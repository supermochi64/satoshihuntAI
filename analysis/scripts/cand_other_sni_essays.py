"""Essays by Tim May and Ian Grigg from the local Satoshi Nakamoto Institute repo clone (server/content/library),
sole-authored only (front-matter authors list has exactly one entry). Also the Cyphernomicon (Tim May, 1994)
from the Wayback capture cited by SNI (genre 'doc': FAQ/outline format with many embedded quotations).
"""
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_other_common import CAND, fetch, make_rec, raw_dir  # noqa: E402

SNI = Path('/tmp/satoshi_scratch/sni/server/content/library')
AUTH = {'timothy-c-may': 'tim_may', 'ian-grigg': 'ian_grigg'}
out = {v: [] for v in AUTH.values()}


def md_to_text(md):
    t = re.sub(r'```.*?```', '', md, flags=re.S)
    t = re.sub(r'^\s*>.*$', '', t, flags=re.M)                     # quoted blocks
    t = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', t)                     # images
    t = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', t)                 # links -> text
    t = re.sub(r'<[^>]+>', '', t)
    t = re.sub(r'^#{1,6}\s*', '', t, flags=re.M)
    t = re.sub(r'(\*\*|__|\*|_)(\S[^*_]*?)\1', r'\2', t)
    t = re.sub(r'\[\^[^\]]+\]', '', t)
    return re.sub(r'\n{3,}', '\n\n', t).strip()


for f in sorted(SNI.glob('*.en.md')):
    s = f.read_text()
    m = re.match(r'---\n(.*?)\n---\n(.*)', s, re.S)
    if not m:
        continue
    fm, body = m.groups()
    am = re.search(r'authors:\s*\n((?:\s*-\s*\S+\n)+)', fm + '\n')
    authors = re.findall(r'-\s*(\S+)', am.group(1)) if am else []
    if len(authors) != 1 or authors[0] not in AUTH:
        continue
    slug = AUTH[authors[0]]
    title = re.search(r'^title:\s*(.*)$', fm, re.M).group(1).strip().strip('"')
    dm = re.search(r'^date:\s*"?([0-9-]+)', fm, re.M)
    date = dm.group(1) if dm else None
    if date and len(date) == 4:
        date = date + '-01-01'
    elif date and len(date) == 7:
        date = date + '-01'
    ext = re.search(r'^external:\s*(\S+)', fm, re.M)
    shutil.copy(f, raw_dir(slug, 'sni_library') / f.name)
    text = md_to_text(body)
    if len(text.split()) < 200:
        continue        # stub (e.g. cyphernomicon.en.md just links out)
    url = f'https://nakamotoinstitute.org/library/{f.name.replace(".en.md", "")}/'
    r = make_rec(slug, 'sni:' + f.stem, title, date, None, 'essay', url, text)
    r['date_precision_note'] = 'date from SNI front matter: ' + (dm.group(1) if dm else 'none')
    r['original_url'] = ext.group(1) if ext else None
    out[slug].append(r)

# Cyphernomicon
cu = 'https://web.archive.org/web/20111115030917id_/http://www.cypherpunks.to/faq/cyphernomicron/cyphernomicon.txt'
t = fetch(cu, raw_dir('tim_may', 'cyphernomicon') / 'cyphernomicon.txt', delay=3)
if t:
    lines = [l for l in t.split('\n') if not l.lstrip().startswith('>')]
    out['tim_may'].append(make_rec('tim_may', 'cyphernomicon', 'The Cyphernomicon (Cypherpunks FAQ and More, v0.666)',
                                   '1994-09-10', None, 'doc', cu, '\n'.join(lines).strip()))

for slug, recs in out.items():
    with open(CAND / slug / 'essay_docs.jsonl', 'w') as fo:
        for r in recs:
            fo.write(json.dumps(r, ensure_ascii=False) + '\n')
    print(slug, [(r['title'][:40], r['words']) for r in recs])
