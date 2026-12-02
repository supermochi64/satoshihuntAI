"""Build corpus/population/cryptography/messages.jsonl -- Perry Metzger's cryptography list, all authors.

The list moved hosts: cryptography@c2.net (1996/97-2001) -> cryptography@wasabisystems.com (2001-2003)
-> cryptography@metzdowd.com (2003-).  Sources (under corpus/population/cryptography/raw/, untrusted):
  * privacy_nb_ca/      Wayback copies of www.privacy.nb.ca/cryptography/archives/cryptography/html/ (1996-12..1999-04)
  * mailarchive_cryptography@c2.net/, mailarchive_cryptography@wasabisystems.com/,
    mailarchive_cryptography@metzdowd.com/  -- www.mail-archive.com message pages (sender e-mail hidden)
  * metzdowd_pipermail/*.txt.gz  -- www.metzdowd.com/pipermail/cryptography/ monthly mboxes (2001-2011)
Dedup by Message-ID; precedence pipermail (full From address) > privacy.nb.ca (original Date) > mail-archive (Date rewritten for c2.net).
'list' is always 'cryptography'; 'archived_as' records the archive/list address the copy came from.
"""
import email
import email.policy
import gzip
import html as htmlmod
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from pop_common import strip_repeated_trailers, POP, body_text, dech, dedup_key, make_record, sort_key, write_jsonl, nwords  # noqa: E402

D = POP / 'cryptography'
RAW = D / 'raw'
MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September',
          'October', 'November', 'December']


def unescape_from(t):
    out, prev_q = [], False
    for ln in t.split('\n'):
        if ln.startswith('>From ') and not prev_q:
            ln = ln[1:]
        prev_q = ln.startswith('>')
        out.append(ln)
    return '\n'.join(out)


def list_for_date(iso):
    if not iso:
        return 'cryptography'
    if iso < '2001-03':
        return 'cryptography@c2.net'
    if iso < '2003-07':
        return 'cryptography@wasabisystems.com'
    return 'cryptography@metzdowd.com'


def iter_pipermail():
    d = RAW / 'metzdowd_pipermail'
    for f in sorted(d.glob('*.txt.gz')):
        t = gzip.open(f).read().decode('utf-8', 'replace')
        parts = re.split(r'\n(?=From \S+(?: at \S+)?\s+\w{3} \w{3}\s+\d+ [\d:]+ \d{4}\n)', '\n' + t)
        for part in parts:
            part = part.strip('\n')
            if not part.startswith('From '):
                continue
            body = part.split('\n', 1)[1] if '\n' in part else ''
            msg = email.message_from_string(body, policy=email.policy.compat32)
            mid = dech(msg.get('Message-ID')).strip()
            url = 'https://www.metzdowd.com/pipermail/cryptography/' + f.name + '#' + mid.strip('<>')
            r = make_record('cryptography@metzdowd.com', mid, dech(msg.get('From')), dech(msg.get('Date')),
                            msg.get('Subject'), unescape_from(body_text(msg)), url, 'metzdowd pipermail')
            r['list'] = 'cryptography'
            r['archived_as'] = 'cryptography@metzdowd.com'
            r['date_offset_suspect'] = False
            yield r


def _t(s):
    return htmlmod.unescape(re.sub(r'<[^>]+>', '', s)).replace('\xa0', ' ')


def parse_mailarchive_page(h):
    subj = re.search(r'<span itemprop="name">(.*?)</span></a></span>\s*</h1>', h, re.S)
    sender = re.search(r'<span class="sender pipe">.*?<span itemprop="name">(.*?)</span>', h, re.S)
    date = re.search(r'<span class="date"><a [^>]*>(.*?)</a></span>', h, re.S)
    mid = re.search(r'<input type="hidden" name="msgid" value="([^"]*)"', h)
    body = re.search(r'<!--X-Body-of-Message-->(.*?)<!--X-Body-of-Message-End-->', h, re.S)
    if not body:
        body = re.search(r'<div itemprop="articleBody" class="msgBody">(.*?)</div>', h, re.S)
    b = body.group(1) if body else ''
    b = re.sub(r'(?i)</?pre[^>]*>', '', b)
    b = re.sub(r'(?i)<br\s*/?>', '\n', b)
    b = re.sub(r'(?i)<(p|/p)>', '\n', b)
    b = _t(b)
    return (_t(subj.group(1)) if subj else '', _t(sender.group(1)).strip() if sender else None,
            _t(date.group(1)).strip() if date else '', htmlmod.unescape(mid.group(1)) if mid else None, b)


