#!/usr/bin/env python3
"""Resumable C Board static-archive collector, restricted to reference/search use.

The publisher's robots.txt says:
    Content-Signal: search=yes,ai-train=no,use=reference
This program therefore builds a deterministic reference archive.  Its payloads
must not be used for AI training or supplied as model input.

Modes:
  index                 preserve sitemaps and build a canonical URL inventory
  sample                fetch a sparse thread-ID/date sample for cutoff planning
  boundary              find the first thread created on/after 2009-01-01
  crawl MAX_THREAD_ID   archive sitemap thread pages at or below the chosen ID
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zlib


OUT = Path("/mnt/usb/satoshis_data/gap_sources/cboard_reference")
UA = "satoshi-research/1.0"
SITEMAPS = [f"https://cboard.cprogramming.com/sitemap-{n}.xml" for n in range(1, 6)]
THREAD_RE = re.compile(r"^https://cboard\.cprogramming\.com/[^/]+/(\d+)-[^/]+\.html$")
DATE_RE = re.compile(rb'"datePublished"\s*:\s*"([^"]+)"')
SIGNAL = "search=yes,ai-train=no,use=reference"


def req(url: str, timeout: int = 90) -> tuple[bytes, dict, int]:
    encoded = urllib.parse.quote(url, safe=":/?#[]@!$&'()*+,;=%")
    with urllib.request.urlopen(urllib.request.Request(encoded, headers={"User-Agent": UA}), timeout=timeout) as response:
        return response.read(), dict(response.headers.items()), response.status


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_atomic(path: Path, data: bytes) -> None:
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_bytes(data)
    tmp.replace(path)


def mode_index() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    raw = OUT / "sitemaps"
    raw.mkdir(exist_ok=True)
    robots, headers, status = req("https://cboard.cprogramming.com/robots.txt")
    text = robots.decode("utf-8", "replace")
    if "Content-Signal: " + SIGNAL not in text or "Allow: /" not in text:
        raise RuntimeError("robots/content-signal changed; refusing to continue")
    write_atomic(raw / "robots.txt", robots)
    records = []
    urls: list[str] = []
    for n, url in enumerate(SITEMAPS, 1):
        dest = raw / f"sitemap-{n}.xml"
        if not dest.exists():
            body, hdr, stat = req(url)
            if stat != 200 or b"<urlset" not in body[:500]:
                raise RuntimeError(f"bad sitemap response: {url} status={stat}")
            write_atomic(dest, body)
            time.sleep(2)
        body = dest.read_bytes()
        root = ET.fromstring(body)
        locs = [x.text for x in root.findall("{http://www.sitemaps.org/schemas/sitemap/0.9}url/{http://www.sitemaps.org/schemas/sitemap/0.9}loc") if x.text]
        urls.extend(locs)
        records.append({"url": url, "path": str(dest), "bytes": len(body), "sha256": sha(body), "urls": len(locs)})
    seen = set()
    rows = []
    for url in urls:
        m = THREAD_RE.match(url)
        if not m or url in seen:
            continue
        seen.add(url)
        rows.append((int(m.group(1)), url))
    rows.sort(key=lambda x: (x[0], x[1]))
    target = OUT / "thread_pages.tsv.gz"
    part = target.with_name(target.name + ".part")
    with gzip.open(part, "wt", encoding="utf-8", compresslevel=6) as fh:
        fh.write("thread_id\turl\n")
        for tid, url in rows:
            fh.write(f"{tid}\t{url}\n")
    part.replace(target)
    counts: dict[int, int] = {}
    for tid, _ in rows:
        counts[tid] = counts.get(tid, 0) + 1
    result = {
        "state": "complete", "created_utc": datetime.now(timezone.utc).isoformat(),
        "robots_sha256": sha(robots), "content_signal": SIGNAL,
        "restriction": "Reference/search indexing only. Never use payloads for AI training or as model input.",
        "sitemaps": records, "all_sitemap_urls": len(urls),
        "thread_page_urls": len(rows), "unique_threads": len(counts),
        "min_thread_id": min(counts) if counts else None, "max_thread_id": max(counts) if counts else None,
        "inventory": str(target), "inventory_sha256": sha(target.read_bytes()),
    }
    write_atomic(OUT / "index_summary.json", (json.dumps(result, indent=2, sort_keys=True) + "\n").encode())
    print(json.dumps(result), flush=True)


def inventory() -> dict[int, list[str]]:
    path = OUT / "thread_pages.tsv.gz"
    if not path.exists():
        raise RuntimeError("run index first")
    result: dict[int, list[str]] = {}
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        next(fh)
        for line in fh:
            raw, url = line.rstrip("\n").split("\t", 1)
            result.setdefault(int(raw), []).append(url)
    return result


def database() -> sqlite3.Connection:
    db = sqlite3.connect(OUT / "reference_pages.sqlite")
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA synchronous=NORMAL")
    db.execute("CREATE TABLE IF NOT EXISTS pages (url TEXT PRIMARY KEY, thread_id INTEGER NOT NULL, fetched_utc TEXT NOT NULL, status INTEGER NOT NULL, content_type TEXT, sha256 TEXT NOT NULL, date_published TEXT, raw_bytes INTEGER NOT NULL, zlib_payload BLOB NOT NULL)")
    db.execute("CREATE INDEX IF NOT EXISTS pages_thread ON pages(thread_id)")
    db.commit()
    return db


def fetch_one(db: sqlite3.Connection, tid: int, url: str) -> str | None:
    if db.execute("SELECT 1 FROM pages WHERE url=?", (url,)).fetchone():
        row = db.execute("SELECT date_published FROM pages WHERE url=?", (url,)).fetchone()
        return row[0] if row else None
    body, headers, status = req(url)
    if status != 200:
        raise RuntimeError(f"unexpected HTTP {status}: {url}")
    m = DATE_RE.search(body)
    date = m.group(1).decode("utf-8", "replace") if m else None
    db.execute("INSERT INTO pages VALUES (?,?,?,?,?,?,?,?,?)", (
        url, tid, datetime.now(timezone.utc).isoformat(), status,
        headers.get("Content-Type"), sha(body), date, len(body), zlib.compress(body, 6),
    ))
    db.commit()
    return date


def mode_sample() -> None:
    inv = inventory()
    tids = sorted(inv)
    # Deterministic quantiles plus extra density around the likely 2008 boundary.
    picks = {tids[round(i * (len(tids) - 1) / 40)] for i in range(41)}
    db = database()
    out = []
    for tid in sorted(picks):
        try:
            date = fetch_one(db, tid, inv[tid][0])
        except urllib.error.HTTPError as e:
            if e.code in (403, 429) or e.code >= 500:
                raise RuntimeError(f"publisher refusal HTTP {e.code}; stopping") from e
            raise
        out.append({"thread_id": tid, "date_published": date, "url": inv[tid][0]})
        print(json.dumps(out[-1]), flush=True)
        time.sleep(2)
    write_atomic(OUT / "date_sample.json", (json.dumps(out, indent=2) + "\n").encode())


def mode_boundary() -> None:
    """Binary-search creation-ordered thread IDs for the 2009 boundary.

    vBulletin assigned these IDs when threads were created.  We retain the
    first post-cutoff ID in the result and crawl only IDs below it; any holes or
    missing sitemap entries therefore cannot cause post-cutoff expansion.
    """
    inv = inventory()
    tids = sorted(inv)
    db = database()
    lo, hi = 0, len(tids)
    checked = []
    while lo < hi:
        mid = (lo + hi) // 2
        tid = tids[mid]
        try:
            date = fetch_one(db, tid, inv[tid][0])
        except urllib.error.HTTPError as e:
            if e.code in (403, 429) or e.code >= 500:
                raise RuntimeError(f"publisher refusal HTTP {e.code}; stopping") from e
            raise
        if not date:
            raise RuntimeError(f"datePublished absent at thread {tid}")
        checked.append({"thread_id": tid, "date_published": date, "url": inv[tid][0]})
        print(json.dumps(checked[-1]), flush=True)
        if date[:10] < "2009-01-01":
            lo = mid + 1
        else:
            hi = mid
        time.sleep(2)
    if lo == 0 or lo >= len(tids):
        raise RuntimeError("cutoff fell outside inventory")
    # Fetch both sides explicitly and record them as the boundary proof.
    before_id, after_id = tids[lo - 1], tids[lo]
    before_date = fetch_one(db, before_id, inv[before_id][0])
    time.sleep(2)
    after_date = fetch_one(db, after_id, inv[after_id][0])
    result = {
        "state": "complete", "cutoff": "2009-01-01T00:00:00Z",
        "max_pre2009_thread_id": before_id, "max_pre2009_date_published": before_date,
        "first_2009_thread_id": after_id, "first_2009_date_published": after_date,
        "pre2009_inventory_threads": lo, "checked": checked,
        "method": "binary search over creation-ordered vBulletin thread IDs; crawl uses IDs strictly below the first 2009 ID",
    }
    write_atomic(OUT / "pre2009_boundary.json", (json.dumps(result, indent=2) + "\n").encode())
    print(json.dumps(result), flush=True)


def mode_crawl(max_id: int) -> None:
    inv = inventory()
    db = database()
    queued = [(tid, url) for tid in sorted(inv) if tid <= max_id for url in sorted(inv[tid])]
    done = db.execute("SELECT count(*) FROM pages WHERE thread_id<=?", (max_id,)).fetchone()[0]
    print(json.dumps({"state": "start", "max_thread_id": max_id, "queued": len(queued), "already_stored": done}), flush=True)
    fetched = 0
    for tid, url in queued:
        try:
            before = db.total_changes
            fetch_one(db, tid, url)
            if db.total_changes > before:
                fetched += 1
                if fetched % 100 == 0:
                    print(json.dumps({"fetched_this_run": fetched, "thread_id": tid, "url": url}), flush=True)
                    if shutil.disk_usage("/mnt/usb").free < 100 * 1024**3:
                        print(json.dumps({"state": "stopped_on_storage_floor", "free_floor_bytes": 100 * 1024**3}), flush=True)
                        return
                if fetched % 1000 == 0:
                    robots, _, _ = req("https://cboard.cprogramming.com/robots.txt")
                    if b"Content-Signal: search=yes,ai-train=no,use=reference" not in robots or b"Allow: /" not in robots:
                        print(json.dumps({"state": "stopped_on_policy_change"}), flush=True)
                        return
                    time.sleep(2)
                time.sleep(2)
        except urllib.error.HTTPError as e:
            if e.code in (403, 429) or e.code >= 500:
                print(json.dumps({"state": "stopped_on_refusal", "http": e.code, "url": url}), flush=True)
                return
            raise
    result = {"state": "complete", "max_thread_id": max_id, "queued": len(queued),
              "stored": db.execute("SELECT count(*) FROM pages WHERE thread_id<=?", (max_id,)).fetchone()[0],
              "database": str(OUT / "reference_pages.sqlite"), "content_signal": SIGNAL,
              "restriction": "Reference/search only; prohibited from AI training/model input."}
    write_atomic(OUT / f"crawl_through_{max_id}_summary.json", (json.dumps(result, indent=2) + "\n").encode())
    print(json.dumps(result), flush=True)


def main() -> None:
    if not os.path.ismount("/mnt/usb"):
        raise RuntimeError("USB is not mounted")
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=("index", "sample", "boundary", "crawl"))
    p.add_argument("max_thread_id", type=int, nargs="?")
    a = p.parse_args()
    if a.mode == "index":
        mode_index()
    elif a.mode == "sample":
        mode_sample()
    elif a.mode == "boundary":
        mode_boundary()
    elif a.max_thread_id is None:
        p.error("crawl requires max_thread_id")
    else:
        mode_crawl(a.max_thread_id)


if __name__ == "__main__":
    main()
