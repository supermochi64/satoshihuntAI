"""Shared helpers for the pop2_* scripts: complete author populations of mailing lists.

Output layout (per list slug):
    corpus/population/<slug>/messages.jsonl   one record per message (all authors)
    corpus/population/<slug>/raw/            raw downloads (untrusted data; parsed, never executed)
    corpus/population/<slug>/authors.json, AUTHORS.md, SOURCES.md

Import with:
    import sys; sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
    from pop2_common import *
"""
import email
import email.policy
import email.utils
import gzip
import hashlib
import json
import re
import sys
import time
import urllib.parse
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path

import requests

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_core_mbox import strip_quotes_and_sig, TZ_ABBR  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
POP = ROOT / 'corpus' / 'population'
UA = ('Mozilla/5.0 (X11; Linux x86_64) research-stylometry-bot/1.0 '
      '(academic authorship study; polite, rate-limited)')
S = requests.Session()
S.headers['User-Agent'] = UA
_last = {}


def list_dir(slug):
    p = POP / slug
    (p / 'raw').mkdir(parents=True, exist_ok=True)
    return p


# ----------------------------------------------------------------------------- network

def _polite(host, delay):
    w = _last.get(host, 0) + delay - time.time()
    if w > 0:
        time.sleep(w)
    _last[host] = time.time()


def http_get(url, delay=1.0, timeout=90, retries=6, allow_redirects=True):
    """GET with per-host rate limit and backoff on 429/5xx / Wayback 'Temporarily Offline'.
    Returns requests.Response (status 200/404/...) or None after exhausting retries."""
    host = urllib.parse.urlparse(url).netloc
    for attempt in range(retries):
        _polite(host, delay)
        try:
            r = S.get(url, timeout=timeout, allow_redirects=allow_redirects)
        except requests.RequestException as e:
            print('  net err', type(e).__name__, url[:120], flush=True)
            time.sleep(min(300, 15 * (attempt + 1)))
            continue
        if r.status_code in (429, 502, 503, 504, 520, 522, 524) or (
                r.status_code == 200 and b'Temporarily Offline' in r.content[:600]
                and b'Internet Archive' in r.content[:600]):
            wait = min(600, 30 * (2 ** attempt))
            print(f'  throttled/offline {r.status_code}; sleep {wait}s', url[:100], flush=True)
            time.sleep(wait)
            continue
        return r
    return None


def fetch_cached(url, dest, delay=1.0, **kw):
    """Download url to dest unless cached. Returns bytes, or None (404/failure; 404 cached as empty file)."""
    dest = Path(dest)
    if dest.exists():
        return dest.read_bytes() or None
    r = http_get(url, delay=delay, **kw)
    if r is None:
        return None
    if r.status_code == 200:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(r.content)
        return r.content
    if r.status_code in (404, 410):
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(b'')
    else:
        print('  HTTP', r.status_code, url[:120])
    return None


def wb_cdx(pattern, cache, extra='', delay=1.5):
    """Wayback CDX query (all 200 captures) -> list of (original, timestamp, length). Cached as text."""
    cache = Path(cache)
    if not cache.exists() or cache.stat().st_size == 0:
        q = ('http://web.archive.org/cdx/search/cdx?url=' + urllib.parse.quote(pattern, safe='/*:')
             + '&fl=original,statuscode,timestamp,length,mimetype&filter=statuscode:200&limit=500000' + extra)
        r = http_get(q, delay=delay, timeout=300)
        if r is None or r.status_code != 200:
            raise RuntimeError(f'cdx failed {pattern}')
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_bytes(r.content)
    out = []
    for ln in cache.read_text(errors='replace').splitlines():
        p = ln.split(' ')
        if len(p) >= 4 and p[1] == '200':
            out.append((p[0], p[2], int(p[3]) if p[3].isdigit() else 0))
    return out


def wb_url(ts, original):
    return f'http://web.archive.org/web/{ts}id_/{original}'


# ----------------------------------------------------------------------------- mail parsing

