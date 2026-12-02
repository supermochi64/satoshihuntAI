"""Download and verify the complete public Reddit comments/submissions for 2005-2010."""
from __future__ import annotations

import concurrent.futures as cf
import hashlib
import json
import re
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "corpus/population/reddit_2005_2010"
REPO = "Avni2110/pushshift-reddit"
API = f"https://huggingface.co/api/datasets/{REPO}/tree/main/original_dump"
BASE = f"https://huggingface.co/datasets/{REPO}/resolve/main"
UA = "satoshi-public-corpus/1.0 (archival research)"


def get_json(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=120) as r:
        return json.load(r)


def sha256(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        while b := f.read(8 << 20): h.update(b)
    return h.hexdigest()


def fetch(row):
    rel = row["path"]
    kind = "comments" if "/comments/" in rel else "submissions"
    destdir = OUT / kind
    destdir.mkdir(parents=True, exist_ok=True)
    dest = destdir / Path(rel).name
    expected = row.get("lfs", {}).get("oid")
    if not dest.exists() or dest.stat().st_size != row["size"]:
        tmp = dest.with_suffix(dest.suffix + ".part")
        url = f"{BASE}/{rel}?download=true"
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=600) as r, tmp.open("wb") as f:
            while b := r.read(8 << 20): f.write(b)
        if tmp.stat().st_size != row["size"]: raise IOError(f"size mismatch for {rel}")
        tmp.replace(dest)
    actual = sha256(dest)
    if expected and actual != expected: raise IOError(f"sha256 mismatch for {rel}")
    return {"path": str(dest.relative_to(ROOT)), "source_path": rel,
            "url": f"{BASE}/{rel}?download=true", "bytes": row["size"],
            "sha256": actual, "published_sha256": expected, "status": "verified"}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for kind in ("comments", "submissions"):
        rows += get_json(f"{API}/{kind}?recursive=false&expand=false&limit=1000")
    rows = [x for x in rows if x.get("type") == "file" and re.search(r"(?:RC|RS)_(200[5-9]|2010)-\d\d\.zst$", x["path"])]
    results = []
    with cf.ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(fetch, x): x for x in rows}
        for fut in cf.as_completed(futures):
            src = futures[fut]
            try: result = fut.result()
            except Exception as exc:
                result = {"source_path": src["path"], "bytes": src.get("size"), "status": "failed", "error": repr(exc)}
            results.append(result)
            print(json.dumps(result, sort_keys=True), flush=True)
    results.sort(key=lambda x: x["source_path"])
    (OUT / "manifest.jsonl").write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in results))
    summary = {"files": len(results), "verified": sum(x["status"] == "verified" for x in results),
               "failed": sum(x["status"] == "failed" for x in results),
               "bytes": sum(x.get("bytes", 0) for x in results if x["status"] == "verified"),
               "retrieved_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    print(json.dumps(summary, sort_keys=True))
    raise SystemExit(1 if summary["failed"] else 0)


if __name__ == "__main__":
    main()
