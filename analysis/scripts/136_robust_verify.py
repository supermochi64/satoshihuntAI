"""Obfuscation-resistant authorship verifier (v2): learned on real cross-era pairs, tested under simulated obfuscation and across genres.
Inputs from 135: analysis/cache/stylefeat2/{slashdot,lists,named}.npz.
Pipeline
  1. counts -> rates per family (sqrt-stabilised); profiles standardised against their own genre population (shift) and the Slashdot spread (scale).
  2. pair vector = |z_a - z_b|.  Logistic verifier trained on Slashdot authors: same person before Nov 2008 vs 2009-11 (positives) and random different people.
     Family dropout during training (a random feature family is blanked in 40 % of pairs) so that no single family is indispensable.
  3. Evaluation on held-out authors: rank of the true earlier profile among all earlier profiles; the same with whole families blanked,
     and with the query's PUNC+CHOICE habits replaced by another person's (simulated deliberate imitation).
  4. Real cross-genre / cross-era checks with named people (list e-mail vs forum/blog/comments) and Satoshi's own channels.
  5. Satoshi (2008-2010) against every earlier profile on Slashdot and the mailing lists; scores are reported with the share of true pairs
     that score at least as high, and the number of strangers expected to.
usage: PYTHONPATH=<usb libs> python 136_robust_verify.py [MINW]   -> analysis/results/robust_verify/summary.json, top_<pool>.json"""
import json, re, sys
import torch
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
ROOT = Path(__file__).resolve().parents[2]; C = ROOT / "analysis/cache/stylefeat3"; OUT = ROOT / "analysis/results/robust_verify"; OUT.mkdir(parents=True, exist_ok=True)
MINW = int(sys.argv[1]) if len(sys.argv) > 1 else 4000
rng = np.random.default_rng(11)


def load(n):
    z = np.load(C / f"{n}.npz", allow_pickle=True); keys = [tuple(k.split("\t")) for k in z["keys"]]
    return keys, z["X"].astype(np.float64), list(z["names"]), list(z["fam"])
SK, SX, names, fam = load("slashdot"); LK, LX, _, _ = load("lists"); NK, NX, _, _ = load("named")
fam = np.array(fam); nm = {n: i for i, n in enumerate(names)}; iW, iS, iP, iT = nm["WORDS"], nm["SENTS"], nm["PARS"], nm["TOKS"]
use = fam != "META"; F = fam[use]; fnames = [n for n, u in zip(names, use) if u]
import os
KEEP = os.environ.get("KEEP_FAMS")                       # e.g. FW,SKEL,CHOICE : formatting-independent families only
GM = np.array([(f in KEEP.split(",")) if KEEP else True for f in F], float)
TAG = ("_" + KEEP.replace(",", "-")) if KEEP else ""
sl = np.array([bool(re.fullmatch(r"sl\d+", n)) for n in names]); par = np.array([bool(re.fullmatch(r"par\d+", n)) for n in names]); sk = fam == "SKEL"


def rates(M):
    M = np.atleast_2d(M); R = M / np.maximum(M[:, [iW]], 1)
    R[:, sl] = M[:, sl] / np.maximum(M[:, [iS]], 1); R[:, par] = M[:, par] / np.maximum(M[:, [iP]], 1); R[:, sk] = M[:, sk] / np.maximum(M[:, [iT]], 1)
    d, g = nm["dbl"], nm["sgl"]; R[:, d] = M[:, d] / np.maximum(M[:, d] + M[:, g], 1); R[:, g] = (M[:, d] + M[:, g]) / np.maximum(M[:, iW], 1)
    return np.sqrt(R[:, use]) * GM


def merge(keys, X, slots):
    d = {}
    for (a, s), x in zip(keys, X):
        if s in slots: d[a] = d.get(a, 0) + x
    return {a: x for a, x in d.items() if x[iW] >= MINW}
