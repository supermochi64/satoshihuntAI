"""One summed ranking instead of hard cuts (follow-up of the recall measurement 176).
176 showed that the rule "reaches Satoshi's own lower quartile" loses about two thirds of a person's EARLIER writing; a cut on the population does better, and no
single cut should decide.  Here every author of the 163 screen gets two pieces of evidence, each expressed as a tail probability among authors of the same size band:
  habits : share of authors in the band with a habit score (163 log LR) at least as high
  topics : share of authors in the band with a topic weight at least as high; topic weight = sum over his 8 subjects of min(mentions, 3) * log(1 / share of authors
           in the band who mention it at all)   (rare subjects such as time-stamping or proof-of-work count more than "money")
and the sum  S = -log10(p_habits) - log10(p_topics)  ranks them (Fisher's combination; under independence the null distribution is known, and it is also measured:
the correlation of the two parts is printed).  Authors under 800 words are not ranked (163: nothing can be decided there).
usage: python 179_summed_rank.py [TOP]   -> analysis/results/small_screen/summed_rank.json   (reads scores.npz of `163 score`; numpy, seconds)"""
import json, os, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; RES = ROOT / "analysis/results/small_screen"; TOP = int(sys.argv[1]) if len(sys.argv) > 1 else 60
TOPICS = ["time-stamping", "proof-of-work", "digital cash", "cryptography", "p2p", "money", "t7", "t8"]
try:
    import importlib.util; sp = importlib.util.spec_from_file_location("s163", Path(__file__).parent / "163_small_screen.py"); S = importlib.util.module_from_spec(sp); sp.loader.exec_module(S); TOPICS = [t[0] for t in S.TOPICS]
except Exception: pass
SC = os.environ.get("SCORES", "scores.npz"); z = np.load(RES / SC, allow_pickle=True); keys, venue, words, score, topics = z["keys"], z["venue"], z["words"], z["score"].astype(np.float64), z["topics"]


def tail(x):                                                                    # empirical P(X >= x) within the group, ties share the upper rank
    o = np.sort(x); return (len(x) - np.searchsorted(o, x, "left")) / len(x)


rows = []; S_all = np.full(len(keys), np.nan); PH = np.ones(len(keys)); PT = np.ones(len(keys))
for lo, hi in ((800, 1500), (1500, 5000), (5000, 20000), (20000, 10 ** 9)):
    m = np.flatnonzero((words >= lo) & (words < hi)); tp = topics[m]; share = np.maximum((tp > 0).mean(0), 1e-7); w = (np.minimum(tp, 3) * np.log(1 / share)).sum(1)
    ph = tail(score[m]); pt = tail(w); pt[w == 0] = 1.0; s = -np.log10(ph) - np.log10(pt); S_all[m] = s; PH[m] = ph; PT[m] = pt
    r = np.corrcoef(np.argsort(np.argsort(score[m])), np.argsort(np.argsort(w)))[0, 1]
    print(f"\nband {lo}-{hi} words: {len(m)} authors | rank correlation habits~topics {r:+.3f} | S quantiles 99 % {np.quantile(s, 0.99):.2f}, 99.9 % {np.quantile(s, 0.999):.2f}, 99.99 % {np.quantile(s, 0.9999):.2f}, max {s.max():.2f}", flush=True)
    for i in m[np.argsort(-s)][:TOP]:
        t = {TOPICS[k]: int(topics[i, k]) for k in range(topics.shape[1]) if topics[i, k]}; rows.append({"band": f"{lo}-{hi}", "venue": str(venue[i]), "key": str(keys[i]), "words": int(words[i]), "S": round(float(S_all[i]), 2), "p_habits": float(PH[i]), "p_topics": float(PT[i]), "habit_score": round(float(score[i]), 2), "topics": t})
        print(f"   S {S_all[i]:5.2f} | habits p {PH[i]:.1e} (score {score[i]:6.2f}) topics p {PT[i]:.1e} | {str(venue[i]):8s} {str(keys[i])[:40]:40s} words {int(words[i]):7d} | " + ", ".join(f"{a} {b}" for a, b in t.items()), flush=True)
json.dump(rows, open(RES / ("summed_rank.json" if SC == "scores.npz" else "summed_rank_" + SC.replace(".npz", "") + ".json"), "w"), indent=1)