def iter_mailarchive():
    for d in sorted(RAW.glob('mailarchive_*')):
        lst = d.name.split('_', 1)[1]
        for p in sorted(d.glob('msg*.html')):
            h = p.read_bytes().decode('utf-8', 'replace')
            subj, name, date, mid, body = parse_mailarchive_page(h)
            if not name and not body:
                continue
            url = f'https://www.mail-archive.com/{lst}/{p.name}'
            r = make_record('cryptography', mid, (name, None), date, subj, body, url, 'mail-archive.com')
            r['archived_as'] = lst
            # mail-archive.com's c2.net copy shows Date in the archiver's zone (-0500 until 1999-04, then -0700)
            r['date_offset_suspect'] = (lst == 'cryptography@c2.net')
            yield r


LI_RE = re.compile(r'<LI><(?:em|b|strong)>([^<]+)</(?:em|b|strong)>:?\s*(.*?)(?:</LI>|\n)', re.S | re.I)


def iter_privacy_nb_ca():
    """Wayback copies of the privacy.nb.ca archive (MHonArc or hypermail pages)."""
    d = RAW / 'privacy_nb_ca'
    if not d.exists():
        return
    for p in sorted(d.iterdir()):
        if not p.name.startswith('cryptography__') or p.name.endswith(('.404', '.part', 'date.html')):
            continue
        h = p.read_bytes().decode('latin-1')
        r = parse_archive_page(h)
        if r is None:
            continue
        frm, date, subj, mid, body = r
        url = 'http://web.archive.org/web/1999/http://www.privacy.nb.ca/cryptography/archives/' + \
            p.name.replace('__', '/')
        rec = make_record('cryptography@c2.net', mid, frm, date, subj, body, url, 'privacy.nb.ca (wayback)')
        rec['list'] = 'cryptography'
        rec['archived_as'] = 'cryptography@c2.net (privacy.nb.ca)'
        rec['date_offset_suspect'] = False
        yield rec


def parse_archive_page(h):
    """Generic MHonArc / hypermail message page parser -> (from, date, subject, msgid, body) or None."""
    if '<!--X-Head-of-Message-->' in h:  # MHonArc
        head = h.split('<!--X-Head-of-Message-->', 1)[1].split('<!--X-Head-of-Message-End-->', 1)[0]
        hd = {}
        for k, v in LI_RE.findall(head):
            hd.setdefault(k.strip().lower(), _t(v).strip())
        mid = re.search(r'<!--X-Message-Id:\s*(.*?)\s*-->', h)
        mb = re.search(r'<!--X-Body-of-Message-->(.*?)<!--X-Body-of-Message-End-->', h, re.S)
        body = mb.group(1) if mb else ''
        body = re.sub(r'(?i)</?PRE>', '', body)
        body = re.sub(r'(?i)<br\s*/?>', '\n', body)
        body = re.sub(r'(?i)<(p|/p)>', '\n', body)
        return (hd.get('from', ''), hd.get('date', ''), hd.get('subject', ''),
                htmlmod.unescape(mid.group(1)) if mid else None, _t(body))
    if '<!-- body="start" -->' in h or '<!-- received=' in h:  # hypermail
        def c(k):
            m = re.search(r'<!-- %s="(.*?)" -->' % k, h, re.S)
            return htmlmod.unescape(m.group(1)) if m else ''
        mb = re.search(r'<!-- body="start" -->(.*?)<!-- body="end" -->', h, re.S)
        body = mb.group(1) if mb else ''
        body = re.sub(r'(?i)\n?<br\s*/?>\n?', '\n', body)   # hypermail: 'line\n<BR>\n'
        body = re.sub(r'(?i)<p>', '\n', body)
        body = re.sub(r'(?i)</p>', '', body)
        frm = c('name')
        em = c('email')
        frm = f'{frm} <{em}>' if em else frm
        return frm, c('sent'), c('subject'), c('id') or None, _t(body)
    return None


def main():
    recs, sec = {}, set()
    stats = Counter()
    for it in (iter_pipermail, iter_privacy_nb_ca, iter_mailarchive):
        for r in it():
            stats[it.__name__ + '_seen'] += 1
            k = dedup_key(r)
            k2 = ((r['author_name'] or '').lower(), r['datetime_utc'], re.sub(r'\s+', ' ', r['text'])[:300])
            if k in recs or (r['datetime_utc'] and k2 in sec):
                stats[it.__name__ + '_dup'] += 1
                continue
            recs[k] = r
            sec.add(k2)
            stats[it.__name__ + '_kept'] += 1
    out = strip_repeated_trailers(sorted(recs.values(), key=sort_key))
    write_jsonl(D / 'messages.jsonl', out)
    print(dict(stats), 'total', len(out))


if __name__ == '__main__':
    main()
