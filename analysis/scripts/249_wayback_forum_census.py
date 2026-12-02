#!/usr/bin/env python3
"""Resumable, sequential Wayback CDX census for missing developer forums.

This records capture metadata only.  Payload retrieval is a later, separately
rate-limited stage after the exact archive surface has been measured.
"""
from __future__ import annotations

from datetime import datetime, timezone
import gzip
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import urllib.error
import urllib.parse
import urllib.request


OUT = Path("/mnt/usb/satoshis_data/gap_sources/wayback_forum_census")
UA = "satoshi-research/1.0"
FIELDS = "timestamp,original,mimetype,statuscode,digest,length"
TARGETS = {
    "codeguru": ("forums.codeguru.com/*", "1999", "2009"),
    "msdn_legacy": ("forums.microsoft.com/MSDN/*", "2005", "2009"),
    "msdn_social": ("social.msdn.microsoft.com/Forums/*", "2008", "2009"),
    "oracle_bdb": ("forums.oracle.com/forums/forum.jspa?forumID=271*", "2005", "2009"),
    "oracle_bdb_ha": ("forums.oracle.com/forums/forum.jspa?forumID=272*", "2005", "2009"),
    "oracle_bdb_je": ("forums.oracle.com/forums/forum.jspa?forumID=273*", "2005", "2009"),
}


def atomic(path: Path, data: bytes) -> None:
    tmp = path.with_name(path.name + ".part")
    tmp.write_bytes(data)
    tmp.replace(path)


def main(label: str) -> None:
    if not os.path.ismount("/mnt/usb"):
        raise RuntimeError("USB is not mounted")
    if label not in TARGETS:
        raise SystemExit("target must be one of: " + ", ".join(TARGETS))
    pattern, start, end = TARGETS[label]
    dest = OUT / label
    pages = dest / "pages"
    pages.mkdir(parents=True, exist_ok=True)
    complete = dest / "summary.json"
    if complete.exists():
        print(complete.read_text())
        return
    state_path = dest / "state.json"
    state = json.loads(state_path.read_text()) if state_path.exists() else {"page": 0, "resume_key": None}
    page = int(state["page"])
    resume = state.get("resume_key")
    rows: dict[tuple[str, str, str], dict] = {}
    for old in sorted(pages.glob("*.json.gz")):
        for row in json.loads(gzip.decompress(old.read_bytes())):
            if not all(k in row for k in ("timestamp", "original", "digest")):
                continue
            rows[(row["timestamp"], row["original"], row["digest"])] = row
    while True:
        params = {
            "url": pattern, "from": start, "to": end, "output": "json",
            "fl": FIELDS, "filter": ["statuscode:200", "mimetype:text/html"],
            "collapse": "digest", "limit": "10000", "showResumeKey": "true",
        }
        if resume:
            params["resumeKey"] = resume
        url = "https://web.archive.org/cdx/search/cdx?" + urllib.parse.urlencode(params, doseq=True)
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=300) as response:
                raw = response.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 429) or e.code >= 500:
                atomic(dest / "stopped.json", (json.dumps({"state": "stopped_on_refusal", "http": e.code, "url": url,
                       "at_utc": datetime.now(timezone.utc).isoformat()}, indent=2) + "\n").encode())
                print(json.dumps({"state": "stopped_on_refusal", "http": e.code}), flush=True)
                return
            raise
        data = json.loads(raw)
        header = data[0] if data and isinstance(data[0], list) else FIELDS.split(",")
        # CDX JSON encodes the resume marker after a blank row as a one-item
        # list, not as a bare JSON string.  Keep only full-width data rows.
        batch = [dict(zip(header, x)) for x in data[1:]
                 if isinstance(x, list) and len(x) == len(header)]
        next_resume = next((x[0] for x in reversed(data[1:])
                            if isinstance(x, list) and len(x) == 1 and x[0]), None)
        packed = gzip.compress(json.dumps(batch, separators=(",", ":")).encode(), compresslevel=6, mtime=0)
        atomic(pages / f"{page:05d}.json.gz", packed)
        for row in batch:
            rows[(row["timestamp"], row["original"], row["digest"])] = row
        page += 1
        atomic(state_path, (json.dumps({"page": page, "resume_key": next_resume, "captures": len(rows)}, indent=2) + "\n").encode())
        print(json.dumps({"label": label, "page": page, "batch": len(batch), "unique": len(rows), "has_resume": bool(next_resume)}), flush=True)
        if not next_resume:
            break
        resume = next_resume
        time.sleep(10)
    target = dest / "captures.jsonl.gz"
    part = target.with_name(target.name + ".part")
    with gzip.open(part, "wt", encoding="utf-8", compresslevel=6) as fh:
        for row in sorted(rows.values(), key=lambda x: (x["timestamp"], x["original"], x["digest"])):
            fh.write(json.dumps(row, separators=(",", ":")) + "\n")
    part.replace(target)
    result = {
        "state": "complete", "label": label, "pattern": pattern, "from": start, "to": end,
        "captures": len(rows), "pages": page, "path": str(target), "bytes": target.stat().st_size,
        "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
        "completed_utc": datetime.now(timezone.utc).isoformat(),
        "limits": "CDX status 200, text/html, digest-collapsed capture metadata; no payloads retrieved in this stage.",
    }
    atomic(complete, (json.dumps(result, indent=2, sort_keys=True) + "\n").encode())
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
