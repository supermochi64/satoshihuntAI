"""Per-author summary of a population list: authors.json + AUTHORS.md, and add 'author_id' to messages.jsonl.

usage: pop_authors.py <list_slug>

Alias merging (union-find), conservative:
  * records with the same e-mail address -> same author
  * e-mail clusters / e-mail-less records sharing an identical normalised full display name
    (>= 2 tokens of >= 2 letters, not a generic/remailer name) -> same author
  * remailer / anonymous senders are never merged by name; they stay keyed by address.
Different people are never merged deliberately; shared names (e.g. two 'John Smith's) are a known risk
and are reported (several distinct e-mail domains) in the 'name_merge_domains' field.
"""
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

POP = (Path(__file__).resolve().parents[2] / 'corpus/population')

GENERIC = re.compile(
    r'(anonymous|anonymus|anon\b|nobody|remailer|mixmaster|mix\b|squirrel|cypherpunk|postmaster|mailer|daemon|'
    r'majordomo|owner|admin|root\b|unknown|undisclosed|list\b|moderator|news\b|digest|bounce|noreply|no-reply|'
    r'cdr\b|mailing|nym\b|server|webmaster|subscribe|editor|info\b|sales|support|lucky green test|^user$)', re.I)
REMAILER_ADDR = re.compile(
    r'(nobody@|anonymous@|anon@|remailer|mixmaster|mix@|replay\.com|anon\.penet|squirrel|'
    r'@nym\.|alpha\.c2\.org|@redneck|dizum|@tatz|@paranoici|frogadmin|@sind|cypherpunks@|'
    r'@anon\.|owner-cypherpunks)', re.I)


def norm_name(n):
    if not n:
        return None
    n = unicodedata.normalize('NFKD', n)
    n = ''.join(c for c in n if not unicodedata.combining(c))
    n = re.sub(r'\(.*?\)|\[.*?\]|".*?"', ' ', n)  # drop nicknames/comments
    n = n.lower()
    if '@' in n:
        return None
    if ',' in n:  # "Last, First"
        a, _, b = n.partition(',')
        n = b + ' ' + a
    toks = re.findall(r'[a-z]+', n)
    toks = [t for t in toks if len(t) >= 2 and t not in ('jr', 'sr', 'dr', 'mr', 'ms', 'ii', 'iii', 'phd', 'esq')]
    if len(toks) < 2:
        return None
    s = ' '.join(toks)
    if GENERIC.search(s):
        return None
    return s


