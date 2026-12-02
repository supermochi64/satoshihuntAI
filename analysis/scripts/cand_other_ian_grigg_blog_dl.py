"""Download financialcryptography.com Movable Type posts by numeric id (polite, cached).
usage: cand_other_ian_grigg_blog_dl.py <id_from> <id_to>
"""
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_other_common import fetch, raw_dir, Throttled  # noqa: E402

a, b = int(sys.argv[1]), int(sys.argv[2])
d = raw_dir('ian_grigg', 'fc_blog')
for i in range(a, b + 1):
    url = f'https://financialcryptography.com/mt/archives/{i:06d}.html'
    try:
        fetch(url, d / f'{i:06d}.html', delay=2.5)
    except Throttled as e:
        print('THROTTLED, stopping', e)
        break
print('done')
