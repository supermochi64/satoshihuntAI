"""Idiolect-leakage screen: low-awareness word-formation habits and real-word errors of Satoshi, searched across the text store.  (23 Nov 2026, deobfuscation)
Why: a disguise works on what the writer knows he does (spelling variety, colloquialisms, spacing).  Forms a spell checker cannot flag and that most writers do not
know they produce survive it: 'lets' for 'let's', 'per-se', sentence-initial '-wise' coinages ('Bandwidthwise,' 'Codewise,' 'Licensewise,'), 'moreso',
'allright', 'resizeable', 'uncompressible', 'unportable', 'inited', 'doubleclick' as one word, 'broadcasted' (his form until Jan 2009), 'the possibility to',
'until now', 'since N days ago', 'e-mail', 'kinda', ' -- '.  Inventory from 219/220 (analysis/results/deobf/).  Each is common enough to be a habit of his and rare
enough in the population to carry weight; together they form a profile his other identity may share without knowing it.  Adds names only (obfuscation rule).
  input   text store parquet (author, era, n_words, docs) under STORE, all venues and eras (Bitcoin-topic documents already dropped by 140)
  output  analysis/results/deobf/idiolect_screen.json: per feature the share of author-eras using it (by length band), the top author-eras by weighted score
          (sum over features present of -log10 of the share of same-length author-eras using it), and the score distribution
usage: python3 221_idiolect_screen.py [VENUE ...]   (STORE=~/satoshis_ssd/store  MINW=1500)"""
import glob, json, math, os, re, sys
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
ROOT = Path(__file__).resolve().parents[2]
STORE = Path(os.environ.get("STORE", os.path.expanduser("~/satoshis_ssd/store"))); MINW = int(os.environ.get("MINW", "1500"))
F = {"lets_verb": (r"(?:^|[.!?]\s+|\bso |\bthen,? )lets (?:say|go|see|try|use|assume|just|start|hope|look|not)\b", re.I),
     "per_se_hyphen": (r"\bper-se\b", re.I), "wise_initial": (r"(?:^|[.!?]\s+)(?!Other|Like|Clock|Counterclock|Street|Penny|Pound|Weather)[A-Z][a-z]{3,}wise,", 0),
     "moreso": (r"\bmoreso\b", re.I), "allright": (r"\ballright\b", re.I), "resizeable": (r"\bresizeable\b", re.I), "uncompressible": (r"\buncompressible\b", re.I),
     "unportable": (r"\bunportable\b", re.I), "inited": (r"\binited\b", re.I), "doubleclick_word": (r"(?:\bdoubleclick(?:s|ed|ing)?\b|\bDoubleclick(?:s|ed|ing)?\b)", 0),
     "broadcasted": (r"\bbroadcasted\b", re.I), "possibility_to": (r"\bthe possibility to\b", re.I), "until_now": (r"\buntil now\b", re.I),
     "since_ago": (r"\bsince \w+ (?:days|weeks|months|years) ago\b", re.I), "e_mail": (r"\be-mail\b", re.I), "kinda": (r"\bkinda\b", re.I), "dash_dd": (r"\w -- \w", 0)}
RX = {k: re.compile(v, fl | re.M) for k, (v, fl) in F.items()}; K = list(F)
BANDS = [(MINW, 3000), (3000, 6000), (6000, 15000), (15000, 10 ** 9)]


def band(n):
    for i, (a, b) in enumerate(BANDS):
        if a <= n < b: return i
    return -1


def part(f):
    t = pq.read_table(f, columns=["author", "era", "n_words", "docs"]).to_pydict(); rows = []
    for a, e, n, docs in zip(t["author"], t["era"], t["n_words"], t["docs"]):
        if n < MINW: continue
        txt = "\n".join(docs); c = [len(RX[k].findall(txt)) for k in K]
        if any(c): rows.append((a, int(e), int(n), c))
        else: rows.append((None, int(e), int(n), None))               # count the author-era for the base rates, keep no name
    return Path(f).parent.name, rows


def main(venues):
    files = [f for v in venues for f in sorted(glob.glob(str(STORE / v / "part-*.parquet")))]
    with Pool(12) as p: parts = p.map(part, files)
    tot = Counter(); has = defaultdict(Counter); recs = []
    for v, rows in parts:
        for a, e, n, c in rows:
            b = band(n); tot[b] += 1
            if c is None: continue
            for i, k in enumerate(K):
                if c[i]: has[b][k] += 1
            recs.append((v, a, e, n, b, c))
    share = {b: {k: (has[b][k] + 0.5) / (tot[b] + 1) for k in K} for b in tot}
    scored = []
    for v, a, e, n, b, c in recs:
        s = sum(-math.log10(share[b][k]) for i, k in enumerate(K) if c[i]); nf = sum(1 for x in c if x)
        scored.append((s, nf, v, a, e, n, {k: c[i] for i, k in enumerate(K) if c[i]}))
    scored.sort(key=lambda r: -r[0]); allsc = np.array([r[0] for r in scored] + [0.0] * (sum(tot.values()) - len(scored)))
    out = {"author_eras": int(sum(tot.values())), "by_band": {str(BANDS[b]): int(tot[b]) for b in tot},
           "feature_share_by_band": {str(BANDS[b]): {k: round(share[b][k], 6) for k in K} for b in share},
           "score_quantiles": {q: round(float(np.quantile(allsc, q)), 3) for q in (0.5, 0.9, 0.99, 0.999, 0.9999)},
           "top": [{"score": round(s, 3), "features": nf, "venue": v, "author": a, "era": e, "words": n, "hits": h} for s, nf, v, a, e, n, h in scored[:600]]}
    o = ROOT / "analysis/results/deobf/idiolect_screen.json"; o.parent.mkdir(parents=True, exist_ok=True); json.dump(out, open(o, "w"), indent=1)
    print(json.dumps({k: out[k] for k in ("author_eras", "by_band", "score_quantiles")}, indent=1))
    for r in out["top"][:60]: print(f"{r['score']:6.2f} {r['features']:2d} {r['venue']:9s} era {r['era']} {r['words']:7d}w  {str(r['author'])[:44]:44s} {r['hits']}")


if __name__ == "__main__":
    main(sys.argv[1:] or ["lists", "lists2", "usenet", "usenet2", "slashdot", "hn", "reddit", "named", "btalk"])