class UF:
    def __init__(self):
        self.p = {}

    def f(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def u(self, a, b):
        a, b = self.f(a), self.f(b)
        if a != b:
            self.p[max(a, b)] = min(a, b)


def main():
    slug = sys.argv[1]
    d = POP / slug
    recs = [json.loads(l) for l in open(d / 'messages.jsonl')]
    uf = UF()
    keys = []
    for r in recs:
        em = r.get('author_email')
        nm = norm_name(r.get('author_name'))
        if em:
            k = 'e:' + em
            uf.f(k)
            if nm and not REMAILER_ADDR.search(em):
                uf.u(k, 'n:' + nm)
        elif nm:
            k = 'n:' + nm
            uf.f(k)
        else:
            k = 'raw:' + (r.get('author_name') or '(unknown)').strip().lower()
            uf.f(k)
        keys.append(k)
    groups = defaultdict(list)
    for r, k in zip(recs, keys):
        groups[uf.f(k)].append(r)
    authors = []
    for root, rs in groups.items():
        names = Counter((r.get('author_name') or '').strip() for r in rs)
        emails = Counter(r['author_email'] for r in rs if r.get('author_email'))
        dts = sorted(r['datetime_utc'] for r in rs if r.get('datetime_utc'))
        offs = Counter(r['date_offset'] for r in rs if r.get('date_offset'))
        offs_ok = Counter(r['date_offset'] for r in rs if r.get('date_offset') and not r.get('date_offset_suspect'))
        doms = sorted({e.split('@')[-1] for e in emails})
        a = {
            'names': dict(names.most_common()),
            'emails': dict(emails.most_common()),
            'messages': len(rs),
            'words': sum(r['words'] for r in rs),
            'first': dts[0] if dts else None,
            'last': dts[-1] if dts else None,
            'top_offsets': offs.most_common(5),
            'top_offsets_reliable': offs_ok.most_common(5),
            'n_offset_suspect': sum(1 for r in rs if r.get('date_offset_suspect')),
            'remailer_or_anonymous': bool(emails) and all(REMAILER_ADDR.search(e) for e in emails),
            'name_merge_domains': doms if len(doms) > 1 else [],
            '_root': root,
        }
        authors.append(a)
    authors.sort(key=lambda a: (-a['messages'], -a['words']))
    root2id = {}
    for i, a in enumerate(authors, 1):
        top = next(iter(a['names']), '') or next(iter(a['emails']), '') or 'unknown'
        slugn = re.sub(r'[^a-z0-9]+', '_', unicodedata.normalize('NFKD', top).encode('ascii', 'ignore').decode().lower()).strip('_')[:40]
        a['author_id'] = f'{slug[:4]}{i:05d}_{slugn or "unknown"}'
        root2id[a.pop('_root')] = a['author_id']
    # write back author_id
    with open(d / 'messages.jsonl.tmp', 'w') as f:
        for r, k in zip(recs, keys):
            r['author_id'] = root2id[uf.f(k)]
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    (d / 'messages.jsonl.tmp').replace(d / 'messages.jsonl')
    authors = [{'author_id': a.pop('author_id'), **a} for a in authors]
    json.dump(authors, open(d / 'authors.json', 'w'), ensure_ascii=False, indent=1)
    # markdown
    L = [f'# {slug} -- authors\n',
         f'Generated by analysis/scripts/pop_authors.py from messages.jsonl ({len(recs)} messages, '
         f'{len(authors)} normalised authors, {sum(r["words"] for r in recs)} own words).\n',
         'Merging: same e-mail address, or identical normalised full display name (>=2 tokens, non-generic). '
         'Remailer/anonymous addresses are never merged by name. `domains>1` marks name-based merges spanning '
         'several mail domains (check these if a name is common). Offsets: most common raw Date-header zones; '
         '"reliable" excludes offsets flagged date_offset_suspect (archive-rewritten). Words = own words after '
         'quote/signature/forward stripping.\n',
         '| # | author_id | main name | e-mail(s) | msgs | words | first | last | top offsets | top reliable offsets | flags |',
         '|---|---|---|---|---|---|---|---|---|---|---|']
    for i, a in enumerate(authors, 1):
        nm = next(iter(a['names']), '').replace('|', '/')
        ems = ', '.join(list(a['emails'])[:3]) + (f' (+{len(a["emails"]) - 3})' if len(a['emails']) > 3 else '')
        fl = []
        if a['remailer_or_anonymous']:
            fl.append('remailer/anon')
        if a['name_merge_domains']:
            fl.append(f'domains>1({len(a["name_merge_domains"])})')
        o = ' '.join(f'{k}:{v}' for k, v in a['top_offsets'][:3])
        o2 = ' '.join(f'{k}:{v}' for k, v in a['top_offsets_reliable'][:3])
        L.append(f'| {i} | {a["author_id"]} | {nm} | {ems.replace("|", "/")} | {a["messages"]} | {a["words"]} | '
                 f'{(a["first"] or "")[:10]} | {(a["last"] or "")[:10]} | {o} | {o2} | {" ".join(fl)} |')
    (d / 'AUTHORS.md').write_text('\n'.join(L) + '\n')
    print(slug, 'messages', len(recs), 'authors', len(authors), 'words', sum(r['words'] for r in recs))


if __name__ == '__main__':
    main()
