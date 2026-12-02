"""Build mailing-list part of the corpus for one cypherpunk-era author.

usage: cand_other_cpera_build.py <slug>
  slug in: tim_may, james_a_donald, ian_grigg, len_sassaman

Sources scanned (see SOURCES.md of each author):
  cypherpunks 1992-1999 (cryptoanarchy.wiki generator repo), cypherpunks 2000-2016 (raw maildir repo),
  cryptography@metzdowd.com pipermail 2001-2012, gnupg-users / gnupg-devel pipermail 1998-2011.
Author identity is decided only from the message's own From: header.
Writes: corpus/candidates/<slug>/mail_docs.jsonl (merged later into docs.jsonl) and raw/<list>/*.eml
"""
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_other_common import CAND, raw_dir  # noqa: E402
from cand_other_mail_extract import (SCR, hdr, iter_cpgen, iter_maildir,  # noqa: E402
                                     iter_pipermail, to_record)

slug = sys.argv[1]

FWD = re.compile(r'^\s*(-{2,}\s*(Begin )?Forwarded message|-{2,}\s*Forwarded|Forwarded message|'
                 r'-{3,}\s*Original Message|-{3,}\s*BEGIN PGP PUBLIC KEY)', re.I)


def cut_at(patterns):
    rx = [re.compile(p, re.I) for p in patterns]

    def f(body):
        out = []
        for ln in body.split('\n'):
            if FWD.match(ln) or any(r.match(ln) for r in rx):
                break
            out.append(ln)
        return '\n'.join(out)
    return f


CFG = {
    'tim_may': dict(
        frm=r'tcmay@|Timothy C\.? May|\bTim May\b',
        excl=r'$^',
        sig=[r'^\s*-{1,2}\s*Tim May\s*$', r'^\s*-{1,2}\s*Tim\s*$', r'^\s*-{5,}:', r'^Timothy C\. May\s{2,}', r'^\s*--\s*Klaus', r'^\s*--\s*TCM\s*$',
             r'^Timothy C\. May\s*\|', r'^\s*--Tim May,', r'^\s*--\s*Timothy C\. May'],
    ),
    'james_a_donald': dict(
        frm=r'jamesd@(echeque|netcom|informix|com\.informix|jim\.com)|James A\.?,? ?\.? ?Donald|James Donald|cipher@jim\.com',
        excl=r'jamesdbell|Jim Bell',
        sig=[r'^\s*-{1,2}\s*digsig', r'^\s*James A\. Donald\s*$', r'^\s*-{2,}\s*James A\. Donald'],
    ),
    'ian_grigg': dict(
        frm=r'Ian Grigg|iang@systemics|iang@iang\.org|\bIan G\b|\bIanG\b|iang@kostunrix|iang@cryptohill',
        excl=r'Goldberg|berkeley',
        sig=[r'^\s*-{1,2}\s*iang\s*$', r'^\s*iang\s*$', r'^\s*-{1,2}\s*Ian G\.?\s*$'],
    ),
    'len_sassaman': dict(
        frm=r'Sassaman|rabbi@(abditum|quickie|cypherpunks)|rss@',
        excl=r'$^',
        sig=[r'^\s*-{1,2}\s*Len\.?\s*$', r'^\s*Len Sassaman\s*$', r'^\s*Security Architect\s*\|',
             r'^\s*-{1,2}\s*Len Sassaman', r'^\s*--Len\b', r'^\s*Len\.?\s*$', r'^\s*L\. Sassaman\s*$'],
    ),
}[slug]

ANNOUNCE = re.compile(r'call for (papers|participation|presentations|submissions)|\bCFP\b|'
                      r'codecon.*(program|announce|registration|deadline|submission)', re.I)
frm_rx = re.compile(CFG['frm'], re.I)
excl_rx = re.compile(CFG['excl'], re.I)
sig_cut = cut_at(CFG['sig'])


def match(msg):
    f = hdr(msg, 'From').replace(' at ', '@')
    return bool(frm_rx.search(f)) and not excl_rx.search(f)


sources = [
    ('cypherpunks', lambda: iter_cpgen(), False),
    ('cypherpunks', lambda: iter_maildir(), False),
    ('cryptography_metzdowd', lambda: iter_pipermail(sorted((SCR / 'metzdowd').glob('*.txt*')),
                                                      'https://www.metzdowd.com/pipermail/cryptography/',
                                                      'cryptography'), True),
    ('gnupg-users', lambda: iter_pipermail(sorted((SCR / 'gnupg-users').glob('*.txt*')),
                                            'https://lists.gnupg.org/pipermail/gnupg-users/', 'gnupg-users'), True),
    ('gnupg-devel', lambda: iter_pipermail(sorted((SCR / 'gnupg-devel').glob('*.txt*')),
                                            'https://lists.gnupg.org/pipermail/gnupg-devel/', 'gnupg-devel'), True),
]
if len(sys.argv) > 2:
    sources = [s for s in sources if s[0] in sys.argv[2:]]

recs, seen_mid = [], set()
counts = {}
for name, it, pm in sources:
    rd = raw_dir(slug, name)
    for item in it():
        if not match(item['msg']):
            continue
        if ANNOUNCE.search(hdr(item['msg'], 'Subject')):
            continue      # conference calls-for-papers / programme announcements (template text)
        rec, mid = to_record(item, slug, sig_cut=sig_cut, pipermail=pm, prefix=name + ':')
        key = mid or hashlib.md5(item['raw'].encode()).hexdigest()
        if key in seen_mid:
            continue
        seen_mid.add(key)
        fn = re.sub(r'[^A-Za-z0-9._@-]+', '_', key)[:120] + '.eml'
        (rd / fn).write_text(item['raw'])
        if rec['words'] < 5:
            continue
        rec['list'] = name
        recs.append(rec)
        counts[name] = counts.get(name, 0) + 1

# Remove recurring boilerplate (signature quotes, slogans): any line of >= 25 chars that
# recurs verbatim in >= 6 different messages of this author is treated as signature material.
from collections import Counter  # noqa: E402
from cand_other_common import nwords  # noqa: E402
lc = Counter()
for r in recs:
    lc.update(set(l.strip() for l in r['text'].split('\n') if len(l.strip()) >= 25))
boiler = {l for l, c in lc.items() if c >= 6}
for r in recs:
    t = '\n'.join(l for l in r['text'].split('\n') if l.strip() not in boiler)
    r['text'] = re.sub(r'\n{3,}', '\n\n', t).strip()
    r['words'] = nwords(r['text'])
recs = [r for r in recs if r['words'] >= 5]
print('boilerplate lines removed:', len(boiler))
(CAND / slug / 'boilerplate_lines_removed.txt').write_text('\n'.join(sorted(boiler)))

with open(CAND / slug / 'mail_docs.jsonl', 'w') as f:
    for r in recs:
        f.write(json.dumps(r, ensure_ascii=False) + '\n')
print(slug, counts, 'words', sum(r['words'] for r in recs))
