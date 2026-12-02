#!/usr/bin/env python3
"""Build a reproducible manifest for the public Bitcoin Institute mirror.

The wget crawl is intentionally kept byte-for-byte.  This script inventories the
result without changing any downloaded object and derives each public source URL
from its path below the mirrored host directory.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlparse
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[2]
COLLECTION = ROOT / "corpus" / "population" / "bitcoin_institute"
HOST_ROOT = COLLECTION / "bitcoin-institute.pages.dev"
MANIFEST = COLLECTION / "manifest.jsonl"
SUMMARY = COLLECTION / "summary.json"
WGET_LOG = ROOT / "corpus" / "population" / "bitcoin_institute_wget.log"
SITEMAP = HOST_ROOT / "sitemap-bing.xml"
EXCLUDED = {MANIFEST.resolve(), SUMMARY.resolve()}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_wget_urls() -> dict[str, str]:
    urls: dict[str, str] = {}
    if not WGET_LOG.exists():
        return urls
    pattern = re.compile(r'URL:(\S+) \[[^]]+\] -> "([^"]+)"')
    with WGET_LOG.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            match = pattern.search(line)
            if match:
                urls[match.group(2)] = match.group(1)
    return urls


def source_url(path: Path, wget_urls: dict[str, str]) -> str:
    root_relative = path.relative_to(ROOT).as_posix()
    if root_relative in wget_urls:
        return wget_urls[root_relative]
    rel = path.relative_to(HOST_ROOT).as_posix()
    if rel == "index.html":
        return "https://bitcoin-institute.pages.dev/"
    if rel.endswith("/index.html"):
        rel = rel[: -len("index.html")]
    return "https://bitcoin-institute.pages.dev/" + rel


def category(path: Path) -> str:
    rel = path.relative_to(HOST_ROOT).parts
    return rel[0] if len(rel) > 1 else "root"


def sitemap_coverage() -> tuple[int, list[str]]:
    if not SITEMAP.exists():
        return 0, []
    tree = ElementTree.parse(SITEMAP)
    urls = [node.text for node in tree.findall("{*}url/{*}loc") if node.text]
    missing: list[str] = []
    for url in urls:
        parsed = urlparse(url)
        rel = unquote(parsed.path).lstrip("/")
        if not rel or rel.endswith("/"):
            rel += "index.html"
        if not (HOST_ROOT / rel).is_file():
            missing.append(url)
    return len(urls), missing


def main() -> None:
    if not HOST_ROOT.is_dir():
        raise SystemExit(f"mirror root missing: {HOST_ROOT}")

    paths = sorted(
        p for p in HOST_ROOT.rglob("*") if p.is_file() and p.resolve() not in EXCLUDED
    )
    wget_urls = load_wget_urls()
    sitemap_declared, sitemap_missing = sitemap_coverage()
    counts: Counter[str] = Counter()
    total = 0
    newest_mtime = 0.0

    with MANIFEST.open("w", encoding="utf-8") as out:
        for p in paths:
            stat = p.stat()
            record = {
                "path": p.relative_to(ROOT).as_posix(),
                "source_url": source_url(p, wget_urls),
                "size": stat.st_size,
                "sha256": sha256(p),
                "mtime_utc": datetime.fromtimestamp(
                    stat.st_mtime, tz=timezone.utc
                ).isoformat(),
                "category": category(p),
            }
            out.write(json.dumps(record, sort_keys=True) + "\n")
            counts[record["category"]] += 1
            total += stat.st_size
            newest_mtime = max(newest_mtime, stat.st_mtime)

    summary = {
        "source": "https://bitcoin-institute.pages.dev/",
        "collection_method": "same-origin wget mirror; robots.txt respected",
        "scope_note": (
            "Public historical archive mirror retained as an independent cross-check. "
            "Presence in this archive is not evidence that every item is primary-source material."
        ),
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "files": len(paths),
        "bytes": total,
        "categories": dict(sorted(counts.items())),
        "wget_log_url_mappings": len(wget_urls),
        "sitemap_declared_urls": sitemap_declared,
        "sitemap_present_urls": sitemap_declared - len(sitemap_missing),
        "sitemap_missing_urls": sitemap_missing,
        "newest_download_mtime_utc": (
            datetime.fromtimestamp(newest_mtime, tz=timezone.utc).isoformat()
            if newest_mtime
            else None
        ),
        "manifest": MANIFEST.relative_to(ROOT).as_posix(),
    }
    SUMMARY.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
