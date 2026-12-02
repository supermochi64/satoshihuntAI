"""Scan every corpus for Bitcoin IRC bootstrap nicknames ('u'/'x' + Base58Check(ip,port)) and decode them.
A valid 4-byte checksum makes accidental matches essentially impossible.  Goal: further sightings of
Satoshi's node IP (68.164.x / Covad) or other early-node IPs, with dates."""
import re, json, glob, hashlib, sqlite3
from concurrent.futures import ProcessPoolExecutor
A = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
RX = re.compile(r'(?<![A-Za-z0-9])([ux][1-9A-HJ-NP-Za-km-z]{13,16})(?![A-Za-z0-9])')
def dec(s):
    n = 0
    for c in s: n = n * 58 + A.index(c)
    b = n.to_bytes((n.bit_length() + 7) // 8, 'big')
    b = b'\x00' * (len(s) - len(s.lstrip('1'))) + b
    if len(b) != 10: return None
    d, k = b[:6], b[6:]
    if hashlib.sha256(hashlib.sha256(d).digest()).digest()[:4] != k: return None
    return '.'.join(map(str, d[:4])), int.from_bytes(d[4:6], 'big')
def scan_text(t):
    out = []
    for m in RX.finditer(t or ''):
        r = dec(m.group(1)[1:])
        if r: out.append((m.group(1), r[0], r[1]))
    return out
def scan_file(f):
    hits = []
    with open(f) as fh:
        for l in fh:
            try: r = json.loads(l)
            except Exception: continue
            for k in ('text', 'clean', 'raw', 'raw_html'):
                for h in scan_text(r.get(k)):
                    hits.append((f.split('/')[-2], r.get('date') or r.get('datetime_utc'), r.get('author') or r.get('poster_name') or r.get('subject'), *h))
    return hits
if __name__ == '__main__':
    files = [f for f in glob.glob('corpus/**/*.jsonl', recursive=True)]
    with ProcessPoolExecutor(6) as ex:
        hits = sorted({h for hs in ex.map(scan_file, files) for h in hs}, key=lambda h: str(h[1]))
    print('valid nick decodes:', len(hits))
    for h in hits: print(' ', h)
    json.dump(hits, open('analysis/results/temporal/irc_nicks.json', 'w'), indent=1)