def decode_bytes(raw):
    if raw[:2] == b'\x1f\x8b':
        raw = gzip.decompress(raw)
    try:
        s = raw.decode('utf-8')
    except UnicodeDecodeError:
        s = raw.decode('latin-1')
    return s.replace('\r\n', '\n')


MBOX_SEP = re.compile(r'^From (\S+|\S+ at \S+|"[^"]*"@\S+) +\w{3} \w{3} +\d+ [\d:]+ (\d{4}|[A-Z]{3,4} \d{4})\s*$', re.M)


def split_mbox_text(s):
    """Split mbox / pipermail .txt text into raw message strings (header+body, without 'From ' line)."""
    starts = [m.start() for m in MBOX_SEP.finditer(s)]
    out = []
    for a, b in zip(starts, starts[1:] + [len(s)]):
        chunk = s[a:b]
        out.append(chunk[chunk.find('\n') + 1:])
    return out


def parse_headers(hdr_text):
    headers = {}
    last = None
    for line in hdr_text.split('\n'):
        if line[:1] in (' ', '\t') and last:
            headers[last] += ' ' + line.strip()
            continue
        k, c, v = line.partition(':')
        if c and re.match(r'^[A-Za-z0-9-]+$', k):
            last = k.strip().lower()
            headers.setdefault(last, v.strip())
    return headers


def decode_hdr(v):
    if not v:
        return v
    try:
        parts = email.header.decode_header(v)
        out = []
        for b, cs in parts:
            if isinstance(b, bytes):
                try:
                    out.append(b.decode(cs or 'latin-1', 'replace'))
                except LookupError:
                    out.append(b.decode('latin-1', 'replace'))
            else:
                out.append(b)
        return re.sub(r'\s+', ' ', ''.join(out)).strip()
    except Exception:
        return v


import email.header  # noqa: E402


def parse_from(v):
    """'foo at bar.com (Name)' / 'Name <foo@bar.com>' -> (name or None, email lower or None)."""
    if not v:
        return None, None
    v = decode_hdr(v)
    v2 = re.sub(r'(\S) at (\S)', r'\1@\2', v)
    m = re.match(r'^\s*(.*?)\s+([^\s<>()]+@[^\s<>()]+)\s*$', v2)
    if m and '<' not in v2 and '(' not in v2:  # 'Name addr@host' (some old pipermail versions)
        nm = m.group(1).strip().strip('"')
        if '@' in nm and nm.lower() == m.group(2).lower():
            nm = ''
        v2 = (f'"{nm}" ' if nm else '') + '<' + m.group(2) + '>'
    name, addr = email.utils.parseaddr(v2)
    addr = addr.strip().lower() or None
    if addr and '@' not in addr:
        if not name:
            name = addr
        addr = None
    name = (name or '').strip().strip('"').strip("'").strip() or None
    if name and addr and name.lower() == addr:
        name = None
    return name, addr


OFF_RE = re.compile(r'([+-]\d{4})\s*(\(.*\))?\s*$')


def parse_date_full(d):
    """Date header -> (utc_iso 'YYYY-MM-DDTHH:MM:SSZ' or None, raw_offset str or None).
    raw_offset is the numeric offset as written ('+0100'); for named zones the abbreviation ('PST')."""
    if not d:
        return None, None
    d0 = d.strip()
    d1 = re.sub(r'\s*\([^)]*\)\s*$', '', d0)
    m = OFF_RE.search(d1)
    raw_off = m.group(1) if m else None
    if raw_off is None:
        m2 = re.search(r'\b([A-Z]{1,5})\s*$', d1)
        if m2:
            raw_off = m2.group(1)
    t = email.utils.parsedate_tz(d1)
    if not t:
        return None, raw_off
    tz = t[9]
    if raw_off and not raw_off[0] in '+-':
        if raw_off in TZ_ABBR:
            tz = TZ_ABBR[raw_off] * 3600
        elif raw_off not in ('GMT', 'UT', 'UTC', 'Z'):
            tz = None
    if raw_off is None:
        tz = None
    if tz is None:
        return None, raw_off
    try:
        ts = email.utils.mktime_tz(t[:9] + (tz,))
    except (OverflowError, ValueError):
        return None, raw_off
    u = datetime.fromtimestamp(ts, timezone.utc)
    if not (1985 <= u.year <= 2030):
        return None, raw_off
    return u.strftime('%Y-%m-%dT%H:%M:%SZ'), raw_off


