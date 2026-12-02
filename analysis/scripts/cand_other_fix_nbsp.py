"""Post-process: replace U+00A0 (from &nbsp;) with a plain space in docs.jsonl 'text', preserving
all other whitespace (so '&nbsp; ' double spaces after periods survive as two spaces).
Usage: cand_other_fix_nbsp.py slug [slug ...]"""
import json, sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_other_common import CAND
for slug in sys.argv[1:]:
    p = CAND / slug / 'docs.jsonl'
    recs = [json.loads(l) for l in open(p)]
    n = 0
    for r in recs:
        if '\xa0' in r['text']:
            r['text'] = r['text'].replace('\xa0', ' '); n += 1
    with open(p, 'w') as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print(slug, 'fixed', n)
