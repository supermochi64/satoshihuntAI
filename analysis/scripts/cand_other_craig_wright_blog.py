"""Craig Wright corpus, part 1: blog 'Cracked, inSecure and Generally Broken' (gse-compliance.blogspot.com)
from Internet Archive Wayback captures only (the blog itself was deleted; COPA v Wright [2024] EWHC 1198 (Ch)
found Wright edited/backdated blog posts, so we use independently archived copies, prefer the earliest
capture, and drop any post touching Bitcoin/crypto-currency topics).

Usage: python -I cand_other_craig_wright_blog.py fetch|parse
"""
import sys, re, json
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_other_common import *

SLUG = 'craig_wright'
RAW = raw_dir(SLUG, 'gse_blog')
CDX = CAND / SLUG / 'raw' / 'cdx' / 'gse_all.txt'

# topics on which Wright is known to have altered/backdated posts (Bitcoin precursors) -> exclude
EXCL = re.compile(r'bitcoin|crypto-?currenc|satoshi|nakamoto|e-?gold|triple[- ]entry|digital cash|'
                  r'electronic cash|e-?cash\b|timestamp server|block ?chain|proof[- ]of[- ]work|hashcash|'
                  r'b-?money|bit ?gold|peer[- ]to[- ]peer (cash|currency)|tominaga', re.I)


def norm(u):
    u = re.sub(r'^https?://', '', u).replace(':80/', '/')
    u = u.split('?')[0].split('#')[0]
    return u


def choose():
    caps = {}
    for line in open(CDX):
        p = line.split()
        if len(p) < 3:
            continue
        ts, url = p[0], p[1]
        n = norm(url)
        if not re.match(r'gse-compliance\.blogspot\.com/20[01]\d/\d\d/[^/]+\.html$', n):
            continue
        caps.setdefault(n, []).append((ts, url))
    out = {}
    for n, lst in caps.items():
        lst.sort()
        out[n] = lst[0]  # earliest capture
    return out


def fetch_all():
    sel = choose()
    print(len(sel), 'posts;', sum(1 for v in sel.values() if v[0] < '2014'), 'with pre-2014 capture')
    for i, (n, (ts, url)) in enumerate(sorted(sel.items())):
        dest = RAW / (ts + '_' + n.replace('/', '_'))
        try:
            fetch(f'http://web.archive.org/web/{ts}id_/{url}', dest, delay=1.5)
        except Throttled as e:
            print('THROTTLED, stopping', e)
            return
        if i % 50 == 0:
            print(i, n, flush=True)


def parse():
    from bs4 import BeautifulSoup
    recs, excluded = [], []
    for f in sorted(RAW.iterdir()):
        if f.stat().st_size == 0:
            continue
        ts = f.name.split('_')[0]
        h = f.read_text('utf-8', 'replace')
        soup = BeautifulSoup(h, 'lxml')
        posts = soup.select('div.post')
        if not posts:
            continue
        post = posts[0]
        t = post.select_one('.post-title')
        title = t.get_text(' ', strip=True) if t else ''
        body = post.select_one('.post-body')
        if body is None:
            continue
        auth = post.select_one('.post-author .fn, .post-author')
        author = auth.get_text(' ', strip=True) if auth else ''
        pub = post.select_one('abbr.published, abbr.updated, a.timestamp-link abbr')
        date = dtu = None
        if pub and pub.get('title'):
            from datetime import datetime, timezone
            try:
                dt = datetime.fromisoformat(pub['title'])
                u = dt.astimezone(timezone.utc)
                date, dtu = u.date().isoformat(), u.strftime('%Y-%m-%dT%H:%M:%SZ')
            except ValueError:
                pass
        url = 'http://' + '/'.join(f.name.split('_', 1)[1].split('_', 3)[:3]) if False else None
        m = re.search(r'(gse-compliance\.blogspot\.com)_(\d{4})_(\d\d)_(.+\.html)$', f.name)
        url = f'http://{m.group(1)}/{m.group(2)}/{m.group(3)}/{m.group(4)}'
        if date is None:
            date = f'{m.group(2)}-{m.group(3)}-01'
            dtu = None
        text = html_to_text(str(body))
        info = {'url': url, 'capture': ts, 'title': title, 'words': nwords(text)}
        if EXCL.search(text) or EXCL.search(title):
            excluded.append(info)
            continue
        if re.search(r'On Liberty', title):  # full reproduction of J.S. Mill's text, not Wright's words
            info['reason'] = 'reproduced third-party text'
            excluded.append(info)
            continue
        if author and 'craig' not in author.lower():
            info['reason'] = 'author ' + author
            excluded.append(info)
            continue
        r = make_rec(SLUG, 'gse:' + m.group(2) + m.group(3) + ':' + m.group(4)[:-5], title, date, dtu,
                     'blog', f'https://web.archive.org/web/{ts}/{url}', text)
        r['archive_capture'] = ts
        r['provenance'] = 'wayback_pre2014' if ts < '2014' else 'wayback_' + ts[:4]
        recs.append(r)
    json.dump(excluded, open(CAND / SLUG / 'raw' / 'gse_excluded.json', 'w'), indent=1)
    json.dump(recs, open(CAND / SLUG / 'raw' / 'gse_parsed.json', 'w'))
    print('kept', len(recs), sum(r['words'] for r in recs), 'excluded', len(excluded))


if __name__ == '__main__':
    {'fetch': fetch_all, 'parse': parse}[sys.argv[1]]()
