"""Download the public Figshare v1 BitcoinTalk scrape onto the mounted box USB."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import time
import urllib.request

BASE = Path('/mnt/usb/satoshis_data/bitcointalk_bulk')
UA = 'satoshi-research/1.0'
META = 'https://api.figshare.com/v2/articles/26305093/versions/1'


def save(name, obj):
    target = BASE / name
    temp = target.with_suffix(target.suffix + '.tmp')
    temp.write_text(json.dumps(obj, indent=2))
    temp.replace(target)


def main():
    if not os.path.ismount('/mnt/usb'):
        raise RuntimeError('External disk is not mounted')
    BASE.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(META, headers={'User-Agent': UA}), timeout=30) as r:
        meta = json.load(r)
    save('figshare_v1_metadata.json', meta)
    item = next(f for f in meta['files'] if f['name'] == 'BitcoinTalkThreads.tar.gz')
    target = BASE / item['name']
    partial = target.with_name(target.name + '.part')
    expected = item['size']
    if target.exists():
        if target.stat().st_size != expected:
            raise RuntimeError('Existing final archive has unexpected size; preserving it')
    else:
        offset = partial.stat().st_size if partial.exists() else 0
        if offset > expected:
            raise RuntimeError('Partial file is larger than advertised; preserving it')
        if shutil.disk_usage(BASE).free < expected - offset + 10 * 1024**3:
            raise RuntimeError('Insufficient free space')
        headers = {'User-Agent': UA, 'Accept-Encoding': 'identity'}
        if offset:
            headers['Range'] = f'bytes={offset}-'
        started = time.monotonic()
        if offset < expected:
            with urllib.request.urlopen(urllib.request.Request(item['download_url'], headers=headers), timeout=60) as r:
                if offset and (r.status != 206 or not r.headers.get('Content-Range', '').startswith(f'bytes {offset}-')):
                    raise RuntimeError('Server did not honor resume range; preserving partial file')
                final_url = r.url
                save('download_response.json', dict(url=item['download_url'], final_url=final_url,
                     status=r.status, content_type=r.headers.get('Content-Type'),
                     content_range=r.headers.get('Content-Range'), offset=offset))
                received = offset
                last_report = 0
                with partial.open('ab' if offset else 'wb') as f:
                    while block := r.read(1024**2):
                        if received + len(block) > expected:
                            raise RuntimeError('Response exceeds advertised size')
                        f.write(block)
                        received += len(block)
                        elapsed = time.monotonic() - started
                        if elapsed - last_report >= 15:
                            status = dict(state='downloading', bytes=received, expected_bytes=expected,
                                          new_bytes_per_second=round((received-offset)/max(elapsed, 1)))
                            save('download_status.json', status)
                            print(json.dumps(status), flush=True)
                            last_report = elapsed
        if partial.stat().st_size != expected:
            raise RuntimeError('Incomplete response; partial archive preserved for resume')
        # Validate before giving the file its final name.
        md5, sha = hashlib.md5(), hashlib.sha256()
        with partial.open('rb') as f:
            while block := f.read(8 * 1024**2):
                md5.update(block); sha.update(block)
        if md5.hexdigest() != item['computed_md5']:
            raise RuntimeError('MD5 mismatch; preserving partial file')
        partial.replace(target)
    md5, sha = hashlib.md5(), hashlib.sha256()
    with target.open('rb') as f:
        while block := f.read(8 * 1024**2):
            md5.update(block); sha.update(block)
    if md5.hexdigest() != item['computed_md5']:
        raise RuntimeError('Final MD5 mismatch')
    status = dict(state='verified', source_metadata=META, url=item['download_url'],
                  path=str(target), bytes=target.stat().st_size, md5=md5.hexdigest(),
                  expected_md5=item['computed_md5'], sha256=sha.hexdigest(),
                  source_license=meta.get('license'), source_claim_messages=14067713,
                  source_claim_threads=546440,
                  coverage='Publisher claims only; run coverage audit for observed dates and counts')
    save('download_status.json', status)
    print(json.dumps(status), flush=True)


if __name__ == '__main__':
    main()
