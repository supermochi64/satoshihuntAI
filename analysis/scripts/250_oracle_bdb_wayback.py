#!/usr/bin/env python3
"""Recover Oracle Berkeley DB forum index pages and linked public threads.

Input is the completed forumID 271/272/273 CDX census from script 249.  Index
captures are replayed first; thread links found in those pages are then replayed
at the referring capture timestamp.  This is necessarily archive-limited and
must not be called a complete forum database.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import html
import json
import os
from pathlib import Path
import re
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
import gzip


BASE = Path("/mnt/usb/satoshis_data/gap_sources")
CENSUS = BASE / "wayback_forum_census"
OUT = BASE / "oracle_bdb_wayback"
UA = "satoshi-research/1.0"
LABELS = ("oracle_bdb", "oracle_bdb_ha", "oracle_bdb_je")
LINK = re.compile(rb'(?:https?://forums\.oracle\.com)?(?:/?forums/)?thread\.jspa\?[^"\'<>\s]+', re.I)


def db_open() -> sqlite3.Connection:
    OUT.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(OUT / "pages.sqlite")
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA synchronous=NORMAL")
    db.execute("CREATE TABLE IF NOT EXISTS pages (key TEXT PRIMARY KEY, kind TEXT NOT NULL, forum_label TEXT NOT NULL, requested_url TEXT NOT NULL, final_url TEXT NOT NULL, fetched_utc TEXT NOT NULL, status INTEGER NOT NULL, content_type TEXT, sha256 TEXT NOT NULL, raw_bytes INTEGER NOT NULL, zlib_payload BLOB NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS links (url TEXT PRIMARY KEY, forum_label TEXT NOT NULL, referring_timestamp TEXT NOT NULL, referring_capture TEXT NOT NULL)")
    db.commit()
    return db


def fetch(url: str) -> tuple[bytes, str, int, str]:
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=120)
        return r.read(), r.geturl(), r.status, r.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        if e.code in (403, 429) or e.code >= 500:
            raise RuntimeError(f"archive refusal HTTP {e.code}: {url}") from e
        raise


def store(db: sqlite3.Connection, key: str, kind: str, label: str, requested: str, body: bytes, final: str, status: int, ctype: str) -> None:
    db.execute("INSERT OR REPLACE INTO pages VALUES (?,?,?,?,?,?,?,?,?,?,?)", (
        key, kind, label, requested, final, datetime.now(timezone.utc).isoformat(), status,
        ctype, hashlib.sha256(body).hexdigest(), len(body), zlib.compress(body, 6),
    ))
    db.commit()


def census_rows(label: str) -> list[dict]:
    path = CENSUS / label / "captures.jsonl.gz"
    if not path.exists():
        raise RuntimeError(f"census incomplete: {label}")
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        return [json.loads(line) for line in fh]


def normalize_link(raw: bytes) -> str | None:
    value = html.unescape(raw.decode("utf-8", "replace"))
    if value.startswith("/forums/"):
        value = "http://forums.oracle.com" + value
    elif value.startswith("forums/"):
        value = "http://forums.oracle.com/" + value
    elif value.lower().startswith("thread.jspa?"):
        value = "http://forums.oracle.com/forums/" + value
    elif not value.lower().startswith(("http://", "https://")):
        return None
    parsed = urllib.parse.urlsplit(value)
    query = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
    tid = next((v for k, v in query if k.lower() == "threadid" and v.isdigit()), None)
    if not tid:
        return None
    # Preserve pagination/message parameters but remove session/tracking keys.
    keep = [(k, v) for k, v in query if k.lower() in {"threadid", "start", "messageid"}]
    return "http://forums.oracle.com/forums/thread.jspa?" + urllib.parse.urlencode(keep)


def main() -> None:
    if not os.path.ismount("/mnt/usb"):
        raise RuntimeError("USB is not mounted")
    db = db_open()
    fetched_index = 0
    for label in LABELS:
        for row in census_rows(label):
            key = "index:" + row["timestamp"] + ":" + row["digest"]
            existing = db.execute("SELECT zlib_payload FROM pages WHERE key=?", (key,)).fetchone()
            if existing:
                body = zlib.decompress(existing[0])
            else:
                replay = f"https://web.archive.org/web/{row['timestamp']}id_/{row['original']}"
                try:
                    body, final, status, ctype = fetch(replay)
                except urllib.error.HTTPError as error:
                    if error.code not in (404, 410):
                        raise
                    print(json.dumps({"index_unavailable": replay, "http": error.code}), flush=True)
                    time.sleep(5)
                    continue
                store(db, key, "forum_index", label, replay, body, final, status, ctype)
                fetched_index += 1
                time.sleep(5)
            for match in LINK.finditer(body):
                url = normalize_link(match.group(0))
                if url:
                    db.execute("INSERT OR IGNORE INTO links VALUES (?,?,?,?)", (url, label, row["timestamp"], row["original"]))
            db.commit()
            if fetched_index and fetched_index % 10 == 0:
                print(json.dumps({"index_fetched": fetched_index, "links": db.execute("SELECT count(*) FROM links").fetchone()[0]}), flush=True)
    links = db.execute("SELECT url,forum_label,referring_timestamp FROM links ORDER BY url").fetchall()
    fetched_threads = 0
    for url, label, timestamp in links:
        key = "thread:" + hashlib.sha256(url.encode()).hexdigest()
        if db.execute("SELECT 1 FROM pages WHERE key=?", (key,)).fetchone():
            continue
        replay = f"https://web.archive.org/web/{timestamp}id_/{url}"
        try:
            body, final, status, ctype = fetch(replay)
        except urllib.error.HTTPError as e:
            # Ordinary missing captures are recorded as misses; refusals stop.
            if e.code in (404, 410):
                time.sleep(5)
                continue
            raise
        store(db, key, "thread", label, replay, body, final, status, ctype)
        fetched_threads += 1
        if fetched_threads % 10 == 0:
            print(json.dumps({"threads_fetched": fetched_threads, "threads_queued": len(links)}), flush=True)
        time.sleep(5)
    result = {
        "state": "complete", "completed_utc": datetime.now(timezone.utc).isoformat(),
        "index_captures": db.execute("SELECT count(*) FROM pages WHERE kind='forum_index'").fetchone()[0],
        "discovered_thread_urls": len(links),
        "stored_thread_pages": db.execute("SELECT count(*) FROM pages WHERE kind='thread'").fetchone()[0],
        "database": str(OUT / "pages.sqlite"),
        "limits": "Archive-limited: only thread links visible in available forum-index captures, then replayed near the referring timestamp. Not a complete Oracle forum dump.",
    }
    tmp = OUT / "summary.json.part"
    tmp.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    tmp.replace(OUT / "summary.json")
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
