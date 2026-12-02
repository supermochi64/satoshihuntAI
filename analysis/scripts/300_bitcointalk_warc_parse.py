#!/usr/bin/env python3
"""Parse the verified low-topic BitcoinTalk WARC into post-level JSONL.

The 25 input ranges were already verified against WARC and CDX payload
digests. This script performs no network access. Each range produces a
separate gzip JSONL and summary, making the run resumable without touching the
source WARCs. Quotes and code are retained in separate fields from own prose.
"""

from __future__ import annotations

import argparse
import collections
import gzip
import hashlib
import html
import json
import re
import sys
from datetime import datetime
from pathlib import Path


DATE_FORMATS = ("%B %d, %Y, %I:%M:%S %p", "%B %d, %Y, %H:%M:%S")


def read_headers(stream) -> dict[str, str] | None:
    first = stream.readline()
    while first and not first.startswith(b"WARC/"):
        first = stream.readline()
    if not first:
        return None
    headers: dict[str, str] = {}
    while True:
        line = stream.readline()
        if line in (b"", b"\n", b"\r\n"):
            break
        key, value = line.decode("latin1", "replace").split(":", 1)
        headers[key.lower()] = value.strip()
    return headers


def dechunk(body: bytes) -> bytes:
    output = bytearray()
    position = 0
    while position < len(body):
        end = body.find(b"\r\n", position)
        if end < 0:
            raise ValueError("unterminated chunk size")
        size = int(body[position:end].split(b";", 1)[0], 16)
        position = end + 2
        if size == 0:
            return bytes(output)
        output.extend(body[position : position + size])
        position += size
        if body[position : position + 2] != b"\r\n":
            raise ValueError("invalid chunk terminator")
        position += 2
    return bytes(output)


def http_body(block: bytes) -> bytes:
    header, body = block.split(b"\r\n\r\n", 1)
    lower = header.lower()
    if b"transfer-encoding: chunked" in lower:
        body = dechunk(body)
    if b"content-encoding: gzip" in lower:
        body = gzip.decompress(body)
    return body


def balanced_div(source: str, opening: int) -> tuple[int, int]:
    inner = source.find(">", opening) + 1
    depth = 1
    pattern = re.compile(r"<(/?)div\b", re.I)
    for match in pattern.finditer(source, inner):
        depth += -1 if match.group(1) else 1
        if depth == 0:
            return inner, match.start()
    return inner, len(source)


def remove_balanced(source: str, class_name: str) -> tuple[str, list[str]]:
    pattern = re.compile(rf'<div\b[^>]*class="[^"]*\b{re.escape(class_name)}\b[^"]*"[^>]*>', re.I)
    output = []
    removed = []
    position = 0
    while True:
        match = pattern.search(source, position)
        if not match:
            output.append(source[position:])
            break
        output.append(source[position : match.start()])
        inner, end = balanced_div(source, match.start())
        removed.append(source[inner:end])
        closing = source.find(">", end)
        position = len(source) if closing < 0 else closing + 1
    return "".join(output), removed


def plain(source: str) -> str:
    source = re.sub(r"(?i)<br\s*/?>|</p>|</li>|</div>", "\n", source)
    source = re.sub(r"(?is)<script\b.*?</script>|<style\b.*?</style>", " ", source)
    value = html.unescape(re.sub(r"<[^>]+>", "", source)).replace("\xa0", " ")
    value = re.sub(r"[ \t]+", " ", value)
    return re.sub(r"\n{3,}", "\n\n", value).strip()


def parse_date(value: str) -> str | None:
    value = plain(value)
    for pattern in DATE_FORMATS:
        try:
            return datetime.strptime(value, pattern).isoformat(sep=" ")
        except ValueError:
            continue
    return None


