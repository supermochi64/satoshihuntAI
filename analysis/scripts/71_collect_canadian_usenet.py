#!/usr/bin/env python3
"""Download and verify every mbox ZIP in IA's public usenet-can umbrella item."""

from __future__ import annotations

import concurrent.futures as futures
import hashlib
import json
import os
import time
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "corpus" / "usenet" / "canadian_hierarchy"
ITEM = "usenet-can"
BASE = f"https://archive.org/download/{ITEM}/"
METADATA_URL = f"https://archive.org/metadata/{ITEM}"
UA = {"User-Agent": "satoshi-public-history-research/1.0"}


def digests(path: Path) -> tuple[str, str, str]:
    md5 = hashlib.md5(usedforsecurity=False)
    sha1 = hashlib.sha1(usedforsecurity=False)
    sha256 = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            md5.update(chunk)
            sha1.update(chunk)
            sha256.update(chunk)
    return md5.hexdigest(), sha1.hexdigest(), sha256.hexdigest()


def load_metadata() -> tuple[dict, list[dict]]:
    request = urllib.request.Request(METADATA_URL, headers=UA)
    with urllib.request.urlopen(request, timeout=180) as response:
        metadata = json.load(response)
    files = []
    for entry in metadata.get("files", []):
        if entry.get("source") != "original" or not entry.get("name", "").endswith(".mbox.zip"):
            continue
        files.append(
            {
                "name": entry["name"],
                "size": int(entry["size"]),
                "publisher_md5": entry.get("md5"),
                "publisher_sha1": entry.get("sha1"),
            }
        )
    return metadata, sorted(files, key=lambda row: row["name"])


def download(entry: dict) -> dict:
    path = OUT / entry["name"]
    partial = path.with_name(path.name + ".part")
    for attempt in range(6):
        try:
            if path.exists() and path.stat().st_size != entry["size"]:
                path.replace(partial)
            offset = partial.stat().st_size if partial.exists() else 0
            if offset > entry["size"]:
                partial.unlink()
                offset = 0
            if not path.exists():
                headers = dict(UA)
                if offset:
                    headers["Range"] = f"bytes={offset}-"
                url = BASE + urllib.parse.quote(entry["name"])
                request = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(request, timeout=300) as response:
                    if offset and response.status != 206:
                        partial.unlink(missing_ok=True)
                        offset = 0
                    mode = "ab" if offset else "wb"
                    with partial.open(mode) as output:
                        while chunk := response.read(2 * 1024 * 1024):
                            output.write(chunk)
                if partial.stat().st_size != entry["size"]:
                    raise OSError(f"size {partial.stat().st_size} != {entry['size']}")
                os.replace(partial, path)

            md5, sha1, sha256 = digests(path)
            if md5 != entry["publisher_md5"] or sha1 != entry["publisher_sha1"]:
                raise OSError("publisher digest mismatch")
            with zipfile.ZipFile(path) as archive:
                bad_member = archive.testzip()
                members = len(archive.infolist())
                uncompressed = sum(member.file_size for member in archive.infolist())
            if bad_member:
                raise OSError(f"ZIP CRC failure: {bad_member}")
            return {
                **entry,
                "source_url": BASE + urllib.parse.quote(entry["name"]),
                "path": path.relative_to(ROOT).as_posix(),
                "sha256": sha256,
                "md5_verified": True,
                "sha1_verified": True,
                "zip_crc": "pass",
                "zip_members": members,
                "uncompressed_bytes": uncompressed,
                "error": None,
            }
        except Exception as error:
            if attempt == 5:
                return {**entry, "error": repr(error)}
            time.sleep(10 * (attempt + 1))
    raise AssertionError("unreachable")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    metadata, entries = load_metadata()
    (OUT / "internet_archive_metadata.json").write_text(
        json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(f"resolved {len(entries)} original mbox ZIPs / {sum(row['size'] for row in entries)} bytes", flush=True)
    rows = []
    with futures.ThreadPoolExecutor(max_workers=4) as pool:
        for number, row in enumerate(pool.map(download, entries), 1):
            rows.append(row)
            print(f"{number}/{len(entries)} {row['name']} {row.get('error') or 'verified'}", flush=True)
    rows.sort(key=lambda row: row["name"])
    with (OUT / "manifest.jsonl").open("w", encoding="utf-8") as output:
        for row in rows:
            output.write(json.dumps(row, sort_keys=True) + "\n")
    successes = [row for row in rows if not row.get("error")]
    failures = [row for row in rows if row.get("error")]
    summary = {
        "source_item": ITEM,
        "source_metadata_url": METADATA_URL,
        "scope": f"every original .mbox.zip exposed by the Internet Archive {ITEM} umbrella item",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "declared_files": len(entries),
        "successful_files": len(successes),
        "failed_files": len(failures),
        "compressed_bytes": sum(row["size"] for row in successes),
        "uncompressed_bytes": sum(row["uncompressed_bytes"] for row in successes),
        "zip_members": sum(row["zip_members"] for row in successes),
        "all_publisher_md5_sha1_verified": not failures,
        "all_zip_crc_checks_pass": not failures,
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
