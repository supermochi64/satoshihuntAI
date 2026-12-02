"""Public wxFormBuilder forum archive discovery; preserve responses and failures.

Run on the box. No login, challenges, rate-limit workarounds, or outreach.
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
UA = "satoshi-research/1.0"


def fetch(label, url):
    record = {"label": label, "url": url,
              "retrieved_at": datetime.now(timezone.utc).isoformat()}
    try:
        request = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(request, timeout=40) as response:
            data = response.read(32 * 1024 * 1024 + 1)
            if len(data) > 32 * 1024 * 1024:
                raise ValueError("response exceeds 32 MiB; needs streaming")
            record.update(status=response.status, final_url=response.url,
                          content_type=response.headers.get("Content-Type"))
        path = OUT / (label + ".payload.gz")
        path.write_bytes(gzip.compress(data, mtime=0))
        record.update(path=str(path.relative_to(ROOT)), bytes=len(data),
                      sha256=hashlib.sha256(data).hexdigest())
        try:
            parsed = json.loads(data)
            if label.startswith("cdx_"):
                record["captures"] = len(parsed) - 1 if parsed else 0
                (OUT / (label + ".json")).write_text(json.dumps(parsed, indent=2))
            elif label == "ia_search":
                record["num_found"] = parsed.get("response", {}).get("numFound")
        except (ValueError, AttributeError):
            pass
    except Exception as exc:
        record["error"] = repr(exc)
    with (OUT / "manifest.jsonl").open("a") as stream:
        stream.write(json.dumps(record, sort_keys=True) + "\n")
    print(json.dumps(record), flush=True)
    time.sleep(5)
    return record


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [
        ("codeblocks_8331", "https://forums.codeblocks.org/index.php?topic=8331.0"),
        ("sourceforge_news", "https://sourceforge.net/p/wxformbuilder/news/"),
        ("ia_search", "https://archive.org/advancedsearch.php?" + urllib.parse.urlencode({
            "q": 'wxformbuilder OR "forum.wxformbuilder.org"', "output": "json", "rows": 100,
            "fl[]": ["identifier", "title", "description"]}, doseq=True)),
        ("availability_2008", "https://archive.org/wayback/available?url=forum.wxformbuilder.org&timestamp=20081231"),
        ("cdx_forum", "https://web.archive.org/cdx/search/cdx?" + urllib.parse.urlencode({
            "url": "forum.wxformbuilder.org/*", "output": "json", "to": "2020",
            "fl": "timestamp,original,mimetype,statuscode,digest,length",
            "filter": "statuscode:200", "collapse": "digest", "showResumeKey": "true"})),
        ("cdx_software_libre", "https://web.archive.org/cdx/search/cdx?" + urllib.parse.urlencode({
            "url": "software-libre.org/forum/forum.php?*forum_id=222*", "output": "json",
            "to": "2010", "filter": "statuscode:200", "collapse": "digest"})),
    ]
    blocked_hosts = set()
    for label, url in jobs:
        host = urllib.parse.urlsplit(url).netloc
        if host in blocked_hosts:
            continue
        result = fetch(label, url)
        if any(x in result.get("error", "") for x in ("HTTP Error 403", "HTTP Error 429")):
            blocked_hosts.add(host)


if __name__ == "__main__":
    main()
