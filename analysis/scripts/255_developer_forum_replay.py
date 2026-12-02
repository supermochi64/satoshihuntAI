"""Recover public MSDN and CodeGuru discussion pages from the CDX inventories."""

import base64
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import time
from urllib.error import HTTPError
from urllib.parse import parse_qs, quote, urlsplit
from urllib.request import Request, urlopen

ROOT = Path("/mnt/usb/satoshis_data/gap_sources")
OUT = ROOT / "developer_forum_replay"
USAGE = "satoshi-research/1.0"


def is_discussion(label, url):
    parts = urlsplit(url)
    path = parts.path.lower().rstrip("/")
    query = parse_qs(parts.query.lower())
    if label == "codeguru":
        return path == "/showthread.php" or "/archive/index.php/t-" in path
    if label == "msdn_legacy":
        return ((path.endswith("/showpost.aspx") or path.endswith("/showthread.aspx"))
                and bool(query.get("postid") or query.get("threadid")))
    return "/thread/" in path or "/threads/" in path


def main(mode):
    if not os.path.ismount("/mnt/usb"):
        raise RuntimeError("USB is not mounted")
    OUT.mkdir(exist_ok=True)
    queues = []
    for label in ("codeguru", "msdn_legacy", "msdn_social"):
        source = ROOT / "wayback_forum_census" / label / "captures.jsonl.gz"
        if not source.is_file():
            print(json.dumps({"state": "waiting_for_census", "label": label}), flush=True)
            continue
        rows = {}
        with gzip.open(source, "rt", encoding="utf-8") as stream:
            for line in stream:
                row = json.loads(line)
                if not is_discussion(label, row["original"]):
                    continue
                prior = rows.get(row["digest"])
                if not prior or row["timestamp"] < prior["timestamp"]:
                    rows[row["digest"]] = row
        queue = sorted(rows.values(), key=lambda row: row["timestamp"])
        queues.append((label, queue))
        inventory = OUT / f"{label}_queue.jsonl.gz"
        pending = inventory.with_suffix(".gz.part")
        with gzip.open(pending, "wt", encoding="utf-8") as stream:
            for row in queue:
                stream.write(json.dumps(row) + "\n")
        pending.replace(inventory)
        print(json.dumps({"label": label, "discussion_captures": len(queue)}), flush=True)
    if mode == "index":
        return
    for label, queue in queues:
        dest = OUT / label
        dest.mkdir(exist_ok=True)
        done = {p.stem for p in dest.glob("*.json")}
        stored = len(done)
        missed = 0
        attempted = 0
        for row in queue:
            digest = row["digest"]
            if not digest.isalnum():
                continue
            if digest in done:
                continue
            if mode == "pilot" and attempted >= 200:
                break
            attempted += 1
            if shutil.disk_usage(OUT).free < 100 * 1024**3:
                raise RuntimeError("External drive reserve reached")
            url = quote(f"https://web.archive.org/web/{row['timestamp']}id_/{row['original']}",
                        safe=":/?#[]@!$&'()*+,;=%")
            time.sleep(5)
            try:
                with urlopen(Request(url, headers={"User-Agent": USAGE, "Accept-Encoding": "identity"}), timeout=90) as response:
                    payload = response.read(16 * 1024**2 + 1)
                    final = response.geturl()
            except HTTPError as error:
                if error.code not in (404, 410):
                    raise
                with (dest / "unavailable.jsonl").open("a") as stream:
                    stream.write(json.dumps({"url": url, "status": error.code}) + "\n")
                missed += 1
                continue
            if not final.startswith("https://web.archive.org/") or len(payload) > 16 * 1024**2:
                raise RuntimeError(f"Unexpected replay response for {url}")
            observed = base64.b32encode(hashlib.sha1(payload).digest()).decode().rstrip("=")
            (dest / (digest + ".gz")).write_bytes(gzip.compress(payload, mtime=0))
            receipt = dest / (digest + ".json")
            pending = receipt.with_suffix(".json.part")
            pending.write_text(json.dumps({**row, "replay": url, "final_url": final,
                              "sha256": hashlib.sha256(payload).hexdigest(),
                              "digest_matches": digest == observed}) + "\n")
            pending.replace(receipt)
            stored += 1
            if stored % 100 == 0:
                print(json.dumps({"label": label, "stored": stored, "queued": len(queue)}), flush=True)
        print(json.dumps({"label": label, "stored": stored, "queued": len(queue), "unavailable": missed}), flush=True)


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 2 or sys.argv[1] not in ("index", "pilot", "fetch"):
        raise SystemExit("usage: 255_developer_forum_replay.py index|pilot|fetch")
    main(sys.argv[1])
