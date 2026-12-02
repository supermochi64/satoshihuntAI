#!/usr/bin/env python3
"""Stream official TorDNSEL archives into a compact searchable event index."""

from __future__ import annotations

import csv
import gzip
import hashlib
import json
import tarfile
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "corpus" / "tor" / "exit_lists_2010_2011"
OUTPUT = SOURCE / "exit_address_events.csv.gz"
SUMMARY = SOURCE / "index_summary.json"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    archives = sorted(SOURCE.glob("exit-list-20??-??.tar.xz"))
    addresses: set[str] = set()
    fingerprints: set[str] = set()
    snapshots = events = malformed = 0

    with gzip.open(OUTPUT, "wt", encoding="utf-8", newline="", compresslevel=6) as out:
        writer = csv.writer(out)
        writer.writerow(
            [
                "archive",
                "snapshot",
                "downloaded_utc",
                "fingerprint",
                "published_utc",
                "last_status_utc",
                "exit_address",
                "exit_scanned_utc",
            ]
        )
        for number, archive in enumerate(archives, 1):
            with tarfile.open(archive, "r:xz") as tar:
                for member in tar:
                    if not member.isfile():
                        continue
                    extracted = tar.extractfile(member)
                    if extracted is None:
                        continue
                    snapshots += 1
                    downloaded = fingerprint = published = last_status = ""
                    for raw in extracted:
                        line = raw.decode("utf-8", "replace").strip()
                        if line.startswith("Downloaded "):
                            downloaded = line[11:]
                        elif line.startswith("ExitNode "):
                            fingerprint = line[9:]
                            published = last_status = ""
                            fingerprints.add(fingerprint)
                        elif line.startswith("Published "):
                            published = line[10:]
                        elif line.startswith("LastStatus "):
                            last_status = line[11:]
                        elif line.startswith("ExitAddress "):
                            parts = line.split()
                            if len(parts) != 4 or not fingerprint:
                                malformed += 1
                                continue
                            address = parts[1]
                            scanned = f"{parts[2]} {parts[3]}"
                            addresses.add(address)
                            writer.writerow(
                                [
                                    archive.name,
                                    member.name,
                                    downloaded,
                                    fingerprint,
                                    published,
                                    last_status,
                                    address,
                                    scanned,
                                ]
                            )
                            events += 1
            print(f"{number}/{len(archives)} {archive.name}: {events} events", flush=True)

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "archives": len(archives),
        "snapshots": snapshots,
        "exit_address_events": events,
        "unique_exit_addresses": len(addresses),
        "unique_relay_fingerprints": len(fingerprints),
        "malformed_exit_address_lines": malformed,
        "output": OUTPUT.relative_to(ROOT).as_posix(),
        "output_bytes": OUTPUT.stat().st_size,
        "output_sha256": sha256(OUTPUT),
    }
    SUMMARY.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
