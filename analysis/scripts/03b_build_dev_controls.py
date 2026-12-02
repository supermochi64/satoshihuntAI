"""Genre-matched NEGATIVE CONTROLS: Bitcoin developers who are certainly not Satoshi, writing in the
same venue/register as the Bitcoin-developer candidates (bitcoin-development / bitcoin-dev list).
If these also rank near Satoshi, a high rank for Hearn/Andresen/Todd reflects genre/topic, not identity.
Reuses the parsing/cleaning of cand_other_bitcoindev.py.  Output: corpus/controls/<slug>/docs.jsonl"""
import sys, re, json, subprocess, email, email.utils, collections
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from cand_other_bitcoindev import REPO, dec, body_text
from cand_other_common import clean_email_body, parse_mail_date
from pathlib import Path
OUT = (Path(__file__).resolve().parents[2] / 'corpus/controls')
CTRL = {  # name patterns (From display name) -> slug
    'gregory_maxwell': r"Gregory Maxwell", 'pieter_wuille': r"Pieter Wuille", 'jeff_garzik': r"Jeff Garzik",
    'luke_dashjr': r"Luke(-Jr| Dashjr)", 'matt_corallo': r"Matt Corallo", 'wladimir_van_der_laan': r"Wladimir( J\. van der Laan)?",
    'jorge_timon': r"Jorge Tim[oó]n", 'eric_lombrozo': r"Eric Lombrozo", 'mark_friedenbach': r"Mark Friedenbach",
    'gavin_EXCLUDED': r"$^",
}
ls = subprocess.run(['git', '-C', str(REPO), 'ls-tree', '-r', 'HEAD'], capture_output=True, text=True, check=True).stdout.split('\n')
p = subprocess.Popen(['git', '-C', str(REPO), 'cat-file', '--batch'], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
out = collections.defaultdict(list); seen = set()
for l in ls:
    if not l: continue
    sha = l.split()[2]
    p.stdin.write((sha + '\n').encode()); p.stdin.flush()
    n = int(p.stdout.readline().split()[2]); b = p.stdout.read(n); p.stdout.read(1)
    m = email.message_from_bytes(b)
    name, addr = email.utils.parseaddr(dec(m.get('From')))
    name = name.strip().strip('"').strip("'").strip()
    name = re.sub(r" via .*$", "", name)
    slug = next((s for s, pat in CTRL.items() if re.fullmatch(pat, name)), None)
    if not slug: continue
    mid = (m.get('Message-ID') or sha).strip()
    if mid in seen: continue
    seen.add(mid)
    date, dt = parse_mail_date(m.get('Date'))
    if not date or date[:4] > '2016': continue        # match the 2011-2016 era of the dev candidates
    body, _ = body_text(m)
    text = clean_email_body(body.replace('\r\n', '\n'))
    if len(text.split()) < 5: continue
    out[slug].append({"id": mid, "author": slug, "title": dec(m.get('Subject')), "date": date, "datetime_utc": dt,
                      "genre": "email", "source_url": "https://gnusha.org/pi/bitcoindev/" + mid.strip('<>') + "/",
                      "text": text, "words": len(text.split())})
p.stdin.close(); p.wait()
for s, recs in out.items():
    (OUT / s).mkdir(parents=True, exist_ok=True)
    with open(OUT / s / 'docs.jsonl', 'w') as f:
        for r in recs: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print(s, len(recs), sum(r['words'] for r in recs))
