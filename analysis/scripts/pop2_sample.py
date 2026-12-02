"""Print a random sample of records of a population list for eye verification.
usage: pop2_sample.py <slug> [n] [seed]"""
import json
import random
import sys

slug = sys.argv[1]
n = int(sys.argv[2]) if len(sys.argv) > 2 else 3
random.seed(int(sys.argv[3]) if len(sys.argv) > 3 else 1)
rs = [json.loads(l) for l in open(str(__import__('pathlib').Path(__file__).resolve().parents[2]) + f'/corpus/population/{slug}/messages.jsonl')]
for r in random.sample(rs, n):
    print('=' * 100)
    print({k: v for k, v in r.items() if k != 'text'})
    print('-' * 40)
    print(r['text'])
