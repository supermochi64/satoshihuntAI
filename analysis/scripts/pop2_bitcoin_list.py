"""bitcoin-list@lists.sourceforge.net: full population.

Sources: (a) SourceForge mailman archive month pages (/p/bitcoin/mailman/bitcoin-list/?viewmonth=YYYYMM),
now removed from SourceForge, via Wayback Machine captures; (b) www.mail-archive.com copy (Sep 2011 ->),
downloaded by pop2_mailarchive.py. Merged and deduplicated (Message-ID where known, else
author+UTC minute+subject).
usage: pop2_bitcoin_list.py [download|build|all]
"""
import html as htmlmod
import re
import sys

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from pop2_common import *  # noqa
import pop2_mailarchive as MA  # noqa

SLUG = 'bitcoin_list'
D = list_dir(SLUG)
RAW = D / 'raw' / 'sourceforge_wayback'
RAW.mkdir(parents=True, exist_ok=True)
SFBASE = 'sourceforge.net/p/bitcoin/mailman/bitcoin-list/'


def month_counts():
    caps = wb_cdx(SFBASE + '*', D / 'raw' / 'cdx_sourceforge_bitcoin-list.txt', delay=2)
    idx = [c for c in caps if re.search(r'bitcoin-list/$', c[0])]
    idx.sort(key=lambda c: c[1])
    best = {}
    for orig, ts, ln in idx[-4:]:
        b = fetch_cached(wb_url(ts, orig), RAW / f'index_{ts}.html', delay=1.5)
        if not b:
            continue
        for m, n in re.findall(r'viewmonth=(\d{6})">\((\d+)\)', b.decode('utf-8', 'replace')):
            best[m] = max(best.get(m, 0), int(n))
    return best, caps


def download():
    counts, caps = month_counts()
    print('months', counts, flush=True)
    for month, n in sorted(counts.items()):
        cands = [c for c in caps if re.search(r'viewmonth=' + month + r'($|&style=flat|&limit=\d+)', c[0])
                 and 'viewday' not in c[0]]
        cands.sort(key=lambda c: c[1], reverse=True)
        got = None
        for orig, ts, ln in cands[:6]:
            b = fetch_cached(wb_url(ts, orig), RAW / f'month_{month}_{ts}.html', delay=1.5)
            if not b:
                continue
            k = len(parse_month_page(b.decode('utf-8', 'replace')))
            if k >= n:
                got = (ts, k)
                break
        print(month, 'expected', n, 'got', got, 'captures', len(cands), flush=True)


def parse_month_page(h):
    out = []
    for m in re.finditer(r'<table id="msg(\d+)">(.*?)</table>', h, re.S):
        sfid, blk = m.group(1), m.group(2)
        subj = re.search(r'<a href="/p/bitcoin/mailman/message/\d+/">(.*?)</a>', blk, re.S)
        frm = re.search(r'<small>From:\s*(.*?)\s*-\s*(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\s*</small>', blk, re.S)
        body = re.search(r'<td class="email-body">\s*<pre>(.*?)</pre>', blk, re.S)
        if not (frm and body):
            continue
        b = re.sub(r'<[^>]+>', '', body.group(1))
        out.append({'sfid': sfid, 'subject': htmlmod.unescape(re.sub(r'<[^>]+>', '', subj.group(1))).strip() if subj else None,
                    'from': htmlmod.unescape(frm.group(1)).strip(), 'dt': frm.group(2),
                    'body': htmlmod.unescape(b)})
    return out


