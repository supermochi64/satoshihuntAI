"""Preserve selected public pre-2009 technical forum discussions."""
import hashlib
import json
import time
import urllib.request
import urllib.robotparser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'corpus/population/codeguru_technical_context'
UA = 'satoshi-research/1.0'
URLS = [
    'https://forums.codeguru.com/showthread.php?465600-Serialization',
    'https://forums.codeguru.com/showthread.php?467357-RESOLVED-Converting-FILE-to-Serialize()',
    'https://forums.codeguru.com/showthread.php?450136-Serialization-of-Parent-Child-Relationship-and-Events',
]
OUT.mkdir(parents=True, exist_ok=True)
robots_url = 'https://forums.codeguru.com/robots.txt'
with urllib.request.urlopen(urllib.request.Request(robots_url, headers={'User-Agent':UA}), timeout=45) as response:
    robots = response.read()
(OUT / 'robots.txt').write_bytes(robots)
parser = urllib.robotparser.RobotFileParser()
parser.parse(robots.decode().splitlines())
rows = []
for url in URLS:
    row = {'url': url}
    if not parser.can_fetch(UA, url):
        row.update(status='blocked_by_robots')
        rows.append(row)
        continue
    try:
        time.sleep(3)
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent':UA}), timeout=45) as response:
            data = response.read()
            row.update(final_url=response.geturl(), content_type=response.headers.get('Content-Type'))
        path = OUT / (hashlib.sha256(url.encode()).hexdigest()[:16] + '.html')
        path.write_bytes(data)
        row.update(status='downloaded', path=str(path.relative_to(ROOT)), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    except Exception as error:
        row.update(status='failed', error=repr(error))
    rows.append(row)
(OUT / 'manifest.jsonl').write_text(''.join(json.dumps(r, sort_keys=True)+'\n' for r in rows))
print(json.dumps(rows, indent=2))
