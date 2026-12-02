"""Collect high-value public records with provenance, checksums and resumability.

The collector is deliberately allow-listed and shallow: it downloads the linked PDF
records from authoritative case indexes plus a small set of primary judgments. It does
not crawl personal profiles, bypass access controls, or fetch non-public material.
"""
from __future__ import annotations

import concurrent.futures as cf
import hashlib
import json
import mimetypes
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "corpus" / "public_records"
UA = "satoshi-public-corpus/1.0 (archival research; contact via repository owner)"

INDEXES = {
    "copa_bitcoin_defense": "https://bitcoindefense.org/our-work/",
    "copa_judiciary": "https://www.judiciary.uk/judgments/copa-v-wright/",
}
PRIMARY = [
    "https://www.judiciary.uk/wp-content/uploads/2024/05/COPA-v-Wright-Judgment.pdf",
    "https://www.judiciary.uk/wp-content/uploads/2024/12/COPA-v-Wright-Approved-Judgment-on-Liability-for-Contempt-2024-EWHC-3315-Ch.pdf",
]
ALLOWED = {"bitcoindefense.org", "www.judiciary.uk"}


def request(url: str, timeout: int = 120):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=timeout)


def safe_name(url: str) -> str:
    name = Path(urllib.parse.unquote(urllib.parse.urlsplit(url).path)).name or "index.html"
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name)[:180]
    digest = hashlib.sha256(url.encode()).hexdigest()[:10]
    return f"{digest}_{name}"


def fetch(url: str, collection: str) -> dict:
    destdir = OUT / collection
    destdir.mkdir(parents=True, exist_ok=True)
    dest = destdir / safe_name(url)
    meta = dest.with_suffix(dest.suffix + ".meta.json")
    if dest.exists() and meta.exists():
        return json.loads(meta.read_text())
    err = None
    for attempt in range(5):
        try:
            with request(url) as r:
                data = r.read()
                final_url = r.geturl()
                headers = {k.lower(): v for k, v in r.headers.items()}
            dest.write_bytes(data)
            row = {
                "collection": collection,
                "url": url,
                "final_url": final_url,
                "retrieved_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "status": "downloaded",
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
                "content_type": headers.get("content-type", mimetypes.guess_type(dest.name)[0]),
                "last_modified": headers.get("last-modified"),
                "etag": headers.get("etag"),
                "path": str(dest.relative_to(ROOT)),
            }
            meta.write_text(json.dumps(row, indent=2, sort_keys=True) + "\n")
            return row
        except Exception as exc:  # keep a machine-readable failure after retries
            err = repr(exc)
            time.sleep(2 ** attempt)
    return {"collection": collection, "url": url, "status": "failed", "error": err}


def links(index_url: str) -> list[str]:
    html = request(index_url).read().decode("utf-8", "replace")
    found = set()
    for raw in re.findall(r'''href=["']([^"']+)["']''', html, re.I):
        url = urllib.parse.urljoin(index_url, raw)
        host = (urllib.parse.urlsplit(url).hostname or "").lower()
        path = urllib.parse.urlsplit(url).path.lower()
        if host in ALLOWED and (path.endswith(".pdf") or "/assets/documents/" in path or "/wp-content/uploads/" in path):
            found.add(url.split("#", 1)[0])
    return sorted(found)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(u, "primary_judgments") for u in PRIMARY]
    index_rows = []
    for name, url in INDEXES.items():
        try:
            row = fetch(url, "indexes")
            index_rows.append(row)
            jobs.extend((u, name) for u in links(url))
        except Exception as exc:
            index_rows.append({"collection": name, "url": url, "status": "failed", "error": repr(exc)})
    jobs = sorted(set(jobs))
    with cf.ThreadPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(lambda x: fetch(*x), jobs))
    rows = index_rows + rows
    (OUT / "manifest.jsonl").write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))
    print(json.dumps({
        "records": len(rows),
        "downloaded": sum(r.get("status") == "downloaded" for r in rows),
        "failed": sum(r.get("status") == "failed" for r in rows),
        "bytes": sum(r.get("bytes", 0) for r in rows),
    }, sort_keys=True))


if __name__ == "__main__":
    main()
