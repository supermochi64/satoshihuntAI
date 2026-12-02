"""Shortlist at the reading depth the planted-account test (188) justifies, ordered by an INDEPENDENT channel.
188 control: a hidden list/Usenet account of a known person lands within the best F50 (about 0.23 %) of its size band in half the cases.  So the honest cut on
Satoshi's ranking is "best F50 of the band" (about 4,800 accounts), not "reaches his own lower quartile" (a handful).  Nobody can read 4,800 accounts, and the
habit score has done its work at that point; what orders the shortlist must not use the same markers.  Here: his subjects (topic counts of 163, weighted by rarity
as in 179).  Printed: how much the shortlist is enriched in his rare subjects against all ranked authors (if habits pick up nothing real, enrichment is 1), and
the shortlisted accounts that mention at least two of {time-stamping, proof-of-work, digital cash} or carry the highest topic weight.
usage: PYTHONPATH=<libs> python 189_shortlist.py [VARIANT=capped] [TOP=80]   -> analysis/results/small_screen/shortlist_<variant>.json   (numpy, a minute)"""
import importlib.util, json, sys
from pathlib import Path
import numpy as np
sp = importlib.util.spec_from_file_location("p188", Path(__file__).parent / "188_planted_rank.py"); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P); S = P.S
VAR = sys.argv[1] if len(sys.argv) > 1 else "capped"; TOP = int(sys.argv[2]) if len(sys.argv) > 2 else 80; T0 = 1 + 2 * P.NP; TN = [t[0] for t in S.TOPICS]; NT = len(TN)

if __name__ == "__main__":
    z = np.load(S.RES / "variant_scores.npz", allow_pickle=True); keys, ven, words, t = z["keys"], z["venue"], z["words"], z[VAR]; F50 = json.load(open(S.RES / "planted_rank.json"))["summary"]["ALL mail pairs"][VAR]["F50"]
    p = P.tail(t, words); TC = np.zeros((len(keys), NT), np.int32)
    for v in sorted(set(ven)):
        c = np.load(S.OUT / f"{v}.npz", allow_pickle=True); ix = {str(k): i for i, k in enumerate(c["keys"])}; m = np.flatnonzero(ven == v); TC[m] = c["C"][[ix[str(k)] for k in keys[m]], T0:T0 + NT]
    sl = p <= F50; W = np.zeros(len(keys))
    for lo, hi in P.BANDS:
        m = (words >= lo) & (words < hi); share = np.maximum((TC[m] > 0).mean(0), 1e-7); W[m] = (np.minimum(TC[m], 3) * np.log(1 / share)).sum(1)
    pw = P.tail(W, words); rare = (TC[:, :3] > 0).sum(1)
    print(f"variant {VAR}: ranked {len(keys)} | F50 {F50:.4f} | shortlist {int(sl.sum())} | by venue {dict(zip(*np.unique(ven[sl], return_counts=True)))}")
    print("enrichment of the shortlist in his subjects (share mentioning it: shortlist vs all ranked, same size mix not enforced):")
    for k in range(NT): a, b = (TC[sl, k] > 0).mean(), (TC[:, k] > 0).mean(); print(f"   {TN[k]:16s} shortlist {a * 100:6.3f} %  all {b * 100:6.3f} %  x{a / max(b, 1e-9):.2f}  (n {int((TC[sl, k] > 0).sum())})")
    for lo, hi in P.BANDS:
        m = (words >= lo) & (words < hi); a, b = (rare[m & sl] >= 1).mean() if (m & sl).any() else 0, (rare[m] >= 1).mean(); print(f"   band {lo}-{hi}: any of time-stamping / proof-of-work / digital cash: shortlist {a * 100:.2f} % ({int((rare[m & sl] >= 1).sum())} of {int((m & sl).sum())}) vs all {b * 100:.2f} %  x{a / max(b, 1e-9):.2f}")
    print(f"   two or more of the three rare subjects: shortlist {int((rare[sl] >= 2).sum())} | all ranked {int((rare >= 2).sum())} (expected in the shortlist by chance {(rare >= 2).sum() * sl.mean():.2f})")
    idx = np.flatnonzero(sl); o = idx[np.lexsort((pw[idx], -rare[idx]))][:TOP]; out = []
    print(f"\nshortlisted accounts, most of his rare subjects first, then topic weight:")
    for i in o:
        r = {"venue": str(ven[i]), "author": str(keys[i]), "words": int(words[i]), "habit_tail": float(p[i]), "habit": round(float(t[i]), 2), "topic_tail": float(pw[i]), "topics": {TN[k]: int(TC[i, k]) for k in range(NT) if TC[i, k]}}; out.append(r)
        print(f"   {r['venue']:8s} {r['author'][:42]:42s} words {r['words']:7d} | habit {r['habit']:6.2f} tail {r['habit_tail']:.1e} | topic tail {r['topic_tail']:.1e} | {r['topics']}", flush=True)
    json.dump({"F50": F50, "shortlist": int(sl.sum()), "rows": out, "all": [{"venue": str(ven[i]), "author": str(keys[i]), "words": int(words[i]), "habit_tail": float(p[i]), "topic_tail": float(pw[i])} for i in idx]}, open(S.RES / f"shortlist_{VAR}.json", "w"))
