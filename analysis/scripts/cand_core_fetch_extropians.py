"""Fetch extropians list messages (1996-2003 hypermail archive at extropians.weidai.com)
for the core candidates, using the per-quarter author.html indexes already downloaded.

Usage: cand_core_fetch_extropians.py <base_raw_dir> [base_url]  (also used for the SL4 hypermail archive)
  base_raw_dir/index/<folder>.author.html must exist; messages saved to base_raw_dir/msgs/<folder>/<path>.
Author attribution is NOT decided here (index names are untrusted); the build step checks
the email in each saved message.
"""
import os
import re
import sys
import time

import requests

UA = "Mozilla/5.0 (research corpus collection; polite)"
NAMES = re.compile(r"hal finney|hfinney|hal@finney|szabo|wei dai|weidai|adam back|aba@|cypherspace", re.I)


def sections(html):
    # author headings: <li><strong>NAME</strong> or <li> <b>NAME</b>
    heads = list(re.finditer(r"<li>\s*<(?:strong|b)>\s*(.*?)\s*</(?:strong|b)>", html, re.I | re.S))
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(html)
        yield m.group(1), html[m.end():end]


def main():
    base = sys.argv[1]
    base_url = sys.argv[2] if len(sys.argv) > 2 else "http://extropians.weidai.com"
    todo = []
    for fn in sorted(os.listdir(os.path.join(base, "index"))):
        folder = fn.replace(".author.html", "")
        html = open(os.path.join(base, "index", fn), encoding="latin-1").read()
        for name, sec in sections(html):
            if NAMES.search(name):
                for href in re.findall(r'href="([0-9/]+\.html)"', sec, re.I):
                    todo.append((folder, name, href))
    # fetch rarer authors first (Hal Finney's many posts last)
    todo.sort(key=lambda t: (bool(re.search(r"hal|finney", t[1], re.I)), t[0], t[2]))
    print("to fetch", len(todo), flush=True)
    s = requests.Session()
    s.headers["User-Agent"] = UA
    for folder, name, href in todo:
        out = os.path.join(base, "msgs", folder, href)
        if os.path.exists(out):
            continue
        os.makedirs(os.path.dirname(out), exist_ok=True)
        url = f"{base_url}/{folder}/{href}"
        r = s.get(url, timeout=60)
        if r.status_code != 200:
            print("HTTP", r.status_code, url, flush=True)
            if r.status_code in (403, 429, 503):
                sys.exit(1)
            continue
        open(out, "wb").write(r.content)
        time.sleep(3.0)


if __name__ == "__main__":
    main()
