"""Fusion sensitivity variant with the calibrated idiolect-variant family of 224 added (24 Nov 2026).
Why: 224 found a weak but calibrated identity channel (low-awareness word formation: joined / hyphenated / spaced variants, nonstandard derivations, repeated
typos).  The fusion of 215 does not contain it.  It shares register with the prose verifier (both favour Windows / tech writers), so it is added as a separate
sensitivity run (TAG _idio); ranking.json / summary.json of 215 are not touched.
  family LR  each store profile's percentile INSIDE ITS COHORT (venue family x length band) under Satoshi's topic-masked forum and e-mail queries (224,
             IDIO_DUMP=1, MIN_PRE_DF=10: only forms that existed before Nov 2008).  A global rank is not usable: long Slashdot / list profiles reach the global
             top 100 about 12x as often as the average unit, and Reddit profiles hardly ever; the cohort percentile removes both effects.  Per unit the best
             percentile over its eras and the two queries, doubled (two looks).  LR = density of the same cohort percentile for the true targets of the cross-site
             same-handle pairs (479 test identities) OF THE SAME LENGTH BAND (short profiles carry almost no signal) in bins <=1e-3 | 1e-2 | 2e-2 | beyond,
             smoothed toward uniform (5 pairs); then the controllable-family damping of 215:
             max(1, (1-Q) LR + Q).  Units outside the dump (and units not in the store) get 1: presence-only, never below 1 (obfuscation rule).
  output     analysis/results/fusion/ranking_idio.json (top 300), summary_idio.json
usage: python3 227_fusion_idio.py   (box; reads satoshis_ssd/fusion/units.npz and analysis/results/deobf/variant_idio_ranks_minpre10.json)
shadow runs (27 Nov 2026; defaults unchanged): 215's FUDIR, FUSION_OUT and TAG apply (output FUSION_OUT/ranking_idio{TAG}.json, summary_idio{TAG}.json).
       research/ranking/README.md, "Shadow runs"."""
import importlib.util, json, math, os
from pathlib import Path
import numpy as np

HERE = Path(__file__).parent; ROOT = HERE.parents[1]
sp = importlib.util.spec_from_file_location("f215", HERE / "215_fusion.py"); F = importlib.util.module_from_spec(sp); sp.loader.exec_module(F)
IDIO = ROOT / os.environ.get("IDIO", "analysis/results/deobf/variant_idio_ranks_minpre10.json")
EDGES = [0.0, 1e-3, 1e-2, 2e-2, 1.0]


def main():
    d = json.load(open(IDIO)); cal = d["calibration_ranks"]["handle_xsite"]
    lr_bins = {}                                                                          # per length band of the true target: short profiles carry almost no signal
    for band in range(4):                                                                 # (band 0 true pairs: median cohort percentile 0.50; band 3: 0.006)
        pct = np.array([x[3] for x in cal if x[1] == band], float); n = len(pct); lr_bins[band] = []
        for a, b in zip(EDGES[:-1], EDGES[1:]):
            k = ((pct > a) & (pct <= b)).sum(); p = (k + 5 * (b - a)) / (n + 5); lr_bins[band].append((a, b, int(k), float(p / (b - a))))   # smoothed toward uniform (5 pairs)
        print(f"band {band}: {n} true pairs | (lo, hi, pairs, LR):", [(a, b, k, round(l, 1)) for a, b, k, l in lr_bins[band]], flush=True)
    def lr_of(p, band):
        for a, b, k, l in lr_bins[band]:
            if a < p <= b: return l
        return lr_bins[band][-1][3]
    best = {}
    for q, rows in d["rows"].items():
        for v, a, e, rk, sc, pc, g in rows:
            if v == "named": continue                                                     # named candidates are ranked by 217, not here
            u = F.unit_key(v, a)
            if pc < best.get(u, (2.0,))[0]: best[u] = (pc, rk, g)
    z = np.load(F.FU / "units.npz", allow_pickle=True); names = [str(x) for x in z["names"]]; R = {f: z[f] for f in F.FAMS}; notes = json.load(open(F.FU / "extras.json"))["notes"]
    pos = {nm: i for i, nm in enumerate(names)}; L = F.effective(R, F.P); lg0 = sum(np.log(L[f]) for f in F.FAMS)
    Lid = np.ones(len(names)); raw = {}; miss = 0
    ovr = json.load(open(ROOT / os.environ["IDIO_LR"])) if os.environ.get("IDIO_LR") else None     # 290 rule v2 (27 Nov 2026): {unit key: raw LR}, missing = 1; default off
    live = json.load(open(F.OUT / "live_config.json")) if (F.OUT / "live_config.json").exists() else {}     # 29 Nov 2026 (v84): live configuration of the output fusion dir
    if ovr is None and live.get("idio_lr"): ovr = json.load(open(ROOT / live["idio_lr"]))                 # v84: idiolect inside the prose value -> {} (all 1)
    for u in (set(best) | set(ovr or ())):
        pc, rk, g = best.get(u, (None, None, ""))
        i = pos.get(u)
        if i is None: miss += 1; continue
        r = float(ovr.get(u, 1.0)) if ovr is not None else lr_of(min(1.0, 2 * pc), int(g.split("/")[-1])); raw[u] = (None if pc is None else round(pc, 7), rk, g, round(r, 1)); Lid[i] = max(1.0, (1 - F.P["Q"]) * r + F.P["Q"])
    lg = lg0 + np.log(Lid); post, pnone = F.posterior(lg, F.P["C"]); post0, pnone0 = F.posterior(lg0, F.P["C"])
    o = np.argsort(-lg)[:300]; r0 = np.argsort(np.argsort(-lg0))
    top = [{"rank": k + 1, "rank_without": int(r0[j]) + 1, "unit": names[j], "log10_LR": round(float(lg[j] / math.log(10)), 3), "log10_LR_without": round(float(lg0[j] / math.log(10)), 3),
            "LR_idio": round(float(Lid[j]), 2), "idio": raw.get(names[j]), "posterior": float(post[j]), "evidence": notes.get(names[j], [])[:8]} for k, j in enumerate(o)]
    summ = {"params": F.P, "bins": lr_bins, "units_with_idio_lr_gt_1": int((Lid > 1).sum()), "units_in_dump_not_in_fusion": miss, "p_none": pnone, "p_none_without": pnone0,
            "posterior_top10_sum": float(post[o[:10]].sum()), "posterior_top100_sum": float(post[o[:100]].sum())}
    out = F.OUT; json.dump(top, open(out / f"ranking_idio{F.TAG}.json", "w"), indent=1); json.dump(summ, open(out / f"summary_idio{F.TAG}.json", "w"), indent=1)      # 215 env FUSION_OUT / TAG (defaults: analysis/results/fusion, "")
    print(json.dumps({k: v for k, v in summ.items() if k not in ("params", "bins")}, indent=1, default=str))
    for t in top[:30]: print(f"{t['rank']:3d} (was {t['rank_without']:>9,}) {t['unit'][:46]:46s} log10LR {t['log10_LR']:5.2f} (was {t['log10_LR_without']:5.2f}) idio LR {t['LR_idio']:6.1f} {t['idio']}")
    for t in top:
        if t["rank"] > 30 and t["LR_idio"] > 3: print(f"  ... {t['rank']:3d} (was {t['rank_without']:>9,}) {t['unit'][:46]:46s} log10LR {t['log10_LR']:5.2f} idio LR {t['LR_idio']:.1f} {t['idio']}")


if __name__ == "__main__":
    main()
