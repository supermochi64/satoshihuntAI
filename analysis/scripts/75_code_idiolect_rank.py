"""Aggregate analysis/cache/codeid/*.json.gz (script 74) per author and rank against Satoshi's code fingerprint.
Layer 1 SPECIFIC: Satoshi-only macros/identifiers in pre-2009 code (strong_feats >= 2 or score >= 12 -> printed with samples).
Layer 2 CONVENTIONS: 12 binary habits; per-convention likelihood ratio LR_k = P(match|Satoshi)/P(match|population), with
  P(.|Satoshi) from his own 200-line chunks (calibration below) and P(.|population) = empirical share among authors where testable;
  author log10 LR = sum over testable conventions (match: log P_s/P_p ; mismatch: log (1-P_s)/(1-P_p)).
Extra (not in LR, reported): UTC-hour r vs Satoshi, prose British share, posting months 2009-2011 (time budget), hosts, tz.
Output analysis/results/code_idiolect/rank75.json"""
import glob, gzip, json, math, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import code_idiolect as C

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "analysis/results/code_idiolect"; OUT.mkdir(parents=True, exist_ok=True)

# Satoshi calibration
src = ROOT / "corpus/satoshi/supplementary/code/v0.1.0_2009-01-08/src"
fs = [f for f in sorted(list(src.glob("*.cpp")) + list(src.glob("*.h"))) if "uibase" not in f.name and f.name not in ("sha.cpp", "sha.h", "ui.cpp", "ui.h")]
L = []; [L.extend(C.code_text(f.read_text(errors="replace"))) for f in fs]
PS = defaultdict(lambda: [0, 0])
for i in range(0, len(L) - 200, 200):
    _, _, res = C.conventions(C.conv("\n".join(L[i:i + 200])), 200)
    for k, v in res.items():
        if v is not None: PS[k][0] += v; PS[k][1] += 1
P_sat = {k: min(max((a + 0.5) / (n + 1), 0.05), 0.95) for k, (a, n) in PS.items()}
SAT_HOURS = np.array(json.load(open(next(p for p in (ROOT / "analysis/results/deep_candidates.json", ROOT / "analysis/results/deep/deep_candidates.json") if p.exists())))["SATOSHI_ALL"]["hours"], float)

A = {}
for f in glob.glob(str(ROOT / "analysis/cache/codeid/*.json.gz")):
    if "test_" in f: continue
    grp = Path(f).name[:-8]
    for k, v in json.load(gzip.open(f, "rt")).items():
        a = A.setdefault(k, {"names": Counter(), "groups": Counter(), "posts": 0, "code_posts": 0, "code_lines": 0, "spec": Counter(), "conv": Counter(),
                             "months": Counter(), "hours": Counter(), "tz": Counter(), "brit": 0, "amer": 0, "words": 0, "hosts": Counter(), "samples": []})
        a["names"].update(v["names"]); a["groups"][grp.rsplit(".", 1)[0]] += v["posts"]
        for q in ("posts", "code_posts", "code_lines", "brit", "amer", "words"): a[q] += v[q]
        for q in ("spec", "conv", "months", "hours", "tz", "hosts"): a[q].update(v[q])
        a["samples"] += [s + f"  [{grp.rsplit('.', 1)[0]}]" for s in v["samples"]][: max(0, 30 - len(a["samples"]))]
print("authors", len(A), "with code>=50 lines", sum(a["code_lines"] >= 50 for a in A.values()), flush=True)

# population rates per convention
pop = defaultdict(lambda: [0, 0]); conv_res = {}
for k, a in A.items():
    if a["code_lines"] < 50: continue
    m, n, res = C.conventions(a["conv"], a["code_lines"]); conv_res[k] = (m, n, res)
    for q, v in res.items():
        if v is not None: pop[q][0] += v; pop[q][1] += 1
P_pop = {q: (x + 1) / (n + 2) for q, (x, n) in pop.items()}


def hour_r(h):
    x = np.array([h.get(str(i), h.get(i, 0)) for i in range(24)], float)
    return float(np.corrcoef(x / x.sum(), SAT_HOURS / SAT_HOURS.sum())[0, 1]) if x.sum() >= 30 else None


