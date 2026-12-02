"""Export the already-held public BitcoinTalk 2013–2014 records without refetching."""
import collections
import gzip
import hashlib
import json
import os
from pathlib import Path
import tarfile

BASE=Path('/mnt/usb/satoshis_data/algorithm_data_expansion')
SRC=Path('/mnt/usb/satoshis_data/bitcointalk_bulk/BitcoinTalkThreads.tar.gz')


def main():
    if not os.path.ismount('/mnt/usb'):raise RuntimeError('USB unmounted')
    out=BASE/'bitcointalk_2013_2014';out.mkdir(exist_ok=True)
    if (out/'summary.json').exists():raise RuntimeError('Completed exports already exist')
    paths={str(y):out/f'posts_{y}.jsonl.gz' for y in (2013,2014)}
    if any(p.exists() for p in paths.values()):raise RuntimeError('Preserving existing exports')
    files={y:gzip.open(p.with_name(p.name+'.part'),'wt',encoding='utf8',compresslevel=3) for y,p in paths.items()}
    counts=collections.Counter();authors={y:set() for y in paths};bad=[]
    try:
        with tarfile.open(SRC,'r|gz') as archive:
            for m in archive:
                if not m.isfile() or not m.name.endswith('.json'):continue
                if m.size>256*1024**2:raise RuntimeError('Unexpected oversized source member')
                try:d=json.load(archive.extractfile(m))
                except (ValueError,UnicodeError):bad.append(m.name);continue
                for key,post in d.items():
                    if not isinstance(post,dict) or 'message' not in post:continue
                    date=str(post.get('date',''));year=date[:4]
                    if year not in files:continue
                    record=dict(source='figshare:26305093.v1:48130462',archive_member=m.name,
                                thread_id=str(d.get('thread_number',Path(m.name).stem)),source_position=str(key),
                                author_handle=post.get('poster'),author_id=post.get('poster_id'),datetime_source=date,
                                title=d.get('title'),text=post['message'],source_url=d.get('thread_url'),
                                text_format='as supplied by dataset; publisher preprocessing may alter quotes and whitespace')
                    files[year].write(json.dumps(record,ensure_ascii=False)+'\n');counts[year]+=1
                    authors[year].add(str(post.get('poster_id','')))
    finally:
        for f in files.values():f.close()
    results={}
    for y,p in paths.items():
        p.with_name(p.name+'.part').replace(p);h=hashlib.sha256()
        with p.open('rb') as f:
            while b:=f.read(8*1024**2):h.update(b)
        results[y]=dict(posts=counts[y],distinct_author_ids=len(authors[y]),path=str(p),bytes=p.stat().st_size,sha256=h.hexdigest())
    assert counts['2013']==1194976 and counts['2014']==1566165
    summary=dict(state='complete',years=results,source=str(SRC),non_json_members=bad,
                 limits='Publisher scrape; source clock and visible-text preprocessing retained; no cross-site identity links inferred.')
    (out/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary),flush=True)


if __name__=='__main__':main()
