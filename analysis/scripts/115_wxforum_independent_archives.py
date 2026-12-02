"""Check independent public crawl indexes for historical forum copies.

These services hold their own archives; this does not proxy Wayback requests.
Record failed response bodies so a no-capture response is not confused with a
server failure. No access challenges, logins, proxies or rate-limit workarounds.
"""
import gzip
import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "corpus/population/wxformbuilder_forum_recovery"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [
        ("arquivo_forum_domain", "https://arquivo.pt/wayback/cdx?" + urllib.parse.urlencode({
            "url": "forum.wxformbuilder.org/*", "output": "json", "limit": "10000"})),
        ("commoncrawl_forum_2013", "https://index.commoncrawl.org/CC-MAIN-2013-48-index?" + urllib.parse.urlencode({
            "url": "forum.wxformbuilder.org/*", "output": "json"})),
        ("commoncrawl_forum_2014", "https://index.commoncrawl.org/CC-MAIN-2014-52-index?" + urllib.parse.urlencode({
            "url": "forum.wxformbuilder.org/*", "output": "json"})),
    ]
    blocked = set()
    for label, url in jobs:
        host = urllib.parse.urlsplit(url).netloc
        if host in blocked:
            continue
        row = {"label": label, "url": url, "retrieved_at": datetime.now(timezone.utc).isoformat()}
        data = b""
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "satoshi-research/1.0"})
            with urllib.request.urlopen(req, timeout=30) as response:
                data = response.read(16 * 1024**2 + 1)
                row.update(status=response.status, final_url=response.url,
                           content_type=response.headers.get("Content-Type"))
            if len(data) > 16 * 1024**2:
                raise ValueError("over 16 MiB; pagination/streaming needed")
            row["json_lines"] = sum(1 for l in data.splitlines() if l.lstrip().startswith(b"{"))
        except urllib.error.HTTPError as exc:
            data = exc.read(8192)
            row.update(status=exc.code, error=str(exc), error_body=data.decode("utf-8", "replace")[:1200])
            if exc.code in (403, 429):
                blocked.add(host)
        except Exception as exc:
            row["error"] = repr(exc)
        if data:
            path = OUT / (label + "_115.payload.gz")
            path.write_bytes(gzip.compress(data, mtime=0))
            row.update(path=str(path.relative_to(ROOT)), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
        with (OUT / "independent_archives115.jsonl").open("a") as f:
            f.write(json.dumps(row, sort_keys=True) + "\n")
        print(json.dumps(row), flush=True)
        time.sleep(5)


if __name__ == "__main__":
    main()
