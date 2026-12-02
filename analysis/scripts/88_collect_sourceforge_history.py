"""Acquire public FLOSSmole SourceForge metadata snapshots from 2004–2008."""
import bz2
import hashlib
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'corpus/population/sourceforge_pre2009'
BASE = 'http://flossdata.syr.edu/data/sf/'
UA = 'satoshi-research/1.0'

def get(url):
    time.sleep(1)
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=90) as response:
        return response.read()

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = []
    for year in range(2008, 2003, -1):
        url = BASE + str(year) + '/'
        data = get(url)
        (OUT / f'index_{year}.html').write_bytes(data)
        months = sorted(set(re.findall(r'href="(' + str(year) + r'-[^"/]+/)', data.decode())), reverse=True)
        # December 2008 supplies the nearest pre-Bitcoin baseline first.
        months.sort(key=lambda m: (m != '2008-Dec/', m))
        for month in months:
            index_url = url + month
            data = get(index_url)
            (OUT / ('index_' + month.rstrip('/') + '.html')).write_bytes(data)
            for name in sorted(set(re.findall(r'href="([^"/]+\.txt\.bz2)"', data.decode()))):
                if 'Donor' in name:
                    continue  # Donation records are not code or professional contribution evidence.
                jobs.append({'url': index_url + urllib.parse.quote(name), 'snapshot': month.rstrip('/'), 'name': name})
    (OUT / 'download_plan.json').write_text(json.dumps(jobs, indent=2)+'\n')
    print(f'PLANNED {len(jobs)} public metadata tables', flush=True)
    manifest = OUT / 'manifest.jsonl'
    done = {}
    if manifest.exists():
        for line in manifest.open():
            row = json.loads(line)
            if row.get('status') == 'downloaded':
                done[row['url']] = row
    with manifest.open('a') as log:
        for number, job in enumerate(jobs, 1):
            path = OUT / job['snapshot'] / job['name']
            if job['url'] in done and path.exists():
                continue
            row = dict(job)
            try:
                if path.exists():
                    data = path.read_bytes()
                else:
                    data = get(job['url'])
                decoded = bz2.decompress(data)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
                row.update(status='downloaded', path=str(path.relative_to(ROOT)), bytes=len(data),
                           uncompressed_bytes=len(decoded), sha256=hashlib.sha256(data).hexdigest(),
                           bz2_integrity='pass')
                done[job['url']] = row
            except Exception as error:
                row.update(status='failed', error=repr(error))
            log.write(json.dumps(row, sort_keys=True)+'\n')
            log.flush()
            print(number, len(jobs), row['status'], job['name'], flush=True)
    summary = {'planned_files': len(jobs), 'downloaded_files': len(done),
               'bytes': sum(r['bytes'] for r in done.values()),
               'scope': 'Public SourceForge project and professional contribution metadata; 2004–2008 text snapshots',
               'source': BASE, 'note': 'Snapshot dates describe observation time; rows are not source-code payloads.'}
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary), flush=True)

if __name__ == '__main__':
    main()