def body_from_message(raw_msg):
    """For real RFC822 messages (mbox): return decoded text/plain body via the email package."""
    msg = email.message_from_string(raw_msg, policy=email.policy.compat32)
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == 'text/plain' and not part.get('Content-Disposition', '').startswith('attachment'):
                pl = part.get_payload(decode=True) or b''
                return pl.decode(part.get_content_charset() or 'latin-1', 'replace')
        for part in msg.walk():
            if part.get_content_type() == 'text/html':
                pl = part.get_payload(decode=True) or b''
                return html_to_text(pl.decode(part.get_content_charset() or 'latin-1', 'replace'))
        return ''
    pl = msg.get_payload(decode=True)
    if pl is None:
        return msg.get_payload() if isinstance(msg.get_payload(), str) else ''
    try:
        t = pl.decode(msg.get_content_charset() or 'latin-1', 'replace')
    except LookupError:
        t = pl.decode('latin-1', 'replace')
    if msg.get_content_type() == 'text/html':
        t = html_to_text(t)
    return t


def html_to_text(h):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(h, 'lxml')
    for s in soup(['script', 'style']):
        s.decompose()
    for br in soup.find_all('br'):
        br.replace_with('\n')
    for p in soup.find_all(['p', 'div', 'li', 'tr']):
        p.insert_after('\n')
    t = soup.get_text().replace('\xa0', ' ')
    return t


WORD_RE = re.compile(r"[A-Za-z0-9]+(?:['’][A-Za-z]+)*")


def nwords(t):
    return len(WORD_RE.findall(t or ''))


# pipermail scrubber notes / attachment stubs
SCRUB_RE = re.compile(r'^(-{10,} next part -{10,}|An HTML attachment was scrubbed\.\.\.|A non-text attachment was scrubbed\.\.\.)', re.M)


def clean_text(body, extra_footers=()):
    """Author's own words: drop quotes/attributions/PGP armour/sig/list footers; keep whitespace in lines."""
    # Hettinga-style forwarded blocks are not the poster's own words
    body = re.sub(r'(?ims)^-{2,3} ?begin forwarded text\s*$.*?(^-{2,3} ?end forwarded text\s*$|\Z)', '', body)
    # SourceForge / list-server advertisement footers introduced by a long dashed rule
    m = re.search(r'(?m)^-{40,}\s*\n(?:[^\n]*\n){0,8}?[^\n]*(sf\.net/|sourceforge|listinfo|mailing list)', body, re.I)
    if m:
        body = body[:m.start()]
    m = SCRUB_RE.search(body)
    if m:
        body = body[:m.start()]
    for f in extra_footers:
        i = body.find(f)
        if i >= 0:
            body = body[:i]
    t = strip_quotes_and_sig(body)
    # strip trailing whitespace-only lines but keep inner whitespace exactly
    return t.strip('\n')


LIST_ADDRS = set()  # list posting addresses or bare local parts ('e-lang'); scripts add theirs


