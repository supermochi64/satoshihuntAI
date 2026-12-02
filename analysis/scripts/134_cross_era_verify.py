"""Cross-decade, spelling-agnostic authorship ranking, calibrated on real people.
Input: analysis/cache/stylefeat/<SOURCE>.npz (133) = per author and era feature counts; SATOSHI.npy.
1. Rates per author-era (feature count / words; layout features / sentences; double-space share).  z-scored on the population.
2. Calibration pairs: authors with >= MINW words in BOTH an early era (1: <=2004, or 2: 2005-Oct 2008) and era 3 (2009-2011).
   Feature weight = between-author variance / within-author (era-to-era) variance, learned on half of the pair authors.
3. Test on the other half: each author's era-3 profile is matched against ALL early profiles; report the rank of his own early profile.
   -> recall@1/10/100/1% : what a null result is worth.
4. Rank every early profile against Satoshi's 2008-2010 text; write the top list.
usage: python 134_cross_era_verify.py slashdot [MINW]   -> analysis/results/cross_era/<SOURCE>.json"""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; C = ROOT / "analysis/cache/stylefeat"
src = sys.argv[1]; MINW = int(sys.argv[2]) if len(sys.argv) > 2 else 5000
Z = np.load(C / f"{src}.npz", allow_pickle=True); uid, era, X, names = Z["uid"], Z["era"], Z["X"].astype(np.float64), list(Z["names"])
S = np.load(C / "SATOSHI.npy").astype(np.float64)
iW, iS, iD, iG = names.index("WORDS"), names.index("SENTS"), names.index("dbl"), names.index("sgl")
sl = [i for i, n in enumerate(names) if n.startswith("sl")]


def rates(M):
    M = np.atleast_2d(M); R = M / M[:, [iW]]
    R[:, sl] = M[:, sl] / np.maximum(M[:, [iS]], 1)
    R[:, iD] = M[:, iD] / np.maximum(M[:, iD] + M[:, iG], 1); R[:, iG] = (M[:, iD] + M[:, iG]) / M[:, iW]
    return np.sqrt(np.delete(R, [iW, iS], axis=1))          # variance-stabilising
fn = [n for n in names if n not in ("WORDS", "SENTS")]
# merge eras 1+2 into one 'early' profile per author as well
def collect(e_set):
    d = {}
    for u, e, x in zip(uid, era, X):
        if e in e_set: d[u] = d.get(u, 0) + x
    return {u: x for u, x in d.items() if x[iW] >= MINW}
