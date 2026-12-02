"""Use documented public ZipNum index files instead of the shared query API."""
import bisect
import collections
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import urllib.request
import urllib.parse
import urllib.error
import time

BASE=Path('/mnt/usb/satoshis_data/algorithm_data_expansion/commoncrawl_offline')
COLLECTIONS=['CC-MAIN-2008-2009','CC-MAIN-2009-2010','CC-MAIN-2012']
TARGETS=['www.codeproject.com','www.codeguru.com','forums.codeguru.com','www.gamedev.net',
         'forums.wxwidgets.org','wxforum.shadonet.com','sourceforge.net/forum/',
         'sourceforge.net/tracker/','www.talkgold.com/forum/','talk.e-gold.com','www.digitalcurrencyforums.com',
         'cboard.cprogramming.com','www.cprogramming.com/board/','forums.microsoft.com/MSDN/',
         'social.msdn.microsoft.com/Forums/','forums.oracle.com/forums/','forums.oracle.com/ords/',
         'community.oracle.com/tech/developers/categories/berkeley-db','pokerai.org/pf3/','pokerai.org/wiki/']
UA='satoshi-research/1.0'


def get(url,start=None,length=None):
    import http.client
    data=bytearray();expected=length
    for attempt in range(6):
        headers={'User-Agent':UA,'Accept-Encoding':'identity'}
        absolute=(start or 0)+len(data)
        if start is not None or data:
            end=(start or 0)+expected-1
            headers['Range']=f'bytes={absolute}-{end}'
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=90) as response:
                if start is not None or data:
                    if response.status!=206 or not response.headers.get('Content-Range','').startswith(f'bytes {absolute}-'):
                        raise RuntimeError('Public server did not honor resume range')
                if expected is None:
                    value=response.headers.get('Content-Length')
                    expected=int(value) if value is not None else None
                while block:=response.read(65536):data.extend(block)
        except urllib.error.HTTPError as exc:
            if exc.code not in (502,503,504) or attempt==5:raise
            required=exc.headers.get('Retry-After','')
            delay=max(10*2**min(attempt,3),int(required) if required.isdigit() else 0)
            print(json.dumps(dict(state='public_service_backoff',status=exc.code,seconds=delay)),flush=True)
            time.sleep(delay);continue
        except (http.client.IncompleteRead,TimeoutError,ConnectionError,urllib.error.URLError) as exc:
            if isinstance(exc,http.client.IncompleteRead):data.extend(exc.partial)
            if attempt==5:raise
        if expected is None or len(data)==expected:return bytes(data)
        if len(data)>expected:raise RuntimeError('Public response exceeds indexed length')
        if attempt<5:
            print(json.dumps(dict(state='resuming_public_response',received=len(data),expected=expected)),flush=True)
            time.sleep(2)
    raise RuntimeError('Repeatedly incomplete public response')


def relevant(row):
    u=urllib.parse.urlsplit(row.get('url',''));host=(u.hostname or '').removeprefix('www.');path=urllib.parse.unquote(u.path).lower();query=u.query.lower()
    if any(x in path for x in ['/members/','/member.php','/profile','/users/','/login','/register']):return False
    if any(x in query for x in ['action=profile','showuser=','mode=viewprofile']):return False
    if host in ('codeproject.com','codeguru.com','cboard.cprogramming.com'):return True
    if host=='sourceforge.net':return path.startswith(('/forum/','/tracker/'))
    if host in ('forums.microsoft.com','social.msdn.microsoft.com'):
        return '/forum' in path or 'showpost' in path or 'thread' in path
    if host in ('forums.oracle.com','community.oracle.com'):
        return ('forum.jspa' in path or 'thread.jspa' in path or 'berkeley-db' in path or
                'berkeley_db' in path or 'berkeley%20db' in path)
    if host=='pokerai.org':
        return ('/pf3/' in path and ('viewtopic' in path or 'viewforum' in path)) or '/wiki/' in path
    if host not in ('cprogramming.com','forums.codeguru.com','gamedev.net','forums.wxwidgets.org','wxforum.shadonet.com','talkgold.com','talk.e-gold.com','digitalcurrencyforums.com'):return False
    if host=='cprogramming.com' and '/board/' in path:return True
    return any(x in path for x in ['forum','topic','thread','showthread','viewtopic']) or any(x in query for x in ['topic_id=','topic=','t='])