rows = []
for k, (m, n, res) in conv_res.items():
    a = A[k]; lr = 0.0
    for q, v in res.items():
        if v is None or q not in P_sat: continue
        ps, pp = P_sat[q], min(max(P_pop[q], 0.01), 0.99)
        lr += math.log10(ps / pp) if v else math.log10((1 - ps) / (1 - pp))
    s, st = C.spec_score(a["spec"])
    mo = a["months"]; act = lambda y0, y1: sum(c for ym, c in mo.items() if y0 <= ym <= y1)
    rows.append({"author": k, "names": [x for x, _ in a["names"].most_common(2)], "groups": [g for g, _ in a["groups"].most_common(4)],
                 "posts": a["posts"], "code_lines": a["code_lines"], "conv_match": m, "conv_testable": n, "log10_LR": round(lr, 2),
                 "conv_failed": [q for q, v in res.items() if v is False], "spec_score": s, "strong": st, "spec": dict(a["spec"]),
                 "hour_r": hour_r(a["hours"]), "brit_share": round(a["brit"] / (a["brit"] + a["amer"]), 2) if a["brit"] + a["amer"] >= 4 else None,
                 "brit_amer": f"{a['brit']}:{a['amer']}", "act_2006_08": act("2006-01", "2008-12"), "act_2009_11": act("2009-01", "2011-04"),
                 "act_2011_12": act("2011-05", "2012-12"), "span": f"{min(mo)}..{max(mo)}" if mo else "", "tz": dict(Counter(a["tz"]).most_common(3)),
                 "hosts": dict(Counter(a["hosts"]).most_common(3)), "samples": a["samples"][:12]})
lrs = np.array([r["log10_LR"] for r in rows if r["conv_testable"] >= 8])
for r in rows: r["LR_pct"] = round(float((lrs < r["log10_LR"]).mean()), 4) if r["conv_testable"] >= 8 else None
spec_hits = sorted([r for r in rows if r["strong"] >= 2 or r["spec_score"] >= 12], key=lambda r: (-r["strong"], -r["spec_score"]))
# also authors < 50 code lines with specific hits
for k, a in A.items():
    if a["code_lines"] < 50 and a["spec"]:
        s, st = C.spec_score(a["spec"])
        if st >= 2: spec_hits.append({"author": k, "names": list(a["names"])[:2], "code_lines": a["code_lines"], "spec_score": s, "strong": st, "spec": dict(a["spec"]), "samples": a["samples"][:12]})
conv_top = sorted([r for r in rows if r["conv_testable"] >= 8], key=lambda r: -r["log10_LR"])[:300]
sat_self = C.conventions(C.conv("\n".join(L)), len(L))
R = {"P_sat": P_sat, "P_pop": P_pop, "n_authors": len(A), "n_scored": len(rows), "n_testable8": int(len(lrs)),
     "LR_pctl_50_90_99_999": [round(float(np.percentile(lrs, q)), 2) for q in (50, 90, 99, 99.9)] if len(lrs) else None,
     "satoshi_self_conventions": sat_self[:2], "spec_hits": spec_hits, "conv_top": conv_top}
json.dump(R, open(OUT / "rank75.json", "w"), indent=1, default=str)
print("P_sat", {k: round(v, 2) for k, v in P_sat.items()}); print("P_pop", {k: round(v, 2) for k, v in P_pop.items()})
print("scored", len(rows), "testable>=8", len(lrs), "LR pctl", R["LR_pctl_50_90_99_999"])
print("\n== SPECIFIC HITS (Satoshi-only features) ==")
for r in spec_hits[:40]: print(r["strong"], r["spec_score"], r["author"], r["names"], r.get("code_lines"), r["spec"], "\n     ", "\n      ".join(r["samples"][:6]))
print("\n== TOP CONVENTION MATCHES ==")
for r in conv_top[:40]:
    print(f"{r['log10_LR']:6.2f} {r['conv_match']}/{r['conv_testable']} fail={r['conv_failed']} {r['author']} {r['names'][:1]} lines={r['code_lines']} "
          f"hour_r={r['hour_r'] and round(r['hour_r'],2)} brit={r['brit_amer']} act06-08/09-11/11-12={r['act_2006_08']}/{r['act_2009_11']}/{r['act_2011_12']} spec={r['spec']} grp={r['groups'][:2]} tz={r['tz']}")
