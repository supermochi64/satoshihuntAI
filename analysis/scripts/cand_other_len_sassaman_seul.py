"""Fetch Len Sassaman's posts from archives.seul.org MHonArc archives (or-talk, or-dev, mixminion-dev).

Author identity: the MHonArc index "From" field and the message's own From header must name Sassaman.
Writes raw HTML under corpus/candidates/len_sassaman/raw/seul/ and seul_docs.jsonl.
"""
import html
import json
import re
import sys

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_other_common import (CAND, Throttled, clean_email_body, fetch, make_rec,  # noqa: E402
                                parse_mail_date, raw_dir)

LISTS = ['or/talk', 'or/dev', 'mixminion/dev']
MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
WHO = re.compile(r'Sassaman|rabbi@', re.I)
slug = 'len_sassaman'
rd = raw_dir(slug, 'seul')
recs = []
try:
    for lst in LISTS:
        base = f'https://archives.seul.org/{lst}/'
        top = fetch(base, rd / (lst.replace('/', '_') + '_index.html'), delay=2) or ''
        months = re.findall(r'HREF="([A-Z][a-z]{2}-(\d{4}))/maillist\.html"', top, re.I)
        for mdir, yr in months:
            if not (2001 <= int(yr) <= 2011):
                continue
            pg = fetch(base + mdir + '/maillist.html', rd / f"{lst.replace('/', '_')}_{mdir}_maillist.html", delay=2) or ''
            for href, frm in re.findall(r'href="(msg\d+\.html)">.*?</a></strong>\s*<ul><li><em>From</em>:\s*([^<]*)</li>', pg, re.S):
                if not WHO.search(frm):
                    continue
                url = base + mdir + '/' + href
                h = fetch(url, rd / f"{lst.replace('/', '_')}_{mdir}_{href}", delay=2) or ''
                head = h.split('<!--X-Head-of-Message-->')[1].split('<!--X-Head-of-Message-End-->')[0] if '<!--X-Head-of-Message-->' in h else ''
                fields = {k.lower(): html.unescape(re.sub('<[^>]+>', '', v)).strip()
                          for k, v in re.findall(r'<li><em>([^<]+)</em>:\s*(.*?)</li>', head, re.S)}
                if not WHO.search(fields.get('from', '')):
                    continue
                body = h.split('<!--X-Body-of-Message-->')[1].split('<!--X-Body-of-Message-End-->')[0] if '<!--X-Body-of-Message-->' in h else ''
                # MHonArc renders quoted text in <blockquote> or as "&gt;" lines
                body = re.sub(r'<blockquote.*?</blockquote>', '', body, flags=re.S | re.I)
                body = re.sub(r'<br\s*/?>', '\n', body, flags=re.I)
                body = re.sub(r'</?(p|div|pre|tt)[^>]*>', '\n', body, flags=re.I)
                body = html.unescape(re.sub(r'<[^>]+>', '', body))
                d, dt = parse_mail_date(fields.get('date', ''))
                text = clean_email_body(body)
                mid = fields.get('message-id', '').strip('<> ')
                recs.append(make_rec(slug, 'seul:' + (mid or url), fields.get('subject', ''), d, dt, 'email', url, text))
except Throttled as e:
    print('THROTTLED - stopping', e)

with open(CAND / slug / 'seul_docs.jsonl', 'w') as f:
    for r in recs:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')
print('seul msgs', len(recs), 'words', sum(r['words'] for r in recs))