early, late, e1, e2 = collect({1, 2}), collect({3}), collect({1}), collect({2})
U = sorted(early); E = rates(np.stack([early[u] for u in U])); mu, sd = E.mean(0), E.std(0) + 1e-9
z = lambda R: (R - mu) / sd
ZE = z(E); both = [u for u in U if u in late]; rng = np.random.default_rng(3); rng.shuffle(both); tr, te = both[: len(both) // 2], both[len(both) // 2:]
ix = {u: i for i, u in enumerate(U)}
ZL = {u: z(rates(late[u]))[0] for u in both}
within = np.mean([(ZL[u] - ZE[ix[u]]) ** 2 for u in tr], axis=0); w = 1.0 / (within + 0.05); w /= w.sum()        # between-var is 1 after z-scoring
def rank_of(q, true_i=None):
    d = ((ZE - q) ** 2 * w).sum(1)                           # weighted distance to every early profile
    return (d, int((d < d[true_i]).sum()) + 1) if true_i is not None else (d, None)
ranks = np.array([rank_of(ZL[u], ix[u])[1] for u in te]); N = len(U)
ranks_unw = []
w0 = w.copy(); w = np.ones_like(w) / len(w)
ranks_unw = np.array([rank_of(ZL[u], ix[u])[1] for u in te]); w = w0
rec = lambda r, k: round(float((r <= k).mean()), 3)
cal = {"early_profiles": N, "pairs_train": len(tr), "pairs_test": len(te), "min_words": MINW,
       "weighted": {"median_rank": int(np.median(ranks)), "recall@1": rec(ranks, 1), "recall@10": rec(ranks, 10), "recall@100": rec(ranks, 100), "recall@1%": rec(ranks, max(N // 100, 1)), "recall@5%": rec(ranks, max(N // 20, 1))},
       "unweighted": {"median_rank": int(np.median(ranks_unw)), "recall@1": rec(ranks_unw, 1), "recall@100": rec(ranks_unw, 100), "recall@1%": rec(ranks_unw, max(N // 100, 1))}}
# older gap only: era 1 -> era 3
g = [u for u in te if u in e1 and u in late]
if g:
    U1 = sorted(e1); Z1 = z(rates(np.stack([e1[u] for u in U1]))); i1 = {u: i for i, u in enumerate(U1)}
    r1 = np.array([int(((((Z1 - ZL[u]) ** 2 * w).sum(1)) < (((Z1[i1[u]] - ZL[u]) ** 2 * w).sum())).sum()) + 1 for u in g])
    cal["era1_to_era3"] = {"pairs": len(g), "pool": len(U1), "median_rank": int(np.median(r1)), "recall@1": rec(r1, 1), "recall@100": rec(r1, 100), "recall@1%": rec(r1, max(len(U1) // 100, 1))}
zs = z(rates(S))[0]; d, _ = rank_of(zs); o = np.argsort(d)
topw = sorted(zip(w, fn), reverse=True)[:25]
sat_dev = sorted(zip(np.abs(zs) * w, fn, zs), reverse=True)[:20]
out = {"source": src, "calibration": cal, "top_weight_features": [(n, round(float(x), 4)) for x, n in topw],
       "satoshi_most_distinctive": [(n, round(float(zv), 2)) for _, n, zv in sat_dev],
       "top": [{"uid": U[i], "dist": round(float(d[i]), 4), "words_early": int(early[U[i]][iW]), "dbl_share": round(float(E[i][fn.index("dbl")] ** 2), 2),
                "words_2009_11": int(late[U[i]][iW]) if U[i] in late else 0} for i in o[:1000]]}
(ROOT / "analysis/results/cross_era").mkdir(parents=True, exist_ok=True); json.dump(out, open(ROOT / f"analysis/results/cross_era/{src}.json", "w"), indent=1)
print(json.dumps(cal, indent=1)); print("top-weight features:", [n for _, n in topw[:15]]); print("Satoshi's most distinctive:", [(n, round(float(zv), 1)) for _, n, zv in sat_dev[:12]])
print("closest early profiles to Satoshi:"); [print("  ", r) for r in out["top"][:15]]
# distance calibration: how close is a true cross-era pair, and how close is the nearest stranger?
dt = np.array([float((((ZE[ix[u]] - ZL[u]) ** 2) * w).sum()) for u in te])
dn = np.array([float(np.partition((((ZE - ZL[u]) ** 2) * w).sum(1) + 1e9 * (np.arange(len(U)) == ix[u]), 0)[0]) for u in te[:800]])
print("true-pair distance  p10/p50/p90:", np.percentile(dt, [10, 50, 90]).round(3)); print("nearest-stranger distance p10/p50/p90:", np.percentile(dn, [10, 50, 90]).round(3))
print("Satoshi nearest distances:", [round(float(x), 3) for x in d[o[:5]]], "| share of true pairs closer than Satoshi best:", round(float((dt < d[o[0]]).mean()), 3), "| share of nearest strangers closer than Satoshi best:", round(float((dn < d[o[0]]).mean()), 3))
out["distance_calibration"] = {"true_pair_p10_p50_p90": np.percentile(dt, [10, 50, 90]).round(3).tolist(), "nearest_stranger_p10_p50_p90": np.percentile(dn, [10, 50, 90]).round(3).tolist(), "satoshi_best": round(float(d[o[0]]), 3)}
json.dump(out, open(ROOT / f"analysis/results/cross_era/{src}.json", "w"), indent=1, default=str)
