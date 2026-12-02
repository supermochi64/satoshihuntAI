"""Preserve original build discussions around the Boost 1.37 release."""
import hashlib
import json
import re
import time
import urllib.request
from datetime import datetime, timezone
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'corpus/population/boost_build_window_2008'
UA = 'satoshi-research/1.0'
TOPIC = re.compile(r'VC\+?\+?\s*6|VC6|VS6|Visual\s*(?:C\+\+|Studio)\s*6|mingw|1[._]37|MSVC', re.I)

def fetch(url, name):
    path = OUT / name
    try:
        if not path.exists():
            time.sleep(3)
            request = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(request, timeout=45) as response:
                data = response.read()
            path.write_bytes(data)
        data = path.read_bytes()
        return {'url': url, 'path': str(path.relative_to(ROOT)), 'bytes': len(data),
                'sha256': hashlib.sha256(data).hexdigest(), 'status': 'downloaded'}, data
    except Exception as exc:
        return {'url': url, 'status': 'failed', 'error': repr(exc)}, b''

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    targets = {}
    for month in ('10', '11', '12'):
        base = f'https://listarchives.boost.org/boost-users/2008/{month}/'
        row, data = fetch(base, f'2008_{month}_index.html')
        rows.append(row)
        for href, title in re.findall(rb'<a href="([^"]+)"><strong>(.*?)</strong></a>', data, re.S):
            title = unescape(re.sub('<[^>]+>', '', title.decode('utf-8', 'replace')))
            href = href.decode('utf-8', 'replace')
            if TOPIC.search(title) and re.fullmatch(r'\d+\.php', href):
                targets[base + href] = (f'2008_{month}_{href[:-4]}.html', title)
    for number, (url, (name, title)) in enumerate(sorted(targets.items()), 1):
        row, _ = fetch(url, name)
        row['thread_title'] = title
        rows.append(row)
        print(number, len(targets), row['status'], title, flush=True)
    (OUT / 'manifest.jsonl').write_text(''.join(json.dumps(r, sort_keys=True) + '\n' for r in rows))
    summary = {'generated_at': datetime.now(timezone.utc).isoformat(),
               'scope': 'Boost.Users Oct-Dec 2008 index titles matching VC6/VS6/MSVC/MinGW/1.37',
               'selected_messages': len(targets), 'downloaded': sum(r['status']=='downloaded' for r in rows),
               'failures': [r for r in rows if r['status']=='failed'],
               'bytes': sum(r.get('bytes', 0) for r in rows)}
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary), flush=True)

if __name__ == '__main__':
    main()
