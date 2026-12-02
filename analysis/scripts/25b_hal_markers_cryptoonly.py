"""Reverse idiolect test for the Hal hypothesis.
Markers M_H = tokens Hal used (pre-2009) in >= 3 different messages that are rare in the reference population
(author frequency <= 2%, computed on pre-2009 text of everyone except Hal), not topical/Bitcoin.
Score(author) = sum of log(1/af) over M_H tokens present in a 20k-word random sample (mean of 20 samples).
Report Satoshi's rank/z among all authors, and the positive control (Hal's own post-2009 writing)."""
import sys, math, random, json
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import importlib.util
spec = importlib.util.spec_from_file_location("11_rare_markers", Path(__file__).parent / "11_rare_markers.py")
rm = importlib.util.module_from_spec(spec); sys.modules[spec.name] = rm; spec.loader.exec_module(rm)
from common import *

if __name__ == "__main__":
    A = rm.load_all_authors()
    hal = A.pop("cand:hal_finney")
    for k in [k for k in A if "finney" in k]:
        hal += A.pop(k)                                   # all Hal aliases out of the reference pool
    import sqlite3
    con = sqlite3.connect(ROOT / "analysis/cache/population.sqlite")
    hal_pre = [{"text": t, "date": d} for t, d in con.execute(
        "SELECT text, date FROM m WHERE (author LIKE '%finney%' OR author LIKE 'hal@%') AND list IN ('cypherpunks','cryptography','coderpunks','hashcash','e_lang','p2p_hackers') AND date < '2009'")]
    hal_post = [d for d in hal if (d.get("date") or "0000")[:4] >= "2009"]
    A["HAL_POST2009 (positive control)"] = hal_post
    A["SATOSHI"] = load_satoshi()
    A = {a: d for a, d in A.items() if words(d) >= 5000}
    with ProcessPoolExecutor(4) as ex:
        res = list(ex.map(rm._author_sets, A.items(), chunksize=4))
    pre_af = Counter(); n = 0
    for a, pre, per in res:
        if a in ("SATOSHI", "HAL_POST2009 (positive control)"):
            continue
        if pre: pre_af.update(pre); n += 1
    mc = Counter()
    for d in hal_pre:
        mc.update(rm.doc_tokens(d["text"]))
    btc = Counter()
    for a, pre, per in res:
        if a.startswith(("bt:", "dev:")):
            btc.update(set().union(*[ts for _, ts, _ in per]))
    floor = 0.5 / n
    af = lambda t: max(pre_af.get(t, 0) / n, floor)
    M = {t: math.log(1 / af(t)) for t, c in mc.items() if c >= 3 and af(t) <= 0.02 and len(t) >= 3
         and t not in rm.TOPICAL and btc.get(t, 0) < 2 and not any(x in t for x in ("bitcoin", "coin", "hash"))}
    Ms = set(M)
    print(f"reference authors: {n}; Hal pre-2009 words: {words(hal_pre)}; Hal markers: {len(M)}")
    rng = random.Random(0); scores = {}; hits = {}
    for a, pre, per in res:
        tot = sum(x[0] for x in per); vals = []; hh = Counter()
        for s in range(20 if tot >= 20000 else 1):
            idx = list(range(len(per))); rng.shuffle(idx); acc, w = set(), 0
            for i in idx:
                acc |= per[i][1]; w += per[i][0]
                if w >= 20000: break
            inter = acc & Ms; vals.append(sum(M[t] for t in inter)); hh.update(inter)
        scores[a] = float(np.mean(vals)); hits[a] = [t for t, _ in hh.most_common(25)]
    sc = np.array([v for k, v in scores.items() if k not in ("SATOSHI", "HAL_POST2009 (positive control)")])
    mu, sd = sc.mean(), sc.std()
    order = sorted(scores, key=lambda a: -scores[a])
    for k in ["HAL_POST2009 (positive control)", "SATOSHI"]:
        print(f"{k:34s} score={scores[k]:7.1f} z={(scores[k]-mu)/sd:+.2f} rank={order.index(k)+1}/{len(order)} shared={hits[k][:20]}")
    print("\nTop 10 authors carrying Hal's idiolect:")
    for a in order[:10]:
        print(f"   {a[:40]:40s} {scores[a]:7.1f} z={(scores[a]-mu)/sd:+.2f} {hits[a][:8]}")
    json.dump({"n_markers": len(M), "scores": scores, "satoshi_hits": hits["SATOSHI"], "mu": mu, "sd": sd},
              open(ROOT / "analysis/results/rare_markers/hal_markers_in_satoshi_cryptoonly.json", "w"), indent=1)
