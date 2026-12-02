"""Write SOURCES.md for peter_todd, gavin_andresen, mike_hearn from docs.jsonl + summary.json."""
import json
import sys
from collections import Counter, defaultdict

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_other_common import CAND

NOTES = {
 'peter_todd': """Peter Todd (b. 1985?, Canadian Bitcoin Core contributor; named as Satoshi by the 2024 HBO film
"Money Electric", which he denies). Secondary candidate.

Sources
- **bitcoin-dev mailing list** (bitcoin-development@lists.sourceforge.net 2011-2015, bitcoin-dev@lists.linuxfoundation.org
  2015-2024, bitcoindev@googlegroups.com 2024-): full public-inbox mirror `git clone --mirror git://gnusha.org/pi-bitcoindev`
  (kept at `corpus/candidates/_shared_raw/bitcoindev.git`). Matched by From: `pete@petertodd.org` / name "Peter Todd".
  Each matched raw message is copied to `raw/bitcoindev/<blob-sha>.eml`. Timestamps = Date: header converted to UTC.
- **BitcoinTalk** account u=2546 (originally named **"retep"**, later renamed "Peter Todd"; the rename makes the
  profile's "Show Posts" history include the retep-era posts from Dec 2010 on). Guest "Show Posts" pages, 8 s/request,
  raw HTML in `raw/bitcointalk/`. Times are forum (UTC) times. Quotes (div.quote/div.quoteheader) removed.
- **petertodd.org** blog: every post linked from the index page (52 posts, 2013-2026); code blocks/blockquotes removed.
  Some posts say "Also published to the bitcoin-dev mailing list", so a few texts appear in both genres (exact
  duplicates were dropped; near-duplicates may remain).

Cleaning (emails): quoted lines (`>`), attribution lines, PGP armour, the `'peter'[:-1]@petertodd.org` signature,
list footers and everything after a `-- ` signature separator removed. Release announcements dropped.
Earliest writing (2010-2014) is mainly the BitcoinTalk material; bitcoin-dev starts in 2012.""",
 'gavin_andresen': """Gavin Andresen (Bitcoin lead developer 2010-2014). Secondary candidate / close Satoshi correspondent.

Sources
- **bitcoin-dev mailing list** (2011-2017), as for Peter Todd (public-inbox mirror at
  `corpus/candidates/_shared_raw/bitcoindev.git`). From: `gavinandresen@gmail.com`, `gavin@bitcoinfoundation.org`
  or name "Gavin Andresen". Release announcements / release notes (contain "How to Upgrade" / "Notable changes")
  were EXCLUDED as collaborative template text.
- **BitcoinTalk** account u=224 "Gavin Andresen": guest "Show Posts" pages (raw in `raw/bitcointalk/`), UTC times.
  Posts from the Satoshi Nakamoto Institute `forum_posts.json` (same 2010-11 threads) were added only when their
  message id was missing from the fetched history (`source_part = sni_forum_posts`).
- **gavintech.blogspot.com** (Blogger JSON feed; 2007-2015, incl. pre-Bitcoin 2007-2008 posts). `published_utc` is the
  Blogger publish time, not a writing timestamp, so `datetime_utc` is null for blog posts.
- **gavinandresen.ninja** (Ghost blog 2015-2017+): domain now redirects elsewhere, so the earliest Wayback capture of each
  post path was used (`archive_capture` field; raw HTML in `raw/blog_ninja/`).""",
 'mike_hearn': """Mike Hearn (Google engineer, bitcoinj author; corresponded with Satoshi 2009-2011). Secondary candidate.

Sources
- **bitcoin-dev mailing list** (2011-2015), public-inbox mirror at `corpus/candidates/_shared_raw/bitcoindev.git`.
  From: `mike@plan99.net`, `hearn@vinumeris.com` or name "Mike Hearn". The parody account
  "NotMike Hearn <not.mike.hearn@gmail.com>" is excluded.
- **BitcoinTalk** account u=2700 "Mike Hearn" (registered Dec 2010): guest "Show Posts" pages, UTC times.
- **Blog** (Medium, blog.plan99.net / @octskyward): only the posts available in the two RSS feeds (most recent
  ~10 each, 2020-2026; full content:encoded). His 2015-2016 Bitcoin essays (e.g. "The resolution of the Bitcoin
  experiment") could not be fetched: Medium returns 403 to scripted requests. Late blog posts are a different period
  and register; filter by date for period-matched comparison.""",
}


def main():
    for slug, intro in NOTES.items():
        recs = [json.loads(l) for l in open(CAND / slug / 'docs.jsonl')]
        summ = json.load(open(CAND / slug / 'summary.json'))
        g = defaultdict(lambda: [0, 0, None, None])
        part = Counter()
        yr = defaultdict(lambda: Counter())
        for r in recs:
            x = g[r['genre']]
            x[0] += 1
            x[1] += r['words']
            if r['date']:
                x[2] = min(x[2] or r['date'], r['date'])
                x[3] = max(x[3] or r['date'], r['date'])
            part[r.get('source_part', '?')] += r['words']
            if r['date']:
                yr[r['date'][:4]][r['genre']] += r['words']
        L = [f'# {slug} corpus', '', intro, '', '## Counts', '',
             f"Total: **{summ['docs']} documents, {summ['words']:,} words**; date range {summ['date_min']} – {summ['date_max']}; "
             f"{summ['with_time']} docs with a UTC timestamp (`datetime_utc`).", '',
             '| genre | docs | words | first | last |', '|---|---:|---:|---|---|']
        for k, v in sorted(g.items()):
            L.append(f'| {k} | {v[0]} | {v[1]:,} | {v[2]} | {v[3]} |')
        L += ['', 'Words per year and genre:', '', '| year | ' + ' | '.join(sorted(g)) + ' |',
              '|---|' + '---:|' * len(g)]
        for y in sorted(yr):
            L.append(f'| {y} | ' + ' | '.join(f'{yr[y][k]:,}' for k in sorted(g)) + ' |')
        L += ['', 'Words by source part: ' + ', '.join(f'{k} {v:,}' for k, v in part.items()), '']
        if summ.get('excluded'):
            L += ['Excluded: ' + '; '.join(f'{k}: {v}' for k, v in summ['excluded'].items()), '']
        L += ['## Notes', '',
              '- Whitespace inside texts is preserved (double spaces after periods kept; `&nbsp;` mapped to a plain space).',
              '- Word counts use the regex `[A-Za-z0-9]+(?:[\'’][A-Za-z]+)*`.',
              '- Remaining noise: occasional pasted code, log lines, URLs and quoted text without `>` markers.',
              '- Scripts: analysis/scripts/cand_other_bitcoindev.py, cand_other_btt.py, cand_other_btc_blogs.py, '
              'cand_other_btc_finalize.py, cand_other_btc_sources_md.py (helpers in cand_other_common.py).', '']
        (CAND / slug / 'SOURCES.md').write_text('\n'.join(L))
        print('wrote', slug)


if __name__ == '__main__':
    main()
