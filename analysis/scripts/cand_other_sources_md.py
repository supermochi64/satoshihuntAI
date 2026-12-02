"""Write SOURCES.md for the fork-built authors (craig_wright, paul_le_roux, dave_kleiman, dorian_nakamoto,
bram_cohen, jed_mccaleb): narrative + statistics computed from docs.jsonl."""
import sys, json
from collections import defaultdict
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_other_common import CAND

NOTES = json.load(open(sys.argv[1]))  # {slug: {"title":..., "sources":[...], "method":[...], "gaps":[...]}}


def stats(slug):
    recs = [json.loads(l) for l in open(CAND / slug / 'docs.jsonl')]
    g = defaultdict(lambda: [0, 0, None, None])
    for r in recs:
        x = g[r['genre']]
        x[0] += 1; x[1] += r['words']
        d = r['date'] or (str(r.get('year')) if r.get('year') else None)
        if d:
            x[2] = min(x[2] or d, d); x[3] = max(x[3] or d, d)
    years = defaultdict(int)
    for r in recs:
        d = r['date'] or (str(r.get('year')) if r.get('year') else None)
        years[d[:4] if d else 'undated'] += r['words']
    return recs, g, years


for slug, n in NOTES.items():
    recs, g, years = stats(slug)
    L = [f"# {n['title']}", '', f"Slug: `{slug}` -- built {n.get('built', '2026-11-11')} by `analysis/scripts/{n['script']}`", '']
    if n.get('banner'):
        L += ['> ' + n['banner'], '']
    tot = sum(r['words'] for r in recs)
    L += [f"**Total: {len(recs)} documents, {tot:,} words** "
          f"({sum(1 for r in recs if r['datetime_utc'])} with a UTC timestamp).", '',
          '| genre | docs | words | first | last |', '|---|---:|---:|---|---|']
    for k, v in sorted(g.items(), key=lambda kv: -kv[1][1]):
        L.append(f'| {k} | {v[0]} | {v[1]:,} | {v[2] or "-"} | {v[3] or "-"} |')
    L += ['', 'Words by year: ' + ', '.join(f'{y}: {w:,}' for y, w in sorted(years.items())), '',
          '## Sources', ''] + [f'- {s}' for s in n['sources']] + ['', '## Method / cleaning', ''] + \
         [f'- {s}' for s in n['method']] + ['', '## Gaps and caveats', ''] + [f'- {s}' for s in n['gaps']] + ['']
    (CAND / slug / 'SOURCES.md').write_text('\n'.join(L))
    print(slug, len(recs), tot)
