"""Polite bulk downloader for population harvesting (pop_* scripts).

usage: pop_fetch_urls.py <url_list_file> <dest_dir> [--delay 1.0] [--workers 1]

url_list_file: one entry per line, either "<url>" or "<url>\t<filename>".
Files are cached (skipped if already present). 404/410 -> empty marker file "<name>.404".
On 429/503/403 the global pause doubles (starting at 60 s) and the request is retried;
after 6 consecutive throttles the run aborts. Downloads are untrusted data and only stored.
"""
import argparse
import hashlib
import re
import sys
import threading
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

UA = ('Mozilla/5.0 (X11; Linux x86_64) research-stylometry-bot/1.0 '
      '(academic authorship study; polite, rate-limited)')

lock = threading.Lock()
state = {'next': 0.0, 'pause': 0.0, 'throttles': 0, 'done': 0, 'err': 0}


def fname_for(url):
    u = urllib.parse.urlparse(url)
    base = re.sub(r'[^A-Za-z0-9._-]+', '_', u.path + ('_' + u.query if u.query else ''))[-120:]
    return base + '_' + hashlib.md5(url.encode()).hexdigest()[:8]


def wait_turn(delay):
    while True:
        with lock:
            now = time.time()
            t = max(state['next'], state['pause'])
            if now >= t:
                state['next'] = now + delay
                return
        time.sleep(min(1.0, max(0.05, t - now)))


def get_one(sess, url, dest, delay):
    if dest.exists() or dest.with_name(dest.name + '.404').exists():
        return 'cached'
    last = ''
    for attempt in range(8):
        wait_turn(delay)
        try:
            r = sess.get(url, timeout=90)
        except requests.RequestException as e:
            time.sleep(15 * (attempt + 1))
            last = str(e)
            continue
        if r.status_code == 200:
            tmp = dest.with_name(dest.name + '.part')
            tmp.write_bytes(r.content)
            tmp.rename(dest)
            with lock:
                state['throttles'] = 0
            return 'ok'
        if r.status_code in (404, 410):
            dest.with_name(dest.name + '.404').write_bytes(b'')
            return '404'
        if r.status_code in (429, 503, 403, 502, 504, 520, 522, 524):
            with lock:
                state['throttles'] += 1
                p = 60 * (2 ** min(state['throttles'] - 1, 4))
                state['pause'] = time.time() + p
                if state['throttles'] > 6:
                    print('ABORT: repeated throttling', r.status_code, url, flush=True)
                    raise SystemExit(2)
            print('throttled', r.status_code, url, 'pause', p, flush=True)
            continue
        last = f'HTTP {r.status_code}'
        time.sleep(5)
    print('FAIL', url, last, flush=True)
    with lock:
        state['err'] += 1
    return 'fail'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('listfile')
    ap.add_argument('dest')
    ap.add_argument('--delay', type=float, default=1.0)
    ap.add_argument('--workers', type=int, default=1)
    a = ap.parse_args()
    dest = Path(a.dest)
    dest.mkdir(parents=True, exist_ok=True)
    items = []
    for ln in open(a.listfile):
        ln = ln.rstrip('\n')
        if not ln.strip():
            continue
        url, _, fn = ln.partition('\t')
        items.append((url, fn or fname_for(url)))
    sess = requests.Session()
    sess.headers['User-Agent'] = UA
    t0 = time.time()

    def job(it):
        res = get_one(sess, it[0], dest / it[1], a.delay)
        with lock:
            state['done'] += 1
            if state['done'] % 200 == 0:
                print(f"{state['done']}/{len(items)} {time.time() - t0:.0f}s err={state['err']}", flush=True)
        return res

    with ThreadPoolExecutor(a.workers) as ex:
        res = list(ex.map(job, items))
    from collections import Counter
    print('finished', Counter(res), flush=True)


if __name__ == '__main__':
    main()
