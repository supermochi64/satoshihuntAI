"""Build corpus/population/cypherpunks/messages.jsonl (all authors).

Sources (all under corpus/population/cypherpunks/raw/, untrusted, parsed only):
  A. cryptoanarchy_wiki_emails_1992-1999.tar.gz  -- github.com/cryptoanarchywiki generator repo
     (_emails/YYYY/MM/<hash>.md, raw message inside {% raw %}); derived from cypherpunks.venona.com.
     NOTE: venona Date headers are largely rewritten to the archiving host's clock (PST/PDT in
     1992-95; '+0800' = inet-one receipt X-Date from late 1995); flagged date_offset_suspect.
  B. inetone/ -- Wayback copies of the Inet-One "Cypherpunks Hyper Archive" MHonArc pages
     (www.inet-one.com/cypherpunks/dir.*/msgNNNNN.html), 1999-2000; these show the ORIGINAL Date.
  D. mailarchive_cypherpunks@minder.net/ -- www.mail-archive.com pages, used to fill gaps (sender e-mail hidden).
  C. cryptoanarchywiki_2000-to-2016-raw-maildir.tar.gz -- full raw messages 1999-2016 (juan's archive).
Dedup by Message-ID; precedence C > B > D > A (raw headers first).  When a message is present in A and B,
the record from B (original Date header) is used.
"""
import email
import email.policy
import html as htmlmod
import re
import sys
import tarfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from pop_common import strip_repeated_trailers, POP, body_text, dech, dedup_key, make_record, sort_key, write_jsonl  # noqa: E402

D = POP / 'cypherpunks'
RAW = D / 'raw'
LIST = 'cypherpunks'
RAW_BLOCK = re.compile(r'\{%\s*raw\s*%\}(.*?)\{%\s*endraw\s*%\}', re.S)
SUSPECT_VENONA = {'PST', 'PDT', '+0800', '-0800', '-0700'}


def iter_cpgen():
    with tarfile.open(RAW / 'cryptoanarchy_wiki_emails_1992-1999.tar.gz') as tf:
        for m in tf:
            if not (m.isfile() and m.name.endswith('.md') and '/_emails/' in '/' + m.name):
                continue
            t = tf.extractfile(m).read().decode('utf-8', 'replace')
            mm = RAW_BLOCK.search(t)
            if not mm:
                continue
            raw = mm.group(1).strip('\n')
            msg = email.message_from_string(raw, policy=email.policy.compat32)
            rel = m.name.split('_emails/', 1)[1][:-3]
            url = f'https://mailing-list-archive.cryptoanarchy.wiki/archive/{rel}'
            r = make_record(LIST, dech(msg.get('Message-ID')), dech(msg.get('From')), dech(msg.get('Date')),
                            msg.get('Subject'), body_text(msg), url, 'cryptoanarchy.wiki (venona)')
            r['date_offset_suspect'] = (r['date_offset'] in SUSPECT_VENONA)
            yield r


LI_RE = re.compile(r'<LI><em>([^<]+)</em>:\s*(.*?)</LI>', re.S | re.I)


def strip_tags(s):
    return htmlmod.unescape(re.sub(r'<[^>]+>', '', s))


def iter_inetone():
    d = RAW / 'inetone'
    if not d.exists():
        return
    for p in sorted(d.iterdir()):
        if p.name.endswith(('.404', '.part')):
            continue
        h = p.read_bytes().decode('latin-1')
        if '<!--X-Head-of-Message-->' not in h:
            continue
        head = h.split('<!--X-Head-of-Message-->', 1)[1].split('<!--X-Head-of-Message-End-->', 1)[0]
        hd = {}
        for k, v in LI_RE.findall(head):
            hd.setdefault(k.strip().lower(), strip_tags(v).strip())
        mid = re.search(r'<!--X-Message-Id:\s*(.*?)\s*-->', h)
        mid = htmlmod.unescape(mid.group(1)) if mid else None
        # MHonArc escapes '.' in some ids as '.' -- keep as is
        mb = re.search(r'<!--X-Body-of-Message-->(.*?)<!--X-Body-of-Message-End-->', h, re.S)
        body = mb.group(1) if mb else ''
        body = re.sub(r'(?i)</?PRE>', '', body)
        body = re.sub(r'(?i)<br\s*/?>', '\n', body)
        body = re.sub(r'(?i)<(p|/p)>', '\n', body)
        body = strip_tags(body)
        dirn, msgn = p.name.split('__')
        url = f'http://web.archive.org/web/2001/http://www.inet-one.com/cypherpunks/{dirn}/{msgn}'
        r = make_record(LIST, mid, hd.get('from', ''), hd.get('date', ''), hd.get('subject', ''),
                        body, url, 'inet-one hyperarchive (wayback)')
        r['date_offset_suspect'] = False
        yield r


def iter_minder():
    """www.mail-archive.com/cypherpunks@minder.net pages (gap filling 2000-03..08, 2001-05, 2002-02..04)."""
    from pop_cryptography_build import parse_mailarchive_page
    d = RAW / 'mailarchive_cypherpunks@minder.net'
    if not d.exists():
        return
    for p in sorted(d.glob('msg*.html')):
        subj, name, date, mid, body = parse_mailarchive_page(p.read_bytes().decode('utf-8', 'replace'))
        if not name and not body:
            continue
        r = make_record(LIST, mid, (name, None), date, subj, body,
                        'https://www.mail-archive.com/cypherpunks@minder.net/' + p.name, 'mail-archive.com (minder.net)')
        r['date_offset_suspect'] = False
        yield r


def iter_maildir():
    with tarfile.open(RAW / 'cryptoanarchywiki_2000-to-2016-raw-maildir.tar.gz') as tf:
        for m in tf:
            if not (m.isfile() and '/cur/' in m.name):
                continue
            b = tf.extractfile(m).read()
            msg = email.message_from_bytes(b, policy=email.policy.compat32)
            fn = m.name.rsplit('/', 1)[1]
            url = ('https://github.com/cryptoanarchywiki/2000-to-2016-raw-cypherpunks-archive/blob/master/cur/'
                   + fn)
            r = make_record(LIST, dech(msg.get('Message-ID')), dech(msg.get('From')), dech(msg.get('Date')),
                            msg.get('Subject'), body_text(msg), url, 'cypherpunks 2000-2016 raw maildir')
            r['date_offset_suspect'] = False
            yield r


def main():
    recs, sec = {}, set()
    stats = Counter()
    for it in (iter_maildir, iter_inetone, iter_minder, iter_cpgen):  # precedence order
        for r in it():
            stats[it.__name__ + '_seen'] += 1
            k = dedup_key(r)
            k2 = ((r['author_email'] or r['author_name'] or '').lower(), r['datetime_utc'],
                  re.sub(r'\s+', ' ', r['text'])[:300])
            if k in recs or (r['datetime_utc'] and not r.get('date_offset_suspect') and k2 in sec):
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
