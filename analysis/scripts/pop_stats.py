"""Coverage statistics for a population list (used to write SOURCES.md).

usage: pop_stats.py <list_slug> [first_year last_year]
Prints totals, per-source counts, per-month message counts and months with zero/low coverage.
"""
import json
import sys
from collections import Counter
from pathlib import Path

POP = (Path(__file__).resolve().parents[2] / 'corpus/population')
slug = sys.argv[1]
recs = [json.loads(l) for l in open(POP / slug / 'messages.jsonl')]
y0 = int(sys.argv[2]) if len(sys.argv) > 2 else None
y1 = int(sys.argv[3]) if len(sys.argv) > 3 else None
print('messages', len(recs), 'words', sum(r['words'] for r in recs))
print('authors', len({r.get('author_id') for r in recs}))
dts = sorted(r['datetime_utc'] for r in recs if r['datetime_utc'])
print('date range', dts[0], dts[-1])
print('no datetime', sum(1 for r in recs if not r['datetime_utc']),
      'no offset', sum(1 for r in recs if not r['date_offset']),
      'offset suspect', sum(1 for r in recs if r.get('date_offset_suspect')),
      'no email', sum(1 for r in recs if not r['author_email']),
      'zero words', sum(1 for r in recs if r['words'] == 0),
      'sig-trailer stripped', sum(1 for r in recs if r.get('sig_lines_removed')))
print('by source', Counter(r['source'] for r in recs).most_common())
if 'archived_as' in recs[0]:
    print('archived_as', Counter(r.get('archived_as') for r in recs).most_common())
months = Counter(r['datetime_utc'][:7] for r in recs if r['datetime_utc'])
years = sorted({m[:4] for m in months})
if y0:
    years = [str(y) for y in range(y0, y1 + 1)]
print('per month:')
for y in years:
    print(y, ' '.join(f'{months.get(f"{y}-{m:02d}", 0):5d}' for m in range(1, 13)),
          '| total', sum(months.get(f'{y}-{m:02d}', 0) for m in range(1, 13)))
