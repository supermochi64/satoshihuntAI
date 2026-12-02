#!/usr/bin/env python3
"""Parse downloaded Mises Discourse or Freedomain Invision payloads to posts."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import html
import json
import re
from pathlib import Path


def balanced(source: str, opening: int, tag: str = "div") -> tuple[int, int]:
    begin = source.find(">", opening) + 1; depth = 1
    for match in re.finditer(rf"<(/?){tag}\b", source[begin:], re.I):
        depth += -1 if match.group(1) else 1
        if depth == 0: return begin, begin + match.start()
    return begin, len(source)


def text(source: str) -> str:
    source = re.sub(r"(?i)<br\s*/?>|</p>|</li>|</div>|</blockquote>|</aside>", "\n", source)
    source = re.sub(r"(?is)<script\b.*?</script>|<style\b.*?</style>", " ", source)
    value = html.unescape(re.sub(r"<[^>]+>", "", source)).replace("\xa0", " ")
    value = re.sub(r"[ \t]+", " ", value)
    return re.sub(r"\n{3,}", "\n\n", value).strip()


def extract_blocks(source: str, tag: str, marker: str) -> tuple[str, list[str]]:
    pattern = re.compile(rf"<{tag}\b[^>]*{marker}[^>]*>", re.I)
    removed, output, pos = [], [], 0
    while True:
        match = pattern.search(source, pos)
        if not match: output.append(source[pos:]); break
        output.append(source[pos:match.start()]); begin, end = balanced(source, match.start(), tag)
        removed.append(source[begin:end]); close = source.find(">", end); pos = len(source) if close < 0 else close + 1
    return "".join(output), removed


def parse_mises(source: Path, output: Path) -> dict:
    posts = {}; topics = set()
    for path in sorted((source / "payloads").glob("*.json.gz")):
        try: data = json.loads(gzip.decompress(path.read_bytes()))
        except Exception: continue
        for post in data.get("post_stream", {}).get("posts", []):
            pid = str(post.get("id") or "")
            if not pid: continue
            cooked = post.get("cooked") or ""
            own, quotes = extract_blocks(cooked, "aside", r'class="[^"]*\bquote\b')
            own, codes = extract_blocks(own, "pre", r"")
            record = {
                "venue": "mises_community", "post_id": pid,
                "thread_id": str(post.get("topic_id") or ""), "account_id": str(post.get("user_id") or ""),
                "display_name": post.get("username") or post.get("name") or "", "created_at": post.get("created_at"),
                "text": text(own), "quotes": "\n\n".join(text(x) for x in quotes if text(x)),
                "code": "\n\n".join(text(x) for x in codes if text(x)),
                "source_url": "https://forum.freecapitalists.org" + (post.get("post_url") or ""),
            }
            if pid not in posts or len(record["text"]) > len(posts[pid]["text"]): posts[pid] = record
            topics.add(record["thread_id"])
    return write_posts(posts, topics, output)


def parse_freedomain(source: Path, output: Path) -> dict:
    posts = {}; topics = set()
    for path in sorted((source / "payloads").glob("*.html.gz")):
        try: page = gzip.decompress(path.read_bytes()).decode("utf-8", "replace")
        except Exception: continue
        topic_match = re.search(r"topic_(\d+)_", path.name); topic = topic_match.group(1) if topic_match else ""
        title_match = re.search(r"(?is)<title>(.*?)</title>", page); title = text(title_match.group(1)) if title_match else ""
        starts = list(re.finditer(r"<div\b[^>]*data-commentID=[\"'](\d+)[\"'][^>]*>", page, re.I))
        for index, start in enumerate(starts):
            segment = page[start.start(): starts[index + 1].start() if index + 1 < len(starts) else len(page)]
            quote_data = re.search(r"data-quoteData=[\"'](.*?)[\"']\s+class=", segment, re.I | re.S)
            meta = {}
            if quote_data:
                try: meta = json.loads(html.unescape(quote_data.group(1)))
                except json.JSONDecodeError: pass
            dt = re.search(r"<time\b[^>]*datetime=[\"']([^\"']+)", segment, re.I)
            body_open = re.search(r"<div\b[^>]*data-role=[\"']commentContent[\"'][^>]*>", segment, re.I)
            if not body_open: continue
            begin, end = balanced(segment, body_open.start())
            body = segment[begin:end]
            own, quotes = extract_blocks(body, "blockquote", r"")
            own, codes = extract_blocks(own, "pre", r"")
            pid = start.group(1)
            record = {
                "venue": "freedomain_forum", "post_id": pid, "thread_id": topic,
                "account_id": str(meta.get("userid") or ""), "display_name": meta.get("username") or "",
                "created_at": dt.group(1) if dt else None, "title": title,
                "text": text(own), "quotes": "\n\n".join(text(x) for x in quotes if text(x)),
                "code": "\n\n".join(text(x) for x in codes if text(x)),
                "source_url": f"https://forum.freedomain.com/topic/{topic}/#findComment-{pid}",
            }
            if pid not in posts or len(record["text"]) > len(posts[pid]["text"]): posts[pid] = record
            topics.add(topic)
    return write_posts(posts, topics, output)


def parse_freedomain_legacy(source: Path, output: Path) -> dict:
    posts = {}; topics = set()
    for path in sorted((source / "payloads").glob("*.gz")):
        try: page = gzip.decompress(path.read_bytes()).decode("utf-8", "replace")
        except Exception: continue
        topic_match = re.search(r"/topic/(\d+)-", page); topic = topic_match.group(1) if topic_match else ""
        starts = list(re.finditer(r"<div\b[^>]*class=['\"][^'\"]*\bpost_block\b[^'\"]*['\"][^>]*id=['\"]post_id_(\d+)['\"][^>]*>", page, re.I))
        for index, start in enumerate(starts):
            segment = page[start.start(): starts[index + 1].start() if index + 1 < len(starts) else len(page)]
            author = re.search(r"<span\b[^>]*itemprop=['\"]creator name['\"][^>]*>(.*?)</span>", segment, re.I | re.S)
            dt = re.search(r"<abbr\b[^>]*itemprop=['\"]commentTime['\"][^>]*title=['\"]([^'\"]+)", segment, re.I)
            body_open = re.search(r"<div\b[^>]*itemprop=['\"]commentText['\"][^>]*>", segment, re.I)
            if not body_open: continue
            begin, end = balanced(segment, body_open.start()); body = segment[begin:end]
            own, quotes = extract_blocks(body, "blockquote", r""); own, codes = extract_blocks(own, "pre", r"")
            pid = start.group(1); name = text(author.group(1)) if author else ""
            posts[pid] = {"venue":"freedomain_forum_legacy","post_id":pid,"thread_id":topic,"account_id":"","display_name":name,
                "created_at":dt.group(1) if dt else None,"text":text(own),"quotes":"\n\n".join(text(x) for x in quotes if text(x)),
                "code":"\n\n".join(text(x) for x in codes if text(x)),"source_url":f"https://board.freedomainradio.com/topic/{topic}/#entry{pid}"}
            topics.add(topic)
    return write_posts(posts, topics, output)


def write_posts(posts: dict, topics: set, output: Path) -> dict:
    output.mkdir(parents=True, exist_ok=True); temporary = output / "posts.jsonl.gz.part"; digest = hashlib.sha256(); authors = set()
    with gzip.open(temporary, "wt", encoding="utf-8", compresslevel=6) as out:
        for pid in sorted(posts, key=lambda x: (0, int(x)) if x.isdigit() else (1, x)):
            row = posts[pid]; line = json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"; out.write(line); digest.update(line.encode()); authors.add((row["account_id"], row["display_name"]))
    temporary.replace(output / "posts.jsonl.gz")
    summary = {"posts": len(posts), "topics": len(topics), "authors": len(authors), "sha256_uncompressed_jsonl": digest.hexdigest(), "quotes_and_code_separate": True}
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8"); print(json.dumps(summary)); return summary


def main() -> int:
    p = argparse.ArgumentParser(); p.add_argument("kind", choices=("mises", "freedomain", "freedomain-legacy")); p.add_argument("source", type=Path); p.add_argument("output", type=Path); args = p.parse_args()
    parser = {"mises":parse_mises,"freedomain":parse_freedomain,"freedomain-legacy":parse_freedomain_legacy}[args.kind]
    parser(args.source, args.output); return 0


if __name__ == "__main__": raise SystemExit(main())
