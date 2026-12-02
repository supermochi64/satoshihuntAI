#!/usr/bin/env python3
"""Preserve GameDev.net's public forum sitemap metadata, with a 5s delay.

GameDev.net permits traditional search indexing but its ai.txt and RSL forbid
AI training, evaluation, grounding, AI indexing, or model input without a
license.  This script therefore collects only machine-readable sitemap
metadata (topic URL and last-modified date).  It does not fetch topic content.
"""
from __future__ import annotations

from datetime import datetime, timezone
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET


OUT = Path("/mnt/usb/satoshis_data/gap_sources/gamedev_search_metadata")
RAW = OUT / "sitemaps"
UA = "satoshi-research/1.0"
DELAY = 5
NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
TOPIC_RE = re.compile(r"^https://gamedev\.net/forums/topic/(\d+)-")


def fetch(url: str) -> tuple[bytes, int]:
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=120)
        return r.read(), r.status
    except urllib.error.HTTPError as e:
        if e.code in (403, 429) or e.code >= 500:
            raise RuntimeError(f"publisher refusal HTTP {e.code}: {url}") from e
        raise


def atomic(path: Path, data: bytes) -> None:
    tmp = path.with_name(path.name + ".part")
    tmp.write_bytes(data)
    tmp.replace(path)


def get_policy(name: str, url: str) -> bytes:
    path = OUT / name
    if not path.exists():
        body, status = fetch(url)
        if status != 200:
            raise RuntimeError(f"HTTP {status}: {url}")
        atomic(path, body)
        time.sleep(DELAY)
    return path.read_bytes()


def main() -> None:
    if not os.path.ismount("/mnt/usb"):
        raise RuntimeError("USB is not mounted")
    OUT.mkdir(parents=True, exist_ok=True)
    RAW.mkdir(exist_ok=True)
    robots = get_policy("robots.txt", "https://gamedev.net/robots.txt")
    ai = get_policy("ai.txt", "https://gamedev.net/ai.txt")
    license_xml = get_policy("license.xml", "https://gamedev.net/license.xml")
    if b"Crawl-delay: 5" not in robots or b"Disallow-AI: /" not in ai or b"ai-all" not in license_xml:
        raise RuntimeError("GameDev policy changed or was not recognized; refusing")
    root = get_policy("sitemap.xml", "https://gamedev.net/sitemaps/sitemap.xml")
    tree = ET.fromstring(root)
    all_maps = [e.text for e in tree.findall(NS + "sitemap/" + NS + "loc") if e.text]
    topic_maps = [u for u in all_maps if "/sitemap-topics-" in u]
    receipts = []
    for i, url in enumerate(topic_maps, 1):
        name = url.rsplit("/", 1)[-1] + ".gz"
        path = RAW / name
        if not path.exists():
            body, status = fetch(url)
            if status != 200 or b"<urlset" not in body[:500]:
                raise RuntimeError(f"bad sitemap HTTP {status}: {url}")
            atomic(path, gzip.compress(body, compresslevel=6, mtime=0))
            time.sleep(DELAY)
        packed = path.read_bytes()
        receipts.append({"url": url, "path": str(path), "bytes": len(packed),
                         "sha256": hashlib.sha256(packed).hexdigest()})
        if i % 10 == 0:
            print(json.dumps({"sitemaps_complete": i, "total": len(topic_maps)}), flush=True)
    rows = {}
    for rec in receipts:
        root = ET.fromstring(gzip.decompress(Path(rec["path"]).read_bytes()))
        for node in root.findall(NS + "url"):
            loc = node.findtext(NS + "loc") or ""
            m = TOPIC_RE.match(loc)
            if not m:
                continue
            modified = node.findtext(NS + "lastmod") or ""
            tid = int(m.group(1))
            old = rows.get(loc)
            if old is None or modified > old[1]:
                rows[loc] = (tid, modified)
    target = OUT / "forum_topics.tsv.gz"
    part = target.with_name(target.name + ".part")
    with gzip.open(part, "wt", encoding="utf-8", compresslevel=6) as fh:
        fh.write("topic_id\tlast_modified\turl\n")
        for url, (tid, modified) in sorted(rows.items(), key=lambda x: (x[1][0], x[0])):
            fh.write(f"{tid}\t{modified}\t{url}\n")
    part.replace(target)
    result = {
        "state": "complete", "created_utc": datetime.now(timezone.utc).isoformat(),
        "root_sitemaps": len(all_maps), "topic_sitemaps": len(topic_maps),
        "unique_topic_urls": len(rows), "min_topic_id": min((x[0] for x in rows.values()), default=None),
        "max_topic_id": max((x[0] for x in rows.values()), default=None),
        "inventory": str(target), "inventory_sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
        "policy": "Traditional search metadata only; no topic content fetched.",
        "restriction": "Do not use for AI training, evaluation, grounding, AI indexing, or model input without GameDev.net's written license.",
        "robots_sha256": hashlib.sha256(robots).hexdigest(), "ai_txt_sha256": hashlib.sha256(ai).hexdigest(),
        "license_sha256": hashlib.sha256(license_xml).hexdigest(), "sitemaps": receipts,
    }
    atomic(OUT / "summary.json", (json.dumps(result, indent=2, sort_keys=True) + "\n").encode())
    print(json.dumps({k: result[k] for k in ("state", "topic_sitemaps", "unique_topic_urls", "inventory")}), flush=True)


if __name__ == "__main__":
    main()
