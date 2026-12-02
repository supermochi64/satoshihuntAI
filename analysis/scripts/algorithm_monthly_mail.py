"""Preserve every linked pre-2009 Metzdowd mbox, respecting host robots rules."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser

BASE=Path('/mnt/usb/satoshis_data/algorithm_data_expansion')
UA='satoshi-research/1.0'
ROOT='https://www.metzdowd.com/pipermail/cryptography/'


def main():
    if not os.path.ismount('/mnt/usb'):raise RuntimeError('USB unmounted')
    out=BASE/'cryptography_mbox';out.mkdir(exist_ok=True)
    index=(BASE/'metzdowd.discovery.body').read_text()
    links=sorted({m[0] for m in re.findall(r'href=["\x27]((\d{4})-[A-Za-z]+\.txt(?:\.gz)?)',index) if int(m[1])<2009})
    robot=urllib.robotparser.RobotFileParser();robot.set_url('https://www.metzdowd.com/robots.txt')
    try:
        with urllib.request.urlopen(urllib.request.Request(robot.url,headers={'User-Agent':UA}),timeout=30) as r:body=r.read().decode()
        robot.parse(body.splitlines());(out/'robots.txt').write_text(body)
    except urllib.error.HTTPError as exc:
        if exc.code!=404:raise
        robot.parse([])
    results=[]
    for name in links:
        url=urllib.parse.urljoin(ROOT,name);path=out/name
        if not robot.can_fetch(UA,url):
            results.append(dict(url=url,status='robots_disallowed'));continue
        receipt=path.with_name(path.name+'.receipt.json')
        if path.exists() and receipt.exists():results.append(json.loads(receipt.read_text()));continue
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':UA,'Accept-Encoding':'identity'}),timeout=45) as r:
                data=r.read(64*1024**2);headers=dict(r.headers)
            if name.endswith('.gz'):gzip.decompress(data)
            path.write_bytes(data)
            result=dict(url=url,path=str(path),bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),
                        status='saved',gzip_crc_verified=name.endswith('.gz'),
                        server_last_modified=headers.get('Last-Modified'),server_etag=headers.get('ETag'))
            receipt.write_text(json.dumps(result,indent=2));results.append(result)
        except Exception as exc:
            results.append(dict(url=url,status='failed',error=repr(exc)))
            if isinstance(exc,urllib.error.HTTPError) and exc.code in (401,403,429):break
        if len(results)%10==0:print(json.dumps(dict(processed=len(results),planned=len(links))),flush=True)
        time.sleep(max(1.,robot.crawl_delay(UA) or 0))
    summary=dict(planned=len(links),saved=sum(r['status']=='saved' for r in results),results=results,
                 scope='All index-linked pre-2009 files, including the anomalous 1970-January bucket; archive dates are not guaranteed message dates.')
    (out/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps({k:v for k,v in summary.items() if k!='results'}),flush=True)
    if summary['saved']!=summary['planned']:raise SystemExit(1)


if __name__=='__main__':main()
