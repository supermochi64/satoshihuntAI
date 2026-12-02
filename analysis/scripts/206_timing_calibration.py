"""How often does an ordinary account of the same size show the co-activity with Satoshi that a lead shows?  (hypothesis passes, 22 Nov 2026)
The battery (204) reports, per lead, posts within 30 / 60 / 180 min of a Satoshi event against the same days moved by whole weeks.  A p of 0.02 is only
meaningful against the population: many heavy posters share Satoshi's weekly trend.  This script runs the same test on every account of the same source
whose deduplicated event count (one event per minute) is within 0.5-2x of the lead's, and reports where the lead falls.
  events     the 180 timing caches (npz: A author index, T unix time, names), window 1 Nov 2008 - 13 Dec 2010; duplicates of one minute dropped
  nulls      weekly: every UTC day moved by a random +-1..4 weeks (weekday and hour kept); local: moved +-1..3 days (hour kept, trend kept)
  output     per lead: observed counts, null means, p (more); population share with a smaller weekly p and a larger z; the account's monthly counts
             2010-2011 next to the source's own monthly volume (does the archive continue after the account stops?)
usage: python 206_timing_calibration.py SRC NAME[|NAME2...] [SRC NAME ...]      (NULL=1000 POP=3000; CPU, minutes)"""
import importlib.util, json, os, random, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent
sp = importlib.util.spec_from_file_location("b204", HERE / "204_hypothesis_battery.py"); B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
sp = importlib.util.spec_from_file_location("t180", HERE / "180_timing_screen.py"); T = importlib.util.module_from_spec(sp); sp.loader.exec_module(T)
NULL = int(os.environ.get("NULL", "1000")); POP = int(os.environ.get("POP", "3000")); rng = np.random.default_rng(5)
WK = np.array([k * 604800 for k in range(-4, 5) if k]); LOC = np.array([k * 86400 for k in (-3, -2, -1, 1, 2, 3)])


def prox(t, St, choices, K, m=(30, 60, 180)):
    """observed and K null counts of events within m minutes of a Satoshi event; all events of one UTC day move together"""
    day = (t // 86400).astype(np.int64); u, inv = np.unique(day, return_inverse=True)
    S = t[None, :] + rng.choice(choices, size=(K, len(u)))[:, inv]
    nn = B.nearest(St, S.ravel()).reshape(S.shape); n0 = B.nearest(St, t)
    return {x: (int((n0 <= x * 60).sum()), (nn <= x * 60).sum(1)) for x in m}


def summary(o, nul):
    return {"obs": o, "null_mean": round(float(nul.mean()), 2), "p_more": round(float((nul >= o).mean()), 4), "z": round(float((o - nul.mean()) / (nul.std() + 1e-9)), 2)}


if __name__ == "__main__":
    St = B.satoshi_events(); args = sys.argv[1:]; out = {}
    for src, names in zip(args[::2], args[1::2]):
        A, Tt, nm = T.load(src); ix = {str(x): i for i, x in enumerate(nm)}
        Tt = Tt.astype(np.float64); win = (Tt >= B.A0) & (Tt < B.A1)
        # one event per author and minute
        key = A[win].astype(np.int64) * 10**8 + (Tt[win] // 60).astype(np.int64); key = np.unique(key); Aw = key // 10**8; Tw = (key % 10**8) * 60.0
        cnt = np.bincount(Aw, minlength=len(nm))
        ids = [ix[n] for n in names.split("|") if n in ix]
        if not ids: print(src, names, "not in cache"); continue
        t = np.sort(np.concatenate([Tw[Aw == i] for i in ids])); n = len(t)
        R = {"events_dedup": n, "events_raw": int(sum(int(((A == i) & win).sum()) for i in ids))}
        pw = prox(t, St, WK, NULL); pl = prox(t, St, LOC, NULL)
        R["weekly"] = {m: summary(*pw[m]) for m in pw}; R["local"] = {m: summary(*pl[m]) for m in pl}
        # population of the same size
        cand = np.where((cnt >= 0.5 * n) & (cnt <= 2 * n))[0]; cand = np.array([c for c in cand if c not in ids])
        if len(cand) > POP: cand = rng.choice(cand, POP, replace=False)
        order = np.argsort(Aw, kind="stable"); As, Ts = Aw[order], Tw[order]; lo = np.searchsorted(As, cand); hi = np.searchsorted(As, cand, side="right")
        P = {m: [] for m in (30, 60, 180)}; PL = {m: [] for m in (30, 60, 180)}
        for c, a, b in zip(cand, lo, hi):
            tc = np.sort(Ts[a:b]); qw = prox(tc, St, WK, 300); ql = prox(tc, St, LOC, 300)
            for m in P: P[m].append(summary(*qw[m])); PL[m].append(summary(*ql[m]))
        R["population"] = {"accounts": int(len(cand))}
        for m in P:
            pz = np.array([x["z"] for x in P[m]]); pp = np.array([x["p_more"] for x in P[m]]); lz = np.array([x["z"] for x in PL[m]])
            R["population"][m] = {"share_with_larger_weekly_z": round(float((pz >= R["weekly"][m]["z"]).mean()), 4), "share_with_smaller_weekly_z": round(float((pz <= R["weekly"][m]["z"]).mean()), 4),
                                  "share_with_weekly_p_le": round(float((pp <= R["weekly"][m]["p_more"]).mean()), 4), "share_with_smaller_local_z": round(float((lz <= R["local"][m]["z"]).mean()), 4),
                                  "share_with_larger_local_z": round(float((lz >= R["local"][m]["z"]).mean()), 4), "median_weekly_z": round(float(np.median(pz)), 2), "median_local_z": round(float(np.median(lz)), 2)}
        # does the account stop while the archive continues?
        allT = Tt[A == ids[0]] if len(ids) == 1 else np.concatenate([Tt[A == i] for i in ids])
        mon = lambda x: np.array([datetime.fromtimestamp(v, timezone.utc).strftime("%Y-%m") for v in x])
        am = mon(allT); um, uc = np.unique(am, return_counts=True)
        R["account_months"] = {k: int(v) for k, v in zip(um, uc) if k >= "2010-01"}; R["account_last"] = datetime.fromtimestamp(float(allT.max()), timezone.utc).isoformat()
        samp = Tt[rng.choice(len(Tt), min(len(Tt), 2_000_000), replace=False)]; sm = mon(samp); vm, vc = np.unique(sm, return_counts=True)
        scale = len(Tt) / len(samp); R["source_months_est"] = {k: int(v * scale) for k, v in zip(vm, vc) if "2009-10" <= k <= "2012-12"}
        out[f"{src}:{names}"] = R; print(json.dumps({f"{src}:{names}": R}, indent=1), flush=True)
    p = HERE.parents[1] / "analysis/results/hypothesis/timing_calibration.json"; old = json.load(open(p)) if p.exists() else {}; old.update(out); json.dump(old, open(p, "w"), indent=1)
