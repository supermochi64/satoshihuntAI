"""Select technical forum/early-article captures from existing public crawl indexes."""
import collections
import concurrent.futures
import gzip
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import sys
import urllib.parse

BASE=Path('/mnt/usb/satoshis_data/algorithm_data_expansion')
OUT=BASE/'developer_text_ranges'


def relevant(url):
    u=urllib.parse.urlsplit(url);path=urllib.parse.unquote(u.path).lower();query=u.query.lower()
    if any(t in path for t in ['/members/','/member.php','/profile/','/profiles/']) or any(t in query for t in ['action=profile','showuser=']):return None
    if any(t in path for t in ['/forums/','/forum/','/messages/','/showthread','/thread/','/threads/']):return 'forum'
    if '/script/forum' in path or ('forum' in path and any(t in query for t in ['msg=','topic=','fid='])):return 'forum'
    if 'codeproject.com' in (u.hostname or ''):
        if path.startswith('/kb/'):return 'legacy_article'
        match=re.match(r'/(?:articles|tips)/(\d+)(?:/|$)',path)
        if match and int(match[1])<=50000:return 'low_id_article'
    return None


def plan():
    source=json.loads((BASE/'supplemental_indexes_plan.json').read_text())
    indexes=[r for r in source['files'] if '.cdx.' in r['path']]
    missing=[r['path'] for r in indexes if not (BASE/r['path']).exists()]
    if missing:raise RuntimeError(f'{len(missing)} crawl indexes are not downloaded yet')
    OUT.mkdir(exist_ok=True);by_source=collections.defaultdict(dict);counts=collections.Counter();hosts=collections.Counter()
    with gzip.open(OUT/'selected_records.jsonl.gz','wt') as selected:
        for info in indexes:
            columns=None
            with gzip.open(BASE/info['path'],'rt',errors='replace') as stream:
                for line in stream:
                    fields=line.split()
                    if not fields:continue
                    if fields[0]=='CDX':columns=fields[1:];continue
                    counts['index_rows']+=1
                    if columns is None or len(fields)!=len(columns):continue
                    c=dict(zip(columns,fields))
                    if c.get('s')!='200' or c.get('m') not in ('text/html','application/xhtml+xml'):continue
                    category=relevant(c.get('a',''))
                    if not category:continue
                    if not c.get('S','').isdigit() or not c.get('V','').isdigit():continue
                    original=c['g'] if '/' in c['g'] else info['source_item']+'/'+c['g']
                    key=(int(c['V']),int(c['S']))
                    if key in by_source[original]:continue
                    by_source[original][key]=True
                    counts[category]+=1;hosts[urllib.parse.urlsplit(c['a']).hostname]+=1
                    selected.write(json.dumps(dict(category=category,source=original,cdx=c))+'\n')
    jobs=[]
    for source,records in sorted(by_source.items()):
        start=end=None;selected_bytes=0
        for offset,length in sorted(records):
            last=offset+length-1
            if start is not None and (last-start+1>128*1024**2 or offset-end>256*1024 or
                                      (last-start+1)>1.4*(selected_bytes+length)):
                jobs.append(dict(source=source,start=start,end=end,selected_bytes=selected_bytes));start=None;selected_bytes=0
            if start is None:start=offset
            end=last;selected_bytes+=length
        if start is not None:jobs.append(dict(source=source,start=start,end=end,selected_bytes=selected_bytes))
    for n,j in enumerate(jobs):
        j.update(filename=f'range_{n:06d}.warc.gz',bytes=j['end']-j['start']+1,
                 url='https://archive.org/download/'+j['source'])
    result=dict(state='planned',counts=dict(counts),hosts=dict(hosts),ranges=len(jobs),bytes=sum(j['bytes'] for j in jobs),jobs=jobs,
                limits='Public HTTP-200 HTML forum responses and CodeProject legacy/low-ID articles only. Low article ID <=50000 is a discovery heuristic, not proof of a pre-2009 publication date; capture time differs from publication time. No private profiles selected.')
    (OUT/'plan.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k!='jobs'}),flush=True)


def download():
    plan=json.loads((OUT/'plan.json').read_text())
    if plan['bytes']>60*1024**3:raise RuntimeError('Inspect plan exceeding 60 GiB before acquisition')
    remaining=sum(j['bytes'] for j in plan['jobs'] if not (OUT/j['filename']).exists())
    priority=json.loads((BASE/'priority_download_plan.json').read_text())
    reserve=sum(r['size']-(BASE/r['path']).stat().st_size if (BASE/r['path']).exists() else
                r['size']-((BASE/(r['path']+'.part')).stat().st_size if (BASE/(r['path']+'.part')).exists() else 0)
                for r in priority['files'])
    if remaining+reserve+15*1024**3>shutil.disk_usage(BASE).free:raise RuntimeError('Priority corpus storage reserve would be exhausted')
    script=Path(__file__).with_name('bitcointalk_warc_ranges.py')
    spec=importlib.util.spec_from_file_location('public_range_collector',script);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.OUT=OUT
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:results=list(ex.map(module.download,plan['jobs']))
    summary=dict(state='complete' if all(results) else 'partial',planned=len(results),saved=sum(r is not None for r in results),
                 bytes=sum(r['bytes'] for r in results if r),counts=plan['counts'],limits=plan['limits'])
    (OUT/'download_summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary),flush=True)


if __name__=='__main__':
    if not os.path.ismount('/mnt/usb'):raise RuntimeError('USB unmounted')
    {'plan':plan,'download':download}[sys.argv[1]]()
