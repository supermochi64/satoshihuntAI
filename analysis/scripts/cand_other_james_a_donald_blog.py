"""James A. Donald's blog (blog.jim.com), 2008-2011, from Internet Archive Wayback captures of the
monthly archive pages (each page carries the full text of the month's posts).

usage: cand_other_james_a_donald_blog.py <cdx_month_list.txt>   (lines: "<timestamp> <url>")
blog.jim.com was a single-author WordPress blog (author "jim" = James A. Donald).
Blockquotes (quoted third-party text) are removed. Only a date is known (no time) -> datetime_utc null.
"""
import json
import re
import sys
from datetime import datetime

from bs4 import BeautifulSoup

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_other_common import CAND, Throttled, fetch, html_to_text, make_rec, raw_dir  # noqa: E402

slug = 'james_a_donald'
rd = raw_dir(slug, 'blog_wayback')
rows = [l.split() for l in open(sys.argv[1]) if l.strip()]
rows = [(ts, u) for ts, u in rows if re.search(r'/20(0[89]|1[01])/', u)]
posts = {}
try:
    for ts, u in rows:
        wb = f'https://web.archive.org/web/{ts}id_/{u}'
        fn = re.sub(r'[^A-Za-z0-9]+', '_', u.split('blog.jim.com')[1]).strip('_') + f'_{ts}.html'
        h = fetch(wb, rd / fn, delay=3)
        if not h:
            continue
        soup = BeautifulSoup(h, 'lxml')
        for p in soup.select('div.post'):
            a = p.select_one('h2 a, h3 a')
            dsm = p.select_one('small')
            ent = p.select_one('div.entry')
            if not (a and dsm and ent):
                continue
            link = a.get('href', '')
            if link in posts:
                continue
            ds = re.sub(r'(\d)(st|nd|rd|th)', r'\1', dsm.get_text(' ', strip=True))
            m = re.search(r'([A-Z][a-z]+ \d{1,2}, \d{4})', ds)
            date = datetime.strptime(m.group(1), '%B %d, %Y').date().isoformat() if m else None
            if ent.find(string=re.compile(r'Read the rest of this entry|Continue reading')):
                trunc = True
            else:
                trunc = False
            text = html_to_text(str(ent), drop_selectors=('blockquote', 'script', 'style'))
            r = make_rec(slug, 'blog:' + link, a.get_text(' ', strip=True), date, None, 'blog',
                         link + f' (via {wb})', text)
            r['truncated_on_archive_page'] = trunc
            posts[link] = r
except Throttled as e:
    print('THROTTLED - stopping', e)

with open(CAND / slug / 'blog_docs.jsonl', 'w') as f:
    for r in posts.values():
        f.write(json.dumps(r, ensure_ascii=False) + '\n')
print('posts', len(posts), 'words', sum(r['words'] for r in posts.values()))
