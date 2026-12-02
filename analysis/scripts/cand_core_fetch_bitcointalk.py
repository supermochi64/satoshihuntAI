"""Fetch a bitcointalk user's 'Show Posts' pages (guest view), saving raw HTML.

Usage: cand_core_fetch_bitcointalk.py <uid> <outdir> [delay_seconds]
Stops on HTTP != 200 or when a page contains no posts. Skips existing files.
"""
import os
import re
import sys
import time

import requests

UA = "Mozilla/5.0 (research corpus collection; polite)"


def main():
    uid, out = sys.argv[1], sys.argv[2]
    delay = float(sys.argv[3]) if len(sys.argv) > 3 else 3.0
    os.makedirs(out, exist_ok=True)
    start = 0
    last = None
    while True:
        fn = os.path.join(out, f"showposts_{start:06d}.html")
        if os.path.exists(fn):
            html = open(fn, encoding="latin-1").read()
        else:
            url = f"https://bitcointalk.org/index.php?action=profile;u={uid};sa=showPosts;start={start}"
            r = requests.get(url, headers={"User-Agent": UA}, timeout=60)
            if r.status_code != 200:
                print("HTTP", r.status_code, url, flush=True)
                if r.status_code in (403, 429, 503):
                    time.sleep(60)
                    r = requests.get(url, headers={"User-Agent": UA}, timeout=60)
                    if r.status_code != 200:
                        print("giving up (throttled)"); sys.exit(1)
                else:
                    sys.exit(1)
            html = r.content.decode("latin-1")
            open(fn, "w", encoding="latin-1").write(html)
            time.sleep(delay)
        n = html.count('<div class="post">')
        if last is None:
            pages = [int(x) for x in re.findall(r"sa=showPosts;start=(\d+)", html)]
            last = max(pages) if pages else 0
            print("last start", last, flush=True)
        print(start, n, flush=True)
        if n == 0 or start >= last:
            break
        start += 20


if __name__ == "__main__":
    main()
