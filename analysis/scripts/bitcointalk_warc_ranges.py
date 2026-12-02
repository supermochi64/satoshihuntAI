"""Preserve indexed early-topic WARC records using coalesced public byte ranges."""
import concurrent.futures
import gzip
import hashlib
import json
import os
from pathlib import Path
import threading
import urllib.request

BASE = Path('/mnt/usb/satoshis_data/bitcointalk_bulk')
ITEM = 'warc_mnt-secondary-grabs-_bitcointalk_org_20171211'
OUT = BASE / 'early_topic_warc'
STOP = threading.Event()
LOCK = threading.Lock()


def download(job):
    if STOP.is_set(): return None
    path = OUT / job['filename']
    receipt = path.with_name(path.name + '.receipt.json')
    if receipt.exists() and path.exists():
        saved = json.loads(receipt.read_text())
        if path.stat().st_size == job['bytes']: return saved
        raise RuntimeError('Existing completed range has unexpected size')
    part = path.with_name(path.name + '.part')
    offset = part.stat().st_size if part.exists() else 0
    if offset > job['bytes']: raise RuntimeError('Partial range exceeds expected size')
    if offset < job['bytes']:
        start, end = job['start'] + offset, job['end']
        request = urllib.request.Request(job['url'], headers={
            'User-Agent':'satoshi-research/1.0', 'Accept-Encoding':'identity',
            'Range':f'bytes={start}-{end}'})
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                if response.status != 206 or not response.headers.get('Content-Range','').startswith(f'bytes {start}-{end}/'):
                    raise RuntimeError('Server did not honor the exact requested range')
                written = offset
                with part.open('ab' if offset else 'wb') as f:
                    while block := response.read(1024**2):
                        if STOP.is_set(): return None
                        if written + len(block) > job['bytes']:
                            raise RuntimeError('Range response exceeded expected length')
                        f.write(block); written += len(block)
        except Exception:
            STOP.set()
            raise
    if part.stat().st_size != job['bytes']:
        STOP.set(); raise RuntimeError('Short range response; partial preserved')
    sha = hashlib.sha256()
    with part.open('rb') as f:
        while block := f.read(8 * 1024**2): sha.update(block)
    part.replace(path)
    result = dict(job, path=str(path), sha256=sha.hexdigest(),
                  validation='Exact 206 Content-Range and length; local SHA256. Validate individual records against CDX payload digests separately.')
    receipt.write_text(json.dumps(result, indent=2))
    with LOCK:
        print(json.dumps(dict(saved=path.name, bytes=job['bytes'])), flush=True)
    return result


def main():
    if not os.path.ismount('/mnt/usb'): raise RuntimeError('USB disk is unmounted')
    OUT.mkdir(exist_ok=True)
    by_file = {}
    count = 0
    with gzip.open(BASE / (ITEM + '.low_topics.jsonl.gz'), 'rt') as f:
        for line in f:
            r = json.loads(line); c = r['cdx']
            by_file.setdefault(c['g'], []).append((int(c['V']), int(c['S'])))
            count += 1
    jobs = []
    for source, spans in sorted(by_file.items()):
        spans = sorted(set(spans))
        # Split at complete indexed response-record boundaries, coalescing small gaps.
        start = end = None
        for offset, length in spans:
            last = offset + length - 1
            if start is not None and (last-start+1 > 128*1024**2 or offset-end > 1024**2):
                jobs.append(dict(source=source, start=start, end=end))
                start = None
            if start is None: start = offset
            end = max(end if end is not None else last, last)
        if start is not None: jobs.append(dict(source=source, start=start, end=end))
    for n, job in enumerate(jobs):
        job.update(filename=f'range_{n:03d}.warc.gz', bytes=job['end']-job['start']+1,
                   url='https://archive.org/download/' + job['source'])
    # Collection is deliberately bounded to public topic pages, not profile metadata.
    total = sum(j['bytes'] for j in jobs)
    if total > 4*1024**3: raise RuntimeError('Unexpected range-plan size')
    plan = dict(item=ITEM, indexed_selected_records=count, bytes=total, jobs=jobs,
                selection='Successful public topic pages with topic ID <=200000; ID is not a date guarantee.',
                note='WARC filenames name the collection start; use each record timestamp for actual capture date.')
    (OUT / 'plan.json').write_text(json.dumps(plan, indent=2))
    print(json.dumps(dict(state='planned', jobs=len(jobs), bytes=total, selected_records=count)), flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        results = list(ex.map(download, jobs))
    summary = dict(state='complete' if all(results) else 'interrupted',
                   ranges=len(jobs), saved=sum(r is not None for r in results),
                   bytes=sum(r['bytes'] for r in results if r), indexed_selected_records=count,
                   source_item=ITEM, limits=plan['selection'])
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary), flush=True)


if __name__ == '__main__': main()
