"""Recover public PokerAI forum/wiki material from the held Wayback census.

The census already contains distinct-digest captures through 2010.  This pass
keeps public discussion, wiki and technical article pages, excludes account,
login and search routes, paces replay requests, verifies CDX SHA-1 digests and
stops on access refusal or repeated transport failures.
"""
import base64
import gzip
import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CENSUS = ROOT / "analysis/results/source_discovery/wayback_capture_census.json"
OUT = Path("/mnt/usb/satoshis_data/pokerai_wayback")
UA = "satoshi-research/1.0"


def route(url):
    u = urllib.parse.urlsplit(url)
    path = urllib.parse.unquote(u.path).lower()
    query = urllib.parse.parse_qs(u.query)
    blocked = ("memberlist", "profile", "login", "register", "posting.php", "search.php", "faq.php")
    if any(x in path for x in blocked):
        return None
    if "viewtopic" in path or "viewforum" in path:
        return "forum"
    if "/wiki/" in path:
        return "wiki"
    if path.endswith((".html", ".htm", ".txt", "/")) or "/files/article/" in path:
        return "technical_context"
    if "download.php" in path and (query.get("id") or query.get("f")):
        return "attachment"
    return None


def main():
    if not os.path.ismount("/mnt/usb"):
        raise SystemExit("USB is not mounted")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "payloads").mkdir(exist_ok=True)
    data = json.loads(CENSUS.read_text())
    target = next(t for t in data["targets"] if t.get("pattern") == "pokerai.org/*")
    jobs = []
    for row in target["captures"]:
        kind = route(row.get("original", ""))
        if kind and row.get("mimetype") in ("text/html", "text/plain", "application/xhtml+xml", "unk"):
            key = hashlib.sha256((row["timestamp"] + "\t" + row["original"] + "\t" + row.get("digest", "")).encode()).hexdigest()
            jobs.append((key, kind, row))
    done = set()
    manifest = OUT / "manifest.jsonl"
    if manifest.exists():
        for line in manifest.open():
            try:
                done.add(json.loads(line)["key"])
            except Exception:
                pass
    failures = OUT / "failures.jsonl"
    fetched = 0
    consecutive = 0
    with manifest.open("a") as good, failures.open("a") as bad:
        for key, kind, row in jobs:
            if key in done:
                continue
            time.sleep(2.5)
            url = f"https://web.archive.org/web/{row['timestamp']}id_/{row['original']}"
            try:
                req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
                with urllib.request.urlopen(req, timeout=45) as response:
                    payload = response.read(32 * 1024 * 1024 + 1)
                if len(payload) > 32 * 1024 * 1024:
                    raise ValueError("payload exceeds 32 MiB guard")
            except urllib.error.HTTPError as exc:
                bad.write(json.dumps({"key": key, "url": url, "error": f"HTTP {exc.code}"}) + "\n"); bad.flush()
                if exc.code in (401, 403, 429):
                    print(f"stopped on archive access refusal {exc.code}", flush=True)
                    break
                consecutive += 1
                if consecutive >= 4:
                    print("stopped after four consecutive failures", flush=True)
                    break
                continue
            except Exception as exc:
                bad.write(json.dumps({"key": key, "url": url, "error": repr(exc)}) + "\n"); bad.flush()
                consecutive += 1
                if consecutive >= 4:
                    print("stopped after four consecutive failures", flush=True)
                    break
                continue
            consecutive = 0
            observed = base64.b32encode(hashlib.sha1(payload).digest()).decode().rstrip("=")
            expected = row.get("digest", "")
            dest = OUT / "payloads" / (key + ".gz")
            dest.write_bytes(gzip.compress(payload, compresslevel=6, mtime=0))
            record = {
                "key": key, "route": kind, "timestamp": row["timestamp"],
                "original": row["original"], "replay_url": url,
                "bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest(),
                "cdx_sha1": expected, "observed_sha1": observed,
                "digest_matches": not expected or expected == observed,
                "payload": str(dest),
            }
            good.write(json.dumps(record) + "\n"); good.flush(); fetched += 1
            if fetched % 100 == 0:
                print(json.dumps({"fetched_this_run": fetched, "eligible": len(jobs), "previously_done": len(done)}), flush=True)
    total = sum(1 for _ in manifest.open()) if manifest.exists() else 0
    summary = {
        "state": "complete" if total == len(jobs) else "partial",
        "census_captures": len(target["captures"]), "eligible": len(jobs),
        "downloaded": total, "fetched_this_run": fetched,
        "scope": "Public PokerAI technical forum/wiki/article pages through the held 2010 Wayback census.",
        "limitation": "Capture dates are not necessarily post dates; parsing and post-level deduplication remain required.",
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()
