"""Bram Cohen corpus: LiveJournal blog bramcohen.livejournal.com (2004-2020).
Usage: python -I cand_other_bram_cohen.py fetch|parse
LJ shows the poster's *local* event time without zone -> stored as datetime_local, datetime_utc stays null.
"""
import sys, re, json
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_other_common import *

SLUG = 'bram_cohen'
RAW = raw_dir(SLUG, 'livejournal')
BASE = 'https://bramcohen.livejournal.com'


def fetch_all():
    ids = set()
    for y in range(2003, 2025):
        h = fetch(f'{BASE}/{y}/', RAW / f'year_{y}.html', delay=2.5)
        if not h:
            continue
        months = sorted(set(re.findall(rf'livejournal\.com/{y}/(\d\d)/"', h)) |
                        set(re.findall(rf'livejournal\.com/{y}/(\d\d)/', h)))
        for m in months:
            mh = fetch(f'{BASE}/{y}/{m}/', RAW / f'month_{y}_{m}.html', delay=2.5)
            if mh:
                ids |= set(re.findall(r'bramcohen\.livejournal\.com/(\d+)\.html', mh))
        print(y, len(ids), flush=True)
    json.dump(sorted(ids, key=int), open(RAW / 'entry_ids.json', 'w'))
    for i, e in enumerate(sorted(ids, key=int)):
        try:
            fetch(f'{BASE}/{e}.html?format=light', RAW / f'entry_{e}.html', delay=2.5)
        except Throttled as ex:
            print('THROTTLED', ex)
            return
        if i % 50 == 0:
            print('entry', i, e, flush=True)


MONTHS = {m: i + 1 for i, m in enumerate(['January', 'February', 'March', 'April', 'May', 'June', 'July',
                                          'August', 'September', 'October', 'November', 'December'])}


def parse():
    from bs4 import BeautifulSoup
    recs = []
    for f in sorted(RAW.glob('entry_*.html')):
        if f.stat().st_size == 0:
            continue
        e = f.stem.split('_')[1]
        s = f.read_text('utf-8', 'replace')
        soup = BeautifulSoup(s, 'lxml')
        body = soup.select_one('div.aentry-post__text')
        if body is None:
            print('no body', f.name)
            continue
        user = soup.select_one('.aentry-head__userpic-img')
        if user is not None and user.get('lj:user') not in (None, 'bramcohen'):
            print('other poster', f.name)
            continue
        tt = soup.select_one('.aentry-post__title-text')
        title = tt.get_text(' ', strip=True) if tt else ''
        tm = soup.select_one('.aentry-head__date time')
        date = dloc = None
        if tm:
            m = re.match(r'\s*(\w+) (\d+) (\d{4}), (\d\d):(\d\d)', tm.get_text())
            if m:
                date = f'{m.group(3)}-{MONTHS[m.group(1)]:02d}-{int(m.group(2)):02d}'
                dloc = f'{date}T{m.group(4)}:{m.group(5)}'
        text = html_to_text(str(body))
        r = make_rec(SLUG, 'lj:' + e, title, date, None, 'blog', f'{BASE}/{e}.html', text)
        r['datetime_local'] = dloc
        recs.append(r)
    n = write_docs(SLUG, recs)
    print('wrote', n, summarize(SLUG))


if __name__ == '__main__':
    {'fetch': fetch_all, 'parse': parse}[sys.argv[1]]()
