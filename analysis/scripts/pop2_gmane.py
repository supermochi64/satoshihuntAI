"""Download whole newsgroups from the Gmane NNTP archive (news.gmane.io, the revived Gmane) and parse them.

Gmane kept full RFC822 headers of mailing-list traffic (original Date header with offset, Message-ID);
author addresses are partly obfuscated as 'local-HASH@public.gmane.org' (HASH is deterministic per
original address, so it is kept as an identity token `author_id_token`, not as an address).

usage:
  pop2_gmane.py harvest                  download all groups in GROUPS sequentially (one NNTP connection
                                          at a time, <= 4 articles/s); raw articles -> raw/gmane/<group>/<n>.eml
  pop2_gmane.py build <slug>             build a gmane-only population (gold_silver_crypto, hashcash, anonp2p)
Other slugs (p2p_hackers, e_lang, e_gold_list, e_gold_tech, bitcoin_list) merge gmane records in their
own build scripts via gmane_records().
"""
import re
import socket
import sys
import time

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from pop2_common import *  # noqa

HOST = 'news.gmane.io'
# group -> (slug, list label, stop_year or None)
GROUPS = {
    'gmane.comp.bitcoin.user': ('bitcoin_list', 'bitcoin-list', None),
    'gmane.comp.finance.e-gold.devel': ('e_gold_tech', 'e-gold-tech', None),
    'gmane.mail.spam.hashcash': ('hashcash', 'hashcash', None),
    'gmane.comp.finance.e-gold.user': ('e_gold_list', 'e-gold-list', None),
    'gmane.network.peer-to-peer.p2p-hackers': ('p2p_hackers', 'p2p-hackers', 2011),
    'gmane.comp.lang.e.general': ('e_lang', 'e-lang', 2011),
    'gmane.network.peer-to-peer.anonp2p': ('anonp2p', 'AnonP2P', 2009),
    'gmane.comp.finance.gold-silver-crypto': ('gold_silver_crypto', 'gold-silver-crypto', 2011),
}


class NNTP:
    def __init__(self):
        self.s = socket.create_connection((HOST, 119), timeout=120)
        self.f = self.s.makefile('rwb')
        self.f.readline()

    def cmd(self, c):
        self.f.write((c + '\r\n').encode())
        self.f.flush()
        l = self.f.readline()
        if not l:
            raise ConnectionError('eof')
        return l.decode('latin-1').strip()

    def multiline(self):
        out = []
        while True:
            l = self.f.readline()
            if not l:
                raise ConnectionError('eof')
            if l in (b'.\r\n', b'.\n'):
                break
            if l.startswith(b'..'):
                l = l[1:]
            out.append(l)
        return b''.join(out).replace(b'\r\n', b'\n')

    def select(self, g):
        p = self.cmd('GROUP ' + g).split()
        return int(p[2]), int(p[3])

    def article(self, n):
        r = self.cmd(f'ARTICLE {n}')
        return self.multiline() if r.startswith('220') else None

    def close(self):
        try:
            self.cmd('QUIT')
            self.s.close()
        except OSError:
            pass


def raw_group_dir(slug, group):
    p = list_dir(slug) / 'raw' / 'gmane' / group
    p.mkdir(parents=True, exist_ok=True)
    return p


def _year(b):
    m = re.search(rb'^Date:\s*(.*)$', b.split(b'\n\n', 1)[0], re.M | re.I)
    if not m:
        return None
    dt, _ = parse_date_full(m.group(1).decode('latin-1'))
    return int(dt[:4]) if dt else None


def download(group, slug, stop_year=None, delay=0.25):
    d = raw_group_dir(slug, group)
    c = NNTP()
    lo, hi = c.select(group)
    print(group, lo, hi, flush=True)
    after, n = 0, lo
    while n <= hi:
        dest = d / f'{n:07d}.eml'
        if dest.exists():
            b = dest.read_bytes()
        else:
            t0 = time.time()
            try:
                b = c.article(n)
            except (OSError, ConnectionError) as e:
                print('  conn err', e, 'reconnect in 30s', flush=True)
                time.sleep(30)
                c = NNTP()
                c.select(group)
                continue
            dest.write_bytes(b or b'')
            w = delay - (time.time() - t0)
            if w > 0:
                time.sleep(w)
        if stop_year and b:
            y = _year(b)
            if y and y > stop_year:
                after += 1
                if after >= 30:
                    print('  stop: 30 consecutive articles after', stop_year, 'at', n, flush=True)
                    break
            elif y:
                after = 0
        if n % 1000 == 0:
            print('  ', n, flush=True)
        n += 1
    c.close()
    print('done', group, flush=True)