def main():
    if not os.path.ismount('/mnt/usb'):raise RuntimeError('USB unmounted')
    BASE.mkdir(exist_ok=True);selected={};coverage=[]
    prefixes=set()
    for target in TARGETS:
        u=urllib.parse.urlsplit('https://'+target);host=u.hostname
        for h in {host,host.removeprefix('www.')}:
            prefixes.add(','.join(reversed(h.split('.')))+')'+(u.path or '/'))
    for collection in COLLECTIONS:
        out=BASE/collection;out.mkdir(exist_ok=True)
        cluster=out/'cluster.idx.gz';url=f'https://data.commoncrawl.org/cc-index/collections/{collection}/indexes/cluster.idx'
        if cluster.exists():data=gzip.decompress(cluster.read_bytes())
        else:
            data=get(url);cluster.write_bytes(gzip.compress(data,compresslevel=3))
        keys=[];descriptors=[]
        for line in data.decode('utf8','replace').splitlines():
            fields=line.split('\t')
            if len(fields)<4:continue
            keys.append(fields[0]);descriptors.append((fields[1],int(fields[2]),int(fields[3])))
        wanted=set()
        for prefix in prefixes:
            start=max(0,bisect.bisect_right(keys,prefix)-1);end=bisect.bisect_left(keys,prefix+'\uffff')
            wanted.update(descriptors[start:end])
        print(json.dumps(dict(collection=collection,state='public_index_blocks_planned',cluster_bytes=len(data),blocks=len(wanted))),flush=True)
        rows=0;kept=0;counts=collections.Counter()
        for i,(filename,offset,length) in enumerate(sorted(wanted)):
            path=out/f'block_{filename}_{offset}_{length}.gz'
            if path.exists():compressed=path.read_bytes()
            else:
                compressed=get(f'https://data.commoncrawl.org/cc-index/collections/{collection}/indexes/{filename}',offset,length)
                path.write_bytes(compressed)
            for line in gzip.decompress(compressed).splitlines():
                try:
                    key,stamp,body=line.decode('utf8','replace').split(' ',2);row=json.loads(body)
                except (ValueError,UnicodeError):continue
                rows+=1
                if str(row.get('status'))!='200' or row.get('mime') not in ('text/html','application/xhtml+xml'):continue
                if not relevant(row):continue
                if not all(row.get(k) for k in ['filename','offset','length']):continue
                row.update(collection=collection,timestamp=stamp,capture_before_nov2008=stamp<'20081101000000')
                selected[(row['filename'],str(row['offset']),str(row['length']))]=row
                kept+=1;counts[urllib.parse.urlsplit(row['url']).hostname]+=1
        coverage.append(dict(collection=collection,cluster_url=url,cluster_sha256=hashlib.sha256(data).hexdigest(),
                             blocks=len(wanted),examined_index_rows=rows,selected_records=kept,hosts=dict(counts)))
        print(json.dumps(coverage[-1]),flush=True)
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
    result=dict(state='planned',coverage=coverage,selected_records=len(selected),
                captures_before_nov2008=sum(r['capture_before_nov2008'] for r in selected.values()),
                ranges=len(jobs),bytes=sum(j['bytes'] for j in jobs),jobs=jobs,
                limits='Independent public Common Crawl ARC/WARC copies. Capture date is distinct from post date; only captures before November 2008 prove availability before that cutoff. Profile URLs excluded; not a full-forum completeness guarantee.')
    (BASE/'plan.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k not in ('jobs','coverage')}),flush=True)


if __name__=='__main__':main()
