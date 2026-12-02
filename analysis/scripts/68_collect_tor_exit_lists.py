#!/usr/bin/env python3
"""Collect official TorDNSEL exit-list archives overlapping Satoshi's era."""

from __future__ import annotations

import hashlib
import json
import lzma
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "corpus" / "tor" / "exit_lists_2010_2011"
BASE = "https://collector.torproject.org/archive/exit-lists/"
PATTERN = re.compile(r'href="(exit-list-(?:2010|2011)-\d{2}\.tar\.xz)"')


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(BASE, timeout=60) as response:
        index = response.read().decode("utf-8", "replace")
    names = sorted(set(PATTERN.findall(index)))
    if not names:
        raise SystemExit("official archive index exposed no 2010-2011 files")

    rows = []
    for number, name in enumerate(names, 1):
        url = BASE + name
        path = OUT / name
        if not path.exists():
            request = urllib.request.Request(url, headers={"User-Agent": "public-history-research/1.0"})
            with urllib.request.urlopen(request, timeout=180) as response, path.open("wb") as out:
                while chunk := response.read(1024 * 1024):
                    out.write(chunk)
        # Read the entire xz stream to force its CRC/integrity check.
        uncompressed = 0
        with lzma.open(path, "rb") as f:
            for chunk in iter(lambda: f.read(4 * 1024 * 1024), b""):
                uncompressed += len(chunk)
        rows.append(
            {
                "source_url": url,
                "path": path.relative_to(ROOT).as_posix(),
                "size": path.stat().st_size,
                "sha256": digest(path),
                "xz_integrity": "pass",
                "uncompressed_tar_bytes": uncompressed,
            }
        )
        print(f"{number}/{len(names)} {name}", flush=True)

    with (OUT / "manifest.jsonl").open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, sort_keys=True) + "\n")
    summary = {
        "source": BASE,
        "scope": "all official TorDNSEL exit-list monthly archives dated 2010 or 2011",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "files": len(rows),
        "bytes": sum(row["size"] for row in rows),
        "uncompressed_tar_bytes": sum(row["uncompressed_tar_bytes"] for row in rows),
        "xz_integrity_failures": 0,
    }
    (OUT / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
