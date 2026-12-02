"""Merge the part files of the cypherpunk-era authors into docs.jsonl and write SOURCES.md stats.

usage: cand_other_cpera_finalize.py <slug> [<slug> ...]
Part files (each produced by its own cand_other_* script):
  mail_docs.jsonl   cand_other_cpera_build.py
  seul_docs.jsonl   cand_other_len_sassaman_seul.py
  blog_docs.jsonl   cand_other_ian_grigg_blog.py / cand_other_james_a_donald_blog.py
  essay_docs.jsonl  cand_other_sni_essays.py
  Sassaman papers: raw/papers/*.pdf (sole-authored only), extracted here with pdftotext.
"""
import json
import re
import subprocess
import sys

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_other_common import CAND, make_rec, summarize, write_docs  # noqa: E402

ANNOUNCE = re.compile(r'call for (papers|participation|presentations|submissions)|\bCFP\b|'
                      r'codecon.*(program|announce|registration|deadline|submission|presentations)', re.I)
KEEP = ('id', 'author', 'title', 'date', 'datetime_utc', 'genre', 'source_url', 'text', 'words')

PAPERS = {  # file stem -> (title, date, url)   (sole-authored by Len Sassaman, verified on title page)
    'cosic_report_896_faithless_endpoint': (
        'The Faithless Endpoint: How Tor puts certain users at greater risk (Tech. Report ESAT-COSIC 2007-003)',
        '2007-05-07', 'https://cosicdatabase.esat.kuleuven.be/backend/publications/files/report/896'),
    'cosic_conferencepaper_1433_be_reasonable': (
        'Ethical Guidelines for Computer Security Researchers: "Be Reasonable" (FC 2010 workshops)',
        '2010-02-27', 'https://www.esat.kuleuven.be/cosic/publications/article-1433.pdf'),
}


def paper_text(pdf):
    t = subprocess.run(['pdftotext', '-enc', 'UTF-8', str(pdf), '-'], capture_output=True, text=True).stdout
    # start at Abstract/Introduction, stop at References/Acknowledgements
    m = re.search(r'^\s*(Abstract|1\s+Introduction|Introduction)\b', t, re.M)
    if m:
        t = t[m.start():]
    m = re.search(r'^\s*(References|Bibliography|Acknowledg(e)?ments)\s*$', t, re.M)
    if m:
        t = t[:m.start()]
    t = re.sub(r'-\n(\w)', r'\1', t)                     # de-hyphenate line breaks
    lines = [l for l in t.split('\n') if not re.fullmatch(r'\s*\d{1,3}\s*', l)]   # page numbers
    return re.sub(r'\n{3,}', '\n\n', '\n'.join(lines)).strip()


def load(p):
    return [json.loads(l) for l in open(p)] if p.exists() else []


for slug in sys.argv[1:]:
    d = CAND / slug
    recs = []
    for part in ('mail_docs.jsonl', 'seul_docs.jsonl', 'blog_docs.jsonl', 'essay_docs.jsonl'):
        for r in load(d / part):
            if r['genre'] == 'email' and ANNOUNCE.search(r['title'] or ''):
                continue
            if r['words'] < 5:
                continue
            recs.append(r)
    if slug == 'len_sassaman':
        for stem, (title, date, url) in PAPERS.items():
            pdf = d / 'raw' / 'papers' / (stem + '.pdf')
            if pdf.exists():
                recs.append(make_rec(slug, 'paper:' + stem, title, date, None, 'paper', url, paper_text(pdf)))
    out = []
    for r in recs:
        o = {k: r.get(k) for k in KEEP}
        for extra in ('time_local_unknown_tz', 'truncated_on_archive_page'):
            if extra in r:
                o[extra] = r[extra]
        out.append(o)
    n = write_docs(slug, out)
    s = summarize(slug)
    print(json.dumps({slug: s}, indent=1))
