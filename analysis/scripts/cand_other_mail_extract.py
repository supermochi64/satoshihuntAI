"""Mail-archive iterators shared by cand_other_{len_sassaman,tim_may,james_a_donald,ian_grigg}.py

Each iterator yields dicts: {msg (email.message.Message), raw (str), url, src}
Sources:
  * cryptoanarchy.wiki generator repo (_emails/*.md, cypherpunks 1992-1999)
  * cryptoanarchy.wiki 2000-2016 raw maildir (cypherpunks 2000-2016)
  * mailman pipermail monthly .txt / .txt.gz archives
"""
import email
import email.policy
import gzip
import re
import sys
from pathlib import Path

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_other_common import clean_email_body, parse_mail_date  # noqa: E402

SCR = Path('/tmp/satoshi_scratch/dl')
CPGEN = SCR / 'cpgen' / '_emails'
CP2000 = SCR / 'cp2000' / 'cur'

RAW_BLOCK = re.compile(r'\{%\s*raw\s*%\}(.*?)\{%\s*endraw\s*%\}', re.S)


def iter_cpgen(d=CPGEN):
    for p in sorted(d.rglob('*.md')):
        t = p.read_text(errors='replace')
        m = RAW_BLOCK.search(t)
        if not m:
            continue
        raw = m.group(1).strip('\n')
        rel = p.relative_to(d).with_suffix('')
        url = f'https://mailing-list-archive.cryptoanarchy.wiki/archive/{rel.as_posix()}'
        msg = email.message_from_string(raw, policy=email.policy.compat32)
        mu = re.search(r'UTC Datetime: ([0-9-]+ [0-9:]+) UTC', t)
        yield {'msg': msg, 'raw': raw, 'url': url, 'src': 'cypherpunks', 'utc_hint': mu.group(1) if mu else None}


def iter_maildir(d=CP2000):
    for p in sorted(d.iterdir()):
        b = p.read_bytes()
        msg = email.message_from_bytes(b, policy=email.policy.compat32)
        yield {'msg': msg, 'raw': b.decode('utf-8', 'replace'), 'src': 'cypherpunks',
               'url': f'https://github.com/cryptoanarchywiki/2000-to-2016-raw-cypherpunks-archive/blob/master/cur/{p.name}'}


def iter_pipermail(files, base_url, src):
    for f in sorted(files):
        f = Path(f)
        b = gzip.open(f).read() if f.suffix == '.gz' else f.read_bytes()
        t = b.decode('utf-8', 'replace')
        parts = re.split(r'\n(?=From \S+(?: at \S+)?\s+\w{3} \w{3}\s+\d+ [\d:]+ \d{4}\n)', '\n' + t)
        for part in parts:
            part = part.strip('\n')
            if not part.startswith('From '):
                continue
            body = part.split('\n', 1)[1] if '\n' in part else ''
            msg = email.message_from_string(body, policy=email.policy.compat32)
            env = re.match(r'From \S+(?: at \S+)?\s+(\w{3} \w{3}\s+\d+ [\d:]+ \d{4})', part)
            yield {'msg': msg, 'raw': part, 'src': src, 'envelope_utc': env.group(1) if env else None,
                   'url': base_url + f.name + '#' + (msg.get('Message-ID', '') or '').strip('<> ')}


def body_text(msg):
    """Return the text/plain body (first text/plain part), decoded."""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == 'text/plain' and not part.get_filename():
                return _dec(part)
        for part in msg.walk():
            if part.get_content_type() == 'text/html':
                from cand_other_common import html_to_text
                return html_to_text(_dec(part))
        return ''
    if msg.get_content_type() == 'text/html':
        from cand_other_common import html_to_text
        return html_to_text(_dec(msg))
    return _dec(msg)


def _dec(part):
    try:
        pl = part.get_payload(decode=True)
    except Exception:
        pl = None
    if pl is None:
        p = part.get_payload()
        return p if isinstance(p, str) else ''
    cs = part.get_content_charset() or 'latin-1'
    try:
        return pl.decode(cs, 'replace')
    except LookupError:
        return pl.decode('latin-1', 'replace')


def unescape_from(t):
    out, prev_q = [], False
    for ln in t.split('\n'):
        if ln.startswith('>From ') and not prev_q:
            ln = ln[1:]
        prev_q = ln.startswith('>')
        out.append(ln)
    return '\n'.join(out)


def hdr(msg, k):
    v = msg.get(k)
    if v is None:
        return ''
    try:
        return str(email.header.make_header(email.header.decode_header(str(v))))
    except Exception:
        return str(v)


def is_forward_or_article(text):
    """Heuristic for posts that are mostly forwarded third-party material."""
    return bool(re.search(r'^(-{3,} ?(Forwarded|Begin forwarded) message|Forwarded message|-+ ?Original Message)', text, re.M | re.I))


def to_record(item, slug, sig_cut=None, pipermail=False, prefix=''):
    """Build a docs.jsonl record (or None) from an iterator item."""
    from cand_other_common import make_rec
    msg = item['msg']
    subj = hdr(msg, 'Subject').strip()
    d, dt = parse_mail_date(hdr(msg, 'Date'))
    if dt is None and item.get('envelope_utc'):
        # Some pipermail archives were regenerated and carry a bogus tz-less Date header
        # (e.g. 'Tue Oct  7 21:26:12 2003'); the mbox envelope line is the original receipt time in UTC.
        from datetime import datetime
        e = datetime.strptime(re.sub(r'\s+', ' ', item['envelope_utc']), '%a %b %d %H:%M:%S %Y')
        d, dt = e.date().isoformat(), e.strftime('%Y-%m-%dT%H:%M:%SZ')
    if dt is None and item.get('utc_hint'):
        dt = item['utc_hint'].replace(' ', 'T') + 'Z'
        d = item['utc_hint'][:10]
    body = body_text(msg)
    if pipermail:
        body = unescape_from(body)
    if sig_cut:
        body = sig_cut(body)
    text = clean_email_body(body)
    mid = (hdr(msg, 'Message-ID') or '').strip().strip('<>')
    rid = prefix + (mid or item['url'])
    return make_rec(slug, rid, subj, d, dt, 'email', item['url'], text), mid
