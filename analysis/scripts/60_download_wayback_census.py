"""Download every public capture in the targeted Wayback census, resumably.

Captures use the `id_` replay form to obtain the archived payload without the
Wayback toolbar rewrite. Payload bytes are SHA-256 hashed and gzip-compressed.
"""
from __future__ import annotations

import concurrent.futures as cf
import gzip
import hashlib
import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CENSUS = ROOT / "analysis/results/source_discovery/wayback_capture_census.json"
DEST = ROOT / "corpus/population/wayback_context_2000s"
MANIFEST = DEST / "manifest.jsonl"
FAILURES = DEST / "failures.jsonl"
UA = "satoshi-public-corpus/1.0 (public archival research)"
LOCK = threading.Lock()


def key(label: str, row: dict) -> str:
    return "\t".join((label, row["timestamp"], row["original"], row.get("digest", "")))


def target_path(label: str, row: dict) -> Path:
    token = hashlib.sha256(key(label, row).encode()).hexdigest()
    return DEST / label / token[:2] / f"{row['timestamp']}_{token[2:18]}.payload.gz"


def fetch(job: tuple[str, dict]) -> dict:
    label, row = job
    replay = f"https://web.archive.org/web/{row['timestamp']}id_/{row['original']}"
    last = None
    # Fail fast enough to keep the census moving; failed keys are retained for
    # a later retry pass instead of blocking all workers for several minutes.
    for attempt in range(3):
        try:
            req = urllib.request.Request(replay, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
            with urllib.request.urlopen(req, timeout=45) as response:
                data = response.read()
                final = response.geturl()
                headers = dict(response.headers.items())
            path = target_path(label, row)
            path.parent.mkdir(parents=True, exist_ok=True)
            temp = path.with_suffix(".tmp")
            with temp.open("wb") as raw:
                with gzip.GzipFile(filename="", mode="wb", fileobj=raw, compresslevel=6, mtime=0) as stream:
                    stream.write(data)
            os.replace(temp, path)
            return {
                "key": key(label, row), "label": label, "timestamp": row["timestamp"],
                "original": row["original"], "cdx_digest": row.get("digest"),
                "cdx_length": row.get("length"), "cdx_mimetype": row.get("mimetype"),
                "replay_url": replay, "final_url": final, "bytes_uncompressed": len(data),
                "bytes_gzip": path.stat().st_size, "sha256_uncompressed": hashlib.sha256(data).hexdigest(),
                "content_type": headers.get("Content-Type"), "path": str(path.relative_to(ROOT)),
                "retrieved_at": datetime.now(timezone.utc).isoformat(), "status": "downloaded",
            }
        except urllib.error.HTTPError as exc:
            last = f"HTTP {exc.code}"
            if exc.code not in (429, 500, 502, 503, 504):
                break
        except Exception as exc:
            last = repr(exc)
        time.sleep(min(60, 2 ** attempt))
    raise RuntimeError(last)


def append(path: Path, row: dict) -> None:
    with LOCK:
        with path.open("a") as stream:
            stream.write(json.dumps(row, sort_keys=True) + "\n")
            stream.flush()


def main() -> None:
    DEST.mkdir(parents=True, exist_ok=True)
    completed = set()
    if MANIFEST.exists():
        for line in MANIFEST.open():
            try:
                row = json.loads(line)
                if row.get("status") == "downloaded" and (ROOT / row["path"]).is_file():
                    completed.add(row["key"])
            except Exception:
                pass
    census = json.loads(CENSUS.read_text())
    priority = {name: i for i, name in enumerate((
        "bitcoin_org", "bitcoin_sourceforge", "sourceforge_bitcoin_project",
        "p2pfoundation_satoshi", "anonymousspeech", "vistomail", "wxformbuilder",
        "financial_cryptography", "unenumerated", "or_talk", "pokerai",
    ))}
    targets = sorted(census["targets"], key=lambda x: priority.get(x["label"], 999))
    jobs = [(item["label"], row) for item in targets for row in item["captures"]
            if key(item["label"], row) not in completed]
    print(f"census={sum(x['count'] for x in targets)} complete={len(completed)} remaining={len(jobs)}", flush=True)
    succeeded = failed = raw_bytes = 0
    # Default to one polite stream; the dedicated box may opt into a small
    # bounded value after a successful rate probe.
    workers = max(1, min(4, int(os.environ.get("WAYBACK_WORKERS", "1"))))
    print(f"workers={workers}", flush=True)
    with cf.ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(fetch, job): job for job in jobs}
        for number, future in enumerate(cf.as_completed(futures), 1):
            label, row = futures[future]
            try:
                result = future.result()
                append(MANIFEST, result)
                succeeded += 1
                raw_bytes += result["bytes_uncompressed"]
            except Exception as exc:
                append(FAILURES, {"key": key(label, row), "label": label, "timestamp": row["timestamp"],
                                  "original": row["original"], "error": repr(exc),
                                  "failed_at": datetime.now(timezone.utc).isoformat()})
                failed += 1
            if number % 50 == 0 or number == len(jobs):
                print(f"processed={number}/{len(jobs)} ok={succeeded} failed={failed} raw_bytes={raw_bytes}", flush=True)
    summary = {"census_records": sum(x["count"] for x in targets), "previously_complete": len(completed),
               "downloaded_this_run": succeeded, "failed_this_run": failed,
               "raw_bytes_this_run": raw_bytes, "finished_at": datetime.now(timezone.utc).isoformat()}
    (DEST / "last_run_summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
