"""Verify indexed WARC response records and preserve their local byte locators."""
import base64
import bisect
import collections
import gzip
import hashlib
import json
import os
from pathlib import Path

BASE = Path('/mnt/usb/satoshis_data/bitcointalk_bulk')
ITEM = 'warc_mnt-secondary-grabs-_bitcointalk_org_20171211'
OUT = BASE / 'early_topic_warc'


def sha1(data):
    return base64.b32encode(hashlib.sha1(data).digest()).decode().rstrip('=')


def main():
    if not os.path.ismount('/mnt/usb'): raise RuntimeError('USB disk is unmounted')
    if json.loads((OUT / 'summary.json').read_text())['state'] != 'complete':
        raise RuntimeError('Range acquisition must finish first')
    jobs = json.loads((OUT / 'plan.json').read_text())['jobs']
    by_source = collections.defaultdict(list)
    for j in jobs: by_source[j['source']].append(j)
    for v in by_source.values(): v.sort(key=lambda j:j['start'])
    starts = {s:[j['start'] for j in js] for s,js in by_source.items()}
    files = {j['filename']:(OUT/j['filename']).open('rb') for j in jobs}
    counts = collections.Counter(); topics=set(); capture_bounds=[None,None]
    try:
        with gzip.open(BASE / (ITEM+'.low_topics.jsonl.gz'), 'rt') as index, gzip.open(OUT/'record_locators.jsonl.gz', 'wt') as output:
            for line in index:
                r=json.loads(line); c=r['cdx']; source=c['g']; offset=int(c['V']); size=int(c['S'])
                j=by_source[source][bisect.bisect_right(starts[source],offset)-1]
                if not (j['start']<=offset and offset+size-1<=j['end']):
                    raise RuntimeError('Indexed response is outside saved ranges')
                f=files[j['filename']];f.seek(offset-j['start']);compressed=f.read(size)
                raw=gzip.decompress(compressed)
                wh, remainder=raw.split(b'\r\n\r\n',1)
                headers={k.lower():v.strip() for k,v in
                         (l.split(':',1) for l in wh.decode('latin1').splitlines()[1:] if ':' in l)}
                length=int(headers['content-length']);block=remainder[:length]
                assert len(block)==length
                assert 'sha1:'+sha1(block)==headers['warc-block-digest']
                _,body=block.split(b'\r\n\r\n',1)
                # This crawl digests the raw HTTP body, including chunk framing.
                digest=sha1(body)
                assert digest==c['k'] and 'sha1:'+digest==headers['warc-payload-digest']
                assert headers['warc-target-uri']==c['a']
                counts['verified_response_records']+=1;topics.add(r['topic_id'])
                stamp=headers['warc-date']
                if capture_bounds[0] is None or stamp<capture_bounds[0]:capture_bounds[0]=stamp
                if capture_bounds[1] is None or stamp>capture_bounds[1]:capture_bounds[1]=stamp
                output.write(json.dumps(dict(topic_id=r['topic_id'], original_url=c['a'],
                             captured_at=stamp, cdx_payload_sha1=digest, local_range=j['filename'],
                             local_offset=offset-j['start'], compressed_record_bytes=size))+'\n')
                if counts['verified_response_records']%20000==0:print(dict(counts),flush=True)
    finally:
        for f in files.values():f.close()
    summary=dict(state='verified', counts=dict(counts), unique_topic_ids=len(topics),
                 earliest_capture=capture_bounds[0], latest_capture=capture_bounds[1],
                 validation='Every selected gzip response record passed CRC, WARC block SHA1, WARC raw payload SHA1 and independent CDX payload SHA1.',
                 limits='Selected HTTP-200 topic responses, not a post count or full-forum completeness guarantee. Long-topic truncation and error-page content not yet audited.')
    (OUT/'verification_summary.json').write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary),flush=True)


if __name__=='__main__':main()