GMANE_ADDR = re.compile(r'^([^@\s]+?)-[A-Za-z0-9+/=]{20,}@public\.gmane\.org$')


def gmane_records(slug, group, list_label, stop_year=None, extra_footers=()):
    """Parse one stored group (streaming over files) -> list of records."""
    d = raw_group_dir(slug, group)
    recs = []
    for p in sorted(d.glob('*.eml')):
        b = p.read_bytes()
        if not b:
            continue
        s = decode_bytes(b)
        hdr = s.partition('\n\n')[0]
        h = parse_headers(hdr)
        if 'from' not in h:
            continue
        try:
            body = body_from_message(s)
        except Exception:
            body = s.partition('\n\n')[2]
        r = make_record(list_label, h, body, f'nntp://news.gmane.io/{group}/{int(p.stem)}', extra_footers=extra_footers)
        r['gmane_article'] = f'{group}:{int(p.stem)}'
        _, addr = parse_from(h.get('from'))
        if addr and addr.endswith('@public.gmane.org'):
            m = GMANE_ADDR.match(addr)
            r['author_email'] = None
            r['author_id_token'] = addr
            r['author_email_localpart'] = m.group(1) if m else None
        y = (r['datetime_utc'] or r.get('date_local_naive') or '')[:4]
        if stop_year and y.isdigit() and int(y) > stop_year:
            continue
        recs.append(r)
    return recs


ONLY = {
    'gold_silver_crypto': ('gmane.comp.finance.gold-silver-crypto',
                           'gold-silver-crypto mailing list (digital gold / silver / crypto-currency discussion), to 2011',
                           'gold-silver-crypto mailing list (List-Id gold-silver-crypto@...; Gmane group '
                           'gmane.comp.finance.gold-silver-crypto, archive starts 24 Apr 2007). Digital gold currency '
                           '(DGC) community list; harvested to the end of 2011.'),
    'hashcash': ('gmane.mail.spam.hashcash', 'hashcash mailing list (Adam Back\'s hashcash proof-of-work)',
                 'hashcash@freelists.org (Adam Back\'s hashcash proof-of-work list; Gmane group gmane.mail.spam.hashcash, '
                 'archive from Mar 2004). Whole group harvested.'),
    'anonp2p': ('gmane.network.peer-to-peer.anonp2p', 'AnonP2P Yahoo group (anonymous P2P networks)',
                'AnonP2P@yahoogroups.com (anonymous peer-to-peer networks; Gmane group '
                'gmane.network.peer-to-peer.anonp2p, from Feb 2004). Whole group harvested (raw/), but only '
                'messages to the end of 2009 are kept: from 2010 the group is dominated by porn/download spam.'),
}


def build_only(slug):
    group, title, about = ONLY[slug]
    recs = gmane_records(slug, group, GROUPS[group][1], GROUPS[group][2])
    warn = ''
    if slug == 'anonp2p':
        warn = ('- WARNING: even before 2010 this group is dominated by spam (1,534 distinct senders for 1,824 '
                'messages; only ~23 senders have >= 3 messages, and the top senders by volume are spam bots). '
                'Not usable as an author population without spam filtering.\n')
    src = f"""# {GROUPS[group][1]} -- sources

{warn}
- List: {about}
- Source: Gmane NNTP archive news.gmane.io (the revived Gmane), group `{group}`. Every article number
  low..high was fetched with ARTICLE over one NNTP connection (<= 4 articles/s), raw articles stored as
  `raw/gmane/{group}/<n>.eml`; `source_url` = nntp://news.gmane.io/<group>/<n>.
- Gmane keeps the original headers: `date_offset` is the offset written in the Date header. Gmane obfuscates
  many sender addresses as 'local-HASH@public.gmane.org'; those are stored as `author_id_token` (stable per
  original address) with `author_email` null; unobfuscated addresses are kept in `author_email`.
- Body = first text/plain MIME part (HTML-only mails converted to text); own-words cleaning as for the other
  pop2 lists. Deduplicated by Message-ID.
"""
    print(slug, write_outputs(slug, recs, title, src))


if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'harvest':
        only = sys.argv[2:] or list(GROUPS)
        for g in only:
            slug, _, stop = GROUPS[g]
            download(g, slug, stop)
        print('HARVEST DONE', flush=True)
    elif a == 'build':
        build_only(sys.argv[2])
