"""Resumable, paced retrieval of publicly archived wxFormBuilder forum output.

Keeps the complete capture inventory, with explicit routing for account/session
pages. Attachments are stored as bytes, never executed or unpacked here.
"""
import base64
import collections
import fcntl
import gzip
import hashlib
import json
import os
import re
import shutil
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "corpus/population/wxformbuilder_forum_recovery/cdx_forum.json"
DEST = Path("/mnt/usb/satoshis_data/wxformbuilder_forum")
EXTRA = Path("/mnt/usb/satoshis_data/claude_ml/wxforum_rest")
UA = "satoshi-research/1.0"


def route(row):
    query = urllib.parse.urlsplit(row["original"]).query.lower()
    action = re.search(r"(?:^|[;&])action=([^;&]+)", query)
    action = action.group(1) if action else ""
    if action == "dlattach":
        return "attachment"
    if action == "profile" and ("showposts" in query or "showattachments" in query):
        return "public_posts"
    if action in {"profile", "login", "login2", "register", "reminder", "activate",
                  "logout", "pm", "admin", "helpadmin", "post", "post2", "markasread",
                  "notify", "notifyboard", "sendtopic", "reporttm", "who", "mlist"}:
        return "account_or_session_page"
    if "topic=" in query or action in {"printpage", ".xml"}:
        return "discussion"
    return "context"


def append(name, row):
    with (DEST / name).open("a") as stream:
        stream.write(json.dumps(row, sort_keys=True) + "\n")


def coverage_queue(rows, done):
    """Visit each thread before fetching its historical/URL variants."""
    eligible = [r for r in rows if r["route"] != "account_or_session_page"]
    threads = collections.defaultdict(list)
    for r in eligible:
        match = re.search(r"[?;&]topic=(\d+)(?:\.|[;&]|$)", r["original"])
        if match and r["route"] == "discussion":
            threads[match.group(1)].append(r)
    def preferred(r):
        pre2009 = r["timestamp"] < "20090101"
        first_page = bool(re.search(r"[?;&]topic=\d+\.0(?:[;&]|$)", r["original"]))
        return (not pre2009, not first_page, -int(r["timestamp"]) if pre2009 else int(r["timestamp"]))
    first = {min(group, key=preferred)["key"] for group in threads.values()}
    def order(r):
        if r["key"] in first:
            rank = 0
        elif r["route"] == "attachment" and not r["mimetype"].startswith("image/"):
            rank = 1
        else:
            rank = {"discussion": 2, "public_posts": 3, "attachment": 4, "context": 5}[r["route"]]
        return rank, preferred(r)
    return sorted((r for r in eligible if r["key"] not in done), key=order), len(first)


def main():
    if not os.path.ismount("/mnt/usb"):
        raise RuntimeError("external disk is not mounted")
    DEST.mkdir(parents=True, exist_ok=True)
    lock = (DEST / "collector.lock").open("a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise RuntimeError("another forum collector is already running")
    raw = json.loads(SOURCE.read_text())
    rows = [dict(zip(raw[0], r)) for r in raw[1:]
            if isinstance(r, list) and len(r) == len(raw[0])]
    inventory = []
    for row in rows:
        row["route"] = route(row)
        row["key"] = hashlib.sha256((row["timestamp"] + "\t" + row["original"] + "\t" + row["digest"]).encode()).hexdigest()
        inventory.append(row)
    (DEST / "inventory.json").write_text(json.dumps(inventory, indent=2))
    done = set()
    manifest = DEST / "manifest.jsonl"
    if manifest.exists():
        for line in manifest.open():
            r = json.loads(line)
            if Path(r["path"]).is_file():
                done.add(r["key"])
    # Laptop-side replay recovered a disjoint set of captures and was synced to
    # the external drive.  Count only keys whose payload is actually present so
    # this tail pass fetches the true union gap instead of duplicating 2,088
    # already-held responses.
    extra_manifest = EXTRA / "manifest.jsonl"
    if extra_manifest.exists():
        for line in extra_manifest.open():
            r = json.loads(line)
            if (EXTRA / "payloads" / r["key"]).is_file():
                done.add(r["key"])
    jobs, thread_count = coverage_queue(rows, done)
    max_requests = max(0, int(os.environ.get("WXFORUM_MAX_REQUESTS", "0")))
    batch_limited = bool(max_requests and len(jobs) > max_requests)
    if max_requests:
        jobs = jobs[:max_requests]
    timeout = max(5, min(30, int(os.environ.get("WXFORUM_TIMEOUT", "15"))))
    print("inventory", len(rows), "routes", dict(collections.Counter(r["route"] for r in rows)),
          "complete", len(done), "queued", len(jobs), "threads_first", thread_count,
          "timeout", timeout, flush=True)
    def checkpoint(state):
        summary = {"inventory": len(rows), "routes": dict(collections.Counter(r["route"] for r in rows)),
                   "downloaded_total": len(done), "thread_targets": thread_count,
                   "state": state, "updated_at": datetime.now(timezone.utc).isoformat()}
        temporary = DEST / "summary.json.tmp"
        temporary.write_text(json.dumps(summary, indent=2))
        os.replace(temporary, DEST / "summary.json")
    checkpoint("running")
    consecutive_failures = 0
    for i, row in enumerate(jobs, 1):
        if shutil.disk_usage(DEST).free < 5 * 1024**3:
            raise RuntimeError("less than 5 GiB external free space")
        url = "https://web.archive.org/web/" + row["timestamp"] + "id_/" + row["original"]
        result = dict(row, replay_url=url, retrieved_at=datetime.now(timezone.utc).isoformat())
        blocked = False
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
            with urllib.request.urlopen(req, timeout=timeout) as response:
                data = response.read(64 * 1024**2 + 1)
                if len(data) > 64 * 1024**2:
                    raise ValueError("over 64 MiB; streaming follow-up required")
                result.update(final_url=response.url, headers=dict(response.headers.items()))
            path = DEST / "payloads" / (row["key"] + ".gz")
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(gzip.compress(data, mtime=0))
            result.update(path=str(path), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
            archive_digest = base64.b32encode(hashlib.sha1(data).digest()).decode().rstrip("=")
            result["cdx_digest_matches"] = archive_digest == row["digest"]
            if "html" in row["mimetype"]:
                title = re.search(rb"<title[^>]*>(.*?)</title>", data, re.I | re.S)
                result["title"] = title.group(1).decode("utf-8", "replace").strip() if title else ""
            append("manifest.jsonl", result)
            done.add(row["key"])
            consecutive_failures = 0
            print(i, len(jobs), row["route"], row["timestamp"], len(data), result.get("title", ""), flush=True)
        except Exception as exc:
            consecutive_failures += 1
            result["error"] = repr(exc)
            append("failures.jsonl", result)
            print(i, "FAILED", repr(exc), flush=True)
            blocked = isinstance(exc, urllib.error.HTTPError) and exc.code in (403, 429)
        if blocked or consecutive_failures >= 3:
            print("Stopped for access restriction or three consecutive failures; retry later.", flush=True)
            checkpoint("stopped_access_or_network_failures")
            return 2
        checkpoint("running")
        time.sleep(3)
    else:
        checkpoint("batch_complete" if batch_limited else "queue_complete")


if __name__ == "__main__":
    raise SystemExit(main() or 0)
