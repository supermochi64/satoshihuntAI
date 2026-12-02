"""Scan acquired SourceForge C/C++ members without extraction or execution."""
import hashlib
import json
import os
import sqlite3
import tarfile
import zipfile
from collections import Counter
from pathlib import Path
from code_idiolect import specific, spec_score

STORE = Path('/mnt/usb/satoshis_data/sourceforge_pre2009')
EXTENSIONS = {'.c', '.cc', '.cpp', '.cxx', '.h', '.hh', '.hpp', '.hxx'}

def main():
    if not os.path.ismount('/mnt/usb'):
        raise SystemExit('External mount absent')
    db = sqlite3.connect(STORE / 'catalog91.sqlite', timeout=60)
    db.execute('create table if not exists scans92 (url text primary key, result text)')
    jobs = db.execute("select a.url,a.project,a.metadata from artifacts a left join scans92 s on a.url=s.url where a.status='downloaded' and s.url is null").fetchall()
    for url, project, encoded in jobs:
        meta = json.loads(encoded)
        path = Path(meta['local_path'])
        result = {'url': url, 'project': project, 'path': str(path), 'listed_date': meta['listed_date'],
                  'archive_sha256': meta['local_sha256'], 'code_members': 0, 'code_lines': 0, 'hits': []}
        def inspect(name, size, stream):
            if Path(name).suffix.lower() not in EXTENSIONS or size > 8*1024*1024:
                return
            data = stream.read()
            text = data.decode('utf-8','replace')
            result['code_members'] += 1
            result['code_lines'] += len(text.splitlines())
            found = specific(text)
            score, strong = spec_score(found)
            if found:
                result['hits'].append({'member': name, 'member_sha256': hashlib.sha256(data).hexdigest(),
                                       'features': found, 'weighted_score': score, 'strong_features': strong})
        try:
            if zipfile.is_zipfile(path):
                with zipfile.ZipFile(path) as archive:
                    for member in archive.infolist():
                        if not member.is_dir() and member.file_size <= 8*1024*1024:
                            with archive.open(member) as stream:
                                inspect(member.filename, member.file_size, stream)
            elif tarfile.is_tarfile(path):
                with tarfile.open(path) as archive:
                    for member in archive:
                        if member.isfile() and member.size <= 8*1024*1024:
                            with archive.extractfile(member) as stream:
                                inspect(member.name, member.size, stream)
            else:
                raise ValueError('Unsupported container; retained for later scanning')
            result['status'] = 'scanned'
        except Exception as error:
            result.update(status='failed',error=repr(error))
        db.execute('insert or replace into scans92 values (?,?)',(url,json.dumps(result,sort_keys=True)))
        db.commit()
        print(project,result['status'],result['code_members'],len(result['hits']),flush=True)
    output = STORE / 'results'
    output.mkdir(exist_ok=True)
    rows = [json.loads(r[0]) for r in db.execute('select result from scans92 order by url')]
    (output/'archive_scans92.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows))
    summary = {'archives':len(rows),'statuses':dict(Counter(r['status'] for r in rows)),
               'code_members':sum(r['code_members'] for r in rows),'code_lines':sum(r['code_lines'] for r in rows),
               'multi_feature_members':[{'project':r['project'],'url':r['url'],**h} for r in rows for h in r['hits'] if h['strong_features']>=2],
               'caveat':'Repeated versions and bundled third-party code are included. Multiple regex features require manual provenance and code review.'}
    (output/'scan92_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary),flush=True)

if __name__=='__main__':
    main()
