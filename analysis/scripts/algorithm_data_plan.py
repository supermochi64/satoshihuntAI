"""Resolve the priority public corpus manifests, without private credentials."""
import concurrent.futures
import json
import os
from pathlib import Path
import re
import urllib.request

BASE=Path('/mnt/usb/satoshis_data/algorithm_data_expansion')
UA='satoshi-research/1.0'


def get(url,name):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':UA}),timeout=90) as r:d=json.load(r)
    (BASE/(name+'.metadata.json')).write_text(json.dumps(d,indent=2))
    return d


def main():
    if not os.path.ismount('/mnt/usb'):raise RuntimeError('USB is unmounted')
    BASE.mkdir(exist_ok=True)
    reddit_meta=get('https://huggingface.co/api/datasets/Avni2110/pushshift-reddit','reddit_repo')
    hn_meta=get('https://huggingface.co/api/datasets/open-index/hacker-news','hn_repo_info')
    reddit_rows=json.loads((BASE/'reddit_comments.metadata.json').read_text())
    reddit=[]
    for r in reddit_rows:
        if re.search(r'RC_201[1-4]-\d\d\.zst$',r.get('path','')):
            reddit.append(dict(kind='reddit',host='huggingface',path='reddit_2011_2014/'+Path(r['path']).name,
                url=f"https://huggingface.co/datasets/Avni2110/pushshift-reddit/resolve/{reddit_meta['sha']}/{r['path']}?download=true",
                size=r['size'],hashes={'sha256':r.get('lfs',{}).get('oid')},source_revision=reddit_meta['sha']))
    reddit.sort(key=lambda r:r['path']);assert len(reddit)==48
    def hn(year):
        rows=get(f'https://huggingface.co/api/datasets/open-index/hacker-news/tree/{hn_meta["sha"]}/data/{year}?limit=1000',f'hn_{year}')
        return [dict(kind='hacker_news',host='huggingface',path='hacker_news_2011_2014/'+Path(r['path']).name,
                     url=f'https://huggingface.co/datasets/open-index/hacker-news/resolve/{hn_meta["sha"]}/{r["path"]}?download=true',
                     size=r['size'],hashes={'sha256':r.get('lfs',{}).get('oid')},source_revision=hn_meta['sha'])
                for r in rows if r.get('type')=='file' and r['path'].endswith('.parquet')]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:hns=sum(list(ex.map(hn,range(2011,2015))),[])
    hns.sort(key=lambda r:r['path']);assert len(hns)==48
    meta=json.loads((BASE/'stackexchange.metadata.json').read_text());so=[]
    for name in ['stackoverflow.com-Users.7z','stackoverflow.com-Comments.7z','stackoverflow.com-Posts.7z']:
        r=next(x for x in meta['files'] if x['name']==name)
        so.append(dict(kind='stackoverflow',host='archive.org',path='stackoverflow/'+name,
                       url='https://archive.org/download/stackexchange/'+name,size=int(r['size']),
                       hashes={k:r.get(k) for k in ['md5','sha1']}))
    rows=[]
    # Interleave venues so all four workers do not spend the first hour on Reddit alone.
    for i in range(max(len(reddit),len(hns))):
        if i<len(reddit):rows.append(reddit[i])
        if i<len(hns):rows.append(hns[i])
        if i<len(so):rows.append(so[i])
    plan=dict(files=rows,source='Public HF monthly mirrors and Stack Exchange CC dump',
              bytes=sum(r['size'] for r in rows),counts={k:sum(r['kind']==k for r in rows) for k in ['reddit','hacker_news','stackoverflow']})
    (BASE/'priority_download_plan.json').write_text(json.dumps(plan,indent=2))
    print(json.dumps({k:v for k,v in plan.items() if k!='files'}),flush=True)


if __name__=='__main__':main()
