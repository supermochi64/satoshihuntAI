#!/usr/bin/env python3
"""Run the verified IA mbox collector for high-priority regional hierarchies."""

from __future__ import annotations

import argparse
import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ITEMS = [
    "usenet-la",
    "usenet-ca",
    "usenet-tor",
    "usenet-ont",
    "usenet-bc",
    "usenet-ab",
    "usenet-qc",
    "usenet-ie",
]
OUT = ROOT / "corpus" / "usenet" / "regional_hierarchies"


def load_collector():
    source = Path(__file__).with_name("71_collect_canadian_usenet.py")
    spec = importlib.util.spec_from_file_location("verified_ia_mbox_collector", source)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {source}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("items", nargs="*", default=DEFAULT_ITEMS)
    args = parser.parse_args()
    collector = load_collector()
    OUT.mkdir(parents=True, exist_ok=True)
    summaries = []
    for item in args.items:
        if not item.startswith("usenet-") or "/" in item or ".." in item:
            raise SystemExit(f"invalid Internet Archive identifier: {item}")
        print(f"=== {item} ===", flush=True)
        collector.ITEM = item
        collector.BASE = f"https://archive.org/download/{item}/"
        collector.METADATA_URL = f"https://archive.org/metadata/{item}"
        collector.OUT = OUT / item
        collector.main()
        summary = json.loads((collector.OUT / "summary.json").read_text(encoding="utf-8"))
        summaries.append(summary)
    aggregate = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "items": args.items,
        "successful_files": sum(row["successful_files"] for row in summaries),
        "failed_files": sum(row["failed_files"] for row in summaries),
        "compressed_bytes": sum(row["compressed_bytes"] for row in summaries),
        "uncompressed_bytes": sum(row["uncompressed_bytes"] for row in summaries),
        "zip_members": sum(row["zip_members"] for row in summaries),
        "all_publisher_md5_sha1_verified": all(
            row["all_publisher_md5_sha1_verified"] for row in summaries
        ),
        "all_zip_crc_checks_pass": all(row["all_zip_crc_checks_pass"] for row in summaries),
        "summaries": summaries,
    }
    (OUT / "summary.json").write_text(
        json.dumps(aggregate, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(json.dumps(aggregate, sort_keys=True))


if __name__ == "__main__":
    main()
