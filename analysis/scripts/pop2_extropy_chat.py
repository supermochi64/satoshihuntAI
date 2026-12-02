"""extropy-chat (lists.extropy.org) 2004-2010: full population from pipermail .txt month files
already downloaded by the candidate-corpus work (corpus/candidates/_shared/raw/extropy_chat/, from
http://lists.extropy.org/pipermail/extropy-chat/). Files are copied into this list's raw/ dir.
"""
import shutil
import sys

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from pop2_common import *  # noqa

SLUG = 'extropy_chat'
D = list_dir(SLUG)
SRC = ROOT / 'corpus/candidates/_shared/raw/extropy_chat'
Y0, Y1 = 2004, 2010
LIST_ADDRS.update({'extropy-chat'})

recs = []
n = 0
for p in sorted(SRC.glob('*.txt')):
    y = int(p.name[:4])
    if not (Y0 <= y <= Y1):
        continue
    dst = D / 'raw' / p.name
    if not dst.exists():
        shutil.copyfile(p, dst)
    n += 1
    recs += parse_pipermail_month(dst.read_bytes(), 'extropy-chat',
                                  f'http://lists.extropy.org/pipermail/extropy-chat/{p.name}')
src = f"""# extropy-chat -- sources

- List: extropy-chat@lists.extropy.org (Extropy Institute's general list, successor of extropians@extropy.org).
- Source: Mailman pipermail monthly text archives http://lists.extropy.org/pipermail/extropy-chat/YYYY-Month.txt,
  previously downloaded for the candidate corpora (corpus/candidates/_shared/raw/extropy_chat/) and copied to
  raw/. Years {Y0}-{Y1} used ({n} month files). Raw files for 2003 and 2011-2014 also exist in the shared dir.
- Date headers are original (with offsets); From addresses are 'x at y' obfuscated by pipermail (de-obfuscated).
- Messages deduplicated by Message-ID. Text cleaning as for the other pop2 lists.
"""
print(write_outputs(SLUG, recs, f'extropy-chat {Y0}-{Y1}', src))
