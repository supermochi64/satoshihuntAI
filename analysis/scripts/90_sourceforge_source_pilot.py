"""Acquire dated wxFormBuilder source releases and scan archive members safely."""
import hashlib
import json
import os
import tarfile
import time
import urllib.request
from pathlib import Path
from code_idiolect import specific

ROOT = Path(__file__).resolve().parents[2]
external = os.environ.get('SATOSHI_SOURCEFORGE_STORAGE')
if external:
    if not os.path.ismount('/mnt/usb'):
        raise SystemExit('External disk is not mounted; refusing to write to the system disk.')
    OUT = Path(external) / 'source_releases'
else:
    OUT = ROOT / 'corpus/code_population/sourceforge_pre2009'
SOURCES = [
    ('2008-08-14', 'wxformbuilder/wxformbuilder-src/3.0.57/wxFormBuilder_v3.0.57-src.tar.bz2'),
    ('2008-03-19', 'wxformbuilder/wxformbuilder-src/3.0.56-RC8/wxFormBuilder_v3.0.56-RC8-src.tar.bz2'),
    ('2007-12-17', 'wxformbuilder/OldFiles/wxFormBuilder_v3.0.51-RC4-src.tar.bz2'),
]
OUT.mkdir(parents=True, exist_ok=True)
rows = []
for date, name in SOURCES:
    url = 'https://downloads.sourceforge.net/project/' + name
    path = OUT / name.split('/')[-1]
    row = {'url': url, 'release_listing_date': date, 'project': 'wxformbuilder'}
    try:
        if not path.exists():
            time.sleep(3)
            req = urllib.request.Request(url, headers={'User-Agent': 'satoshi-research/1.0'})
            with urllib.request.urlopen(req, timeout=120) as response:
                data = response.read()
                row['final_url'] = response.geturl()
            path.write_bytes(data)
        data = path.read_bytes()
        hits = []
        files = lines = 0
        with tarfile.open(path) as archive:
            for member in archive:
                if not member.isfile() or member.size > 8*1024*1024:
                    continue
                if Path(member.name).suffix.lower() not in ('.h', '.cpp', '.c', '.hpp', '.cc', '.cxx'):
                    continue
                text = archive.extractfile(member).read().decode('utf-8', 'replace')
                files += 1
                lines += len(text.splitlines())
                found = specific(text)
                if any(found.values()):
                    hits.append({'member': member.name, 'hits': found})
        row.update(status='downloaded', path=str(path), bytes=len(data),
                   sha256=hashlib.sha256(data).hexdigest(), code_files=files, code_lines=lines,
                   specific_hits=hits, archive_parsed=True)
    except Exception as error:
        row.update(status='failed', error=repr(error))
    rows.append(row)
    print(json.dumps(row), flush=True)
(OUT / 'manifest90.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows))
