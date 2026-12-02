"""Resumable, checksum-verified acquisition from an explicit public-data plan."""
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import shutil
import threading
import time
import urllib.error
import urllib.request

BASE=Path('/mnt/usb/satoshis_data/algorithm_data_expansion')
LOCK=threading.Lock()
BLOCKED=set()


def download(row):
    kind=row['kind'];dest=BASE/row['path'];dest.parent.mkdir(parents=True,exist_ok=True)
    receipt=dest.with_name(dest.name+'.receipt.json')
    if receipt.exists() and dest.exists():
        old=json.loads(receipt.read_text())
        if old.get('status')=='verified' and dest.stat().st_size==row['size']:return old
    block_scope=row.get('block_scope',row['host'])
    with LOCK:
        if row['host'] in BLOCKED or block_scope in BLOCKED:return dict(row,status='source_paused_after_refusal')
    part=dest.with_name(dest.name+'.part')
    expected=row['size'];offset=part.stat().st_size if part.exists() else 0
    sha=hashlib.sha256();md5=hashlib.md5();sha1=hashlib.sha1()
    def update(block):sha.update(block);md5.update(block);sha1.update(block)
    if dest.exists() and dest.stat().st_size!=expected:raise RuntimeError('Preserving unexpected existing final file')
    if not dest.exists():
        if offset>expected:raise RuntimeError('Preserving oversized partial file')
        if shutil.disk_usage(BASE).free < expected-offset+15*1024**3:raise RuntimeError('Space reserve would be exhausted')
        if offset:
            prefix_bytes=0
            with part.open('rb') as f:
                while block:=f.read(8*1024**2):update(block);prefix_bytes+=len(block)
            offset=prefix_bytes
            if offset>expected:raise RuntimeError('Existing partial content exceeds expected size')
        attempts=0
        while offset<expected:
            attempts+=1
            if attempts>16:raise RuntimeError('Transfer repeatedly interrupted; partial preserved')
            before=offset
            headers={'User-Agent':'satoshi-research/1.0','Accept-Encoding':'identity'}
            if offset:headers['Range']=f'bytes={offset}-'
            try:
                with urllib.request.urlopen(urllib.request.Request(row['url'],headers=headers),timeout=90) as response:
                    if offset and (response.status!=206 or not response.headers.get('Content-Range','').startswith(f'bytes {offset}-')):
                        raise RuntimeError('Resume range was not honored; partial preserved')
                    with part.open('ab' if offset else 'wb') as f:
                        while block:=response.read(4*1024**2):
                            if offset+len(block)>expected:raise RuntimeError('Response larger than manifest')
                            if f.write(block)!=len(block):raise RuntimeError('Short filesystem write')
                            update(block);offset+=len(block)
            except urllib.error.HTTPError as exc:
                if exc.code in (401,403,429):
                    with LOCK:BLOCKED.add(row['host'] if exc.code==429 else block_scope)
                raise
            if offset<expected:
                if offset==before:raise RuntimeError('No progress; partial preserved')
                print(json.dumps(dict(path=row['path'],state='resuming_interrupted_response',bytes=offset,expected=expected)),flush=True)
                time.sleep(1)
        if offset!=expected:raise RuntimeError('Short download; partial preserved')
    else:
        with dest.open('rb') as f:
            while block:=f.read(8*1024**2):update(block)
    hashes=dict(sha256=sha.hexdigest(),md5=md5.hexdigest(),sha1=sha1.hexdigest())
    for key,expected_hash in row.get('hashes',{}).items():
        if expected_hash and hashes[key]!=expected_hash:raise RuntimeError(key+' mismatch; file preserved')
    if not dest.exists():part.replace(dest)
    result=dict(row,status='verified',local_path=str(dest),observed_hashes=hashes,
                verified_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()))
    receipt.write_text(json.dumps(result,indent=2))
    with LOCK:
        with (BASE/'download_events.jsonl').open('a') as f:f.write(json.dumps(result)+'\n')
        print(json.dumps(dict(kind=kind,path=row['path'],bytes=row['size'],status='verified')),flush=True)
    return result


def main():
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('plan');parser.add_argument('--workers',type=int,default=4)
    args=parser.parse_args()
    if not os.path.ismount('/mnt/usb'):raise RuntimeError('USB is unmounted')
    plan=json.loads(Path(args.plan).read_text());rows=plan['files']
    remaining=sum(r['size'] for r in rows if not (BASE/r['path']).exists())
    if remaining+15*1024**3>shutil.disk_usage(BASE).free:raise RuntimeError('Plan exceeds available external-disk space')
    results=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futures={ex.submit(download,r):r for r in rows}
        for fut in concurrent.futures.as_completed(futures):
            row=futures[fut]
            try:r=fut.result()
            except Exception as exc:
                r=dict(row,status='failed',error=repr(exc));print(json.dumps(r),flush=True)
                with LOCK:
                    with (BASE/'download_failures.jsonl').open('a') as f:f.write(json.dumps(r)+'\n')
            results.append(r)
    summary=dict(state='complete' if all(r['status']=='verified' for r in results) else 'partial',
                 verified=sum(r['status']=='verified' for r in results),planned=len(rows),
                 verified_bytes=sum(r['size'] for r in results if r['status']=='verified'),
                 blocked_hosts=sorted(BLOCKED),results=results)
    target=Path(args.plan).with_suffix('.results.json');target.write_text(json.dumps(summary,indent=2))
    print(json.dumps({k:v for k,v in summary.items() if k!='results'}),flush=True)
    if summary['state']!='complete':raise SystemExit(1)


if __name__=='__main__':main()
