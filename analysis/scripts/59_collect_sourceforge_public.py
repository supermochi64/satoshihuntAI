"""Snapshot surviving public SourceForge Bitcoin project metadata and posts."""
from __future__ import annotations

import hashlib
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "corpus/satoshi/supplementary/downloads/sourceforge_public_api"
BASE = "https://sourceforge.net/rest/p/bitcoin"
SEEDS = [BASE, BASE + "/code/", BASE + "/news/", BASE + "/activity/"]
UA = "satoshi-public-corpus/1.0 (public historical metadata archival)"


def get(url: str) -> tuple[bytes, dict, str]:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as response:
        return response.read(), dict(response.headers.items()), response.geturl()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    queue = list(SEEDS)
    seen = set()
    rows = []
    while queue:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        try:
            data, headers, final = get(url)
            payload = json.loads(data)
            # The news index exposes the only two surviving public post API URLs.
            if isinstance(payload, dict):
                for post in payload.get("posts", []):
                    child = post.get("url")
                    if isinstance(child, str) and child.startswith(BASE + "/news/"):
                        queue.append(child)
                discussion = payload.get("discussion_thread_url")
                if isinstance(discussion, str) and discussion.startswith(BASE + "/news/"):
                    queue.append(discussion)
            name = hashlib.sha256(url.encode()).hexdigest()[:12] + ".json"
            path = OUT / name
            path.write_bytes(data)
            rows.append({
                "url": url, "final_url": final, "status": "downloaded", "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(), "path": str(path.relative_to(ROOT)),
                "content_type": headers.get("Content-Type"), "last_modified": headers.get("Last-Modified"),
                "retrieved_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            })
        except Exception as exc:
            rows.append({"url": url, "status": "failed", "error": repr(exc)})
    rows.sort(key=lambda x: x["url"])
    (OUT / "manifest.jsonl").write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in rows))
    print(json.dumps({"records": len(rows), "downloaded": sum(x["status"] == "downloaded" for x in rows),
                      "bytes": sum(x.get("bytes", 0) for x in rows)}, sort_keys=True))


if __name__ == "__main__":
    main()
