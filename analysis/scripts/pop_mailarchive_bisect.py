"""Find mail-archive.com message-number boundaries for given dates (binary search; ~2 s/request).

usage: pop_mailarchive_bisect.py <list@address> <max_msg_no> YYYYMMDD [YYYYMMDD ...]
Prints, for each date, the first message number whose archive date is >= that date (archive order is
roughly chronological; used only to choose download ranges for gap filling).
"""
import re
import sys
import time

import requests

UA = 'Mozilla/5.0 (X11; Linux x86_64) research-stylometry-bot/1.0 (academic authorship study; polite)'
s = requests.Session()
s.headers['User-Agent'] = UA
cache = {}


def date_of(lst, n):
    if n in cache:
        return cache[n]
    for k in range(4):
        time.sleep(2)
        r = s.get(f'https://www.mail-archive.com/{lst}/msg{n:05d}.html', timeout=60)
        if r.status_code == 200:
            m = re.search(r'q=date:(\d{8})', r.text)
            cache[n] = m.group(1) if m else None
            return cache[n]
        if r.status_code == 404:
            cache[n] = None
            return None
        time.sleep(30)
    return None


def probe(lst, n, hi):
    # skip over pages without a date
    for d in range(0, 20):
        if n + d > hi:
            break
        v = date_of(lst, n + d)
        if v:
            return v
    return '99999999'


lst, hi = sys.argv[1], int(sys.argv[2])
for target in sys.argv[3:]:
    lo, h = 0, hi
    while lo < h:
        mid = (lo + h) // 2
        if probe(lst, mid, hi) < target:
            lo = mid + 1
        else:
            h = mid
    print(target, lo, flush=True)
