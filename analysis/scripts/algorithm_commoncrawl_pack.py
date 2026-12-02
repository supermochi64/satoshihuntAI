"""Retrieve independently public ARC captures into sequential, indexed data packs."""
import argparse
import base64
import collections
import concurrent.futures
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import threading
import time
import signal
from datetime import datetime,timezone

import requests
import urllib3

BASE=Path('/mnt/usb/satoshis_data/algorithm_data_expansion/commoncrawl_offline')
LOCAL=threading.local();STOP=threading.Event();STOP_REASON='operator requested stop'
UA='satoshi-research/1.0'
RATE_LOCK=threading.Lock();NEXT_REQUEST=0.;INTERVAL=0.


def halt(reason):
    global STOP_REASON
    STOP_REASON=reason;STOP.set()


def session():
    if not hasattr(LOCAL,'client'):
        LOCAL.client=requests.Session();LOCAL.client.headers.update({'User-Agent':UA,'Accept-Encoding':'identity'})
    return LOCAL.client


def fetch(job):
    global NEXT_REQUEST
    data=bytearray();expected=job['end']-job['start']+1
    for attempt in range(6):
        if STOP.is_set():raise RuntimeError('Paused: '+STOP_REASON)
        start=job['start']+len(data)
        try:
            with RATE_LOCK:
                if STOP.wait(max(0,NEXT_REQUEST-time.monotonic())):raise RuntimeError('Paused: '+STOP_REASON)
                NEXT_REQUEST=time.monotonic()+INTERVAL
            with session().get('https://data.commoncrawl.org/'+job['source'],
                headers={'Range':f'bytes={start}-{job["end"]}'},stream=True,timeout=(20,90)) as response:
                if response.status_code in (401,403,429):halt('explicit public host refusal '+str(response.status_code));response.raise_for_status()
                if response.status_code in (502,503,504):
                    if response.status_code==503 and b'<Code>SlowDown</Code>' in response.content:
                        halt('HTTP 503 SlowDown: reduce request rate; collection stopped for review')
                        response.raise_for_status()
                    required=response.headers.get('Retry-After','');delay=max(5*2**attempt,int(required) if required.isdigit() else 0)
                    if attempt==5:response.raise_for_status()
                    STOP.wait(delay);continue
                response.raise_for_status()
                if response.status_code!=206 or not response.headers.get('Content-Range','').startswith(f'bytes {start}-'):
                    raise RuntimeError('Public server did not honor exact range start')
                while block:=response.raw.read(65536,decode_content=False):
                    data.extend(block)
                    if len(data)>expected:raise RuntimeError('Range exceeded indexed length')
        except (requests.exceptions.ConnectionError,requests.exceptions.Timeout,urllib3.exceptions.ProtocolError,urllib3.exceptions.ReadTimeoutError) as exc:
            if attempt==5:raise
        if len(data)==expected:return job,bytes(data)
        time.sleep(1)
    raise RuntimeError('Public range repeatedly interrupted')


def digest(raw):
    if raw.startswith(b'WARC/'):
        wh,rest=raw.split(b'\r\n\r\n',1)
        headers={k.lower():v.strip() for k,v in (line.split(b':',1) for line in wh.splitlines()[1:] if b':' in line)}
        block=rest[:int(headers[b'content-length'])]
    else:
        first,rest=raw.split(b'\n',1);length=int(first.rsplit(b' ',1)[1]);block=rest[:length]
        if len(block)!=length:raise RuntimeError('ARC record shorter than declared length')
    _,body=block.split(b'\r\n\r\n',1)
    return base64.b32encode(hashlib.sha1(body).digest()).decode().rstrip('=')


