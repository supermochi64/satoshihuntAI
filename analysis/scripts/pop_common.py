"""Shared helpers for the population harvest (pop_* scripts).

Builds one record per mailing-list message:
  list, msg_id, author_name, author_email, datetime_utc, date_offset, subject, text, words, source_url
plus a few provenance fields (date_raw, date_offset_suspect, source).

Text cleaning reuses cand_core_mbox.strip_quotes_and_sig (quotes, attribution lines, PGP armour,
list footers, trailing '-- ' signature) and additionally cuts forwarded third-party material.
Whitespace inside kept lines is preserved exactly.
All input is untrusted data: it is parsed only, never executed.
"""
import email
import email.header
import email.policy
import email.utils
import hashlib
import html as htmlmod
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_core_mbox import parse_date, strip_quotes_and_sig  # noqa: E402

POP = (Path(__file__).resolve().parents[2] / 'corpus/population')

WORD_RE = re.compile(r"[A-Za-z0-9]+(?:['’][A-Za-z]+)*")


def nwords(t):
    return len(WORD_RE.findall(t or ''))


def dech(v):
    """Decode RFC2047 header value to str."""
    if v is None:
        return ''
    v = str(v)
    try:
        return str(email.header.make_header(email.header.decode_header(v)))
    except Exception:
        return v


OFFSET_RE = re.compile(r'(?:\s|^)([+-]\d{4}|[A-Z]{1,5}(?:[+-]\d{1,4})?)\s*(\([^)]*\))?\s*$')


def date_info(date_hdr):
    """Return (datetime_utc ISO or None, raw offset string or None, offset_known bool)."""
    d = (date_hdr or '').strip()
    if not d:
        return None, None, False
    m = OFFSET_RE.search(d)
    off = m.group(1) if m else None
    if off and re.fullmatch(r'\d{4}', off):
        off = None
    u, known = parse_date(d)
    iso = u.strftime('%Y-%m-%dT%H:%M:%SZ') if u else None
    if not known and u is not None and off is None:
        iso = None  # tz-less date: cannot place in UTC
    return iso, off, bool(known)


FWD_CUT = re.compile(
    r'^\s*(-{2,} ?begin forwarded (text|message)|-{3,} ?Forwarded message|Begin forwarded message:'
    r'|-{3,} ?Original Message ?-{3,}|=+ ?BEGIN FORWARDED MESSAGE|-{2,}\s*Forwarded by '
    r'|>>> .{0,120}>>>\s*$)', re.I)   # last alternative: GroupWise top-posting header
FWD_END = re.compile(r'^\s*(-{2,} ?end forwarded (text|message)|=+ ?END FORWARDED MESSAGE)', re.I)


def cut_forwarded(body):
    """Remove forwarded blocks ('--- begin forwarded text' ... '--- end forwarded text').
    Text after an end marker (the forwarder's own comment / sig) is kept; an unterminated
    forwarded block removes everything after its start."""
    out, skip = [], False
    lines = body.split('\n')
    for i, ln in enumerate(lines):
        if not skip and re.match(r'^\s*From: .+', ln) and any(
                re.match(r'^\s*(Sent|Date): ', x) for x in lines[i + 1:i + 3]) and (
                i == 0 or not lines[i - 1].strip() or set(lines[i - 1].strip()) <= set('_-')):
            skip = True  # Outlook-style top-posted original message header block
            if out and set(out[-1].strip()) <= set('_-') and out[-1].strip():
                out.pop()
            continue
        if not skip and FWD_CUT.match(ln):
            skip = True
            continue
        if skip:
            if FWD_END.match(ln):
                skip = False
            continue
        out.append(ln)
    return '\n'.join(out)


LIST_FOOTERS = re.compile(
    r'^(The following is an automated advertisement|You are subscribed to the cryptography'
    r'|To unsubscribe from this list|For help on using this list|Unsubscribe by sending'
    r'|---------------------------------------------------------------------\s*$)', re.I)


def clean_text(body):
    body = body.replace('\r\n', '\n').replace('\r', '\n')
    for _ in range(3):  # undo (possibly nested) PGP clearsign dash-escaping
        body = re.sub(r'(?m)^- (?=-)', '', body)
    body = cut_forwarded(body)
    lines = body.split('\n')
    for i, ln in enumerate(lines):
        if LIST_FOOTERS.match(ln):
            tail = '\n'.join(lines[i:i + 6])
            if re.search(r'(unsubscribe|majordomo|mailing list|listinfo)', tail, re.I):
                lines = lines[:i]
                break
    t = strip_quotes_and_sig('\n'.join(lines))
    return t


