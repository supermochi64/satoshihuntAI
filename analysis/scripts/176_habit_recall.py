"""How often would the small-sample habit screen (163) find a person's EARLIER writing?  (recall across years, measured on other people)
163 was calibrated with Satoshi's own 2008-10 text cut into samples: that gives the recall for text of the same years and register (75 % at his lower quartile by
construction).  What the screen is used for is different: finding what he wrote years before.  This script measures that on stand-ins: authors with a large LATE
sample (the "target", playing Satoshi's 2008-10 corpus) and text from an EARLY window.  For every stand-in the 163 model is built from his late text exactly as for
Satoshi (same markers, same population model), his late text is cut into samples to get his own lower-quartile threshold, and his early samples are scored.
Reported: share of early samples that reach the stand-in's own late lower quartile (the rule used for Satoshi), and recall at a fixed false-positive rate among
strangers of the same size (0.1 % and 1 %).
usage: PYTHONPATH=<libs> python 176_habit_recall.py VENUE EARLY_TO LATE_FROM [EARLY_FROM] [N]   e.g.  usenet 200212 200601   |   usenet 200506 200601 200401   |   reddit 200812 201101
   -> analysis/results/small/recall_<venue>_<early_to>_<late_from>.json   (GPU for the scoring)"""
import glob, gzip, importlib.util, json, multiprocessing as mp, os, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
sp = importlib.util.spec_from_file_location("s163", Path(__file__).parent / "163_small_screen.py"); S = importlib.util.module_from_spec(sp); sp.loader.exec_module(S)
NP = S.NP; LATE_MIN = 25000; SAMP = int(os.environ.get("SAMP", "3000")); EARLY_MIN = SAMP


def shard(args):
    f, e_from, e_to, l_from, per = args; A = defaultdict(lambda: [[], [], 0, 0])
    with gzip.open(f, "rt", encoding="utf-8", errors="replace") as fh:
        for l in fh:
            try: a, ym, t = json.loads(l)[:3]
            except Exception: continue
            if e_from <= ym <= e_to: r = A[a]; r[0].append(t); r[2] += t.count(" ") + 1
            elif ym >= l_from: r = A[a]; r[1].append(t); r[3] += t.count(" ") + 1
    out = []
    for a, (e, la, ne, nl) in A.items():
        if ne >= EARLY_MIN and nl >= LATE_MIN:
            dd = lambda ts: " \n\n ".join(dict.fromkeys(ts)).split(" ")
            ew, lw = dd(e), dd(la)
            if len(ew) < EARLY_MIN or len(lw) < LATE_MIN: continue
            es = [S.count(" ".join(ew[s:s + SAMP])) for s in range(0, len(ew) - SAMP + 1, SAMP)][:6]; ls = [S.count(" ".join(lw[s:s + SAMP])) for s in range(0, min(len(lw), 150000) - SAMP + 1, SAMP)]
            out.append((a, S.count(" ".join(lw[:150000])), es, ls))
            if len(out) >= per: break
    return out


if __name__ == "__main__":
    v, e_to, l_from = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); e_from = int(sys.argv[4]) if len(sys.argv) > 4 else 0; ntar = int(sys.argv[5]) if len(sys.argv) > 5 else 320
    fs = sorted(glob.glob(f"{S.SH[v]}/{v}/shard-*.jsonl.gz")); per = max(ntar // max(len(fs), 1) + 1, 2); T = []
    with mp.Pool(int(os.environ.get("NPROC", "6"))) as pool:
        for o in pool.imap_unordered(shard, [(f, e_from, e_to, l_from, per) for f in fs]): T += o
    T = T[:ntar]; print(f"{v}: stand-ins with >= {LATE_MIN} words from {l_from} on and >= {EARLY_MIN} words in {e_from}-{e_to}: {len(T)}", flush=True)
    Cs = []
    for f in sorted(glob.glob(str(S.OUT / "*.npz"))): Cs.append(np.load(f, allow_pickle=True)["C"])
    C = np.concatenate(Cs); a = C[:, 1:1 + 2 * NP:2]; b = C[:, 2:2 + 2 * NP:2]; t = a + b; fr = a / np.maximum(t, 1); PI = np.zeros((NP, len(S.GRID)))
    for j in range(NP): PI[j] = np.histogram(fr[t[:, j] >= 10, j], np.linspace(0, 1, len(S.GRID) + 1))[0] + 2.0
    PI /= PI.sum(1, keepdims=True); rng = np.random.default_rng(0); pool_ = C[(C[:, 0] >= 1500) & (C[:, 0] < 5000)]; pool_ = pool_[rng.permutation(len(pool_))[:60000]]; rows = []
    for name, late, es, ls in T:
        late = np.array(late); sa = late[1:1 + 2 * NP:2]; sb = late[2:2 + 2 * NP:2]; use = (sa + sb) >= 4; lw_ = sa[:, None] * np.log(S.GRID) + sb[:, None] * np.log(1 - S.GRID); WS = np.exp(lw_ - lw_.max(1, keepdims=True)); WS = WS / WS.sum(1, keepdims=True) * 0.9 + 0.1 / len(S.GRID); WS = np.where(use[:, None], WS, PI)
        _, tl = S.loglr(np.array(ls), WS, PI); _, te = S.loglr(np.array(es), WS, PI); _, h0 = S.loglr(pool_, WS, PI); thr = float(np.quantile(tl, 0.25)); f1, f01 = float(np.quantile(h0, 0.99)), float(np.quantile(h0, 0.999))
        rows.append({"author": name, "markers": int(use.sum()), "late_q25": thr, "late_median": float(np.median(tl)), "early": [float(x) for x in te], "early_at_own_q25": float((te >= thr).mean()), "strangers_at_own_q25": float((h0 >= thr).mean()),
                     "late_at_fp0.1": float((tl >= f01).mean()), "early_at_fp0.1": float((te >= f01).mean()), "late_at_fp1": float((tl >= f1).mean()), "early_at_fp1": float((te >= f1).mean())})
    m = lambda k: float(np.mean([r[k] for r in rows])) if rows else float("nan")
    print(f"   rule used for Satoshi (own lower quartile): same-years samples 0.75 by construction | EARLY samples reach it: {m('early_at_own_q25'):.3f} | strangers reach it: {m('strangers_at_own_q25') * 100:.3f} % (median stand-in {np.median([r['strangers_at_own_q25'] for r in rows]) * 100:.3f} %)")
    print(f"   at 0.1 % false positives: late (same years) {m('late_at_fp0.1'):.3f} | early {m('early_at_fp0.1'):.3f}")
    print(f"   at 1 % false positives:   late (same years) {m('late_at_fp1'):.3f} | early {m('early_at_fp1'):.3f}")
    d = [r for r in rows if r["strangers_at_own_q25"] <= 0.002]
    if d: print(f"   stand-ins as distinctive as Satoshi (<= 0.2 % of strangers reach their q25): {len(d)} | their early samples reach it: {np.mean([r['early_at_own_q25'] for r in d]):.3f}")
    S.RES.mkdir(parents=True, exist_ok=True); json.dump({"venue": v, "early_from": e_from, "early_to": e_to, "late_from": l_from, "n": len(rows), "rows": rows}, open(S.RES / f"recall_{v}_{e_to}_{l_from}.json", "w"))
