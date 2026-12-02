"""Summarize forum coverage and check independent public archive indexes."""
import collections
import importlib.util
import json
import re
import urllib.parse

from pathlib import Path

spec = importlib.util.spec_from_file_location("wxrecover", Path(__file__).with_name("98_wxforum_recovery.py"))
recovery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recovery)


def main():
    out = recovery.OUT
    raw = json.loads((out / "cdx_forum.json").read_text())
    rows = [dict(zip(raw[0], r)) for r in raw[1:] if isinstance(r, list) and len(r) == len(raw[0])]
    topics, attachments, boards = collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(list)
    for row in rows:
        query = urllib.parse.urlsplit(row["original"]).query
        for name, target in (("topic", topics), ("attach", attachments), ("board", boards)):
            match = re.search(r"(?:^|[;&])" + name + r"=(\d+)", query)
            if match:
                target[match.group(1)].append(row)
    summary = {"capture_records": len(rows), "unique_topics": len(topics),
               "unique_attachment_ids": len(attachments), "unique_boards": len(boards),
               "years": dict(collections.Counter(r["timestamp"][:4] for r in rows)),
               "mimetypes": dict(collections.Counter(r["mimetype"] for r in rows)),
               "cdx_resume_present": any(not isinstance(r, list) for r in raw),
               "note": "Capture dates are not post dates; absence from this index is not proof of absence."}
    (out / "inventory_summary100.json").write_text(json.dumps(summary, indent=2))
    (out / "topic_capture_map100.json").write_text(json.dumps(topics, indent=2))
    (out / "attachment_capture_map100.json").write_text(json.dumps(attachments, indent=2))
    print(json.dumps(summary), flush=True)
    jobs = [
        ("cc_2013", "https://index.commoncrawl.org/CC-MAIN-2013-48-index?" + urllib.parse.urlencode({
            "url": "forum.wxformbuilder.org/*", "output": "json", "filter": "status:200"})),
        ("cc_2014", "https://index.commoncrawl.org/CC-MAIN-2014-52-index?" + urllib.parse.urlencode({
            "url": "forum.wxformbuilder.org/*", "output": "json", "filter": "status:200"})),
        ("arquivo_history", "https://arquivo.pt/textsearch?" + urllib.parse.urlencode({
            "versionHistory": "forum.wxformbuilder.org", "maxItems": 50})),
    ]
    blocked_hosts = set()
    for label, url in jobs:
        host = urllib.parse.urlsplit(url).netloc
        if host in blocked_hosts:
            continue
        result = recovery.fetch(label, url)
        if any(s in result.get("error", "") for s in ("HTTP Error 403", "HTTP Error 429")):
            blocked_hosts.add(host)


if __name__ == "__main__":
    main()
