"""Jed McCaleb corpus: BitcoinTalk posts.
 - account 'mtgox' (u=489): every post shown by the account is dated <= 2011-03-06, i.e. before Jed's
   'Mtgox is changing owners' post; Mark Karpeles posted under his own 'MagicalTux' account.
 - account 'jed' (Jed's own, named in that post), if its id is supplied.
Guest 'showPosts' pages; very slow polite rate (8 s/page). Forum times for guests are UTC.
Usage: python -I cand_other_jed_mccaleb.py fetch <uid> <name> <pages> | parse
"""
import sys, re, json, html as H
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_other_common import *

SLUG = 'jed_mccaleb'
RAW = raw_dir(SLUG, 'bitcointalk')
CUTOFF = '2011-03-06T00:23:19Z'  # Jed's hand-over post on the mtgox account


def fetch_posts(uid, name, pages):
    for p in range(int(pages)):
        url = f'https://bitcointalk.org/index.php?action=profile;u={uid};sa=showPosts;start={p*20}'
        try:
            h = fetch(url, RAW / f'{name}_u{uid}_start{p*20:05d}.html', delay=8)
        except Throttled as e:
            print('THROTTLED', e); return
        if not h or 'on:' not in h:
            break
        print(name, p, flush=True)


def parse_showposts(f, expect_name):
    from bs4 import BeautifulSoup
    from datetime import datetime
    s = f.read_bytes().decode('latin-1')
    soup = BeautifulSoup(s, 'lxml')
    out = []
    for tbl in soup.select('table.bordercolor'):
        hdr = tbl.select_one('td.middletext, td.titlebg2')
        post = tbl.select_one('div.post')
        if not post:
            continue
        txt_hdr = tbl.get_text(' ', strip=True)
        m = re.search(r'on: (\w+ \d\d, \d{4}, \d\d:\d\d:\d\d [AP]M)', txt_hdr)
        if not m:
            continue
        dt = datetime.strptime(m.group(1), '%B %d, %Y, %I:%M:%S %p')
        links = [a for a in tbl.select('td.middletext a[href*="topic="]')]
        link = links[0]['href'] if links else None
        title = links[0].get_text(strip=True) if links else ''
        text = html_to_text(str(post))
        out.append((dt, link, title, text))
    return out


def parse():
    recs = []
    for f in sorted(RAW.glob('*.html')):
        name = f.name.split('_u')[0]
        for dt, link, title, text in parse_showposts(f, name):
            iso = dt.strftime('%Y-%m-%dT%H:%M:%SZ')
            if name == 'mtgox' and iso > CUTOFF:
                continue
            mid = re.search(r'msg(\d+)', link or '')
            r = make_rec(SLUG, f'btt:{name}:' + (mid.group(1) if mid else iso), title, iso[:10], iso,
                         'forum', link, text)
            r['account'] = name
            recs.append(r)
    n = write_docs(SLUG, recs)
    print('wrote', n, summarize(SLUG))


if __name__ == '__main__':
    if sys.argv[1] == 'fetch':
        fetch_posts(*sys.argv[2:5])
    else:
        parse()
