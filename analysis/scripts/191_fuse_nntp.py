"""Three independent channels crossed on Usenet 2002-2010 display names: habits x hours x subjects (and the clock).
188 showed what the habit channel is worth on list/Usenet text (a hidden account lands in the best 1 % of its size band in 72 % of planted cases) and that it was
wrongly used as a veto on the text-free shortlists (V32, V33).  Here nothing is a veto; each channel is a cut whose base rate is measured on all ranked nntp authors,
and what is read is the intersection, against the number expected if the channels were independent:
  H  habits: tail share within the size band <= HCUT (0.01), marker set VARIANT (capped: spelling out, persona-settable markers cannot cost)
  T  hours : >= 60 dated posts, <= 5 % of them 07-13 UTC, and the 24-hour UTC profile correlates >= RCUT (0.8) with Satoshi's   (ukclock_parts of 185, all years)
  K  subjects: at least one mention of time-stamping, proof-of-work, digital cash, cryptography or p2p
  U  British clock (>= 80 % +0100 in summer and +0000 in winter)  - reported, not required
Also printed: the corrected habit position of the 133 "UK clock, American hours" accounts of V33.
usage: PYTHONPATH=<libs> python 191_fuse_nntp.py [VARIANT=capped]   -> analysis/results/small_screen/fuse_nntp_<variant>.json   (numpy, minutes)"""
import importlib.util, json, os, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent
sp = importlib.util.spec_from_file_location("p188", HERE / "188_planted_rank.py"); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P); S = P.S
sp = importlib.util.spec_from_file_location("t180", HERE / "180_timing_screen.py"); T180 = importlib.util.module_from_spec(sp); sp.loader.exec_module(T180)
VAR = sys.argv[1] if len(sys.argv) > 1 else "capped"; HCUT = float(os.environ.get("HCUT", "0.01")); RCUT = float(os.environ.get("RCUT", "0.8")); T0 = 1 + 2 * P.NP; TN = [t[0] for t in S.TOPICS]
PARTS = Path(__import__('os').path.expanduser('~') + "/satoshis_ssd/timing_cache/ukclock_parts")

if __name__ == "__main__":
    z = np.load(S.RES / "variant_scores.npz", allow_pickle=True); tail = {k: P.tail(z[k], z["words"]) for k in P.VARS}; m = z["venue"] == "nntp"; keys = z["keys"][m]; words = z["words"][m]; tl = {k: v[m] for k, v in tail.items()}; ix = {str(k): i for i, k in enumerate(keys)}
    C = np.zeros((len(keys), 29), np.int64)
    for f in sorted(PARTS.glob("*.npz")):
        p = np.load(f, allow_pickle=True); j = np.array([ix.get(str(a), -1) for a in p["names"]]); ok = j >= 0; np.add.at(C, j[ok], p["C"][ok])
    n = C[:, 0]; H24 = C[:, 5:].astype(float); sh = np.bincount(T180.satoshi() % 86400 // 3600, minlength=24).astype(float); ps = sh / sh.sum(); Pr = H24 / np.maximum(n, 1)[:, None]
    r = ((Pr - Pr.mean(1, keepdims=True)) * (ps - ps.mean())).sum(1) / np.maximum(np.sqrt(((Pr - Pr.mean(1, keepdims=True)) ** 2).sum(1) * ((ps - ps.mean()) ** 2).sum()), 1e-12); silent = H24[:, 7:13].sum(1) / np.maximum(n, 1)
    c = np.load(S.OUT / "nntp.npz", allow_pickle=True); cx = {str(k): i for i, k in enumerate(c["keys"])}; TC = c["C"][[cx[str(k)] for k in keys], T0:T0 + len(TN)]
    has = n >= 60; Hc = tl[VAR] <= HCUT; Tc = has & (silent <= 0.05) & (r >= RCUT); Kc = (TC[:, :5] > 0).any(1); su = C[:, 1] + C[:, 2]; wi = C[:, 3] + C[:, 4]; U = has & (su >= 15) & (wi >= 15) & (C[:, 1] >= 0.8 * su) & (C[:, 3] >= 0.8 * wi)
    N = int(has.sum()); f = lambda x: int((x & has).sum())
    print(f"nntp authors ranked (>= 800 words): {len(keys)} | with >= 60 dated posts: {N} | variant {VAR}")
    print(f"   H habits best {HCUT * 100:g} %: {f(Hc)} | T hours like his: {f(Tc)} ({f(Tc) / N * 100:.2f} %) | K his subjects: {f(Kc)} ({f(Kc) / N * 100:.2f} %) | U British clock: {f(U)}")
    for nm, a, b in (("H and T", Hc, Tc), ("H and K", Hc, Kc), ("T and K", Tc, Kc), ("H and U", Hc, U)):
        print(f"   {nm}: {f(a & b)} | expected if independent {f(a) * f(b) / N:.1f} | x{f(a & b) / max(f(a) * f(b) / N, 1e-9):.2f}")
    print(f"   H and T and K: {f(Hc & Tc & Kc)} | expected if independent {f(Hc) * f(Tc) * f(Kc) / N ** 2:.2f}")
    print(f"   habit position of authors with his hours (T): median tail {np.median(tl[VAR][Tc]):.3f} (0.5 = no relation) | of British clock + his hours (U and T, {f(U & Tc)}): median {np.median(tl[VAR][U & Tc]) if (U & Tc).any() else float('nan'):.3f}")
    rows = lambda idx: [{"author": str(keys[i]), "words": int(words[i]), "posts": int(n[i]), **{"tail_" + k: round(float(tl[k][i]), 4) for k in ("all", "capped", "neutral")}, "silent_07_13": round(float(silent[i]), 3), "hour_corr": round(float(r[i]), 2), "british_clock": bool(U[i]), "topics": {TN[k]: int(TC[i, k]) for k in range(len(TN)) if TC[i, k]}} for i in idx]
    pr = lambda R: [print(f"   {x['author'][:34]:34s} words {x['words']:7d} posts {x['posts']:6d} | tail all {x['tail_all']:.4f} capped {x['tail_capped']:.4f} neutral {x['tail_neutral']:.4f} | 07-13 {x['silent_07_13'] * 100:4.1f} % r {x['hour_corr']:.2f} {'UKclock ' if x['british_clock'] else ''}| {x['topics']}", flush=True) for x in R]
    i1 = np.flatnonzero(Hc & Tc); i1 = i1[np.lexsort((tl[VAR][i1], ~Kc[i1]))]; out = {"H_T": rows(i1)}
    print(f"\nH and T ({len(i1)}), his subjects first, then habit position:"); pr(out["H_T"][:int(os.environ.get("TOP", "70"))])
    i2 = np.flatnonzero(U & Tc); i2 = i2[np.argsort(np.minimum(tl["capped"][i2], tl["neutral"][i2]))]; out["U_T"] = rows(i2)
    print(f"\nBritish clock and his hours ({len(i2)}; the V33 population restricted to ranked authors), by corrected habit position:"); pr(out["U_T"][:40])
    json.dump(out, open(S.RES / f"fuse_nntp_{VAR}.json", "w"))
