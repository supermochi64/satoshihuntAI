"""Craig S. Wright corpus (NEGATIVE CONTROL: COPA v Wright [2024] EWHC 1198 (Ch) held he is not Satoshi and
found many of his documents forged/back-dated). Only independently archived material is used:
  1. Blog 'Cracked, inSecure and Generally Broken' (gse-compliance.blogspot.com) via Wayback captures
     -> built by cand_other_craig_wright_blog.py parse  (raw/gse_parsed.json; Bitcoin-topic posts excluded)
  2. GIAC Gold papers served by giac.org (SANS) -> genre paper
  3. SecurityFocus 'Security Basics' list posts archived on seclists.org -> genre email
"""
import sys, re, json, subprocess
from collections import Counter
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_other_common import *
from cand_other_seclists import parse_seclists

SLUG = 'craig_wright'
R = CAND / SLUG / 'raw'
recs = []

# 1 blog
blog = json.load(open(R / 'gse_parsed.json'))
recs += blog

# 2 GIAC papers
WM = re.compile(r'^(©|SA|NS|Ins|titu|te|20\d?\d?|,|\.|hts|rig|ful|l|ins|eta|rr|tho|Au|\d{1,3}|[A-Za-z]{1,4}|'
                r'.{0,3}\s?.{0,3})$')
TITLES = {'gcfa_265': 'GCFA Gold paper', 'gcia_2913': 'GCIA Gold paper: Current Issues in DNS',
          'gcih_6896': 'GCIH Gold paper: Detecting Hydan', 'gleg_6': 'GLEG Gold paper: Electronic Contracting in an Insecure World',
          'gsec_10056': 'GSEC Gold paper', 'gslc_2178': 'GSLC Gold paper',
          'gsna_571': 'GSNA Gold paper: A Taxonomy of Information Systems Audits, Assessments and Reviews'}


def clean_paper(t):
    years = Counter(re.findall(r'© SANS Institute (20\d\d)', t))
    year = years.most_common(1)[0][0] if years else None
    HEX = r'(AF19|FA27|2F94|998D|FDB5|DE3D|F8B5|06E4|A169|4E46)'
    raw_lines = [re.sub(r'\s+', ' ', re.sub(HEX, ' ', ln)).strip() for ln in t.split('\n')]
    hkey = lambda x: re.sub(r'^\d+\s+|\s+\d+$', '', x)
    freq = Counter(hkey(x) for x in raw_lines)
    lines = []
    for s in raw_lines:
        if freq[hkey(s)] >= 3 and nwords(s) <= 20:
            continue  # running headers / footers
        if re.match(r'(Author Retains Full Rights|This paper is taken from the GIAC|Interested in learning more|'
                    r'Check out the list of upcoming|at http://www\.giac\.org|Key fingerprint)', s):
            continue
        if not s or WM.match(s) or s.startswith('Key fingerprint') or 'SANS Institute' in s \
                or 'retains full rights' in s or re.search(r'\.{6,}', s) or s.startswith('Global Information Assurance'):
            continue
        lines.append(s)
    # stop at the reference list (last 'References'/'Bibliography' heading in the second half)
    cut = len(lines)
    for i, s in enumerate(lines):
        if i > len(lines) * 0.5 and re.match(r'^(\d+\.?\s*)?(References|Bibliography|Works Cited|Appendix\b)', s, re.I):
            cut = i
            break
    paras, cur = [], []
    for s in lines[:cut]:
        cur.append(s)
        if re.search(r'[.?!:]["”’)]?$', s):
            paras.append(' '.join(cur)); cur = []
    if cur:
        paras.append(' '.join(cur))
    keep = [p for p in paras if nwords(p) >= 15 and re.search(r'[a-z]{3,} [a-z]{3,} [a-z]{2,}', p)]
    return '\n\n'.join(keep), year


for f in sorted((R / 'papers').glob('giac_*.pdf')):
    key = f.stem[5:]
    t = subprocess.run(['pdftotext', str(f), '-'], capture_output=True, text=True).stdout
    text, year = clean_paper(t)
    cert, num = key.split('_')
    r = make_rec(SLUG, 'giac:' + key, TITLES.get(key, key), None, None, 'paper',
                 f'https://www.giac.org/paper/{cert}/{num}/x/107335', text)
    r['year'] = year
    recs.append(r)

# 3 seclists Security Basics
sec = []
for lst in ('basics', 'pen-test', 'fulldisclosure'):
    sec += parse_seclists(SLUG, lst, r'craig|c\.s\.wright|cwright')
# drop footers/sigs typical of his posts
# c.s.wright@unn.ac.uk posts (Apr 2006, 4 msgs) are dropped: inline-quoted text without '>' markers
sec = [r for r in sec if 'unn ac uk' not in r['from']]
DISC = r'(?im)^.*(Liability limited by|scheme approved under|intended recipient|is confidential and may|' \
       r'This (e-?mail|message|communication).{0,40}confidential).*$'
for r in sec:
    r['text'] = re.split(r'\n(Craig Wright|Craig S\.? Wright|Regards,?\s*\n\s*Craig)\b', r['text'])[0].strip()
    r['text'] = re.split(DISC, r['text'])[0].strip()
    r['words'] = nwords(r['text'])
recs += sec

n = write_docs(SLUG, recs)
print('wrote', n, json.dumps(summarize(SLUG), indent=1))
froms = Counter(r.get('from', '') for r in sec)
print(froms.most_common(20))
