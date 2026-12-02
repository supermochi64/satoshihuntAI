"""dbs@philodox.com (Digital Bearer Settlement list, Robert Hettinga / Philodox, founded March 1998):
the only public archive found is the 'Quail' web archive at www.philodox.com/dbs-archive/ (196 messages,
15 Mar - 8 Apr 1998), retrieved from the Wayback Machine.
usage: pop2_dbs.py [download|build|all]
"""
import html as htmlmod
import re
import sys
from datetime import datetime

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from pop2_common import *  # noqa

SLUG = 'dbs_philodox'
D = list_dir(SLUG)
RAW = D / 'raw'


def plan():
    caps = wb_cdx('www.philodox.com/dbs-archive/*', RAW / 'cdx_philodox_dbs-archive.txt', delay=3)
    best = {}
    for orig, ts, ln in caps:
        m = re.search(r'/dbs-archive/messages/(\d+)\.html$', orig)
        if m and ln > 500:
            n = int(m.group(1))
            if n not in best or ts > best[n][1]:
                best[n] = (orig, ts, ln)
    return best


def download():
    best = plan()
    print('pages', len(best), flush=True)
    allcaps = wb_cdx('www.philodox.com/dbs-archive/*', RAW / 'cdx_philodox_dbs-archive.txt')
    for n, (orig, ts, ln) in sorted(best.items()):
        if fetch_cached(wb_url(ts, orig), RAW / f'msg{n:05d}_{ts}.html', delay=1.2):
            continue
        (RAW / f'msg{n:05d}_{ts}.html').unlink(missing_ok=True)  # empty/failed capture: try older ones
        alts = sorted((c for c in allcaps if c[0].endswith(f'/messages/{n:05d}.html') and c[1] != ts),
                      key=lambda c: c[1], reverse=True)
        for o2, ts2, _ in alts:
            if fetch_cached(wb_url(ts2, o2), RAW / f'msg{n:05d}_{ts2}.html', delay=1.2):
                break
            (RAW / f'msg{n:05d}_{ts2}.html').unlink(missing_ok=True)
    for idx in ('dateIndex.html', 'authorIndex.html', 'messageIndex.html'):
        caps = [c for c in wb_cdx('www.philodox.com/dbs-archive/*', RAW / 'cdx_philodox_dbs-archive.txt')
                if c[0].endswith('/' + idx)]
        if caps:
            o, ts, _ = max(caps, key=lambda c: c[1])
            fetch_cached(wb_url(ts, o), RAW / idx, delay=1.2)


def parse(h):
    subj = re.search(r'<h2>(.*?)</h2>', h, re.S)
    hdr = re.search(r'<hr size=3><font size=-1><b>On (.*?), </b></font><font size=-1><b>(.*?) wrote:</b></font><br><br>', h, re.S)
    end = h.find('<hr width=100% size = 3>')
    if not hdr or end < 0:
        return None
    body = h[hdr.end():end]
    body = re.sub(r'(?i)<br\s*/?>', '\n', body)
    body = re.sub(r'(?s)<[^>]+>', '', body)
    body = htmlmod.unescape(body)
    try:
        d = datetime.strptime(hdr.group(1).strip(), '%d %b %Y').strftime('%Y-%m-%d')
    except ValueError:
        d = None
    return {'subject': htmlmod.unescape(subj.group(1)).strip() if subj else None,
            'name': htmlmod.unescape(hdr.group(2)).strip(), 'date': d, 'date_raw': hdr.group(1), 'body': body}


def build():
    recs = []
    for p in sorted(RAW.glob('msg*.html')):
        h = p.read_text(encoding='latin-1')
        m = parse(h)
        if not m:
            print('unparsed', p.name)
            continue
        n, ts = p.stem[3:].split('_')
        r = make_record('dbs', {'from': m['name'], 'subject': m['subject'], 'message-id': f'philodox-dbs-{n}'},
                        m['body'], wb_url(ts, f'http://www.philodox.com:80/dbs-archive/messages/{n}.html'))
        r['author_name'] = m['name']
        r['author_email'] = None
        r['date_raw'] = m['date_raw']
        r['date_local_naive'] = m['date']
        r['date_note'] = 'archive shows date only (no time, no zone)'
        recs.append(r)
    src = f"""# dbs (Digital Bearer Settlement list) -- sources

- List: dbs@philodox.com, Robert Hettinga's (Philodox Financial Technology Evangelism) list on digital
  bearer settlement / bearer cash, founded March 1998 (TBTF 1998-04-20 announcement). Later traffic
  (1998-2003) survives only as cross-posts to cypherpunks / cryptography / dcsb archives (not collected
  here; the cypherpunks + cryptography populations are harvested separately).
- Archive used: the 'Quail' (Frontier) web archive http://www.philodox.com/dbs-archive/ ("The dbs@philodox.com
  Mailing List Archive", messages 15 Mar 1998 - 8 Apr 1998, "Message N of 196"), retrieved from the Wayback
  Machine (newest capture per message page). {len(recs)} message pages parsed.
- The archive shows only the sender's display name and the date (day only): `author_email`, `datetime_utc`,
  `date_offset` are null; `date_local_naive` holds the day. msg_id = 'philodox-dbs-<page number>'.
- Text: quoted '>' lines, attribution lines and trailing signature removed; whitespace inside lines kept.
"""
    print(write_outputs(SLUG, recs, 'dbs@philodox.com (Digital Bearer Settlement), Mar-Apr 1998', src))


if __name__ == '__main__':
    a = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if a in ('download', 'all'):
        download()
    if a in ('build', 'all'):
        build()
