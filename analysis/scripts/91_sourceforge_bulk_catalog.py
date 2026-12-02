"""Durable, polite SourceForge release acquisition for the historical C/C++ union."""
import argparse
import gzip
import hashlib
import html
import json
import os
import re
import shutil
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STORE = Path('/mnt/usb/satoshis_data/sourceforge_pre2009')
UA = 'satoshi-research/1.0'
PRIORITY = ('wxformbuilder', 'mingw', 'wxwindows', 'pokersource', 'gnucleus', 'mute-net', 'shareaza')
ARCHIVE = re.compile(r'\.(?:zip|tar\.gz|tgz|tar\.bz2|tbz2|tar\.xz|7z)$', re.I)

def request(url):
    time.sleep(3)
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    return urllib.request.urlopen(req, timeout=60)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--pages', type=int, default=500)
    args = parser.parse_args()
    if not os.path.ismount('/mnt/usb'):
        raise SystemExit('External mount absent')
    STORE.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(STORE / 'catalog91.sqlite')
    db.execute('create table if not exists pages (url text primary key, project text, status text, error text)')
    db.execute('create table if not exists artifacts (url text primary key, project text, metadata text, status text, error text)')
    for project in PRIORITY:
        db.execute('insert or ignore into pages values (?,?,?,NULL)',
                   (f'https://sourceforge.net/projects/{project}/files/', project, 'pending'))
    inventory = ROOT / 'analysis/results/sourceforge_pre2009/c_cpp_projects.jsonl'
    for line in inventory.open():
        row = json.loads(line)
        project = row['project']
        if row['pre2009_language_evidence'] and re.fullmatch(r'[a-zA-Z0-9_.-]+', project):
            db.execute('insert or ignore into pages values (?,?,?,NULL)',
                       (f'https://sourceforge.net/projects/{project}/files/', project, 'pending'))
    db.commit()
    (STORE / 'catalog_pages').mkdir(exist_ok=True)
    (STORE / 'source_releases').mkdir(exist_ok=True)
    for number in range(args.pages):
        if not os.path.ismount('/mnt/usb') or shutil.disk_usage(STORE).free < 10 * 1024**3:
            raise SystemExit('Mount/capacity guard stopped acquisition')
        # The seed projects already have deep coverage.  Continue breadth-first
        # across the 25k-project historical union so one enormous directory
        # tree (formerly MinGW/wxWindows) cannot starve every other project.
        job = db.execute("select p.url,p.project from pages p left join "
                         "(select project,count(*) n from pages where status='cataloged' group by project) c "
                         "on c.project=p.project where p.status='pending' "
                         "order by coalesce(c.n,0),p.rowid limit 1").fetchone()
        if not job:
            break
        url, project = job
        try:
            with request(url) as response:
                data = response.read(8*1024*1024+1)
                if len(data) > 8*1024*1024:
                    raise ValueError('Listing exceeds 8 MiB')
            text = data.decode('utf-8', 'replace')
            marker = 'net.sf.files = '
            if marker not in text:
                raise ValueError('Expected public file-list JSON absent; no challenge handling attempted')
            listing, _ = json.JSONDecoder().raw_decode(text.split(marker,1)[1])
            token = hashlib.sha256(url.encode()).hexdigest()
            page = STORE / 'catalog_pages' / (token + '.html.gz')
            page.write_bytes(gzip.compress(data, mtime=0))
            dates = {}
            for name, body in re.findall(r'<tr\s+title="([^"]+)"[^>]*>(.*?)</tr>',text,re.S):
                match = re.search(r'<abbr\s+title="([0-9]{4}-[0-9]{2}-[0-9]{2})',body)
                if match:
                    dates[html.unescape(name)] = match.group(1)
            for entry in listing.values():
                path = entry.get('full_path','').lstrip('/')
                if not path or '..' in path.split('/'):
                    continue
                child = f'https://sourceforge.net/projects/{project}/files/' + urllib.parse.quote(path, safe='/') + '/'
                if entry.get('type') == 'd':
                    db.execute('insert or ignore into pages values (?,?,?,NULL)',(child,project,'pending'))
                    continue
                date = dates.get(entry.get('name',''))
                if not date or date >= '2009-01-01' or not ARCHIVE.search(path):
                    continue
                download = 'https://downloads.sourceforge.net/project/' + project + '/' + urllib.parse.quote(path,safe='/')
                evidence = dict(entry, listed_date=date, listing_url=url, listing_sha256=hashlib.sha256(data).hexdigest())
                db.execute('insert or ignore into artifacts values (?,?,?,?,NULL)',
                           (download,project,json.dumps(evidence,sort_keys=True),'pending'))
            db.execute("update pages set status='cataloged',error=NULL where url=?",(url,))
            print('PAGE',number+1,project,url,flush=True)
        except Exception as error:
            db.execute("update pages set status='failed',error=? where url=?",(repr(error),url))
            db.commit()
            print('PAGE_FAILED',url,repr(error),flush=True)
            if isinstance(error,urllib.error.HTTPError) and error.code in (403,429):
                print('Access refusal: stopping this pass without bypass or repeated retries.',flush=True)
                break
            continue
        db.commit()
        # Download discovered pre-2009 containers, preserving publisher hashes.
        for source, meta in db.execute("select url,metadata from artifacts where status='pending' and project=?",(project,)).fetchall():
            try:
                if shutil.disk_usage(STORE).free < 10*1024**3:
                    raise RuntimeError('Capacity guard')
                evidence = json.loads(meta)
                projectdir = STORE / 'source_releases' / project
                projectdir.mkdir(exist_ok=True)
                name = hashlib.sha256(source.encode()).hexdigest()[:16] + '_' + Path(evidence['name']).name
                dest = projectdir / name
                with request(source) as response:
                    payload = response.read(256*1024*1024+1)
                if len(payload) > 256*1024*1024:
                    raise ValueError('Artifact exceeds 256 MiB; requires streaming follow-up')
                digest = hashlib.sha256(payload).hexdigest()
                if evidence.get('sha256') and evidence['sha256'] != digest:
                    raise ValueError('Publisher SHA-256 mismatch')
                dest.write_bytes(payload)
                evidence.update(local_path=str(dest), local_sha256=digest, bytes=len(payload))
                db.execute("update artifacts set status='downloaded',metadata=?,error=NULL where url=?",(json.dumps(evidence,sort_keys=True),source))
                print('SOURCE',project,evidence['name'],len(payload),flush=True)
            except Exception as error:
                db.execute("update artifacts set status='failed',error=? where url=?",(repr(error),source))
                print('SOURCE_FAILED',source,repr(error),flush=True)
                if isinstance(error,urllib.error.HTTPError) and error.code in (403,429):
                    db.commit()
                    return
            db.commit()
    summary = {'pages': dict(db.execute('select status,count(*) from pages group by status')),
               'artifacts': dict(db.execute('select status,count(*) from artifacts group by status')),
               'scope_note':'Historical C/C++ union; archive listing dates are evidence to cross-check, not immutable provenance.'}
    (STORE / 'catalog91_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary),flush=True)

if __name__ == '__main__':
    main()
