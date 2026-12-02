"""Parse Satoshi's posts in the BitcoinTalk staff-forum print pages (bitcointalk.org/first_topics/{1,2,4}.pdf).

Usage: python -I sup_build_staff_posts.py SUPPLEMENTARY_DIR
Writes supplementary/forum_staff_posts.jsonl (Satoshi-authored posts only; others kept in raw context fields).
"""
import json
import os
import re
import subprocess
import sys
from datetime import datetime

SUP = sys.argv[1]
D = os.path.join(SUP, "downloads", "web", "bitcointalk_first_topics")
out = []
for n in (1, 2, 4):
    txt = subprocess.run(["pdftotext", "-layout", os.path.join(D, f"{n}.pdf"), "-"], capture_output=True, text=True,
                         check=True).stdout
    # drop print-page headers/footers
    lines = [l for l in txt.replace("\f", "\n").split("\n")
             if not re.search(r"(\d+ of \d+\s+\d+/\d+/\d{4}|^Print Page - |Powered by SMF)", l.strip())]
    txt = "\n".join(lines)
    parts = re.split(r"^\s*Title: (.*)\n\s*Post by: (\S+) on (.+?)\s*$", txt, flags=re.M)
    for i in range(1, len(parts) - 3, 4):
        title, author, dstr, body = parts[i].strip(), parts[i + 1], parts[i + 2], parts[i + 3]
        body = "\n".join(l.strip() for l in body.strip("\n").split("\n")).strip()
        body = re.sub(r"\n{3,}", "\n\n", body)
        if author != "satoshi":
            continue
        dt = datetime.strptime(dstr, "%B %d, %Y, %I:%M:%S %p")
        out.append({"id": f"staff-t{n}-{len(out) + 1}", "topic": n, "title": title, "author": author,
                    "date_raw": dstr, "date_utc": dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "date_basis": "SMF print page (printed 2012-07-12 as guest); assumed forum default UTC display",
                    "source_url": f"https://bitcointalk.org/first_topics/{n}.pdf", "text": body,
                    "words": len(body.split())})
with open(os.path.join(SUP, "forum_staff_posts.jsonl"), "w") as f:
    for r in out:
        f.write(json.dumps(r) + "\n")
print(len(out), "posts,", sum(r["words"] for r in out), "words")