def make_record(list_slug, headers, body, source_url, raw_body_is_decoded=True, extra_footers=()):
    name, addr = parse_from(headers.get('from'))
    if addr and (addr in LIST_ADDRS or addr.split('@')[0] in LIST_ADDRS or re.match(r'^[^@]*(-request|-owner|-bounces)@', addr)):
        addr = None  # archive-anonymised 'From: list@host (Name)' -> no personal address
    dt_utc, off = parse_date_full(headers.get('date'))
    mid = (headers.get('message-id') or '').strip().strip('<>').strip() or None
    text = clean_text(body, extra_footers)
    naive = None
    if not dt_utc and headers.get('date'):
        t = email.utils.parsedate_tz(re.sub(r'\s*\([^)]*\)\s*$', '', headers['date'].strip()))
        if t:
            try:
                naive = datetime(*t[:6]).strftime('%Y-%m-%dT%H:%M:%S')
            except ValueError:
                pass
    rec = {
        'list': list_slug,
        'msg_id': mid,
        'author_name': name,
        'author_email': addr,
        'datetime_utc': dt_utc,
        'date_offset': off,
        'date_raw': headers.get('date'),
        'date_local_naive': naive,  # only when Date has no zone: wall-clock time of unknown zone
        'subject': decode_hdr(headers.get('subject')),
        'in_reply_to': (headers.get('in-reply-to') or '').strip() or None,
        'text': text,
        'words': nwords(text),
        'source_url': source_url,
    }
    if not rec['msg_id']:
        rec['msg_id'] = 'nomid-' + hashlib.md5(
            f"{headers.get('from')}|{headers.get('date')}|{headers.get('subject')}|{body[:500]}".encode()).hexdigest()[:16]
    return rec


def parse_pipermail_month(raw_bytes, list_slug, source_url, extra_footers=()):
    s = decode_bytes(raw_bytes)
    recs = []
    for chunk in split_mbox_text(s):
        hdr, _, body = chunk.partition('\n\n')
        h = parse_headers(hdr)
        if 'from' not in h:
            continue
        recs.append(make_record(list_slug, h, body, source_url, extra_footers=extra_footers))
    return recs


# ----------------------------------------------------------------------------- authors / output

def norm_name(n):
    if not n:
        return None
    n = re.sub(r'\(.*?\)', '', n)
    n = re.sub(r'[^a-z0-9 ]+', ' ', n.lower())
    toks = n.split()
    return ' '.join(toks) or None


