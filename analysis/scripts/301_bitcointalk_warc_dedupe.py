#!/usr/bin/env python3
"""Collapse parsed BitcoinTalk WARC snapshots to stable unique post IDs.

All snapshot instances remain in the range files. This derived corpus keeps the
longest visible version of each post plus capture counts and first/last capture.
No network access is performed.
"""

from __future__ import annotations

import argparse
import gzip
import json
import sqlite3
from pathlib import Path


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("parsed", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(args.output / "unique_posts.sqlite")
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA synchronous=NORMAL")
    db.execute("CREATE TABLE IF NOT EXISTS posts(post_id TEXT PRIMARY KEY, record TEXT NOT NULL, text_len INTEGER NOT NULL, captures INTEGER NOT NULL, first_capture TEXT, last_capture TEXT)")
    instances = 0
    for source in sorted(args.parsed.glob("range_*.posts.jsonl.gz")):
        with gzip.open(source, "rt", encoding="utf-8") as handle:
            for line in handle:
                row = json.loads(line); instances += 1
                pid = row.get("post_id")
                if not pid: continue
                capture = row.get("capture") or ""
                size = len(row.get("text") or "") + len(row.get("code") or "")
                db.execute(
                    """INSERT INTO posts VALUES(?,?,?,?,?,?)
                    ON CONFLICT(post_id) DO UPDATE SET
                      record=CASE WHEN excluded.text_len>posts.text_len THEN excluded.record ELSE posts.record END,
                      text_len=MAX(posts.text_len,excluded.text_len), captures=posts.captures+1,
                      first_capture=MIN(posts.first_capture,excluded.first_capture),
                      last_capture=MAX(posts.last_capture,excluded.last_capture)""",
                    (pid, json.dumps(row, ensure_ascii=False, sort_keys=True), size, 1, capture, capture),
                )
                if instances % 10000 == 0: db.commit()
        db.commit()
        print(json.dumps({"range": source.name, "instances": instances}), flush=True)
    unique = 0
    with gzip.open(args.output / "unique_posts.jsonl.gz", "wt", encoding="utf-8", compresslevel=6) as out:
        for record, captures, first, last in db.execute("SELECT record,captures,first_capture,last_capture FROM posts ORDER BY CAST(post_id AS INTEGER)"):
            row = json.loads(record); row.update(snapshot_captures=captures, first_capture=first, last_capture=last)
            out.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"); unique += 1
    summary = {"snapshot_instances": instances, "unique_posts": unique, "dedupe_key": "stable SMF post_id", "selection": "longest visible version; first/last capture retained"}
    (args.output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary))
    db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
