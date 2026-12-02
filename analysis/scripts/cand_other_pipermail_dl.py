"""Download monthly pipermail .txt / .txt.gz archives of a mailing list (polite, cached).

usage: cand_other_pipermail_dl.py <list_index_url> <dest_dir> <year_from> <year_to> [delay]
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_other_common import fetch  # noqa: E402

idx, dest, y0, y1 = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
delay = float(sys.argv[5]) if len(sys.argv) > 5 else 2.0
dest.mkdir(parents=True, exist_ok=True)
if not idx.endswith('/'):
    idx += '/'
page = fetch(idx, dest / '_index.html', delay=delay)
names = sorted(set(re.findall(r'href="(\d{4}-[A-Za-z]+\.txt(?:\.gz)?)"', page)))
n = 0
for nm in names:
    y = int(nm[:4])
    if not (y0 <= y <= y1):
        continue
    b = fetch(idx + nm, dest / nm, delay=delay, binary=True)
    n += 1 if b else 0
print('downloaded/cached', n, 'files to', dest)
