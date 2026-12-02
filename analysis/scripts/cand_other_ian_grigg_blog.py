"""Parse financialcryptography.com posts (raw/fc_blog/*.html) written by Ian Grigg ("Posted by iang").

Only the post body is kept (comments dropped); <blockquote> material (quoted third-party text) is removed.
Blog times are in an unstated local timezone, so datetime_utc is null; the local time is kept in
"time_local_unknown_tz".
"""
import json
import re
import sys
from datetime import datetime

from bs4 import BeautifulSoup

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_other_common import CAND, html_to_text, make_rec  # noqa: E402

slug = 'ian_grigg'
recs = []
others = {}
for p in sorted((CAND / slug / 'raw' / 'fc_blog').glob('*.html')):
    h = p.read_text(errors='replace')
    if not h.strip():
        continue
    soup = BeautifulSoup(h, 'lxml')
    body = soup.select_one('div.blogbody')
    if body is None:
        continue
    posted = body.select_one('span.posted')
    m = re.search(r'Posted by\s+(.+?)\s+at\s+([A-Z][a-z]+ \d{1,2}, \d{4} \d{1,2}:\d{2} [AP]M)',
                  posted.get_text(' ', strip=True) if posted else '')
    if not m:
        continue
    who = m.group(1).strip()
    if who.lower() != 'iang':
        others[who] = others.get(who, 0) + 1
        continue
    dt = datetime.strptime(m.group(2), '%B %d, %Y %I:%M %p')
    title_el = body.select_one('h3.title')
    title = title_el.get_text(' ', strip=True) if title_el else ''
    if title_el:
        title_el.decompose()
    posted.decompose()
    text = html_to_text(str(body), drop_selectors=('blockquote', 'script', 'style'))
    url = f'https://financialcryptography.com/mt/archives/{p.stem}.html'
    r = make_rec(slug, 'fcblog:' + p.stem, title, dt.date().isoformat(), None, 'blog', url, text)
    r['time_local_unknown_tz'] = dt.strftime('%H:%M')
    recs.append(r)

with open(CAND / slug / 'blog_docs.jsonl', 'w') as f:
    for r in recs:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')
print('iang posts', len(recs), 'words', sum(r['words'] for r in recs), 'other authors skipped', others)
