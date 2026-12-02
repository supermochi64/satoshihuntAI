"""Harvest ALL messages of a list archived at www.mail-archive.com by walking msgNNNNN.html pages.

usage: pop2_mailarchive.py download <list@address> <slug> [start] [end] [delay]
       (end defaults to the highest msg number on the list's front page)
Pages cached under corpus/population/<slug>/raw/mail_archive_com/<list>/msgNNNNN.html (404 -> empty file).
Parsing into records: parse_page(html) -> dict (used by per-list build scripts).
"""
import html as htmlmod
import re
import sys

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from pop2_common import *  # noqa

BASE = 'https://www.mail-archive.com/'


def raw_dir_for(slug, lst):
    p = list_dir(slug) / 'raw' / 'mail_archive_com' / lst
    p.mkdir(parents=True, exist_ok=True)
    return p


def max_msg(lst, slug):
    d = raw_dir_for(slug, lst)
    r = http_get(BASE + lst + '/', delay=1.0)
    (d / '_front.html').write_bytes(r.content)
    nums = [int(x) for x in re.findall(r'msg(\d+)\.html', r.text)]
    # also date index pages may list higher numbers
    return max(nums) if nums else 0


def download(lst, slug, start=0, end=None, delay=1.0):
    d = raw_dir_for(slug, lst)
    if end is None:
        end = max_msg(lst, slug)
    print('range', start, end, flush=True)
    miss = 0
    for n in range(start, end + 1):
        dest = d / f'msg{n:05d}.html'
        if dest.exists():
            continue
        b = fetch_cached(f'{BASE}{lst}/msg{n:05d}.html', dest, delay=delay)
        if not b:
            miss += 1
        if n % 250 == 0:
            print(n, 'missing so far', miss, flush=True)
    print('done; missing', miss)


def _decode_cf(hexs):
    k = int(hexs[:2], 16)
    return ''.join(chr(int(hexs[i:i + 2], 16) ^ k) for i in range(2, len(hexs), 2))


def _body_html_to_text(h):
    # blockquotes (mail-archive sometimes renders quotes this way) -> '> ' prefixed lines
    def bq(m):
        inner = _body_html_to_text(m.group(1))
        return '\n'.join('> ' + l for l in inner.split('\n'))
    h = re.sub(r'(?is)<blockquote[^>]*>(.*?)</blockquote>', bq, h)
    h = re.sub(r'(?is)<a [^>]*class="__cf_email__"[^>]*data-cfemail="([0-9a-f]+)"[^>]*>.*?</a>',
               lambda m: _decode_cf(m.group(1)), h)
    h = re.sub(r'(?is)</pre>\s*<pre>', '', h)  # mhonarc splits PGP-signed bodies into several <pre>
    h = re.sub(r'(?i)<br\s*/?>', '\n', h)
    h = re.sub(r'(?s)<!--.*?-->', '', h)
    h = re.sub(r'(?s)<[^>]+>', '', h)
    return htmlmod.unescape(h).replace('\xa0', ' ')


def parse_page(h):
    if not h:
        return None
    m = re.search(r'<span itemprop="name">(.*?)</span></a></span>\s*</h1>', h, re.S)
    subj = re.search(r'<span class="subject">.*?<span itemprop="name">(.*?)</span>', h, re.S)
    auth = re.search(r'<span itemprop="author".*?<span itemprop="name">(.*?)</span>', h, re.S)
    date = re.search(r'<span class="date"><a [^>]*>(.*?)</a>', h, re.S)
    mid = re.search(r'<input type="hidden" name="msgid" value="([^"]*)"', h)
    body = re.search(r'<div itemprop="articleBody" class="msgBody">(.*?)</div>\s*<div class="msgButtons', h, re.S)
    if not (auth and body):
        return None
    return {
        'subject': htmlmod.unescape(re.sub(r'<[^>]+>', '', subj.group(1))).strip() if subj else None,
        'from_name': htmlmod.unescape(re.sub(r'<[^>]+>', '', auth.group(1))).strip(),
        'date': htmlmod.unescape(date.group(1)).strip() if date else None,
        'msgid': htmlmod.unescape(mid.group(1)) if mid else None,
        'body': _body_html_to_text(body.group(1)),
    }


def build_records(lst, slug, list_label, extra_footers=()):
    d = raw_dir_for(slug, lst)
    recs = []
    for p in sorted(d.glob('msg*.html')):
        h = p.read_text(encoding='utf-8', errors='replace')
        pg = parse_page(h)
        if not pg:
            continue
        hdrs = {'from': pg['from_name'], 'date': pg['date'], 'subject': pg['subject'],
                'message-id': pg['msgid']}
        r = make_record(list_label, hdrs, pg['body'], f'{BASE}{lst}/{p.name}', extra_footers=extra_footers)
        # mail-archive shows only the display name; a bare address-like name stays as name
        r['author_email'] = None
        # mail-archive.com renders every Date in US/Pacific time: UTC instant is right, the offset is NOT
        # the sender's own -> do not record it as the author's offset
        r['date_offset'] = None
        r['date_note'] = 'mail-archive.com display date (US/Pacific); original offset unknown'
        r['author_name'] = pg['from_name'] or None
        recs.append(r)
    return recs


if __name__ == '__main__':
    if sys.argv[1] == 'download':
        lst, slug = sys.argv[2], sys.argv[3]
        start = int(sys.argv[4]) if len(sys.argv) > 4 else 0
        end = int(sys.argv[5]) if len(sys.argv) > 5 and sys.argv[5] != '-' else None
        delay = float(sys.argv[6]) if len(sys.argv) > 6 else 1.0
        download(lst, slug, start, end, delay)