def body_text(msg):
    """First text/plain part (decoded); falls back to stripped text/html."""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == 'text/plain' and not part.get_filename():
                return _dec(part)
        for part in msg.walk():
            if part.get_content_type() == 'text/html':
                return html_to_text(_dec(part))
        return ''
    if msg.get_content_type() == 'text/html':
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
    cs = part.get_content_charset() or 'utf-8'
    try:
        return pl.decode(cs)
    except (LookupError, UnicodeDecodeError):
        try:
            return pl.decode('utf-8')
        except UnicodeDecodeError:
            return pl.decode('latin-1', 'replace')


def html_to_text(h):
    t = re.sub(r'(?is)<(script|style).*?</\1>', '', h)
    t = re.sub(r'(?i)<br\s*/?>', '\n', t)
    t = re.sub(r'(?i)</(p|div|tr|li|h\d)>', '\n', t)
    t = re.sub(r'<[^>]+>', '', t)
    t = htmlmod.unescape(t).replace('\xa0', ' ')
    return t


def parse_from(v):
    """-> (name, email lowercased or None). Handles 'x at y' obfuscation."""
    v = dech(v).strip()
    v = re.sub(r'(\S) at (\S)', r'\1@\2', v) if '@' not in v else v
    name, addr = email.utils.parseaddr(v)
    addr = addr.strip().lower() or None
    if addr and '@' not in addr:
        if not name:
            name = addr
        addr = None
    name = name.strip().strip('"\'').strip()
    if not name and addr:
        name = addr.split('@')[0]
    return name or None, addr


def make_record(lst, msg_id, frm, date_hdr, subject, body, url, source, **extra):
    name, addr = parse_from(frm) if isinstance(frm, str) else frm
    iso, off, known = date_info(date_hdr)
    text = clean_text(body)
    r = {'list': lst, 'msg_id': (msg_id or '').strip().strip('<>') or None,
         'author_name': name, 'author_email': addr,
         'datetime_utc': iso, 'date_offset': off, 'subject': re.sub(r'\r?\n[ \t]*', ' ', dech(subject)).strip(),
         'text': text, 'words': nwords(text), 'source_url': url,
         'date_raw': (date_hdr or '').strip() or None, 'source': source}
    r.update(extra)
    return r


def dedup_key(r):
    if r['msg_id']:
        return 'id:' + r['msg_id'].lower()
    h = hashlib.md5(((r['author_email'] or r['author_name'] or '') + '|' + (r['date_raw'] or '') + '|' +
                     re.sub(r'\s+', ' ', r['text'])[:2000]).encode('utf-8', 'replace')).hexdigest()
    return 'h:' + h


def write_jsonl(path, recs):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w') as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')


def sort_key(r):
    return (r['datetime_utc'] or (r.get('date_raw') or '9999'), r['msg_id'] or '')


def strip_repeated_trailers(recs, min_msgs=3, min_share=0.1, max_lines=15):
    """Remove per-author repeated signature blocks that lack a '-- ' delimiter.

    For each sender (e-mail, else name) the trailing non-blank-line blocks (2..max_lines lines) of every
    message are counted; the longest trailing block that occurs identically (modulo trailing whitespace)
    in >= min_msgs messages and >= min_share of that sender's messages is removed.  Sets r['sig_lines_removed'].
    """
    by = defaultdict(list)
    for r in recs:
        by[(r.get('author_email') or r.get('author_name') or '').lower()].append(r)
    for k, rs in by.items():
        if len(rs) < min_msgs:
            continue
        cnt = Counter()
        tails = []
        for r in rs:
            ls = [l.rstrip() for l in r['text'].split('\n')]
            while ls and not ls[-1].strip():
                ls.pop()
            tails.append(ls)
            seen = set()
            for n in range(2, min(max_lines, len(ls) - 1) + 1):
                blk = tuple(ls[-n:])
                if sum(1 for x in blk if x.strip()) < 2:
                    continue
                if blk not in seen:
                    seen.add(blk)
                    cnt[blk] += 1
        thr = max(min_msgs, min_share * len(rs))
        good = {b for b, c in cnt.items() if c >= thr}
        if not good:
            continue
        for r, ls in zip(rs, tails):
            best = 0
            for n in range(2, min(max_lines, len(ls) - 1) + 1):
                if tuple(ls[-n:]) in good:
                    best = n
            if best:
                # keep original line whitespace for the remaining lines
                orig = r['text'].split('\n')
                while orig and not orig[-1].strip():
                    orig.pop()
                r['text'] = '\n'.join(orig[:len(orig) - best]).rstrip('\n')
                r['words'] = nwords(r['text'])
                r['sig_lines_removed'] = best
    return recs
