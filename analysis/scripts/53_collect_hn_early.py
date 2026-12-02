"""Download the complete monthly Hacker News partitions from inception through 2010."""
from __future__ import annotations

import concurrent.futures as cf
import hashlib
import json
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "corpus/population/hacker_news_2006_2010"
BASE = "https://huggingface.co/datasets/open-index/hacker-news/resolve/main/data"
UA = "satoshi-public-corpus/1.0 (archival research)"


def months():
    for year in range(2006, 2011):
        first = 10 if year == 2006 else 1
        for month in range(first, 13):
            yield year, month


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while b := f.read(8 << 20): h.update(b)
    return h.hexdigest()


def fetch(ym):
    year, month = ym
    name = f"{year}-{month:02d}.parquet"
    url = f"{BASE}/{year}/{name}?download=true"
    dest = OUT / name
    if not dest.exists():
        tmp = dest.with_suffix(".parquet.part")
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=300) as r, tmp.open("wb") as f:
            while b := r.read(8 << 20): f.write(b)
        tmp.replace(dest)
    return {"month": name[:-8], "url": url, "path": str(dest.relative_to(ROOT)),
            "bytes": dest.stat().st_size, "sha256": sha256(dest), "status": "downloaded"}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    with cf.ThreadPoolExecutor(max_workers=6) as pool:
        futures = {pool.submit(fetch, ym): ym for ym in months()}
        for future in cf.as_completed(futures):
            ym = futures[future]
            try: row = future.result()
            except Exception as exc:
                row = {"month": f"{ym[0]}-{ym[1]:02d}", "status": "failed", "error": repr(exc)}
            rows.append(row)
            print(json.dumps(row, sort_keys=True), flush=True)
    rows.sort(key=lambda x: x["month"])
    (OUT / "manifest.jsonl").write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in rows))
    print(json.dumps({"months": len(rows), "downloaded": sum(x["status"] == "downloaded" for x in rows),
                      "bytes": sum(x.get("bytes", 0) for x in rows),
                      "retrieved_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}, sort_keys=True))


if __name__ == "__main__":
    main()
