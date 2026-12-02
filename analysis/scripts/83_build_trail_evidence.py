"""Extract dated build-trail evidence from public toolchain message corpora."""
import json
import re
from pathlib import Path
from email.utils import parsedate_to_datetime

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'analysis/results/build_trail'
PATTERNS = {
    'rsa_stub': r'ERR_load_RSA_strings',
    'gmp_source': r'e_gmp\.c',
    'no_rsa': r'no-rsa|OPENSSL_NO_RSA',
    'boost_vc6': r'visual\s*c\+\+\s*6|msvc\s*6|\bvc6\b',
    'bdb_mingw': r'--enable-mingw(?![\w-])',
}

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    hits = []
    scanned = 0
    paths = [p for directory in ('gmane2', 'toolchain')
             for p in (ROOT / 'corpus/population' / directory).glob('*.jsonl')]
    for path in sorted(paths):
        if not any(x in path.name for x in ('openssl', 'boost', 'berkeley', 'mingw')):
            continue
        for line in path.open(errors='replace'):
            try:
                row = json.loads(line)
                date = parsedate_to_datetime(row.get('date', ''))
            except Exception:
                continue
            if not 2007 <= date.year <= 2008:
                continue
            scanned += 1
            body = row.get('text', '')
            matched = [k for k, pattern in PATTERNS.items() if re.search(pattern, body, re.I)]
            if matched:
                hits.append({'source': str(path.relative_to(ROOT)), 'article': row.get('n'),
                             'name': row.get('name'), 'date': row.get('date'),
                             'matched': matched, 'text': body})
    (OUT / 'messages83.jsonl').write_text(''.join(json.dumps(r, sort_keys=True) + '\n' for r in hits))
    summary = {'dated_messages_scanned': scanned, 'matching_messages': len(hits),
               'pattern_counts': {k: sum(k in r['matched'] for r in hits) for k in PATTERNS},
               'note': 'Matches include quotations and generic dependency discussions; no authorship inference.'}
    (OUT / 'summary83.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))

if __name__ == '__main__':
    main()
