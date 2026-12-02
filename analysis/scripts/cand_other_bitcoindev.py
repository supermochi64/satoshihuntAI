"""Extract Peter Todd / Gavin Andresen / Mike Hearn messages from the bitcoin-dev mailing list archive.

Source: public-inbox mirror of bitcoin-development (SourceForge 2011-2015) / bitcoin-dev
(lists.linuxfoundation.org 2015-2024) / bitcoindev@googlegroups.com (2024-), cloned with
    git clone --mirror git://gnusha.org/pi-bitcoindev corpus/candidates/_shared_raw/bitcoindev.git
Each blob in the repo is one raw RFC822 message (untrusted data; only parsed).

Authorship is decided only from the decoded From: header (name + address, see AUTHORS).
Output: corpus/candidates/<slug>/bitcoindev_docs.jsonl (merged later by cand_other_btc_finalize.py)
and raw/bitcoindev/<message-sha>.eml copies of every matched message.
"""
import email
import email.header
import email.policy
import email.utils
import json
import re
import subprocess
import sys

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_other_common import CAND, clean_email_body, make_rec, parse_mail_date, raw_dir

REPO = CAND / '_shared_raw' / 'bitcoindev.git'

AUTHORS = {
    'peter_todd': lambda name, addr: addr == 'pete@petertodd.org' or
    (re.fullmatch(r"'?Peter Todd'?( via .*)?", name) is not None),
    'gavin_andresen': lambda name, addr: addr in ('gavinandresen@gmail.com', 'gavin@bitcoinfoundation.org') or
    (re.fullmatch(r"'?Gavin Andresen'?( via .*)?", name) is not None),
    'mike_hearn': lambda name, addr: addr in ('mike@plan99.net', 'hearn@vinumeris.com', 'hearn@google.com') or
    (re.fullmatch(r"'?Mike Hearn'?( via .*)?", name) is not None),
}
# 'NotMike Hearn <not.mike.hearn@gmail.com>' is a parody account and is excluded by the exact rules above.

def dec(h):
    if h is None:
        return ''
    try:
        return str(email.header.make_header(email.header.decode_header(str(h))))
    except Exception:
        return str(h)


def body_text(m):
    """Return the first text/plain part (decoded), falling back to text/html converted to text."""
    plain, htmlp = None, None
    for part in m.walk():
        if part.is_multipart():
            continue
        ct = part.get_content_type()
        if part.get('Content-Disposition', '').lower().startswith('attachment'):
            continue
        payload = part.get_payload(decode=True)
        if payload is None:
            continue
        cs = part.get_content_charset() or 'utf-8'
        try:
            txt = payload.decode(cs, 'replace')
        except LookupError:
            txt = payload.decode('utf-8', 'replace')
        if ct == 'text/plain' and plain is None:
            plain = txt
        elif ct == 'text/html' and htmlp is None:
            htmlp = txt
    if plain is not None:
        return plain, 'plain'
    if htmlp is not None:
        from cand_other_common import html_to_text
        return html_to_text(htmlp, drop_selectors=('blockquote', 'div.gmail_quote', 'script', 'style')), 'html'
    return '', 'none'


def main():
    ls = subprocess.run(['git', '-C', str(REPO), 'ls-tree', '-r', 'HEAD'], capture_output=True, text=True,
                        check=True).stdout.split('\n')
    entries = [l.split() for l in ls if l]
    p = subprocess.Popen(['git', '-C', str(REPO), 'cat-file', '--batch'], stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE)
    out = {s: [] for s in AUTHORS}
    seen_mid = set()
    for e in entries:
        sha, path = e[2], e[3]
        p.stdin.write((sha + '\n').encode())
        p.stdin.flush()
        hdr = p.stdout.readline().split()
        n = int(hdr[2])
        b = p.stdout.read(n)
        p.stdout.read(1)
        m = email.message_from_bytes(b)
        frm = dec(m.get('From'))
        name, addr = email.utils.parseaddr(frm)
        name, addr = name.strip().strip('"').strip(), addr.lower()
        slug = next((s for s, f in AUTHORS.items() if f(name, addr)), None)
        if not slug:
            continue
        mid = (m.get('Message-ID') or sha).strip()
        if mid in seen_mid:
            continue
        seen_mid.add(mid)
        subj = re.sub(r'\s+', ' ', dec(m.get('Subject'))).strip()
        date, dt = parse_mail_date(m.get('Date'))
        body, kind = body_text(m)
        body = body.replace('\r\n', '\n')
        text = clean_email_body(body)
        if slug == 'peter_todd':
            text = re.sub(r"\n\s*'peter'\[:-1\]@petertodd\.org.*$", '', text, flags=re.S).strip()
        rd = raw_dir(slug, 'bitcoindev')
        (rd / (sha + '.eml')).write_bytes(b)
        lid = (m.get('List-Id') or '')
        url = 'https://gnusha.org/pi/bitcoindev/' + re.sub(r'^<|>$', '', mid) + '/'
        rec = make_rec(slug, 'bitcoindev:' + re.sub(r'^<|>$', '', mid), subj, date, dt, 'email', url, text)
        rec['list'] = 'bitcoin-dev' if 'bitcoin-dev' in lid or 'googlegroups' in lid else \
            ('bitcoin-development' if lid else 'bitcoin-dev')
        rec['body_format'] = kind
        rec['raw_file'] = 'raw/bitcoindev/' + sha + '.eml'
        out[slug].append(rec)
    p.stdin.close()
    p.wait()
    for slug, recs in out.items():
        with open(CAND / slug / 'bitcoindev_docs.jsonl', 'w') as f:
            for r in sorted(recs, key=lambda r: r['datetime_utc'] or r['date'] or ''):
                f.write(json.dumps(r, ensure_ascii=False) + '\n')
        print(slug, len(recs), sum(r['words'] for r in recs))


if __name__ == '__main__':
    main()
