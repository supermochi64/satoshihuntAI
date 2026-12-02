"""Resolve existing public forum crawl files and the published Cypherpunks corpus."""
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import re
import time
import urllib.parse
import urllib.request

BASE=Path('/mnt/usb/satoshis_data/algorithm_data_expansion')
DOMAINS=['www.codeproject.com','codeproject.com','forums.codeguru.com','www.gamedev.net',
         'gamedev.net','forums.wxwidgets.org','wxforum.shadonet.com','www.wxforum.org']


def get(url):
    key=hashlib.sha256(url.encode()).hexdigest()
    cached=BASE/'discovery_receipts'/f'{key}.body'
    if cached.exists():return cached.read_bytes()
    request=urllib.request.Request(url,headers={'User-Agent':'satoshi-research/1.0'})
    with urllib.request.urlopen(request,timeout=45) as response:
        data=response.read(16*1024**2);status=response.status
    (BASE/'discovery_receipts').mkdir(exist_ok=True)
    (BASE/'discovery_receipts'/f'{key}.body').write_bytes(data)
    (BASE/'discovery_receipts'/f'{key}.json').write_text(json.dumps(dict(url=url,status=status,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()),indent=2))
    return data


def main():
    if not os.path.ismount('/mnt/usb'):raise RuntimeError('USB unmounted')
    zen=json.loads((BASE/'zenodo_cpunks.discovery.body').read_text());files=[]
    for f in zen['files']:
        algorithm,checksum=f['checksum'].split(':',1)
        files.append(dict(kind='cypherpunks_zenodo',host='zenodo.org',path='cypherpunks_zenodo/'+f['key'],
                          url=f['links']['self'],size=f['size'],hashes={algorithm:checksum}))
    jobs=set();coverage=[]
    for domain in DOMAINS:
        url='https://archive.fart.website/archivebot/viewer/domain/'+domain
        try:
            text=get(url).decode('utf8','replace')
            found=set(re.findall(r'/archivebot/viewer/job/([A-Za-z0-9]+)',text));jobs.update(found)
            coverage.append(dict(domain=domain,status='catalogued',jobs=sorted(found)))
        except Exception as exc:coverage.append(dict(domain=domain,status='unavailable',error=repr(exc)))
        time.sleep(.3)
    urls=set()
    for job in sorted(jobs):
        try:
            text=get('https://archive.fart.website/archivebot/viewer/job/'+job).decode('utf8','replace')
            urls.update(re.findall(r'https://archive.org/download/[^\"\x27<>\s]+\.warc\.gz',text))
        except Exception as exc:coverage.append(dict(job=job,status='job_failed',error=repr(exc)))
        time.sleep(.3)
    by_item={}
    for url in urls:
        if '-meta.warc.gz' in url:continue
        item,name=url.split('/download/',1)[1].split('/',1)
        by_item.setdefault(item,set()).add(name)
    for item,names in sorted(by_item.items()):
        data=json.loads(get('https://archive.org/metadata/'+item))
        wanted=set(names)|{n.replace('.warc.gz','.warc.os.cdx.gz') for n in names}
        for f in data.get('files',[]):
            if f['name'] not in wanted:continue
            files.append(dict(kind='developer_forum_crawl',host='archive.org',
                              path='developer_forum_crawls/'+item+'/'+f['name'],
                              url='https://archive.org/download/'+item+'/'+urllib.parse.quote(f['name']),size=int(f['size']),
                              hashes={k:f.get(k) for k in ['md5','sha1']},source_item=item))
    total=sum(r['size'] for r in files)
    plan=dict(files=files,bytes=total,coverage=coverage,
              limits='Existing public crawls only; shallow captures may contain no historical forum posts. Inspect payloads before claiming coverage.')
    (BASE/'supplemental_download_plan.json').write_text(json.dumps(plan,indent=2))
    print(json.dumps(dict(files=len(files),bytes=total,domains=coverage)),flush=True)
    if total>20*1024**3:raise RuntimeError('Forum plan exceeds initial budget; inspect catalog before downloading')


if __name__=='__main__':main()
