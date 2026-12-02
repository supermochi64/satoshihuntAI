"""Dave Kleiman corpus: his posts to SecurityFocus mailing lists archived on seclists.org
(Security Basics; plus funsec / pen-test / full-disclosure where found).
Authorship: From header must contain 'kleiman' (addresses dave@netmedic.net, dave@isecureu.com,
dave@davekleiman.com, dave@ComputerForensicsLLC.com ...). Quoted text, Outlook 'Original Message' blocks,
sign-offs and signatures removed. Usage: python -I cand_other_dave_kleiman.py
"""
import sys, json
from collections import Counter
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_other_common import *
from cand_other_seclists import parse_seclists

SLUG = 'dave_kleiman'
recs = []
for lst in ('basics', 'funsec', 'pen-test', 'fulldisclosure'):
    recs += parse_seclists(SLUG, lst, r'kleiman')
print(Counter(r['from'] for r in recs).most_common())
n = write_docs(SLUG, recs, min_words=3)
print('wrote', n, json.dumps(summarize(SLUG)))
