"""Download every unique public source cited by the SatoshiTimeline dataset."""
from __future__ import annotations

import concurrent.futures as cf
import hashlib
import ipaddress
import json
import socket
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AGG = ROOT / "corpus/satoshi/supplementary/downloads/public_aggregators/2e21bb97e1bb_data.js"
OUT = ROOT / "corpus/satoshi/supplementary/downloads/timeline_cited_sources"
UA = "satoshi-public-corpus/1.0 (public source preservation)"


def safe_url(url: str) -> bool:
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False
    host = parsed.hostname.lower()
    if host in ("localhost", "localhost.localdomain") or host.endswith(".local"):
        return False
    try:
        ip = ipaddress.ip_address(host)
        return not (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved)
    except ValueError:
        return True


def fetch(url: str) -> dict:
    token = hashlib.sha256(url.encode()).hexdigest()
    path = OUT / token[:2] / (token[2:] + ".bin")
    meta = path.with_suffix(".meta.json")
    if path.is_file() and meta.is_file():
        return json.loads(meta.read_text())
    if not safe_url(url):
        return {"url": url, "status": "rejected_nonpublic_target"}
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=120) as response:
            final = response.geturl()
            if not safe_url(final):
                return {"url": url, "final_url": final, "status": "rejected_nonpublic_redirect"}
            data = response.read(64 * 1024 * 1024 + 1)
            headers = dict(response.headers.items())
        if len(data) > 64 * 1024 * 1024:
            return {"url": url, "final_url": final, "status": "failed", "error": "response exceeds 64 MiB"}
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        row = {"url": url, "final_url": final, "status": "downloaded", "bytes": len(data),
               "sha256": hashlib.sha256(data).hexdigest(), "content_type": headers.get("Content-Type"),
               "last_modified": headers.get("Last-Modified"), "path": str(path.relative_to(ROOT)),
               "retrieved_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        meta.write_text(json.dumps(row, indent=2, sort_keys=True) + "\n")
        return row
    except Exception as exc:
        return {"url": url, "status": "failed", "error": repr(exc)}


def main() -> None:
    raw = AGG.read_text()
    dataset = json.loads(raw.split("=", 1)[1].rstrip(" ;\n"))
    urls = sorted({event.get("url") for event in dataset["events"] if isinstance(event.get("url"), str)})
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"unique cited URLs: {len(urls)}", flush=True)
    with cf.ThreadPoolExecutor(max_workers=6) as pool:
        rows = []
        for number, row in enumerate(pool.map(fetch, urls), 1):
            rows.append(row)
            if number % 50 == 0 or number == len(urls):
                print(f"processed {number}/{len(urls)}", flush=True)
    rows.sort(key=lambda x: x["url"])
    (OUT / "manifest.jsonl").write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in rows))
    summary = {"urls": len(rows), "downloaded": sum(x["status"] == "downloaded" for x in rows),
               "failed": sum(x["status"] == "failed" for x in rows),
               "bytes": sum(x.get("bytes", 0) for x in rows)}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
