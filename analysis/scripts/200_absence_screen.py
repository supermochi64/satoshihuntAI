"""Absence screen: which account goes quiet exactly when Satoshi's mining machine goes quiet?
Obfuscation-proof by construction.  He could change his wording, his code layout and the hours he chose to post, but the gaps in his own mining (199) are a
physical record of a machine being off, and he could not have known that the extranonce resets would be read back fifteen years later.  If he was away from his
desk, the miner stopped AND any other account of his fell silent in the same window.
So this screen uses ABSENCE, not presence: for every account, how much of its activity falls inside his miner's outage windows, against how much its own rate
predicts.  A real match is an account that is unusually SILENT in those windows.
  windows  the outages of `199_miner_outages.py` (>= MINH hours, no message of his inside: he was away, not merely quiet), total W hours
  per account  n events in the period, k of them inside the windows; expected k0 = n * W / T.  Score = -log10 P(K <= k) under Poisson(k0)   (one-sided: silence)
  null     the same windows shifted by +-1..NSH weeks; the shifted score distribution gives the empirical significance, so weekly and seasonal rhythms
           (weekends, holidays, term time) cannot produce a hit by themselves
Accounts with fewer than MINN events in the period are not scored (nothing can be said).  No text, no code, no hours-of-day feature is used anywhere.
usage: PYTHONPATH=<libs> python 200_absence_screen.py SRC [...]      SRC = nntp | usenet3 | slashdot | so | reddit | btalk ... (timing caches of 180)
       env: MINH=12 MINN=200 NSH=8 TOP=40                         -> analysis/results/timing/absence_<src>.json   (numpy; GPU not needed)"""
import importlib.util, json, os, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent; ROOT = HERE.parents[1]
sp = importlib.util.spec_from_file_location("t180", HERE / "180_timing_screen.py"); T = importlib.util.module_from_spec(sp); sp.loader.exec_module(T)
MINH = float(os.environ.get("MINH", "12")); MINN = int(os.environ.get("MINN", "200")); NSH = int(os.environ.get("NSH", "8")); TOP = int(os.environ.get("TOP", "40"))
ts = lambda s: int(datetime.fromisoformat(s.replace("Z", "+00:00")).replace(tzinfo=timezone.utc).timestamp())


def windows():
    """his miner's outages: >= MINH hours and no message of his inside (he was away from the machine, not just quiet)"""
    d = json.load(open(ROOT / "analysis/results/timing/miner_outages.json"))
    W = [(ts(r["stop_utc"] + "Z"), ts(r["restart_utc"] + "Z")) for r in d["outages"] if r["hours"] >= MINH and not r["events_inside"]]
    return sorted(W)


def inside(T_, W):
    """count per event whether it falls in any window (W sorted, disjoint)"""
    a = np.array([w[0] for w in W]); b = np.array([w[1] for w in W]); j = np.searchsorted(a, T_, "right") - 1
    return (j >= 0) & (T_ < b[np.clip(j, 0, len(b) - 1)])


def logp_le(k, mu):
    """-log10 P(K <= k) for Poisson(mu), vectorised, k small"""
    k = np.asarray(k, np.int64); mu = np.asarray(mu, float); out = np.zeros(len(k)); term = np.exp(-mu); cum = term.copy()
    for i in range(1, int(k.max()) + 1):
        term = term * mu / i; cum = np.where(k >= i, cum + term, cum)
    return -np.log10(np.clip(cum, 1e-300, 1.0))


if __name__ == "__main__":
    W = windows(); T0 = min(w[0] for w in W); T1 = max(w[1] for w in W); span = T1 - T0; wh = sum(b - a for a, b in W)
    print(f"his absence windows: {len(W)} totalling {wh / 3600:.0f} h inside {datetime.utcfromtimestamp(T0):%Y-%m-%d} .. {datetime.utcfromtimestamp(T1):%Y-%m-%d} ({span / 3600:.0f} h) = {wh / span * 100:.2f} % of the period", flush=True)
    for src in sys.argv[1:]:
        A, Tt, names = T.load(src); m = (Tt >= T0) & (Tt < T1); A, Tt = A[m], Tt[m]; nA = len(names)
        n = np.bincount(A, minlength=nA); k = np.bincount(A[inside(Tt, W)], minlength=nA); sel = np.flatnonzero(n >= MINN)
        print(f"\n{src}: {len(Tt)} events in the period, {nA} accounts, {len(sel)} with >= {MINN} events", flush=True)
        if not len(sel): continue
        mu = n[sel] * wh / span; sc = logp_le(k[sel], mu)
        NU = np.zeros((2 * NSH, len(sel)))                                            # null: the same windows shifted by whole weeks, so weekly rhythm cannot score
        for i, sh in enumerate([s * 604800 for s in list(range(1, NSH + 1)) + [-s for s in range(1, NSH + 1)]]):
            Ws = [(a + sh, b + sh) for a, b in W]; ks = np.bincount(A[inside(Tt, Ws)], minlength=nA)[sel]; NU[i] = logp_le(ks, mu)
        q99 = np.quantile(NU, 0.99); q999 = np.quantile(NU, 0.999); mx = NU.max()
        beat = (NU >= sc[None, :]).mean(0)                                            # share of shifts that score at least as high for the same account
        print(f"   null (windows shifted by +-1..{NSH} weeks): 99th pct {q99:.2f}, 99.9th {q999:.2f}, max {mx:.2f} | real scores above the null max: {int((sc > mx).sum())}", flush=True)
        own = int((sc > NU.max(0)).sum()); print(f"   accounts more silent in his windows than in all {2 * NSH} of their own shifted copies: {own} (chance alone gives about {len(sel) / (2 * NSH + 1):.0f})", flush=True)
        o = np.argsort(-(sc - NU.max(0)))[:TOP]; rows = []
        for i in o:
            j = sel[i]; rows.append({"account": str(names[j]), "events": int(n[j]), "in_windows": int(k[i]), "expected": round(float(mu[i]), 1), "score": round(float(sc[i]), 2), "null_max_for_this_account": round(float(NU[:, i].max()), 2), "shifts_at_least_as_high": round(float(beat[i]), 3)})
        print(f"   {'account':38s} {'events':>7s} {'in windows':>11s} {'expected':>9s} {'score':>7s} {'own null max':>13s} {'shifts >=':>10s}")
        for r in rows[:TOP]: print(f"   {r['account'][:38]:38s} {r['events']:7d} {r['in_windows']:11d} {r['expected']:9.1f} {r['score']:7.2f} {r['null_max_for_this_account']:13.2f} {r['shifts_at_least_as_high']:10.3f}", flush=True)
        o2 = ROOT / "analysis/results/timing"; o2.mkdir(parents=True, exist_ok=True); json.dump({"windows": [[int(a), int(b)] for a, b in W], "window_hours": wh / 3600, "share": wh / span, "null_q99": float(q99), "null_max": float(mx), "rows": rows}, open(o2 / f"absence_{src}.json", "w"), indent=1)
