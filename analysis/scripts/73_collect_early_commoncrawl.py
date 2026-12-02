#!/usr/bin/env python3
"""Collect exact early Common Crawl ARC records for identity-relevant targets."""

from __future__ import annotations

import concurrent.futures as futures
import gzip
import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "corpus" / "population" / "commoncrawl_early_context"
RECORDS = OUT / "records"
# The 2008-2009 endpoint currently opens a connection but repeatedly times out
# before returning headers. Preserve that as an explicit gap and collect the
# responsive early index first; add the older index on a later retry.
INDEXES = ("CC-MAIN-2009-2010",)
TARGETS = (
    ("bitcoin_org", "bitcoin.org", "domain"),
    ("bitcoin_sourceforge", "bitcoin.sourceforge.net", "domain"),
    ("anonymousspeech", "anonymousspeech.com", "domain"),
    ("vistomail", "vistomail.com", "domain"),
    ("financial_cryptography", "financialcryptography.com", "domain"),
    ("unenumerated", "unenumerated.blogspot.com", "domain"),
    ("bitcoin_whois", "who.is/whois/bitcoin.org", "exact"),
    ("bitcoin_domaintools", "whois.domaintools.com/bitcoin.org", "exact"),
    ("satoshi_p2p_profile", "p2pfoundation.ning.com/profile/SatoshiNakamoto", "exact"),
    ("wxwidgets_forum_root", "forums.wxwidgets.org/", "exact"),
)
UA = "satoshi-public-history-research/1.0"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def query(index: str, label: str, url: str, match_type: str) -> list[dict]:
    endpoint = f"https://index.commoncrawl.org/{index}-index"
    params = urllib.parse.urlencode(
        {"url": url, "matchType": match_type, "output": "json", "filter": "status:200"}
    )
    last_error: Exception | None = None
    for attempt in range(6):
        try:
            request = urllib.request.Request(endpoint + "?" + params, headers={"User-Agent": UA})
            with urllib.request.urlopen(request, timeout=120) as response:
                body = response.read().decode("utf-8", "replace")
            rows = []
            for line in body.splitlines():
                if not line.startswith("{"):
                    continue
                row = json.loads(line)
                if not all(field in row for field in ("filename", "offset", "length", "url", "timestamp")):
                    continue
                row.update({"index": index, "target_label": label, "query_url": url, "match_type": match_type})
                rows.append(row)
            return rows
        except Exception as error:
            last_error = error
            time.sleep(min(60, 5 * (attempt + 1)))
    print(f"QUERY_FAILED {index} {label}: {last_error!r}", flush=True)
    return []


def record_key(row: dict) -> str:
    identity = "\t".join(
        str(row[field]) for field in ("index", "filename", "offset", "length", "url", "timestamp")
    )
    return hashlib.sha256(identity.encode()).hexdigest()


def fetch(row: dict) -> dict:
    key = record_key(row)
    destination = RECORDS / key[:2] / f"{row['timestamp']}_{key[2:18]}.arc-record.gz"
    destination.parent.mkdir(parents=True, exist_ok=True)
    expected = int(row["length"])
    offset = int(row["offset"])
    source_url = "https://data.commoncrawl.org/" + row["filename"]
    last_error: Exception | None = None
    for attempt in range(5):
        try:
            if destination.exists() and destination.stat().st_size == expected:
                compressed = destination.read_bytes()
            else:
                request = urllib.request.Request(
                    source_url,
                    headers={"User-Agent": UA, "Range": f"bytes={offset}-{offset + expected - 1}"},
                )
                with urllib.request.urlopen(request, timeout=240) as response:
                    if response.status != 206 or not response.headers.get("Content-Range"):
                        raise OSError(f"range request not honored: HTTP {response.status}")
                    compressed = response.read(expected + 1)
                if len(compressed) != expected:
                    raise OSError(f"range size {len(compressed)} != {expected}")
                temporary = destination.with_suffix(".tmp")
                temporary.write_bytes(compressed)
                temporary.replace(destination)
            uncompressed = gzip.decompress(compressed)
            first_line = uncompressed.split(b"\n", 1)[0].decode("utf-8", "replace")
            return {
                **row,
                "record_key": key,
                "source_url": source_url,
                "range_start": offset,
                "range_end": offset + expected - 1,
                "path": destination.relative_to(ROOT).as_posix(),
                "compressed_bytes": len(compressed),
                "uncompressed_bytes": len(uncompressed),
                "sha256_compressed": sha256(compressed),
                "sha256_uncompressed": sha256(uncompressed),
                "gzip_integrity": "pass",
                "arc_first_line": first_line,
                "status_local": "downloaded",
                "error": None,
            }
        except Exception as error:
            last_error = error
            time.sleep(min(60, 5 * (attempt + 1)))
    return {**row, "record_key": key, "status_local": "failed", "error": repr(last_error)}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    index_rows = []
    query_counts = Counter()
    for index in INDEXES:
        for label, url, match_type in TARGETS:
            rows = query(index, label, url, match_type)
            index_rows.extend(rows)
            query_counts[f"{index}:{label}"] = len(rows)
            print(f"INDEX {index} {label} {len(rows)}", flush=True)
            time.sleep(1)

    unique = {}
    labels_by_key: dict[str, set[str]] = {}
    for row in index_rows:
        key = record_key(row)
        unique.setdefault(key, row)
        labels_by_key.setdefault(key, set()).add(row["target_label"])
    with (OUT / "index_records.jsonl").open("w", encoding="utf-8") as output:
        for row in sorted(index_rows, key=lambda r: (r["index"], r["target_label"], r["timestamp"], r["url"])):
            output.write(json.dumps(row, sort_keys=True) + "\n")

    rows = []
    jobs = [unique[key] for key in sorted(unique)]
    with futures.ThreadPoolExecutor(max_workers=4) as pool:
        for number, result in enumerate(pool.map(fetch, jobs), 1):
            result["target_labels"] = sorted(labels_by_key[result["record_key"]])
            rows.append(result)
            if number % 25 == 0 or number == len(jobs):
                print(f"FETCH {number}/{len(jobs)} {result['status_local']}", flush=True)
    rows.sort(key=lambda row: (row.get("timestamp", ""), row.get("url", ""), row["record_key"]))
    with (OUT / "manifest.jsonl").open("w", encoding="utf-8") as output:
        for row in rows:
            output.write(json.dumps(row, sort_keys=True) + "\n")
    successes = [row for row in rows if row["status_local"] == "downloaded"]
    failures = [row for row in rows if row["status_local"] == "failed"]
    summary = {
        "source": "Common Crawl official CDXJ indexes and data.commoncrawl.org ARC ranges",
        "indexes": INDEXES,
        "targets": [dict(label=a, url=b, match_type=c) for a, b, c in TARGETS],
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "index_rows": len(index_rows),
        "unique_records": len(rows),
        "downloaded_records": len(successes),
        "failed_records": len(failures),
        "compressed_bytes": sum(row["compressed_bytes"] for row in successes),
        "uncompressed_bytes": sum(row["uncompressed_bytes"] for row in successes),
        "query_counts": dict(sorted(query_counts.items())),
        "failures": failures,
    }
    (OUT / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, sort_keys=True))
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