S_early, S_late, S_e1 = merge(SK, SX, {"1", "2"}), merge(SK, SX, {"3"}), merge(SK, SX, {"1"})
L_early, L_late = merge(LK, LX, {"1", "2"}), merge(LK, LX, {"3"})
US = sorted(S_early); RS = rates(np.stack([S_early[u] for u in US])); mu_s, sd = RS.mean(0), RS.std(0) + 1e-6
UL = sorted(L_early); RL = rates(np.stack([L_early[u] for u in UL])) if UL else np.zeros((0, use.sum())); mu_l = RL.mean(0) if len(UL) else mu_s
bt = [(k, x) for k, x in zip(NK, NX) if k[0].startswith("bt:") and x[iW] >= 2500]; mu_f = rates(np.stack([x for _, x in bt])).mean(0)
MU = {"comment": mu_s, "email": mu_l, "forum": mu_f, "blog": mu_l, "all": mu_f, "x": mu_l}
zS = (RS - mu_s) / sd; zL = (RL - mu_l) / sd
late_z = {u: ((rates(S_late[u]) - mu_s) / sd)[0] for u in US if u in S_late}
both = sorted(late_z); rng.shuffle(both); tr, te = both[: len(both) // 2], both[len(both) // 2:]; ix = {u: i for i, u in enumerate(US)}
FAMS = ["FW", "PUNC", "LEN", "SKEL", "CHOICE"]; fmask = {f: (F == f) for f in FAMS}


def pairs(users, nneg=8, dropout=0.0):
    X, y = [], []
    for u in users:
        q = late_z[u]; X.append(np.abs(zS[ix[u]] - q)); y.append(1)
        for j in rng.integers(0, len(US), nneg):
            if US[j] != u: X.append(np.abs(zS[j] - q)); y.append(0)
    X = np.array(X); y = np.array(y)
    if dropout:
        for i in np.where(rng.random(len(X)) < dropout)[0]: X[i, fmask[FAMS[rng.integers(0, len(FAMS))]]] = 0
    return X, y
Xtr, ytr = pairs(tr, dropout=0.4)
clf = LogisticRegression(C=0.05, max_iter=400, class_weight="balanced").fit(Xtr, ytr); w, b = clf.coef_[0], float(clf.intercept_[0])


DEV = "cuda" if torch.cuda.is_available() else "cpu"
_tw = torch.tensor(w, dtype=torch.float32, device=DEV); _cache = {}
def _t(Z):
    k = id(Z)
    if k not in _cache: _cache[k] = torch.tensor(np.asarray(Z), dtype=torch.float32, device=DEV)
    return _cache[k]


def scores_many(Q, Z, mask=None, bs=6):
    """GPU: score every query row of Q against every profile of Z -> (len(Q), len(Z)) numpy."""
    Zt = _t(Z); wt = _tw if mask is None else _tw * torch.tensor(mask, dtype=torch.float32, device=DEV); out = []
    Qt = torch.tensor(np.asarray(Q), dtype=torch.float32, device=DEV)
    for i in range(0, len(Qt), bs):
        out.append(((Zt[None, :, :] - Qt[i:i + bs, None, :]).abs() @ wt + b).cpu())
    return torch.cat(out).numpy()


def scores(q, Z, mask=None):
    return scores_many(np.asarray(q)[None, :], Z, mask)[0]


def recall(users, mask=None, swap=None, pool=zS, idx=ix):
    Q = np.stack([late_z[u] for u in users])
    if swap is not None:
        perm = rng.permutation(len(users)); Q = Q.copy(); Q[:, swap] = Q[perm][:, swap]
    Sm = scores_many(Q, pool, mask); own = Sm[np.arange(len(users)), [idx[u] for u in users]]
    r = (Sm > own[:, None]).sum(1) + 1; N = len(pool)
    return {"median_rank": int(np.median(r)), "top1": round(float((r <= 1).mean()), 3), "top10": round(float((r <= 10).mean()), 3), "top100": round(float((r <= 100).mean()), 3), "top1pct": round(float((r <= N // 100).mean()), 3)}
tes = te[:1500]
ev = {"pool_slashdot_early": len(US), "pool_lists_early": len(UL), "train_pairs": len(tr), "test_authors": len(tes), "min_words": MINW, "features": {f: int(fmask[f].sum()) for f in FAMS},
      "all_features": recall(tes)}
for f in FAMS: ev["without_" + f] = recall(tes, mask=(~fmask[f]).astype(float))
ev["without_PUNC_and_CHOICE"] = recall(tes, mask=(~(fmask["PUNC"] | fmask["CHOICE"])).astype(float))
ev["only_SKEL"] = recall(tes, mask=fmask["SKEL"].astype(float)); ev["only_FW_SKEL"] = recall(tes, mask=(fmask["SKEL"] | fmask["FW"]).astype(float))
ev["imitating_other_PUNC_CHOICE"] = recall(tes, swap=(fmask["PUNC"] | fmask["CHOICE"]))
ev["imitating_other_PUNC_CHOICE_scored_without_them"] = recall(tes, mask=(~(fmask["PUNC"] | fmask["CHOICE"])).astype(float), swap=(fmask["PUNC"] | fmask["CHOICE"]))
g = [u for u in tes if u in S_e1]
if g:
    U1 = sorted(S_e1); Z1 = (rates(np.stack([S_e1[u] for u in U1])) - mu_s) / sd; i1 = {u: i for i, u in enumerate(U1)}
    ev["long_gap_upto2004_to_2009_11"] = dict(recall(g, pool=Z1, idx=i1), pool=len(U1), authors=len(g))
# score distributions for true pairs and best strangers
_Sm = scores_many(np.stack([late_z[u] for u in tes]), zS); _own = np.array([ix[u] for u in tes])
tp = _Sm[np.arange(len(tes)), _own].copy(); _Sm[np.arange(len(tes)), _own] = -1e9; bs = _Sm.max(1); del _Sm
ev["score_true_pair_p10_p50_p90"] = np.percentile(tp, [10, 50, 90]).round(2).tolist(); ev["score_best_stranger_p10_p50_p90"] = np.percentile(bs, [10, 50, 90]).round(2).tolist()

# ---- real cross-genre / cross-era people
named = {}
for (a, slot), x in zip(NK, NX):
    if x[iW] >= 2500: named[(a, slot)] = x
def zprof(x, genre): return ((rates(x) - MU.get(genre, mu_l)) / sd)[0]
POOL = np.vstack([zS, zL]) if len(UL) else zS; POOLK = [("slashdot", u) for u in US] + [("lists", u) for u in UL]
xg = []
cands = sorted({a for a, _ in named if a.startswith("cand:")})
for a in cands:
    slots = sorted(s for (aa, s) in named if aa == a)
    for s1 in slots:
        for s2 in slots:
            g1, e1 = s1.split(":"); g2, e2 = s2.split(":")
            if not (e1 < e2 or (e1 == e2 and g1 < g2)): continue
            if g1 == g2 and e1 == e2: continue
            q = zprof(named[(a, s2)], g2); t = zprof(named[(a, s1)], g1)
            sc = scores(q, POOL); st = scores(q, t[None, :])[0]
            xg.append({"who": a[5:], "target": s1, "query": s2, "rank_among": int((sc > st).sum()) + 1, "pool": len(POOL), "score": round(float(st), 2),
                       "share_true_pairs_scoring_lower": round(float((tp < st).mean()), 3)})
ev["cross_genre_named"] = xg
if xg:
    rr = np.array([x["rank_among"] for x in xg]); ev["cross_genre_summary"] = {"tests": len(xg), "median_rank": int(np.median(rr)), "top1": round(float((rr <= 1).mean()), 2), "top10": round(float((rr <= 10).mean()), 2), "top100": round(float((rr <= 100).mean()), 2), "top1pct": round(float((rr <= len(POOL) // 100).mean()), 2)}
# Satoshi internal consistency
sat = {s: x for (a, s), x in zip(NK, NX) if a == "SATOSHI"}
def sat_test(qs, ts, gq, gt):
    q, t = zprof(sat[qs], gq), zprof(sat[ts], gt); sc = scores(q, POOL); st = scores(q, t[None, :])[0]
    return {"query": qs, "target": ts, "rank_among": int((sc > st).sum()) + 1, "score": round(float(st), 2), "share_true_pairs_scoring_lower": round(float((tp < st).mean()), 3)}
ev["satoshi_internal"] = [sat_test("half0", "half1", "forum", "forum"), sat_test("email", "forum", "email", "forum"), sat_test("forum", "email", "forum", "email")]
# ---- Satoshi against the pools
res = {}
for qname, genre in (("all", "forum"), ("forum", "forum"), ("email", "email")):
    q = zprof(sat[qname], genre); sc = scores(q, POOL); o = np.argsort(-sc)
    res[qname] = [{"pool": POOLK[i][0], "author": POOLK[i][1], "score": round(float(sc[i]), 2), "share_true_pairs_scoring_lower": round(float((tp < sc[i]).mean()), 3),
                   "share_best_strangers_scoring_higher": round(float((bs > sc[i]).mean()), 3), "words_early": int((S_early.get(POOLK[i][1]) if POOLK[i][0] == "slashdot" else L_early.get(POOLK[i][1]))[iW])} for i in o[:500]]
    ev[f"satoshi_{qname}_best_score"] = round(float(sc[o[0]]), 2)
top_w = sorted(zip(-w, fnames))[:30]
ev["most_persistent_features"] = [n for _, n in top_w]
json.dump(ev, open(OUT / f"summary{TAG}.json", "w"), indent=1); json.dump(res, open(OUT / f"top_satoshi{TAG}.json", "w"), indent=1)
np.savez(OUT / f"model{TAG}.npz", w=w, b=b, mu_s=mu_s, sd=sd, mu_l=mu_l, mu_f=mu_f, fnames=np.array(fnames))
show = {k: v for k, v in ev.items() if k not in ("cross_genre_named", "most_persistent_features")}
print(json.dumps(show, indent=1)); sg = [x["rank_among"] for x in xg if x["target"].split(":")[0] == x["query"].split(":")[0]]; cg = [x["rank_among"] for x in xg if x["target"].split(":")[0] != x["query"].split(":")[0]]
for lab, v in (("named same-genre", sg), ("named cross-genre", cg)):
    v = np.array(v); print(lab, len(v), "median rank", int(np.median(v)), "top10", round(float((v <= 10).mean()), 2), "top100", round(float((v <= 100).mean()), 2), "top1%", round(float((v <= len(POOL) // 100).mean()), 2))
print("most persistent:", ev["most_persistent_features"][:25])
print("Satoshi (all text) closest profiles:"); [print("  ", r) for r in res["all"][:20]]
