"""BitcoinTalk 'Show Posts' fetcher/parser for Peter Todd (u=2546, formerly 'retep'), Gavin Andresen (u=224),
Mike Hearn (u=2700). Guest pages, 8 s between requests, stops immediately if throttled.
Forum times shown to guests are UTC. Quotes (div.quote / div.quoteheader) are removed.
Usage:
  python -I cand_other_btt.py fetch slug uid maxpages
  python -I cand_other_btt.py parse slug uid
"""
import re
import sys
from datetime import datetime

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_other_common import Throttled, fetch, html_to_text, make_rec, raw_dir, CAND
import json


def fetch_posts(slug, uid, pages):
    RAW = raw_dir(slug, 'bitcointalk')
    prev = None
    for p in range(int(pages)):
        url = f'https://bitcointalk.org/index.php?action=profile;u={uid};sa=showPosts;start={p*20}'
        try:
            h = fetch(url, RAW / f'u{uid}_start{p*20:05d}.html', delay=8)
        except Throttled as e:
            print('THROTTLED', e, flush=True)
            return
        if not h or ' on: ' not in h and 'on: ' not in h:
            print('end at page', p, flush=True)
            break
        # SMF clamps 'start' past the end and serves the last page again -> stop on a repeat
        ids = re.findall(r'msg(\d+)#msg', h)
        if p and ids and ids == prev:
            print('end (repeat) at page', p, flush=True)
            break
        prev = ids
        print(slug, p, flush=True)


def parse_showposts(path):
    from bs4 import BeautifulSoup
    s = path.read_bytes().decode('latin-1')
    soup = BeautifulSoup(s, 'lxml')
    out = []
    for tbl in soup.select('table.bordercolor'):
        post = tbl.select_one('div.post')
        if not post:
            continue
        txt_hdr = tbl.get_text(' ', strip=True)
        m = re.search(r'on: (\w+ \d\d, \d{4}, \d\d:\d\d:\d\d [AP]M)', txt_hdr)
        if not m:
            continue
        dt = datetime.strptime(m.group(1), '%B %d, %Y, %I:%M:%S %p')
        links = tbl.select('td.middletext a[href*="topic="]')
        link = links[-1]['href'] if links else None
        title = links[-1].get_text(strip=True) if links else ''
        # html_to_text drops div.quote/div.quoteheader and maps &nbsp; to a space (keeps double spaces)
        text = html_to_text(str(post))
        out.append((dt, link, title, text, str(post)))
    return out


def parse(slug, uid):
    RAW = CAND / slug / 'raw' / 'bitcointalk'
    recs = {}
    for f in sorted(RAW.glob(f'u{uid}_start*.html')):
        for dt, link, title, text, rawhtml in parse_showposts(f):
            iso = dt.strftime('%Y-%m-%dT%H:%M:%SZ')
            mid = re.search(r'msg(\d+)', link or '')
            rid = 'btt:' + (mid.group(1) if mid else iso)
            r = make_rec(slug, rid, title, iso[:10], iso, 'forum', link, text)
            r['account_uid'] = int(uid)
            recs[rid] = r
    with open(CAND / slug / 'bitcointalk_docs.jsonl', 'w') as f:
        for r in sorted(recs.values(), key=lambda r: r['datetime_utc']):
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print(slug, len(recs), sum(r['words'] for r in recs.values()))


if __name__ == '__main__':
    if sys.argv[1] == 'fetch':
        fetch_posts(*sys.argv[2:5])
    else:
        parse(*sys.argv[2:4])
