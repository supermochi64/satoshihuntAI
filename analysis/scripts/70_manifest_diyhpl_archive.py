#!/usr/bin/env python3
"""Inventory the public diyhpl.us Bitcoin/Satoshi preservation mirror."""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
COLLECTION = ROOT / "corpus" / "satoshi" / "supplementary" / "downloads" / "diyhpl_bitcoin-satoshi"
LOG = COLLECTION.with_name("diyhpl_bitcoin-satoshi_wget.log")
MANIFEST = COLLECTION / "manifest.jsonl"
SUMMARY = COLLECTION / "summary.json"
EXCLUDED = {MANIFEST.resolve(), SUMMARY.resolve()}

URL_RE = re.compile(r"^--[^ ]+ [^ ]+--\s+(https?://\S+)")
SAVE_RE = re.compile(r"Saving to: [‘'](.+?)[’']\s*$")
HTTP_ERROR_RE = re.compile(r"ERROR (\d{3}):")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_wget_log() -> tuple[dict[str, str], Counter[str]]:
    mappings: dict[str, str] = {}
    errors: Counter[str] = Counter()
    current_url: str | None = None
    if not LOG.exists():
        return mappings, errors
    with LOG.open("r", encoding="utf-8", errors="replace") as stream:
        for line in stream:
            url_match = URL_RE.search(line)
            if url_match:
                current_url = url_match.group(1)
            error_match = HTTP_ERROR_RE.search(line)
            if error_match:
                errors[error_match.group(1)] += 1
            save_match = SAVE_RE.search(line)
            if save_match and current_url:
                saved = Path(save_match.group(1))
                try:
                    key = saved.resolve().relative_to(ROOT).as_posix()
                except ValueError:
                    key = saved.as_posix()
                mappings[key] = current_url
    return mappings, errors


def category(path: Path) -> str:
    rel = path.relative_to(COLLECTION)
    parts = rel.parts
    if "bitcoin-satoshi" in parts:
        index = parts.index("bitcoin-satoshi")
        if len(parts) > index + 2:
            return parts[index + 1]
        return "archive-root"
    return parts[0] if len(parts) > 1 else "mirror-metadata"


def extension(path: Path) -> str:
    suffixes = "".join(path.suffixes).lower()
    if suffixes.endswith(".txt.gz"):
        return ".txt.gz"
    return path.suffix.lower() or "[none]"


def main() -> None:
    if not COLLECTION.is_dir():
        raise SystemExit(f"mirror missing: {COLLECTION}")
    url_mappings, http_errors = parse_wget_log()
    paths = sorted(
        path for path in COLLECTION.rglob("*")
        if path.is_file() and path.resolve() not in EXCLUDED
    )
    categories: Counter[str] = Counter()
    extensions: Counter[str] = Counter()
    mapped = 0
    total_bytes = 0
    with MANIFEST.open("w", encoding="utf-8") as output:
        for path in paths:
            rel = path.relative_to(ROOT).as_posix()
            source_url = url_mappings.get(rel)
            record = {
                "path": rel,
                "source_url": source_url,
                "size": path.stat().st_size,
                "sha256": sha256(path),
                "category": category(path),
            }
            output.write(json.dumps(record, sort_keys=True) + "\n")
            categories[record["category"]] += 1
            extensions[extension(path)] += 1
            total_bytes += record["size"]
            mapped += source_url is not None

    summary = {
        "source": "https://diyhpl.us/~bryan/irc/bitcoin-satoshi/",
        "scope": "public preservation tree and same-origin dependencies reachable during the crawl",
        "collection_method": "recursive same-origin wget crawl with link conversion",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "files": len(paths),
        "bytes": total_bytes,
        "manifest_sha256": sha256(MANIFEST),
        "source_url_mapped_files": mapped,
        "source_url_unmapped_files": len(paths) - mapped,
        "wget_http_errors": dict(sorted(http_errors.items())),
        "categories": dict(sorted(categories.items())),
        "extensions": dict(sorted(extensions.items())),
        "notes": [
            "The crawl log is retained adjacent to the collection, including failed historical links.",
            "Mirrored material is heterogeneous; inclusion records preservation context, not authorship or authenticity.",
            "Generated manifest.jsonl and summary.json are excluded from file and byte totals.",
        ],
    }
    SUMMARY.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
