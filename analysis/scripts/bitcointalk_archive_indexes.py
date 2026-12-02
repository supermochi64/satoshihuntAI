"""Acquire public crawl indexes, then inventory topic pages without profile scraping."""
import concurrent.futures
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import urllib.parse
import urllib.request

BASE = Path('/mnt/usb/satoshis_data/bitcointalk_bulk')
ITEMS = ['warc_home-grab-grabs-_bitcointalk_org-all_20171023',
         'warc_mnt-secondary-grabs-_bitcointalk_org_20171211']


def run(item):
    meta = json.loads((BASE / (item + '.metadata.json')).read_text())
    info = next(f for f in meta['files'] if f.get('format') == 'Item CDX Index')
    target = BASE / info['name']
    if not target.exists():
        url = 'https://archive.org/download/' + item + '/' + urllib.parse.quote(info['name'])
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent':'satoshi-research/1.0'}), timeout=60) as r:
            with target.with_name(target.name + '.part').open('wb') as f:
                while block := r.read(1024**2): f.write(block)
        target.with_name(target.name + '.part').replace(target)
    md5 = hashlib.md5()
    with target.open('rb') as f:
        while block := f.read(1024**2): md5.update(block)
    assert target.stat().st_size == int(info['size']) and md5.hexdigest() == info['md5']
    counts = dict(index_rows=0, topic_rows=0, low_topic_rows=0)
    topics, low_topics = set(), set()
    header = None
    # The low-ID cut is only a discovery heuristic, never a publication-date assertion.
    with gzip.open(target, 'rt', errors='replace') as f, gzip.open(BASE / (item + '.low_topics.jsonl.gz'), 'wt') as out:
        for line in f:
            fields = line.split()
            if not fields: continue
            if fields[0] == 'CDX':
                header = fields[1:]
                continue
            counts['index_rows'] += 1
            if header is None or len(fields) != len(header): continue
            row = dict(zip(header, fields))
            url = urllib.parse.unquote(row.get('a', ''))
            match = re.search(r'[?;&]topic=(\d+)(?:[.;&#]|$)', url)
            if not match: continue
            counts['topic_rows'] += 1
            topic = int(match[1]); topics.add(topic)
            if topic <= 200000 and row.get('s') == '200':
                counts['low_topic_rows'] += 1; low_topics.add(topic)
                out.write(json.dumps(dict(item=item, topic_id=topic, cdx=row)) + '\n')
    result = dict(item=item, path=str(target), bytes=target.stat().st_size,
                  md5=md5.hexdigest(), checksum_verified=True, cdx_header=header,
                  counts=counts, distinct_topic_ids=len(topics),
                  distinct_successful_low_topic_ids=len(low_topics),
                  limits='Topic ID <=200000 is a discovery heuristic; capture dates are 2017, not post dates.')
    (BASE / (item + '.index_summary.json')).write_text(json.dumps(result, indent=2))
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    if not os.path.ismount('/mnt/usb'): raise RuntimeError('USB disk is unmounted')
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
        list(ex.map(run, ITEMS))
