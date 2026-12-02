"""Extract searchable message bodies and exact identifier hits from Boost HTML."""
import hashlib
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'corpus/population/boost_build_window_2008'
OUT = ROOT / 'analysis/results/build_trail'
TERMS = ('CRITICAL_BLOCK', 'CCriticalBlock', 'IMPLEMENT_RANDOMIZE_STACK',
         'IMPLEMENT_SERIALIZE', 'PAIRTYPE', 'CDataStream', 'ERR_load_RSA_strings')
rows = []
for path in sorted(BASE.glob('*.html')):
    if path.name.endswith('_index.html'):
        continue
    raw = path.read_bytes()
    source = raw.decode('utf-8', 'replace')
    match = re.search(r'<!-- body="start" -->(.*?)<!-- body="end" -->', source, re.S)
    body = match.group(1) if match else ''
    body = re.sub(r'<br\s*/?>|</?p\b[^>]*>', '\n', body, flags=re.I)
    body = html.unescape(re.sub('<[^>]+>', '', body)).strip()
    rows.append({'source': str(path.relative_to(ROOT)), 'sha256': hashlib.sha256(raw).hexdigest(),
                 'body_found': bool(match), 'text': body,
                 'identifier_counts': {term: len(re.findall(r'\b'+term+r'\b', body)) for term in TERMS}})
OUT.mkdir(parents=True, exist_ok=True)
(OUT / 'boost_window86.jsonl').write_text(''.join(json.dumps(r, sort_keys=True)+'\n' for r in rows))
summary = {'messages': len(rows), 'missing_bodies': sum(not r['body_found'] for r in rows),
           'identifier_counts': {term: sum(r['identifier_counts'][term] for r in rows) for term in TERMS},
           'note': 'Counts include quotations. No candidate inference is made from compiler or dependency overlap.'}
(OUT / 'boost_window86_summary.json').write_text(json.dumps(summary, indent=2)+'\n')
print(json.dumps(summary))
