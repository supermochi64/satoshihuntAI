"""Hash the small original-source build-trail collection."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'corpus/population/build_trail_sources'
rows = []
for path in sorted(OUT.glob('*.html')):
    name = path.name
    if name.startswith('boost_users_2008_11_'):
        article = name.removeprefix('boost_users_2008_11_').removesuffix('.html')
        suffix = '' if article == 'index' else article + '.php'
        url = 'https://listarchives.boost.org/boost-users/2008/11/' + suffix
    elif name == 'boost137_compiler_specifics.html':
        url = 'https://www.boost.org/doc/libs/1_37_0/libs/multi_index/doc/compiler_specifics.html'
    else:
        url = 'https://codefromthe70s.org/sslimprov.asp'
    data = path.read_bytes()
    rows.append({'path': str(path.relative_to(ROOT)), 'url': url,
                 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
(OUT / 'manifest.jsonl').write_text(''.join(json.dumps(r, sort_keys=True) + '\n' for r in rows))
print(json.dumps({'files': len(rows), 'bytes': sum(r['bytes'] for r in rows)}))
