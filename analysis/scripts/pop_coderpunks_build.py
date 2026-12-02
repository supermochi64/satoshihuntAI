"""Build corpus/population/coderpunks/messages.jsonl (coderpunks@toad.com, all authors).

Source: Wayback Machine copies of the hypermail archive at
www.privacy.nb.ca/cryptography/archives/coderpunks/new/YYYY-MM/NNNN.html (1998-01 .. 1999-04),
raw files in corpus/population/coderpunks/raw/privacy_nb_ca/ (untrusted, parsed only).
The 'sent' field of each hypermail page is the original Date header (with sender offset).
"""
import re
import sys
from collections import Counter

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from pop_common import strip_repeated_trailers, POP, dedup_key, make_record, sort_key, write_jsonl  # noqa: E402
from pop_cryptography_build import parse_archive_page  # noqa: E402

D = POP / 'coderpunks'


def main():
    recs = {}
    st = Counter()
    for p in sorted((D / 'raw' / 'privacy_nb_ca').iterdir()):
        if not p.name.startswith('coderpunks__') or p.name.endswith(('.404', '.part', 'date.html')):
            continue
        h = p.read_bytes().decode('latin-1')
        r = parse_archive_page(h)
        if r is None:
            st['unparsed'] += 1
            continue
        frm, date, subj, mid, body = r
        url = ('http://web.archive.org/web/1999/http://www.privacy.nb.ca/cryptography/archives/'
               + p.name.replace('__', '/'))
        rec = make_record('coderpunks', mid, frm, date, subj, body, url, 'privacy.nb.ca hypermail (wayback)')
        rec['date_offset_suspect'] = False
        k = dedup_key(rec)
        if k in recs:
            st['dup'] += 1
            continue
        recs[k] = rec
        st['kept'] += 1
    out = strip_repeated_trailers(sorted(recs.values(), key=sort_key))
    write_jsonl(D / 'messages.jsonl', out)
    print(dict(st), 'total', len(out))


if __name__ == '__main__':
    main()
