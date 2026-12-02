"""p2p-hackers mailing list (zgp.org 2001-2006, lists.zooko.com 2006-2015): full population.

Monthly pipermail .txt/.txt.gz archives retrieved from the Internet Archive Wayback Machine
(the live hosts are gone). For each host+month the largest .txt and largest .txt.gz capture is
downloaded; messages are merged and deduplicated by Message-ID.
usage: pop2_p2p_hackers.py [download|build|all]
"""
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from pop2_common import *  # noqa
import pop2_mailarchive as MA  # noqa

SLUG = 'p2p_hackers'
D = list_dir(SLUG)
RAW = D / 'raw'
LIST_ADDRS.update({'p2p-hackers'})
HOSTS = ['zgp.org/pipermail/p2p-hackers/', 'lists.zooko.com/pipermail/p2p-hackers/']
MONTH_RE = re.compile(r'/pipermail/p2p-hackers/(\d{4}-[A-Za-z]+)\.(txt|txt\.gz)$')


MONTHS = {m: i for i, m in enumerate(['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
                                       'September', 'October', 'November', 'December'], 1)}
REBUILD = '20061209'  # zgp.org archive was regenerated on 2006-12-09: original Date/From headers lost


def plan():
    """Per host+month+format choose a capture. zgp.org: prefer the newest capture taken after the month
    ended but before the 2006-12-09 archive rebuild (original headers); otherwise the largest capture."""
    best = {}
    for h in HOSTS:
        host = h.split('/')[0]
        caps = wb_cdx(h + '*', RAW / ('cdx_' + host + '.txt'))
        groups = defaultdict(list)
        for orig, ts, ln in caps:
            m = MONTH_RE.search(orig)
            if m:
                groups[(host, m.group(1), m.group(2))].append((orig, ts, ln))
        for key, cs in groups.items():
            y, mo = int(key[1][:4]), MONTHS[key[1][5:]]
            end = f'{y + (mo == 12)}{mo % 12 + 1:02d}01'
            pre = [c for c in cs if host == 'zgp.org' and end <= c[1] < REBUILD and c[2] > 0]
            if pre:
                best[key] = max(pre, key=lambda c: c[1])
            else:
                best[key] = max(cs, key=lambda c: (c[2], c[1]))
    return best


def fpath(host, month, ext, ts):
    return RAW / host / f'{month}__{ts}.{ext}'


def download():
    best = plan()
    print('files to fetch', len(best), flush=True)
    for (host, month, ext), (orig, ts, ln) in sorted(best.items()):
        dest = fpath(host, month, ext, ts)
        b = fetch_cached(wb_url(ts, orig), dest, delay=1.2)
        print(host, month, ext, ts, ln, 'ok' if b else 'MISSING', flush=True)


def build():
    best = plan()
    recs = []
    months = defaultdict(set)
    for (host, month, ext), (orig, ts, ln) in sorted(best.items()):
        p = fpath(host, month, ext, ts)
        if not p.exists() or p.stat().st_size == 0:
            continue
        try:
            rs = parse_pipermail_month(p.read_bytes(), 'p2p-hackers', wb_url(ts, orig))
        except Exception as e:  # e.g. truncated gzip capture
            print('parse fail', p, e)
            continue
        for r in rs:
            r['source_url'] = wb_url(ts, orig)
            r['archive_month'] = month
            if host == 'zgp.org' and ts >= REBUILD and month != '2006-December' and r['date_local_naive'] \
                    and r['date_local_naive'].startswith('2006-12-09'):
                r['date_local_naive'] = None  # time of the 2006-12-09 archive regeneration, not of posting
        months[month].add(len(rs))
        recs += rs
    n_ma = 0
    for lst in ('p2p-hackers@zgp.org', 'p2p-hackers@lists.zooko.com'):
        if (RAW / 'mail_archive_com' / lst).exists():
            ma = MA.build_records(lst, SLUG, 'p2p-hackers')
            n_ma += len(ma)
            recs += ma
    print('mail-archive records', n_ma)
    import pop2_gmane as GM
    gm = GM.gmane_records(SLUG, 'gmane.network.peer-to-peer.p2p-hackers', 'p2p-hackers', 2011)
    print('gmane records', len(gm))
    recs += gm
    src = SOURCES_MD.format(n_files=sum(1 for k, v in best.items() if fpath(k[0], k[1], k[2], v[1]).exists()))
    st = write_outputs(SLUG, recs, 'p2p-hackers mailing list', src)
    print(st)


SOURCES_MD = """# p2p-hackers -- sources

- List: p2p-hackers@zgp.org (archives from 2001) and later p2p-hackers@lists.zooko.com (2006-2015).  Topic: peer-to-peer system design.
- Live archives no longer reachable (zgp.org/pipermail/p2p-hackers/ -> 404; lists.zooko.com is a parked domain).
- Retrieved: monthly Mailman/pipermail text archives (`YYYY-Month.txt` and `.txt.gz`) from the
  Internet Archive Wayback Machine, via raw `id_` URLs, chosen from the CDX index (`raw/cdx_*.txt`).
  IMPORTANT: the zgp.org pipermail archive (Mailman 2.0) shows, from 2002 on, anonymised From lines
  ('p2p-hackers@zgp.org (Name)') and zone-less server Date strings ('Mon Mar  4 22:05:02 2002'), already
  in captures made in 2002; only the 2001 months keep original From addresses and Date headers with
  offsets. For 2002-2006 zgp.org months therefore `datetime_utc`/`date_offset`/`author_email` are null
  and `date_local_naive` holds the zone-less archive time. Capture choice for zgp.org: newest capture
  taken after month-end but before 2006-12-09 (archive regenerated that day); otherwise the largest
  capture. lists.zooko.com (2006-06 ->) is
  merged in (its archive also has zone-less dates for part of 2007; see per-year offset counts in AUTHORS.md). Files are named `<Month>__<capture timestamp>.<ext>`.
  {n_files} month files downloaded to `raw/<host>/`.
- Supplement: www.mail-archive.com copies of p2p-hackers@zgp.org (Mar-Jun 2006) and
  p2p-hackers@lists.zooko.com (2006 ->), all msgNNNNN.html pages (`raw/mail_archive_com/`). These fill
  months where Wayback only has the rebuilt zgp archive. mail-archive.com shows dates in US/Pacific,
  so for messages known only from mail-archive `date_offset` is null (UTC instant kept) and the
  sender address is not shown (`author_email` null).
- Supplement: Gmane NNTP archive news.gmane.io group gmane.network.peer-to-peer.p2p-hackers (Mar 2006 ->,
  harvested to end of 2011), raw articles in `raw/gmane/`. Gmane keeps the original Date header (offset) and
  Message-ID; on Message-ID duplicates the copy with a Date offset is kept. Obfuscated gmane addresses are
  stored as `author_id_token`.
- Both hosts overlap in 2006; messages are merged and deduplicated by Message-ID.
- Parsing: pipermail .txt keeps the original `Date:` header (with offset), `From:` (address obfuscated
  'x at y'), Subject, Message-ID, In-Reply-To. Body text = author's own words (quoted '>' lines,
  attribution lines, PGP armour, signatures after '-- ', Mailman footer and scrubbed attachments removed).
  Whitespace inside lines is preserved.
- Known gaps: months not captured by Wayback are missing (see AUTHORS.md per-year counts);
  pipermail archives omit attachments and HTML parts.
"""

if __name__ == '__main__':
    a = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if a in ('download', 'all'):
        download()
    if a in ('build', 'all'):
        build()
