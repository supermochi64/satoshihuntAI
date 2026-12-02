"""Snapshot public Satoshi research aggregators for completeness comparison."""
from __future__ import annotations

import hashlib
import json
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "corpus/satoshi/supplementary/downloads/public_aggregators"
URLS = [
    "https://satoshitimeline.com/",
    "https://satoshitimeline.com/data.js",
    "https://satoshitimeline.com/price-data.js",
    "https://satoshitimeline.com/app.js",
    "https://satoshitimeline.com/styles.css",
    "https://satoshi-archive.org/",
    "https://satoshi-archive.org/archive.md",
]
UA = "satoshi-public-corpus/1.0 (public historical archive comparison)"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for url in URLS:
        name = hashlib.sha256(url.encode()).hexdigest()[:12] + "_" + (Path(url.rstrip("/")).name or "index.html")
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as response:
                data = response.read()
                headers = dict(response.headers.items())
                final = response.geturl()
            path = OUT / name
            path.write_bytes(data)
            rows.append({"url": url, "final_url": final, "status": "downloaded", "bytes": len(data),
                         "sha256": hashlib.sha256(data).hexdigest(), "content_type": headers.get("Content-Type"),
                         "path": str(path.relative_to(ROOT)),
                         "retrieved_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
        except Exception as exc:
            rows.append({"url": url, "status": "failed", "error": repr(exc)})
    (OUT / "manifest.jsonl").write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in rows))
    print(json.dumps({"downloaded": sum(x["status"] == "downloaded" for x in rows),
                      "failed": sum(x["status"] == "failed" for x in rows),
                      "bytes": sum(x.get("bytes", 0) for x in rows)}, sort_keys=True))


if __name__ == "__main__":
    main()
