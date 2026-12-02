"""Merge part files for peter_todd / gavin_andresen / mike_hearn into docs.jsonl and write SOURCES.md.

Parts (made by cand_other_bitcoindev.py, cand_other_btt.py, cand_other_btc_blogs.py):
  bitcoindev_docs.jsonl, bitcointalk_docs.jsonl, blog_docs.jsonl
plus, for gavin_andresen, SNI forum_posts.json (2010 BitcoinTalk posts in Satoshi threads) for any post
not already present from the BitcoinTalk fetch.
Usage: cand_other_btc_finalize.py <sni_repo_dir>
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_other_common import CAND, html_to_text, make_rec, summarize, write_docs

RELEASE_RE = re.compile(r'How to Upgrade|Notable changes|^Release notes|release notes for', re.I | re.M)


def load(p):
    return [json.loads(l) for l in open(p)] if p.exists() else []


def tidy(text):
    lines = text.replace('\xa0', ' ').split('\n')
    while lines and re.fullmatch(r'\s*(- --|-|--)\s*', lines[-1]):
        lines.pop()
    return '\n'.join(lines).strip()


def main(sni):
    for slug in ('peter_todd', 'gavin_andresen', 'mike_hearn'):
        d = CAND / slug
        recs, excluded = [], defaultdict(int)
        for part in ('bitcoindev_docs.jsonl', 'bitcointalk_docs.jsonl', 'blog_docs.jsonl'):
            for r in load(d / part):
                r['text'] = tidy(r['text'])
                from cand_other_common import nwords
                r['words'] = nwords(r['text'])
                if r['genre'] == 'email' and RELEASE_RE.search(r['text']):
                    excluded['release announcements / release notes (collaborative text)'] += 1
                    continue
                r['source_part'] = part.replace('_docs.jsonl', '')
                recs.append(r)
        if slug == 'gavin_andresen':
            have = {r['id'] for r in recs}
            posts = json.load(open(Path(sni) / 'server/data/forum_posts.json'))
            for p in posts:
                if p.get('poster_name') != 'Gavin Andresen' or 'u=224' not in (p.get('poster_url') or ''):
                    continue
                m = re.search(r'msg(\d+)', p.get('url') or '')
                rid = 'btt:' + (m.group(1) if m else str(p['id']))
                if rid in have:
                    continue
                text = html_to_text(p['text'])
                r = make_rec(slug, rid, p.get('subject'), p['date'][:10], p['date'], 'forum', p.get('url'), text)
                r['source_part'] = 'sni_forum_posts'
                recs.append(r)
        n = write_docs(slug, recs)
        s = summarize(slug)
        s['excluded'] = dict(excluded)
        json.dump(s, open(d / 'summary.json', 'w'), indent=1)
        print(slug, n, s)


if __name__ == '__main__':
    main(sys.argv[1])
