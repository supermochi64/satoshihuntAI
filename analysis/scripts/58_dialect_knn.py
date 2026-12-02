"""Nonparametric check: which labelled reference writers have a dialect profile closest to Satoshi's?
Vector = smoothed share of variant A for alternations where Satoshi has >=2 tokens + log rate for rate markers that are informative
(Satoshi or classes non-zero); z-scored over references (>=15k words); Euclidean distance.  Reports nearest-50 class mix and
class enrichment (share among k nearest / base share), for k = 25, 50, 100, 200.  Also an 'L2 index' (non-native construction rate)
and a 'British colloquial index' per class vs Satoshi.  Output analysis/results/dialect/knn.json"""
import json, math, sys
from collections import Counter
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import importlib.util
spec = importlib.util.spec_from_file_location("m57", Path(__file__).parent / "57_dialect_model.py"); M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
import dialect_features as DF

lab = M.load_refs(); S = M.satoshi()
ALT = [k for k in DF.ALT if not M.EXCL.search(k) and S.get(f"{k}:A", 0) + S.get(f"{k}:B", 0) >= 2]
RATES = [k for k in DF.RATE if not M.EXCL.search(k) and (k.startswith(("uk_", "us_", "au_", "ca_", "l2_", "eu_", "ie_", "sc_", "nz_", "sg_")))]
def vec(x):
    v = [(x.get(f"{k}:A", 0) + 0.5) / (x.get(f"{k}:A", 0) + x.get(f"{k}:B", 0) + 1) for k in ALT]
    v += [math.log((x.get(k, 0) + 0.5) / x["words"] * 1e4) for k in RATES]; return v
refs = [(a, c, x) for a, (c, x) in lab.items() if x["words"] >= 15000]
X = np.array([vec(x) for _, _, x in refs]); mu, sd = X.mean(0), X.std(0) + 1e-9; Z = (X - mu) / sd
s = (np.array(vec(S)) - mu) / sd
d = np.sqrt(((Z - s) ** 2).sum(1)); order = np.argsort(d)
base = Counter(c for _, c, _ in refs); N = len(refs)
out = {"features": ALT + RATES, "n_refs": N, "base": dict(base), "nearest": [], "enrichment": {}}
for k in (25, 50, 100, 200):
    cc = Counter(refs[i][1] for i in order[:k])
    out["enrichment"][k] = {c: {"n": cc[c], "ratio": round((cc[c] / k) / (base[c] / N), 2)} for c in sorted(base, key=lambda c: -cc[c]) if cc[c]}
for i in order[:30]:
    a, c, x = refs[i]; out["nearest"].append({"class": c, "dist": round(float(d[i]), 2), "words": x["words"], "author": a[:3] + "…"})
# where does Satoshi sit relative to the distribution of within-class distances? (is he an outlier for every class?)
pct = {}
for c in base:
    idx = [i for i, r in enumerate(refs) if r[1] == c]
    cen = Z[idx].mean(0); dd = np.sqrt(((Z[idx] - cen) ** 2).sum(1)); ds = float(np.sqrt(((s - cen) ** 2).sum()))
    pct[c] = {"satoshi_dist_to_centroid": round(ds, 2), "class_median": round(float(np.median(dd)), 2), "pct_of_class_closer": round(float((dd < ds).mean()), 3)}
out["centroid_check"] = dict(sorted(pct.items(), key=lambda t: t[1]["satoshi_dist_to_centroid"]))
# indices
L2 = ["l2_possibility_to", "l2_since_years", "l2_until_now", "l2_more_easy", "l2_mass_plural", "l2_explain_me", "l2_discuss_about", "l2_depends_of", "l2_in_internet", "l2_return_back", "eu_dotdate"]
BRC = ["uk_bloody", "uk_rubbish", "uk_reckon", "uk_mate", "uk_cheers", "uk_shall", "uk_whilst", "uk_bloke", "uk_quid", "uk_fortnight", "uk_brilliant", "uk_lovely", "uk_fancy"]
USC = ["us_gotten", "us_kinda", "us_you_guys", "us_gonna", "ph_of_off", "us_awesome", "us_dude"]
def idx(x, keys): return sum(x.get(k, 0) for k in keys) / x["words"] * 1e4
out["indices_per10k"] = {"SATOSHI": {"L2": round(idx(S, L2), 2), "BritColloq": round(idx(S, BRC), 2), "AmColloq": round(idx(S, USC), 2)}}
for c in base:
    xs = [x for _, cc, x in refs if cc == c]
    for nm, keys in (("L2", L2), ("BritColloq", BRC), ("AmColloq", USC)):
        v = np.array([idx(x, keys) for x in xs])
        out["indices_per10k"].setdefault(c, {})[nm] = [round(float(np.percentile(v, q)), 2) for q in (10, 50, 90)]
        out["indices_per10k"][c][nm + "_share_ge_satoshi"] = round(float((v >= idx(S, keys)).mean()), 3) if nm != "BritColloq" else round(float((v <= idx(S, keys)).mean()), 3)
json.dump(out, open(M.OUT / "knn.json", "w"), indent=1)
print("features", len(ALT), "+", len(RATES), "refs", N)
for k, e in out["enrichment"].items(): print(f"k={k}:", {c: (v['n'], v['ratio']) for c, v in list(e.items())[:7]})
print("centroid:", {c: (v["satoshi_dist_to_centroid"], v["pct_of_class_closer"]) for c, v in out["centroid_check"].items()})
print("indices (Satoshi; class 10/50/90 pct; share of class at least as extreme):")
for c, v in out["indices_per10k"].items(): print("  ", c, v)
