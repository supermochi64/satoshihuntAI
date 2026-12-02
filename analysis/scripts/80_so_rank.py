"""Rank Stack Overflow users (2008-07..2011-06; analysis/cache/so/so_users.json.gz from script 76) against Satoshi's code fingerprint.
Same LR as script 75 (P_sat/P_pop from rank75.json, population = Usenet code posters).  Adds: British share in prose,
UTC hour r vs Satoshi, activity by period (Satoshi era Nov 2008-Apr 2011), top tags.  -> analysis/results/code_idiolect/so_rank80.json"""
import gzip, json, math, sys
from collections import Counter
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import code_idiolect as C

ROOT = Path(__file__).resolve().parents[2]
R75 = json.load(open(ROOT / "analysis/results/code_idiolect/rank75.json")); PS, PP = R75["P_sat"], R75["P_pop"]
SAT_H = np.array(json.load(open(next(p for p in (ROOT / "analysis/results/deep_candidates.json", ROOT / "analysis/results/deep/deep_candidates.json") if p.exists())))["SATOSHI_ALL"]["hours"], float)
A = json.load(gzip.open(ROOT / "analysis/cache/so/so_users.json.gz", "rt"))


def lr(res):
    s = 0.0
    for q, v in res.items():
        if v is None or q not in PS: continue
        ps, pp = PS[q], min(max(PP[q], .01), .99); s += math.log10(ps / pp) if v else math.log10((1 - ps) / (1 - pp))
    return s


rows = []
for u, a in A.items():
    if a["code_lines"] < 50: continue
    m, n, res = C.conventions(Counter(a["conv"]), a["code_lines"]); s, st = C.spec_score(Counter(a["spec"]))
    h = np.array([a["hours"].get(str(i), 0) for i in range(24)], float)
    hr = float(np.corrcoef(h / h.sum(), SAT_H / SAT_H.sum())[0, 1]) if h.sum() >= 30 else None
    mo = a["months"]; act = lambda x, y: sum(c for k, c in mo.items() if x <= k <= y)
    rows.append({"user": u, "name": a["name"], "posts": a["posts"], "code_lines": a["code_lines"], "conv": f"{m}/{n}", "testable": n, "log10_LR": round(lr(res), 2),
                 "failed": [q for q, v in res.items() if v is False], "spec_score": s, "strong": st, "spec": a["spec"], "samples": a["samples"][:10],
                 "brit_amer": f"{a['brit']}:{a['amer']}", "brit_share": round(a["brit"] / (a["brit"] + a["amer"]), 2) if a["brit"] + a["amer"] >= 4 else None,
                 "words": a["words"], "hour_r": hr, "first": a["first"], "last": a["last"], "act_2008": act("2008-01", "2008-12"),
                 "act_sat_era": act("2009-01", "2011-04"), "tags": [t for t, _ in Counter(a["tags"]).most_common(6)]})
lrs = np.array([r["log10_LR"] for r in rows if r["testable"] >= 8])
for r in rows: r["LR_pct"] = round(float((lrs < r["log10_LR"]).mean()), 4) if r["testable"] >= 8 and len(lrs) else None
spec = sorted([r for r in rows if r["strong"] >= 2], key=lambda r: (-r["strong"], -r["spec_score"]))
top = sorted([r for r in rows if r["testable"] >= 8], key=lambda r: -r["log10_LR"])[:300]
both = sorted([r for r in rows if r["testable"] >= 8 and r["log10_LR"] >= 1.5 and (r["brit_share"] or 0) >= 0.5], key=lambda r: -r["log10_LR"])
out = {"n_users": len(A), "n_scored": len(rows), "n_testable8": int(len(lrs)), "LR_pctl_50_90_99_999": [round(float(np.percentile(lrs, q)), 2) for q in (50, 90, 99, 99.9)] if len(lrs) else None,
       "spec_hits": spec, "conv_top": top, "conv_and_british": both}
json.dump(out, open(ROOT / "analysis/results/code_idiolect/so_rank80.json", "w"), indent=1)
print("users", len(A), "scored", len(rows), "testable>=8", len(lrs), "LR pctl", out["LR_pctl_50_90_99_999"])
print("\n== SATOSHI-SPECIFIC (strong>=2) =="); [print(r["strong"], r["spec_score"], r["user"], r["name"], r["code_lines"], r["spec"], r["samples"][:4]) for r in spec[:30]]
print("\n== TOP CONVENTIONS ==")
for r in top[:30]: print(f"{r['log10_LR']:5.2f} {r['conv']} u{r['user']} {r['name']!r} lines={r['code_lines']} fail={r['failed']} brit={r['brit_amer']} hr={r['hour_r'] and round(r['hour_r'],2)} {r['first']}..{r['last']} era={r['act_sat_era']} tags={r['tags'][:4]}")
print("\n== CONVENTIONS >=1.5 AND BRITISH SPELLING >=0.5 ==")
for r in both[:30]: print(f"{r['log10_LR']:5.2f} {r['conv']} u{r['user']} {r['name']!r} lines={r['code_lines']} brit={r['brit_amer']} hr={r['hour_r'] and round(r['hour_r'],2)} {r['first']}..{r['last']} tags={r['tags'][:4]}")
