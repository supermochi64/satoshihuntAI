"""Collect public Common Crawl indexes and technical pages; no live-site crawl."""
import collections
import concurrent.futures
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE=Path('/mnt/usb/satoshis_data/algorithm_data_expansion/commoncrawl')
COLLECTIONS=['CC-MAIN-2008-2009','CC-MAIN-2009-2010','CC-MAIN-2012']
TARGETS=['www.codeproject.com/*','forums.codeguru.com/*','www.gamedev.net/*',
         'forums.wxwidgets.org/*','wxforum.shadonet.com/*',
         'sourceforge.net/forum/*','sourceforge.net/tracker/*',
         'www.talkgold.com/forum/*','talk.e-gold.com/*','www.digitalcurrencyforums.com/*']
UA='satoshi-research/1.0'


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':UA}),timeout=90) as r:data=r.read(64*1024**2)
    time.sleep(2)
    return data


def allowed(row):
    url=urllib.parse.urlsplit(row.get('url',''));path=urllib.parse.unquote(url.path).lower();query=url.query.lower()
    if any(x in path for x in ['/members/','/member.php','/profile','/users/','/login','/register']):return False
    if any(x in query for x in ['action=profile','showuser=','mode=viewprofile']):return False
    host=url.hostname or ''
    if host.endswith('codeproject.com'):return True
    if host.endswith('sourceforge.net'):return path.startswith(('/forum/','/tracker/'))
    return any(x in path for x in ['forum','topic','thread','showthread','viewtopic']) or any(x in query for x in ['topic_id=','topic=','t='])


def indexes():
    BASE.mkdir(parents=True,exist_ok=True);(BASE/'indexes').mkdir(exist_ok=True)
    results=[];selected={}
    for collection in COLLECTIONS:
        for target in TARGETS:
            key=collection+'_'+hashlib.sha256(target.encode()).hexdigest()[:12]
            prefix='https://index.commoncrawl.org/'+collection+'-index?'
            params=[('url',target),('output','json'),('filter','status:200'),('filter','mime:text/html')]
            info=dict(collection=collection,target=target)
            path=BASE/'indexes'/(key+'.jsonl.gz')
            if path.exists():
                with gzip.open(path,'rt') as f:rows=[json.loads(line) for line in f]
                info.update(state='cached',records=len(rows))
            else:
                try:
                    count_url=prefix+urllib.parse.urlencode(params+[('showNumPages','true')])
                    pages=json.loads(fetch(count_url));num=int(pages.get('pages',0));rows=[]
                    if num>50:raise RuntimeError('Query too broad for shared URL index; inspect before continuation')
                    for page in range(num):
                        url=prefix+urllib.parse.urlencode(params+[('page',str(page))])
                        data=fetch(url)
                        rows.extend(json.loads(line) for line in data.splitlines() if line.strip())
                    with gzip.open(path,'wt') as f:
                        for row in rows:f.write(json.dumps(row)+'\n')
                    info.update(state='saved',pages=num,records=len(rows))
                except urllib.error.HTTPError as exc:
                    info.update(state='empty' if exc.code==404 else 'failed',error=repr(exc));results.append(info)
                    if exc.code in (401,403,429):
                        (BASE/'index_results.json').write_text(json.dumps(results,indent=2));raise
                    print(json.dumps(info),flush=True);continue
                except Exception as exc:
                    info.update(state='failed',error=repr(exc));results.append(info);print(json.dumps(info),flush=True);continue
            info['local_path']=str(path);results.append(info);print(json.dumps(info),flush=True)
            for row in rows:
                if not allowed(row):continue
                if not all(row.get(k) for k in ['filename','offset','length']):continue
                record=dict(row,collection=collection,query_target=target,
                            capture_before_nov2008=str(row.get('timestamp',''))<'20081101000000')
                selected[(row['filename'],str(row['offset']),str(row['length']))]=record
    (BASE/'index_results.json').write_text(json.dumps(results,indent=2))
    counts=collections.Counter(r['collection'] for r in selected.values())
    with gzip.open(BASE/'selected_records.jsonl.gz','wt') as f:
        for row in selected.values():f.write(json.dumps(row)+'\n')
    groups=collections.defaultdict(list)
    for row in selected.values():groups[row['filename']].append((int(row['offset']),int(row['length'])))
    jobs=[]
    for source,spans in sorted(groups.items()):
        start=end=None;payload=0
        for offset,length in sorted(set(spans)):
            last=offset+length-1
            if start is not None and (last-start+1>64*1024**2 or offset-end>128*1024 or (last-start+1)>1.6*(payload+length)):
                jobs.append(dict(source=source,start=start,end=end,selected_bytes=payload));start=None;payload=0
            if start is None:start=offset
            end=last;payload+=length
        if start is not None:jobs.append(dict(source=source,start=start,end=end,selected_bytes=payload))
    for n,j in enumerate(jobs):j.update(filename=f'range_{n:06d}.arc_or_warc.gz',bytes=j['end']-j['start']+1,url='https://data.commoncrawl.org/'+j['source'])
    result=dict(state='planned',queries=results,selected_records=len(selected),collections=dict(counts),
                captures_before_nov2008=sum(r['capture_before_nov2008'] for r in selected.values()),
                ranges=len(jobs),bytes=sum(j['bytes'] for j in jobs),jobs=jobs,
                limits='Independent public Common Crawl data, not access to restricted ArchiveBot files. Capture date is distinct from post date. Query/profile filtering and source retention limit completeness.')
    (BASE/'plan.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k not in ('jobs','queries')}),flush=True)


def download():
    plan=json.loads((BASE/'plan.json').read_text())
    if plan['bytes']>20*1024**3:raise RuntimeError('Inspect unexpectedly large Common Crawl plan')
    out=BASE/'ranges';out.mkdir(exist_ok=True)
    spec=importlib.util.spec_from_file_location('range_fetch',Path(__file__).with_name('bitcointalk_warc_ranges.py'))
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.OUT=out
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:results=list(ex.map(module.download,plan['jobs']))
    summary=dict(state='complete' if all(results) else 'partial',saved=sum(r is not None for r in results),
                 planned=len(results),bytes=sum(r['bytes'] for r in results if r),selected_records=plan['selected_records'])
    (BASE/'download_summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary),flush=True)


if __name__=='__main__':
    if not os.path.ismount('/mnt/usb'):raise RuntimeError('USB unmounted')
    {'indexes':indexes,'download':download}[sys.argv[1]]()
