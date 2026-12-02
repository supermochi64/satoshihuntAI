"""Fetch messages from www.mail-archive.com list archives by sender display name.

Usage: cand_core_fetch_mailarchive.py <outdir> <list@address> <"Display Name"> [more names...]
Saves search result pages and message pages under outdir/<list>/.  1 request / 2.5 s; stops on 403/429/503.
Attribution is decided later in the build step (display name + decoded Message-ID domain).
"""
import os
import re
import sys
import time
import urllib.parse

import requests

UA = "Mozilla/5.0 (research corpus collection; polite)"


def get(s, url):
    r = s.get(url, timeout=60)
    time.sleep(2.5)
    if r.status_code in (403, 429, 503):
        print("throttled", r.status_code, url)
        sys.exit(1)
    return r


def main():
    out, lst, names = sys.argv[1], sys.argv[2], sys.argv[3:]
    d = os.path.join(out, lst)
    os.makedirs(d, exist_ok=True)
    s = requests.Session()
    s.headers["User-Agent"] = UA
    msgs = set()
    for name in names:
        page = 0
        while True:
            q = urllib.parse.quote(f'from:"{name}"')
            url = f"https://www.mail-archive.com/search?l={lst}&q={q}&a=1&start={page * 100}"
            fn = os.path.join(d, f"search_{name.replace(' ', '_')}_{page:03d}.html")
            if os.path.exists(fn):
                html = open(fn, encoding="utf-8", errors="replace").read()
            else:
                r = get(s, url)
                html = r.text
                open(fn, "w", encoding="utf-8").write(html)
            found = re.findall(r'href="/' + re.escape(lst) + r'/(msg\d+\.html)"', html)
            new = [m for m in found if m not in msgs]
            msgs.update(found)
            print(name, page, len(found), len(new), flush=True)
            if not new or len(found) < 100 or page > 50:
                break
            page += 1
    for m in sorted(msgs):
        fn = os.path.join(d, m)
        if os.path.exists(fn):
            continue
        r = get(s, f"https://www.mail-archive.com/{lst}/{m}")
        if r.status_code == 200:
            open(fn, "w", encoding="utf-8").write(r.text)
    print("messages", len(msgs))


if __name__ == "__main__":
    main()
