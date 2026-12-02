"""Shared helpers for building secondary-candidate / impostor corpora (cand_other_* scripts).

Import from a cand_other_* script with:
    import sys; sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
    from cand_other_common import *

All downloaded material is treated as untrusted data: it is only parsed, never executed.
"""
import email.utils
import gzip
import hashlib
import html as htmlmod
import json
import re
import time
import urllib.parse
from datetime import timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
CAND = ROOT / 'corpus' / 'candidates'
UA = ('Mozilla/5.0 (X11; Linux x86_64) research-stylometry-bot/1.0 '
      '(academic authorship study; polite, rate-limited)')

_session = requests.Session()
_session.headers['User-Agent'] = UA
_last = {}


class Throttled(Exception):
    pass


def raw_dir(slug, sub=''):
    p = CAND / slug / 'raw' / sub
    p.mkdir(parents=True, exist_ok=True)
    return p


def safe_name(url):
    u = urllib.parse.urlparse(url)
    base = re.sub(r'[^A-Za-z0-9._-]+', '_', (u.netloc + u.path + ('_' + u.query if u.query else '')))[-150:]
    return base + '_' + hashlib.md5(url.encode()).hexdigest()[:8]


def fetch(url, dest, delay=2.0, binary=False, timeout=60, retries=3, ok404=True):
    """Download url to dest (Path) unless cached. Politely rate-limited per host.
    Returns content (bytes if binary else str) or None on 404. Raises Throttled on 429/503."""
    dest = Path(dest)
    if dest.exists() and dest.stat().st_size > 0:
        b = dest.read_bytes()
        return b if binary else b.decode('utf-8', 'replace')
    if dest.exists() and dest.stat().st_size == 0 and ok404:
        return None
    host = urllib.parse.urlparse(url).netloc
    for attempt in range(retries):
        wait = _last.get(host, 0) + delay - time.time()
        if wait > 0:
            time.sleep(wait)
        _last[host] = time.time()
        try:
            r = _session.get(url, timeout=timeout)
        except requests.RequestException as e:
            if attempt == retries - 1:
                print('ERR', url, e)
                return None
            time.sleep(10 * (attempt + 1))
            continue
        if r.status_code == 200:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(r.content)
            if binary:
                return r.content
            try:  # prefer UTF-8 when the bytes are valid UTF-8 (servers often omit/misstate charset)
                return r.content.decode('utf-8')
            except UnicodeDecodeError:
                return r.content.decode(r.encoding or 'latin-1', 'replace')
        if r.status_code in (404, 410):
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(b'')
            return None
        if r.status_code in (429, 503, 403):
            if attempt == retries - 1:
                raise Throttled(f'{r.status_code} {url}')
            time.sleep(30 * (attempt + 1))
            continue
        print('HTTP', r.status_code, url)
        return None
    return None


WORD_RE = re.compile(r"[A-Za-z0-9]+(?:['’][A-Za-z]+)*")


def nwords(t):
    return len(WORD_RE.findall(t or ''))


def parse_mail_date(s):
    """RFC2822 date string -> (iso_date, iso_datetime_utc) or (None, None)."""
    if not s:
        return None, None
    try:
        dt = email.utils.parsedate_to_datetime(s.strip())
    except Exception:
        return None, None
    if dt is None:
        return None, None
    if dt.tzinfo is None:
        # no zone given -> keep date, cannot place time in UTC
        return dt.date().isoformat(), None
    u = dt.astimezone(timezone.utc)
    return u.date().isoformat(), u.strftime('%Y-%m-%dT%H:%M:%SZ')


ATTRIB_RE = re.compile(
    r'^\s*(On .{0,200}(wrote|writes|said)\s*:?\s*$|.{0,120}\b(wrote|writes)\s*:\s*$|'
    r'In (message|article) .{0,200}$|Quoting .{0,100}:\s*$|-+\s*Original Message\s*-+|'
    r'At \d.{0,80}wrote:?\s*$|.{0,80}<[^>]+@[^>]+>\s*(wrote|writes)?:?\s*$|'
    r'.{0,120}\bsays\.\.\.\s*$|<[^>\s]+@[^>\s]+>,?\s*$)', re.I)
