"""Dorian S. Nakamoto: the only verifiable written own-text found is his signed 17 March 2014 statement
(released through attorney Ethan Kirschner; scan archived by Cryptome). Possibly lawyer-assisted."""
import sys, subprocess, re
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_other_common import *
SLUG = 'dorian_nakamoto'
pdf = CAND / SLUG / 'raw' / 'cryptome_nakamoto-14-0317.pdf'
t = subprocess.run(['pdftotext', str(pdf), '-'], capture_output=True, text=True).stdout
t = t.split('Dorian Satoshi Nakamoto\nTemple City')[0]
paras = [re.sub(r'\s*\n\s*', ' ', p).strip() for p in re.split(r'\n\s*\n', t) if p.strip()]
text = '\n\n'.join(p for p in paras if not p.startswith('Dorian Satoshi Nakamoto'))
r = make_rec(SLUG, 'statement-2014-03-17', 'Statement denying the Newsweek report', '2014-03-17', None, 'doc',
             'https://cryptome.org/2014/03/nakamoto-14-0317.pdf', text)
r['note'] = 'signed statement released via attorney; may be lawyer-drafted/edited'
print(write_docs(SLUG, [r]), summarize(SLUG))