def parse_posts(page: str, target: str, capture: str) -> list[dict]:
    topic_match = re.search(r"[?&]topic=(\d+)", target)
    topic = topic_match.group(1) if topic_match else None
    starts = list(re.finditer(r'<td\b[^>]*class="poster_info"[^>]*>', page, re.I))
    posts = []
    for index, start in enumerate(starts):
        segment = page[start.start() : starts[index + 1].start() if index + 1 < len(starts) else len(page)]
        author = re.search(r'action=profile;u=(\d+)[^>]*>(.*?)</a>', segment, re.I | re.S)
        subject = re.search(r'class="subject"\s+id="subject_(\d+)"[^>]*>\s*<a[^>]*>(.*?)</a>', segment, re.I | re.S)
        if not subject:
            continue
        after_subject = segment[subject.end() : subject.end() + 1000]
        date_match = re.search(r'<div class="smalltext">(.*?)</div>', after_subject, re.I | re.S)
        body_open = re.search(r'<div class="post">', segment, re.I)
        if not body_open:
            continue
        body_start, body_end = balanced_div(segment, body_open.start())
        body_html = segment[body_start:body_end]
        without_quotes, quotes = remove_balanced(body_html, "quote")
        without_headers, _ = remove_balanced(without_quotes, "quoteheader")
        without_code, code = remove_balanced(without_headers, "code")
        record = {
            "source": "bitcointalk_warc_2018",
            "topic_id": topic,
            "post_id": subject.group(1),
            "subject": plain(subject.group(2)),
            "author_id": author.group(1) if author else None,
            "author": plain(author.group(2)) if author else "",
            "date_source": parse_date(date_match.group(1)) if date_match else None,
            "capture": capture,
            "target": target,
            "text": plain(without_code),
            "quotes": "\n\n".join(filter(None, (plain(value) for value in quotes))),
            "code": "\n\n".join(filter(None, (plain(value) for value in code))),
        }
        posts.append(record)
    return posts


def parse_range(path: Path, output: Path) -> dict:
    counts = collections.Counter()
    years = collections.Counter()
    authors = set()
    digest = hashlib.sha256()
    with gzip.open(path, "rb") as source, gzip.open(output, "wt", encoding="utf-8", compresslevel=6) as target:
        while True:
            headers = read_headers(source)
            if headers is None:
                break
            counts["warc_records"] += 1
            try:
                block = source.read(int(headers["content-length"]))
                page = http_body(block).decode("latin1", "replace")
                posts = parse_posts(page, headers.get("warc-target-uri", ""), headers.get("warc-date", ""))
                if not posts:
                    counts["pages_without_posts"] += 1
                for post in posts:
                    line = json.dumps(post, ensure_ascii=False, sort_keys=True) + "\n"
                    target.write(line)
                    digest.update(line.encode("utf-8"))
                    counts["posts"] += 1
                    if post["author_id"]:
                        authors.add(post["author_id"])
                    if post["date_source"]:
                        years[post["date_source"][:4]] += 1
                    else:
                        counts["posts_without_date"] += 1
            except Exception:
                counts["record_errors"] += 1
    return {
        "input": str(path),
        "output": str(output),
        "counts": dict(counts),
        "posts_by_year": dict(sorted(years.items())),
        "distinct_author_ids": len(authors),
        "uncompressed_jsonl_sha256": digest.hexdigest(),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--max-ranges",
        type=int,
        default=None,
        help="Process at most this many source ranges (for validation runs).",
    )
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    summaries = []
    paths = sorted(args.source.glob("range_*.warc.gz"))
    if args.max_ranges is not None:
        paths = paths[: args.max_ranges]
    for path in paths:
        stem = path.name.removesuffix(".warc.gz")
        output = args.output / f"{stem}.posts.jsonl.gz"
        summary_path = args.output / f"{stem}.summary.json"
        if output.exists() and summary_path.exists():
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
            summaries.append(summary)
            print(json.dumps({"range": stem, "state": "already_complete", "posts": summary["counts"].get("posts", 0)}), flush=True)
            continue
        temporary = args.output / f"{stem}.posts.jsonl.gz.part"
        summary = parse_range(path, temporary)
        temporary.replace(output)
        summary["output"] = str(output)
        summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        summaries.append(summary)
        print(json.dumps({"range": stem, **summary["counts"]}), flush=True)
    aggregate = {
        "ranges": len(summaries),
        "warc_records": sum(row["counts"].get("warc_records", 0) for row in summaries),
        "posts": sum(row["counts"].get("posts", 0) for row in summaries),
        "record_errors": sum(row["counts"].get("record_errors", 0) for row in summaries),
        "scope": "All posts visible in the verified low-topic 2018 WARC pages; quotes/code separated, not discarded.",
    }
    (args.output / "summary.json").write_text(json.dumps(aggregate, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(aggregate), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