FOOTER_RE = re.compile(
    r'^\s*(_{10,}|-{5,}\s*$|The Cryptography Mailing List|Unsubscribe by sending|'
    r'bitcoin-dev mailing list|Bitcoin-development mailing list|'
    r'Gnupg-(users|devel) mailing list|_______________________________________________|'
    r'-- \s*$|--\s*$|-----BEGIN PGP SIGNATURE-----)', re.I)


def clean_email_body(body, extra_stop=()):
    """Remove quoted lines, attribution lines, PGP armor headers, sigs and list footers."""
    lines = body.replace('\r\n', '\n').split('\n')
    out = []
    in_pgp_sig = False
    for ln in lines:
        s = ln.strip()
        if s.startswith('-----BEGIN PGP SIGNED MESSAGE-----'):
            continue
        if s.startswith('Hash:') and len(out) < 3:
            continue
        if s.startswith('-----BEGIN PGP SIGNATURE-----'):
            in_pgp_sig = True
            continue
        if in_pgp_sig:
            if s.startswith('-----END PGP SIGNATURE-----'):
                in_pgp_sig = False
            continue
        if s in ('--', '-- ', '-----') and not any(o.strip() for o in out):
            # a bare separator before any own text (e.g. James A. Donald's leading "    --"
            # digsig marker) is not a signature delimiter; skip it instead of stopping
            continue
        if FOOTER_RE.match(ln) or any(s.startswith(x) for x in extra_stop):
            # stop at sig separator / list footer -- but only if not followed by much own text?
            break
        if s.startswith('>') or s.startswith('|>') or re.match(r'^[A-Za-z]{1,4}>', s):
            continue
        if ATTRIB_RE.match(ln):
            continue
        if s.startswith('- -----'):  # dash-escaped in PGP signed body
            ln = ln.replace('- -', '-', 1)
        out.append(ln.rstrip())
    t = '\n'.join(out)
    t = re.sub(r'\n{3,}', '\n\n', t)
    return t.strip()


def html_to_text(h, drop_selectors=('div.quote', 'div.quoteheader', 'blockquote', 'script', 'style')):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(h, 'lxml')
    for sel in drop_selectors:
        for q in soup.select(sel):
            q.decompose()
    for br in soup.find_all('br'):
        br.replace_with('\n')
    for p in soup.find_all(['p', 'div', 'li', 'h1', 'h2', 'h3', 'h4', 'pre', 'tr']):
        p.insert_after('\n')
    t = htmlmod.unescape(soup.get_text())
    # keep whitespace runs (double spaces after periods are a stylometric feature); nbsp -> space
    t = t.replace('\xa0', ' ')
    t = re.sub(r'[ \t]+\n', '\n', t)
    t = re.sub(r'\n{3,}', '\n\n', t)
    return t.strip()


def make_rec(slug, id_, title, date, dt_utc, genre, url, text):
    return {'id': id_, 'author': slug, 'title': title, 'date': date, 'datetime_utc': dt_utc,
            'genre': genre, 'source_url': url, 'text': text, 'words': nwords(text)}


def write_docs(slug, recs, fname='docs.jsonl', min_words=1):
    p = CAND / slug
    p.mkdir(parents=True, exist_ok=True)
    seen = set()
    n = 0
    with open(p / fname, 'w') as f:
        for r in sorted(recs, key=lambda r: (r['date'] or '9999', r['id'])):
            if r['words'] < min_words:
                continue
            h = hashlib.md5(re.sub(r'\s+', ' ', r['text']).encode()).hexdigest()
            if h in seen:
                continue
            seen.add(h)
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
            n += 1
    return n


def summarize(slug, fname='docs.jsonl'):
    from collections import defaultdict
    recs = [json.loads(l) for l in open(CAND / slug / fname)]
    g = defaultdict(lambda: [0, 0])
    for r in recs:
        g[r['genre']][0] += 1
        g[r['genre']][1] += r['words']
    dates = sorted(r['date'] for r in recs if r['date'])
    return {'docs': len(recs), 'words': sum(r['words'] for r in recs),
            'by_genre': {k: {'docs': v[0], 'words': v[1]} for k, v in g.items()},
            'date_min': dates[0] if dates else None, 'date_max': dates[-1] if dates else None,
            'with_time': sum(1 for r in recs if r['datetime_utc'])}
