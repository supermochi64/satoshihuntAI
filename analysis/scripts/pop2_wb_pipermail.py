"""Generic: harvest a Mailman/pipermail list's monthly .txt/.txt.gz archives from the Wayback Machine.

usage: pop2_wb_pipermail.py <slug> [download|build|all]
Configured lists are in CONFIG below. For each host-prefix + month + format the largest capture is fetched.
"""
import re
import sys

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from pop2_common import *  # noqa

CONFIG = {
    'e_lang': {
        'label': 'e-lang',
        'title': 'e-lang (ERights / E language, capability security & smart contracts) mailing list',
        'prefixes': ['www.eros-os.org/pipermail/e-lang/'],
        'year_max': 2016,
        'gmane': ('gmane.comp.lang.e.general', 2011),
        'list_addrs': ['e-lang', 'e-lang-admin', 'e-lang-request'],
        'about': ('e-lang@mail.eros-os.org (Mailman at eros-os.org, run by Jonathan Shapiro; E language by '
                  'Mark S. Miller et al.; discussion of capability security, smart contracts, ERTP / '
                  'MintMaker capability-based money). Live archive http://www.eros-os.org/pipermail/e-lang/ '
                  'no longer reachable (HTTP 522 in 2026).'),
    },
    'p2p_research': {
        'label': 'p2p-research',
        'title': 'p2presearch (P2P Foundation research list)',
        'prefixes': ['p2pfoundation.net/backups/p2p_research-archives/',
                     'listcultures.org/pipermail/p2presearch_listcultures.org/'],
        'year_max': 2015,
        'list_addrs': ['p2presearch', 'p2p-research', 'p2presearch_listcultures.org'],
        'about': ('P2P Foundation research mailing list p2presearch@listcultures.org (mailman at '
                  'listcultures.org; Satoshi Nakamoto posted here Feb 2009 as satoshin@gmx.com). Live list gone; '
                  'the P2P Foundation published a backup of the pipermail archive at '
                  'p2pfoundation.net/backups/p2p_research-archives/ (now 404), captured by the Wayback Machine. '
                  'A mirror of the same backup exists at diyhpl.us/~bryan/irc/bitcoin-satoshi/p2presearch-again/ '
                  '(bot-challenge protected; its Wayback CDX query failed repeatedly, so not used).'),
    },
}


def plan(slug):
    c = CONFIG[slug]
    raw = list_dir(slug) / 'raw'
    best = {}
    for pref in c['prefixes']:
        try:
            caps = wb_cdx(pref + '*', raw / ('cdx_' + re.sub(r'[^A-Za-z0-9.]+', '_', pref) + '.txt'), delay=2)
        except RuntimeError as e:
            print('CDX failed', pref, e)
            continue
        for orig, ts, ln in caps:
            m = re.search(r'/(\d{4}-[A-Za-z]+)\.(txt|txt\.gz)$', orig)
            if not m or int(m.group(1)[:4]) > c['year_max']:
                continue
            key = (re.sub(r'[^A-Za-z0-9.]+', '_', pref), m.group(1), m.group(2))
            if key not in best or ln > best[key][2] or (ln == best[key][2] and ts > best[key][1]):
                best[key] = (orig, ts, ln)
    return best


def download(slug):
    raw = list_dir(slug) / 'raw'
    best = plan(slug)
    print('files', len(best), flush=True)
    for (pk, month, ext), (orig, ts, ln) in sorted(best.items()):
        b = fetch_cached(wb_url(ts, orig), raw / pk / f'{month}.{ext}', delay=1.2)
        print(pk, month, ext, ts, ln, 'ok' if b else 'MISSING', flush=True)


def build(slug):
    c = CONFIG[slug]
    LIST_ADDRS.update(c.get('list_addrs', []))
    raw = list_dir(slug) / 'raw'
    best = plan(slug)
    recs = []
    nfiles = 0
    for (pk, month, ext), (orig, ts, ln) in sorted(best.items()):
        p = raw / pk / f'{month}.{ext}'
        if not p.exists() or p.stat().st_size == 0:
            continue
        try:
            rs = parse_pipermail_month(p.read_bytes(), c['label'], wb_url(ts, orig))
        except Exception as e:
            print('parse fail', p, e)
            continue
        nfiles += 1
        for r in rs:
            r['archive_month'] = month
        recs += rs
    gnote = ''
    if c.get('gmane'):
        import pop2_gmane as GM
        g, stop = c['gmane']
        gm = GM.gmane_records(slug, g, c['label'], stop)
        recs += gm
        gnote = (f"- Supplement: Gmane NNTP archive news.gmane.io group `{g}` (harvested to end of {stop}), "
                 f"{len(gm)} articles with original headers (Date offset, Message-ID) in `raw/gmane/`; merged by "
                 "Message-ID, the copy with a Date offset wins (fills the zone-less 2004-2005 pipermail period).\n")
    src = f"""# {c['label']} -- sources

- List: {c['about']}
- Retrieved: monthly pipermail text archives (`YYYY-Month.txt` / `.txt.gz`) from the Internet Archive
  Wayback Machine (raw `id_` captures). For each host+month+format the largest capture listed in the CDX
  index (`raw/cdx_*.txt`) was downloaded; {nfiles} files parsed (`raw/<host_prefix>/`).
  Prefixes: {', '.join(c['prefixes'])}
{gnote}- Messages merged and deduplicated by Message-ID (largest/most complete version kept).
- Fields: Date header kept verbatim in `date_raw`; `date_offset` is the numeric offset as written.
  `text` = author's own words (quotes, attribution lines, PGP armour, '-- ' signatures, Mailman footer and
  scrubbed-attachment stubs removed; whitespace within lines preserved).
- Some archive periods were regenerated by Mailman with zone-less dates ('Sat May  7 23:42:16 2005') and
  'From: x at y (Name)' only: for those `datetime_utc`/`date_offset` are null and `date_local_naive` holds
  the wall-clock time of unknown zone.
- Gaps: months without a Wayback capture are missing; a capture taken mid-month is incomplete for that month.
  See AUTHORS.md for messages per year.
"""
    print(write_outputs(slug, recs, c['title'], src))


if __name__ == '__main__':
    slug = sys.argv[1]
    a = sys.argv[2] if len(sys.argv) > 2 else 'all'
    if a in ('download', 'all'):
        download(slug)
    if a in ('build', 'all'):
        build(slug)