def author_keys(recs):
    """Union-find over emails and normalized multi-token names -> stable author key per record."""
    parent = {}

    def f(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def u(a, b):
        ra, rb = f(a), f(b)
        if ra != rb:
            parent[rb] = ra
    nodes = []
    for r in recs:
        e = r['author_email']
        n = norm_name(r['author_name'])
        ks = []
        if e:
            ks.append('e:' + e)
        elif r.get('author_id_token'):
            ks.append('g:' + r['author_id_token'].lower())
        if n and (len(n.split()) >= 2 or not (e or r.get('author_id_token'))):
            ks.append('n:' + n)
        if not ks:
            ks.append('unknown')
        for k in ks:
            f(k)
        for k in ks[1:]:
            u(ks[0], k)
        nodes.append(ks[0])
    return [f(k) for k in nodes]


def write_outputs(slug, recs, title, sources_md):
    """Dedupe by msg_id, sort, write messages.jsonl, authors.json, AUTHORS.md, SOURCES.md."""
    d = list_dir(slug)
    seen = {}
    for r in recs:
        k = r['msg_id']
        if k in seen:
            # keep the version with more text / a known offset
            o = seen[k]
            # prefer the copy carrying the original Date offset, then the one with an e-mail address,
            # then the longer text
            rk = (bool(r['date_offset']), bool(r['datetime_utc'] or r.get('date_local_naive')),
                  bool(r['author_email']), len(r['text']))
            ok = (bool(o['date_offset']), bool(o['datetime_utc'] or o.get('date_local_naive')),
                  bool(o['author_email']), len(o['text']))
            keep, other = (r, o) if rk > ok else (o, r)
            if not keep['datetime_utc'] and other['datetime_utc']:
                # e.g. pipermail copy with zone-less date + mail-archive.com copy with the UTC instant
                keep = dict(keep)
                keep['datetime_utc'] = other['datetime_utc']
                keep['date_note'] = 'datetime_utc taken from duplicate copy ' + (other.get('source_url') or '')
            seen[k] = keep
            continue
        seen[k] = r
    recs = sorted(seen.values(), key=lambda r: (r['datetime_utc'] or '9999', r['msg_id']))
    keys = author_keys(recs)
    agg = defaultdict(lambda: {'messages': 0, 'words': 0, 'names': Counter(), 'emails': Counter(),
                               'offsets': Counter(), 'first': None, 'last': None})
    for r, k in zip(recs, keys):
        r['author_key'] = k
        a = agg[k]
        a['messages'] += 1
        a['words'] += r['words']
        if r['author_name']:
            a['names'][r['author_name']] += 1
        if r['author_email']:
            a['emails'][r['author_email']] += 1
        if r['date_offset']:
            a['offsets'][r['date_offset']] += 1
        dt = r['datetime_utc'] or r.get('date_local_naive')  # zone-less fallback for first/last only
        if dt:
            a['first'] = min(a['first'] or dt, dt)
            a['last'] = max(a['last'] or dt, dt)
    with open(d / 'messages.jsonl', 'w') as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    authors = []
    for k, a in agg.items():
        authors.append({'author_key': k,
                        'display_name': (a['names'].most_common(1)[0][0] if a['names'] else
                                         (a['emails'].most_common(1)[0][0] if a['emails'] else k)),
                        'names': dict(a['names'].most_common()), 'emails': dict(a['emails'].most_common()),
                        'messages': a['messages'], 'words': a['words'],
                        'first_date': a['first'], 'last_date': a['last'],
                        'top_offsets': a['offsets'].most_common(5)})
    authors.sort(key=lambda x: (-x['words'], -x['messages']))
    json.dump(authors, open(d / 'authors.json', 'w'), indent=1, ensure_ascii=False)
    dts = sorted(r['datetime_utc'] for r in recs if r['datetime_utc'])
    tw = sum(r['words'] for r in recs)
    def _yr(r):
        return (r['datetime_utc'] or r.get('date_local_naive') or r.get('archive_month') or '????')[:4]
    by_year = Counter(_yr(r) for r in recs)
    off_year = Counter(_yr(r) for r in recs if r['date_offset'] and r['date_offset'][0] in '+-')
    lines = [f'# {title} -- author population', '',
             f'- messages: {len(recs)}', f'- distinct authors (normalized): {len(authors)}',
             f'- own-text words: {tw}',
             f'- date range (UTC): {dts[0] if dts else None} .. {dts[-1] if dts else None}',
             f'- messages without parseable UTC datetime: {sum(1 for r in recs if not r["datetime_utc"])}',
             f'- messages with numeric date offset: {sum(1 for r in recs if r["date_offset"] and r["date_offset"][0] in "+-")}',
             '- messages per year (UTC date, else zone-less archive date, else archive month): '
             + ', '.join(f'{y}: {n}' for y, n in sorted(by_year.items())),
             '- of which with numeric Date offset: '
             + ', '.join(f'{y}: {off_year.get(y, 0)}' for y in sorted(by_year)), '',
             'Authors are merged by union of e-mail address and normalized multi-word display name; '
             'review before relying on merges.', '',
             '| # | author | emails | msgs | words | first | last | top Date offsets |',
             '|---|---|---|---|---|---|---|---|']
    for i, a in enumerate(authors, 1):
        em = ', '.join(list(a['emails'])[:3]).replace('|', '/')
        nm = a['display_name'].replace('|', '/')
        offs = ' '.join(f'{o}({c})' for o, c in a['top_offsets'][:3])
        lines.append(f"| {i} | {nm} | {em} | {a['messages']} | {a['words']} | {(a['first_date'] or '')[:10]} | "
                     f"{(a['last_date'] or '')[:10]} | {offs} |")
    (d / 'AUTHORS.md').write_text('\n'.join(lines) + '\n')
    (d / 'SOURCES.md').write_text(sources_md)
    return {'messages': len(recs), 'authors': len(authors), 'words': tw,
            'first': dts[0] if dts else None, 'last': dts[-1] if dts else None}