def main():
    global INTERVAL
    signal.signal(signal.SIGTERM,lambda *_:halt('operator requested stop'))
    parser=argparse.ArgumentParser();parser.add_argument('--collection',action='append',required=True)
    parser.add_argument('--name',required=True);parser.add_argument('--workers',type=int,default=3)
    parser.add_argument('--reuse-dir',action='append',default=[])
    parser.add_argument('--interval',type=float,default=1.)
    parser.add_argument('--not-before',help='UTC ISO timestamp for a deliberate cooldown before any network request')
    args=parser.parse_args()
    INTERVAL=max(0.,args.interval)
    if args.not_before:
        until=datetime.fromisoformat(args.not_before).replace(tzinfo=timezone.utc).timestamp()
        while time.time()<until:
            if STOP.wait(min(30,until-time.time())):return
    if not os.path.ismount('/mnt/usb'):raise RuntimeError('USB unmounted')
    spec=importlib.util.spec_from_file_location('cc_catalog',Path(__file__).with_name('algorithm_commoncrawl_offline.py'))
    catalog=importlib.util.module_from_spec(spec);spec.loader.exec_module(catalog)
    out=BASE/args.name;out.mkdir(exist_ok=True);records={}
    for collection in args.collection:
        for path in (BASE/collection).glob('block_*.gz'):
            for line in gzip.decompress(path.read_bytes()).splitlines():
                try:key,stamp,body=line.decode('utf8','replace').split(' ',2);row=json.loads(body)
                except (ValueError,UnicodeError):continue
                if str(row.get('status'))!='200' or row.get('mime') not in ('text/html','application/xhtml+xml') or not catalog.relevant(row):continue
                if not all(row.get(k) for k in ['filename','offset','length']):continue
                record=dict(row,collection=collection,timestamp=stamp,capture_before_nov2008=stamp<'20081101000000')
                record['record_key']=hashlib.sha256(f'{row["filename"]}:{row["offset"]}:{row["length"]}'.encode()).hexdigest()
                records[record['record_key']]=record
    done=set();prior=[]
    for source_dir in [out]+[BASE/name for name in args.reuse_dir]:
        for path in source_dir.glob('records_*.jsonl'):
            with path.open() as f:
                for line in f:
                    try:r=json.loads(line)
                    except ValueError:continue
                    pack_path=source_dir/r['pack']
                    if r['record_key'] in records and pack_path.exists() and pack_path.stat().st_size>=r['pack_offset']+r['compressed_bytes']:
                        r['pack']=os.path.relpath(pack_path,out);done.add(r['record_key']);prior.append(r)
    if args.reuse_dir:
        (out/'reused_records.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in prior))
    pending=[r for key,r in records.items() if key not in done]
    groups=collections.defaultdict(list)
    for row in pending:groups[row['filename']].append(row)
    jobs=[]
    for source,rs in sorted(groups.items()):
        rs.sort(key=lambda r:int(r['offset']));job=None;payload=0
        for r in rs:
            start=int(r['offset']);end=start+int(r['length'])-1
            if job is not None and (end-job['start']+1>32*1024**2 or start-job['end']>128*1024 or end-job['start']+1>1.6*(payload+int(r['length']))):
                jobs.append(job);job=None;payload=0
            if job is None:job=dict(source=source,start=start,end=end,records=[])
            job['end']=end;job['records'].append(r);payload+=int(r['length'])
        if job:jobs.append(job)
    total=sum(j['end']-j['start']+1 for j in jobs)
    jobs.sort(key=lambda j:min(r['timestamp'] for r in j['records']))
    if total>20*1024**3:raise RuntimeError('Inspect unexpectedly large packed-capture plan')
    summary=dict(state='planned',collections=args.collection,selected_records=len(records),already_saved=len(done),
                 pending_records=len(pending),range_requests=len(jobs),network_bytes_planned=total,
                 captures_before_nov2008=sum(r['capture_before_nov2008'] for r in records.values()),
                 hosts=dict(collections.Counter(__import__('urllib.parse',fromlist=['urlsplit']).urlsplit(r['url']).hostname for r in records.values())))
    (out/'plan_summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary),flush=True)
    numbers=[int(p.stem.split('_')[1]) for p in out.glob('pack_*.bin')];number=max(numbers,default=-1)+1
    pack_name=f'pack_{number:04d}.bin';pack=(out/pack_name).open('wb',buffering=4*1024**2)
    ledger=(out/f'records_{number:04d}.jsonl').open('w',buffering=1024**2)
    counts=collections.Counter();failures=[];saved=[]
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
            iterator=iter(jobs);futures={}
            def enqueue():
                if STOP.is_set():return
                job=next(iterator,None)
                if job is not None:futures[ex.submit(fetch,job)]=job
            for _ in range(args.workers*2):enqueue()
            while futures:
                future=next(iter(concurrent.futures.wait(futures,return_when=concurrent.futures.FIRST_COMPLETED).done))
                job=futures.pop(future)
                enqueue()
                try:_,data=future.result()
                except Exception as exc:
                    failures.append(dict(source=job['source'],start=job['start'],end=job['end'],error=repr(exc)))
                    if len(failures)<=10:print(json.dumps(failures[-1]),flush=True)
                    continue
                for r in job['records']:
                    offset=int(r['offset'])-job['start'];length=int(r['length']);compressed=data[offset:offset+length]
                    if len(compressed)!=length:raise RuntimeError('Indexed response outside range')
                    crc_ok=False;actual=None;error=None
                    try:actual=digest(gzip.decompress(compressed));crc_ok=True
                    except Exception as exc:error=repr(exc)
                    expected=str(r.get('digest','')).removeprefix('sha1:')
                    match=crc_ok and actual==expected
                    if pack.tell()+length>1024**3:
                        pack.close();number+=1;pack_name=f'pack_{number:04d}.bin';pack=(out/pack_name).open('wb',buffering=4*1024**2)
                    entry=dict(r,pack=pack_name,pack_offset=pack.tell(),compressed_bytes=length,
                               compressed_sha256=hashlib.sha256(compressed).hexdigest(),gzip_and_structure_ok=crc_ok,
                               observed_payload_sha1=actual,index_digest_matches=match,verification_error=error)
                    pack.write(compressed);ledger.write(json.dumps(entry)+'\n');saved.append(entry)
                    counts['saved']+=1;counts['index_digest_matches']+=match;counts['needs_review']+=not match
                if counts['saved']%100<len(job['records']):
                    pack.flush();ledger.flush();print(json.dumps(dict(counts)),flush=True)
                if STOP.is_set():
                    for queued in futures:queued.cancel()
    finally:pack.close();ledger.close()
    all_records={r['record_key']:r for r in prior+saved}
    result=dict(state='complete' if set(records)<=set(all_records) else 'partial',selected_records=len(records),
                saved_records=len(set(records)&set(all_records)),index_digest_matches=sum(r.get('index_digest_matches',False) for r in all_records.values()),
                captures_before_nov2008=sum(r.get('capture_before_nov2008',False) for r in all_records.values()),
                range_failures=len(failures),failures=failures,
                stop_reason=STOP_REASON if STOP.is_set() else None,
                limits='Selected public archive responses, not distinct forum posts or site-completeness proof. Only selected records are packed; profile URLs and unselected gaps are not retained. Publication dates require separate parsing.')
    (out/'summary.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k!='failures'}),flush=True)
    if result['state']!='complete':raise SystemExit(1)


if __name__=='__main__':main()
