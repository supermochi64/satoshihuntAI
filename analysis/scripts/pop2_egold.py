"""Build e-gold-list and e-gold-tech populations from www.mail-archive.com pages
(downloaded by: pop2_mailarchive.py download <list> <slug> ...).
usage: pop2_egold.py [e_gold_list|e_gold_tech|all]
"""
import re
import sys

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from pop2_common import *  # noqa
import pop2_mailarchive as MA  # noqa

LISTS = {
    'e_gold_list': ('e-gold-list@talk.e-gold.com', 'e-gold-list',
                    'e-gold-list (talk.e-gold.com; e-gold users / digital gold currency discussion)'),
    'e_gold_tech': ('e-gold-tech@talk.e-gold.com', 'e-gold-tech',
                    'e-gold-tech (talk.e-gold.com; e-gold developer / automation-interface list)'),
}
GMANE = {'e_gold_list': 'gmane.comp.finance.e-gold.user', 'e_gold_tech': 'gmane.comp.finance.e-gold.devel'}
FOOTERS = ('\n---\nYou are currently subscribed to', '\n---\r\nYou are currently subscribed to',
           '\nYou are currently subscribed to e-gold')


def build(slug):
    lst, label, title = LISTS[slug]
    recs = MA.build_records(lst, slug, label, extra_footers=FOOTERS)
    import pop2_gmane as GM
    group = GMANE[slug]
    gm = GM.gmane_records(slug, group, label, extra_footers=FOOTERS)
    recs += gm
    d = MA.raw_dir_for(slug, lst)
    nfiles = len(list(d.glob('msg*.html')))
    nempty = sum(1 for p in d.glob('msg*.html') if p.stat().st_size == 0)
    src = f"""# {label} -- sources

- List: {lst} -- e-gold Ltd's discussion list run on Lyris / ListManagerSQL at talk.e-gold.com
  (subscription via lyris.pl; e-gold-list, e-gold-tech and e-gold-announce existed). The list host is long gone;
  no Lyris web archive was captured by the Wayback Machine (only the subscription pages).
- Archive used: www.mail-archive.com/{lst}/ (fed by the subscriber address archive@jab.org), every page
  msg00000.html .. last msg number shown on the list front page, fetched at about 1 request/s
  ({nfiles} page slots, {nempty} returned 404 and are recorded as empty files) -> `raw/mail_archive_com/`.
- mail-archive.com shows the sender's display name only (no address) -> `author_email` null; dates are
  rendered in US/Pacific, so `datetime_utc` is the correct instant but the sender's own offset is unknown
  (`date_offset` null; `date_raw` keeps the displayed string). msg_id = the Message-ID mail-archive keeps
  (Lyris-generated 'LYRIS-...'/'LISTMANAGERSQL-...' ids for list traffic).
- Text: Lyris footer ('---' + 'You are currently subscribed to ...') cut; quotes, attributions, PGP armour
  and '-- ' signatures removed; whitespace inside lines preserved. Cloudflare-obfuscated addresses in bodies
  decoded.
- Supplement (Oct 2004 ->): Gmane NNTP archive news.gmane.io group `{group}`, {len(gm)} articles with original
  headers (Date offset kept in `date_offset`; obfuscated gmane addresses as `author_id_token`), raw in
  `raw/gmane/`. Note there is no source for Feb-Sep 2004 (between the mail-archive.com and Gmane coverage).
- Author identity for mail-archive.com records rests on display names only: the same person may appear under several names and
  different people may share a display name (review authors.json before relying on merges).
"""
    print(slug, write_outputs(slug, recs, title, src))


if __name__ == '__main__':
    a = sys.argv[1] if len(sys.argv) > 1 else 'all'
    for s in (LISTS if a == 'all' else [a]):
        build(s)
