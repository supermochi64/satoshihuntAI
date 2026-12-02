#!/usr/bin/env python3
"""Normalize the Server Fault, Super User, and MetaFilter public dumps.

The Stack Exchange archives are read directly through 7z, one XML member at a
time.  No expanded XML is written.  MetaFilter's official timing-only dump is
converted to stable gzip TSV files while preserving its public IDs.
"""
from __future__ import annotations

import csv
from datetime import datetime
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
import zipfile


BASE = Path("/mnt/usb/satoshis_data/gap_sources")
STACK = BASE / "stackexchange"
META = BASE / "metafilter_infodump"
END = "2015-01-01"


def atomic_json(path: Path, value: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    tmp.replace(path)


def verified(path: Path) -> None:
    receipt = path.with_name(path.name + ".receipt.json")
    if not receipt.exists():
        raise RuntimeError(f"missing receipt: {receipt}")
    data = json.loads(receipt.read_text())
    # Gap-source acquisition receipts use ``state=complete`` after hashing;
    # older acquisition code used ``status=verified``.
    if data.get("status") != "verified" and data.get("state") != "complete":
        raise RuntimeError(f"source is not verified: {path}")


def seven_stream(archive: Path, member: str):
    return subprocess.Popen(
        ["7z", "x", "-so", str(archive), member],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )


def stack_member(site: str, member: str) -> None:
    archive = STACK / f"{site}.com.7z"
    verified(archive)
    label = {"serverfault": "Server Fault", "superuser": "Super User"}[site]
    outdir = STACK / f"{site}_normalized"
    outdir.mkdir(exist_ok=True)
    stem = member.removesuffix(".xml").lower()
    summary = outdir / f"{stem}_summary.json"
    if summary.exists():
        print(json.dumps({"state": "already_complete", "path": str(summary)}))
        return
    suffix = "_labels.tsv.gz" if member == "Users.xml" else "_2008_2014.jsonl.gz"
    target = outdir / f"{stem}{suffix}"
    part = target.with_name(target.name + ".part")
    rows = kept = 0
    first = last = None
    started = time.monotonic()
    proc = seven_stream(archive, member)
    assert proc.stdout is not None and proc.stderr is not None
    with gzip.open(part, "wt", encoding="utf-8", compresslevel=3, newline="") as fh:
        writer = None
        if member == "Users.xml":
            writer = csv.writer(fh, delimiter="\t", lineterminator="\n")
            writer.writerow(["user_id", "display_name", "account_id", "created_at"])
        parser = ET.iterparse(proc.stdout, events=("start", "end"))
        _, root = next(parser)
        for event, elem in parser:
            if event != "end" or elem.tag != "row":
                continue
            rows += 1
            r = elem.attrib
            date = r.get("CreationDate", "")
            if member == "Users.xml":
                assert writer is not None
                writer.writerow([r.get("Id", ""), r.get("DisplayName", ""),
                                 r.get("AccountId", ""), date])
                kept += 1
            elif date and date < END:
                rec = {
                    "source": f"{label} public data dump",
                    "site": site,
                    "id": r.get("Id"),
                    "datetime_utc": date,
                    "user_id": r.get("OwnerUserId") if member == "Posts.xml" else r.get("UserId"),
                    "text": r.get("Body", "") if member == "Posts.xml" else r.get("Text", ""),
                    "text_format": "HTML as supplied by public XML" if member == "Posts.xml" else "plain text as supplied by public XML",
                }
                if member == "Posts.xml":
                    rec.update({
                        "genre": "qa_post", "post_type": r.get("PostTypeId"),
                        "parent_id": r.get("ParentId"), "title": r.get("Title"),
                        "tags": r.get("Tags"), "content_license": r.get("ContentLicense"),
                        "source_url": f"https://{site}.com/" +
                                      (("a/" if r.get("PostTypeId") == "2" else "q/") + r.get("Id", "")),
                    })
                else:
                    pid = r.get("PostId", "")
                    rec.update({"genre": "qa_comment", "post_id": pid,
                                "source_url": f"https://{site}.com/posts/{pid}#comment{r.get('Id','')}_{pid}"})
                fh.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")
                kept += 1
                first = date if first is None else min(first, date)
                last = date if last is None else max(last, date)
            elem.clear()
            if rows % 5000 == 0:
                root.clear()
            if rows % 500000 == 0:
                print(json.dumps({"site": site, "member": member, "scanned": rows, "kept": kept}), flush=True)
    err = proc.stderr.read().decode("utf-8", "replace")
    rc = proc.wait()
    if rc:
        raise RuntimeError(f"7z failed ({rc}): {err[-1000:]}")
    part.replace(target)
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    result = {
        "state": "complete", "site": site, "member": member,
        "source": str(archive), "source_rows": rows, "exported_rows": kept,
        "range_rule": "CreationDate < 2015-01-01" if member != "Users.xml" else "all public users; minimal label fields only",
        "first": first, "last": last, "path": str(target), "bytes": target.stat().st_size,
        "sha256": digest, "elapsed_seconds": round(time.monotonic() - started),
        "privacy": "Only public numeric IDs, display names, account IDs and creation dates are retained from Users.xml; profile/contact fields are excluded.",
    }
    atomic_json(summary, result)
    print(json.dumps(result), flush=True)


def meta_date(raw: str) -> str:
    # Example: Dec  8 2003 01:42:13:800PM
    clean = " ".join(raw.split())
    return datetime.strptime(clean, "%b %d %Y %I:%M:%S:%f%p").isoformat()


def metafilter() -> None:
    outdir = META / "normalized"
    outdir.mkdir(exist_ok=True)
    summary_path = outdir / "summary.json"
    if summary_path.exists():
        print(json.dumps({"state": "already_complete", "path": str(summary_path)}))
        return
    results = []
    for src in sorted(META.glob("*.txt.zip")):
        verified(src)
        target = outdir / (src.name.removesuffix(".txt.zip") + ".tsv.gz")
        part = target.with_name(target.name + ".part")
        rows = kept = 0
        continuations = 0
        first = last = None
        with zipfile.ZipFile(src) as zf:
            names = [n for n in zf.namelist() if not n.endswith("/")]
            if len(names) != 1:
                raise RuntimeError(f"unexpected members in {src}: {names}")
            with zf.open(names[0]) as raw, gzip.open(part, "wt", encoding="utf-8", newline="") as dst:
                lines = (b.decode("utf-8", "replace").rstrip("\r\n") for b in raw)
                archive_stamp = next(lines)
                header = next(lines).split("\t")
                writer = csv.writer(dst, delimiter="\t", lineterminator="\n")
                date_col = header.index("datestamp") if "datestamp" in header else header.index("joindate")
                has_reason = header[-1].casefold() == "reason"
                columns = header[:-1] if has_reason else header
                writer.writerow(columns + [header[date_col] + "_site_iso"])
                for line in lines:
                    if not line:
                        continue
                    fields = line.split("\t", len(header) - 1)
                    if has_reason and rows and (len(fields) < date_col + 1
                                                or not fields[0].isdigit()):
                        continuations += 1
                        continue
                    if len(fields) != len(header):
                        raise RuntimeError(f"bad field count in {src} row {rows + 1}")
                    iso = meta_date(fields[date_col])
                    rows += 1
                    if iso[:10] < END:
                        writer.writerow(fields[:len(columns)] + [iso])
                        kept += 1
                        first = iso if first is None else min(first, iso)
                        last = iso if last is None else max(last, iso)
        part.replace(target)
        result = {
            "source": str(src), "archive_stamp": archive_stamp, "source_rows": rows,
            "exported_rows": kept, "range_rule": "event/join date < 2015-01-01",
            "reason_continuation_lines": continuations,
            "first": first, "last": last, "path": str(target), "bytes": target.stat().st_size,
            "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
        }
        results.append(result)
        print(json.dumps(result), flush=True)
    atomic_json(summary_path, {
        "state": "complete", "source": "MetaFilter official infodump",
        "limits": "The official infodump is metadata/timing only; it contains no post or comment text.",
        "clock": "ISO fields preserve the source clock without inferring a timezone.",
        "reason": "Deletion reason fields and their continuation lines remain in the original ZIP.",
        "files": results, "exported_rows": sum(x["exported_rows"] for x in results),
    })


def main() -> None:
    if not os.path.ismount("/mnt/usb"):
        raise RuntimeError("USB is not mounted")
    if len(sys.argv) < 2:
        raise SystemExit("usage: 246_normalize_gap_sources.py stack SITE MEMBER | metafilter")
    if sys.argv[1] == "stack":
        stack_member(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "metafilter":
        metafilter()
    else:
        raise SystemExit("unknown mode")


if __name__ == "__main__":
    main()