def build():
    recs = []
    best = {}
    for p in sorted(RAW.glob('month_*.html')):
        if p.stat().st_size == 0:
            continue
        for m in parse_month_page(p.read_text(encoding='utf-8', errors='replace')):
            ts = p.stem.split('_')[2]
            m['url'] = wb_url(ts, 'https://' + SFBASE + '?viewmonth=' + p.stem.split('_')[1])
            if m['sfid'] not in best or len(m['body']) > len(best[m['sfid']]['body']):
                best[m['sfid']] = m
    for m in best.values():
        name, addr = parse_from(m['from'])
        r = make_record('bitcoin-list', {'from': m['from'], 'subject': m['subject'],
                                         'message-id': 'sf-' + m['sfid']}, m['body'], m['url'])
        # SourceForge shows a truncated address ('satoshin@gm...') and a UTC timestamp without offset
        r['author_name'] = name or m['from']
        r['author_email'] = None
        r['author_email_truncated'] = addr
        r['datetime_utc'] = m['dt'].replace(' ', 'T') + 'Z'
        r['date_offset'] = None
        r['date_note'] = 'SourceForge archive timestamp (UTC); original Date offset not shown'
        r['sf_msg_id'] = m['sfid']
        recs.append(r)
    ma = MA.build_records('bitcoin-list@lists.sourceforge.net', SLUG, 'bitcoin-list')
    # dedupe mail-archive copies of SF messages: same normalized subject and UTC time within 10 minutes
    from datetime import datetime as _dt

    def _t(x):
        return _dt.strptime(x, '%Y-%m-%dT%H:%M:%SZ')

    def _s(x):
        return re.sub(r'\W+', ' ', (x or '').lower()).strip()
    sf = [(_s(r['subject']), _t(r['datetime_utc'])) for r in recs]
    n_dup = 0
    for r in ma:
        if r['datetime_utc'] and any(s == _s(r['subject']) and abs((t - _t(r['datetime_utc'])).total_seconds()) < 600
                                     for s, t in sf):
            n_dup += 1
            continue
        recs.append(r)
    # (c) Gmane copy (gmane.comp.bitcoin.user, Nov 2011 ->) keeps original headers incl. Date offset:
    # it replaces matching SF / mail-archive records (same subject, UTC within 10 min)
    import pop2_gmane as GM
    gm = GM.gmane_records(SLUG, 'gmane.comp.bitcoin.user', 'bitcoin-list')
    gk = [(_s(re.sub(r'^(re:\s*)?\[bitcoin-list\]\s*', lambda m: m.group(1) or '', g['subject'] or '', flags=re.I)),
           _t(g['datetime_utc'])) for g in gm if g['datetime_utc']]

    def _match(r):
        if not r['datetime_utc']:
            return False
        sj = _s(re.sub(r'\[bitcoin-list\]\s*', '', r['subject'] or '', flags=re.I))
        t0 = _t(r['datetime_utc'])
        return any(sj == s2 and abs((t - t0).total_seconds()) < 600 for s2, t in gk)
    before = len(recs)
    recs = [r for r in recs if not _match(r)]
    n_gdup = before - len(recs)
    recs += gm
    print('sf', len(best), 'mail-archive', len(ma), 'dups dropped', n_dup, 'gmane', len(gm), 'replaced', n_gdup)
    src = f"""# bitcoin-list -- sources

- List: bitcoin-list@lists.sourceforge.net (Bitcoin announcement/user list on SourceForge, from Dec 2008).
  Satoshi Nakamoto posted release announcements here 2009-2010.
- (a) SourceForge's own mailman archive (https://sourceforge.net/p/bitcoin/mailman/bitcoin-list/) has been
  removed (redirects to the project page). Month pages `?viewmonth=YYYYMM` were retrieved from the Wayback
  Machine (`raw/sourceforge_wayback/`); for each month the newest capture containing the full number of
  messages shown on the archive index was used. SourceForge pages show the sender's display name, a
  truncated address ('satoshin@gm...') and a UTC timestamp -> `date_offset` is null for these messages,
  `author_email` null (truncated form in `author_email_truncated`). msg_id = 'sf-<SourceForge message id>'.
  {len(best)} messages.
- (b) www.mail-archive.com/bitcoin-list@lists.sourceforge.net/ (archive starts Sep 2011): {len(ma)} pages
  (`raw/mail_archive_com/`). mail-archive.com renders dates in US/Pacific, so only the UTC instant is kept
  (`date_offset` null). {n_dup} messages duplicated in (a) were dropped (same subject, UTC time within 10 min).
- (c) Gmane NNTP archive news.gmane.io, group gmane.comp.bitcoin.user (Nov 2011 ->): {len(gm)} articles with
  original headers (`date_offset` from the Date header; obfuscated gmane addresses kept as `author_id_token`),
  `raw/gmane/`. {n_gdup} SourceForge/mail-archive records of the same messages (same subject without the
  '[bitcoin-list]' tag, UTC within 10 min) were replaced by the Gmane copy.
- Text cleaning as for other lists (quotes, attributions, signatures, list footer removed; whitespace kept).
- Gaps: none known for 2008-12..2011-08 if every month matched its index count (see build log in SOURCES
  of download); messages per year in AUTHORS.md.
"""
    print(write_outputs(SLUG, recs, 'bitcoin-list@lists.sourceforge.net', src))


if __name__ == '__main__':
    a = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if a in ('download', 'all'):
        download()
    if a in ('build', 'all'):
        build()
