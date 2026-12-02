"""Document-level screen: single posts on Satoshi's subjects, ranked by his habits, whoever (or nobody) signed them.
Every author-level screen misses text that has no stable author key: Slashdot "Anonymous Coward", remailer and guest posts, throw-away names, munged Usenet addresses
(140 drops nobody@/nospam@/invalid addresses), one-off blog comment names, and people whose text is split over many addresses.  Here the unit is the post:
  keep a post if it has >= 120 words and at least TWO mentions from {time-stamping, proof-of-work, digital cash}  (the knowledge he showed in 2008), written before Nov 2008;
  score it with the 163 habit model (log LR over the either/or markers) and list the best, with the author key only as a label.
A single post of a few hundred words cannot identify anyone (163: about 9 % of strangers reach his lower quartile at 150-400 words); the output is a reading list.
usage: PYTHONPATH=<libs> python 177_doc_screen.py VENUE [...]   -> analysis/results/small/doc_screen.json   (CPU pass over the shards, GPU scoring)"""
import glob, gzip, importlib.util, json, multiprocessing as mp, os, sys
from pathlib import Path
import numpy as np
sp = importlib.util.spec_from_file_location("s163", Path(__file__).parent / "163_small_screen.py"); S = importlib.util.module_from_spec(sp); sp.loader.exec_module(S)
NP = S.NP; T0 = 1 + 2 * NP; LIM = int(os.environ.get("LIM", "200810"))


def shard(args):
    v, f = args; out = []
    try:
        with gzip.open(f, "rt", encoding="utf-8", errors="replace") as fh:
            for l in fh:
                try: x = json.loads(l)
                except Exception: continue
                a, ym, t = x[:3]
                if ym > LIM or len(t) < 700: continue
                k = [len(r.findall(t)) for r in S.TX[:3]]
                if sum(k) < 2: continue
                c = S.count(t[:60000])
                if c[0] >= 120: out.append((v, a, ym, x[3] if len(x) > 3 else "", c, t[:700]))
    except EOFError: pass
    return out


if __name__ == "__main__":
    D = []
    with mp.Pool(int(os.environ.get("NPROC", "8"))) as pool:
        for v in sys.argv[1:]:
            fs = sorted(glob.glob(f"{S.SH[v]}/{v}/shard-*.jsonl.gz")); n0 = len(D)
            for o in pool.imap_unordered(shard, [(v, f) for f in fs]): D += o
            print(f"{v}: posts on his subjects before {LIM}: {len(D) - n0}", flush=True)
    docs = S.satoshi_text(); Sx = np.array(S.count("\n\n".join(docs))); sa = Sx[1:1 + 2 * NP:2].copy(); sb = Sx[2:2 + 2 * NP:2].copy(); jd = [n for n, *_ in S.PAIRS].index("double space after a sentence : single")
    Se = np.array(S.count("\n\n".join(json.loads(l).get("clean") or "" for l in open(S.ROOT / "corpus/satoshi/emails.jsonl")))); sa[jd] = Se[1 + 2 * jd]; sb[jd] = Se[2 + 2 * jd]; use = (sa + sb) >= 4
    Cs = [np.load(f, allow_pickle=True)["C"] for f in sorted(glob.glob(str(S.OUT / "*.npz")))]; C = np.concatenate(Cs); a = C[:, 1:1 + 2 * NP:2]; b = C[:, 2:2 + 2 * NP:2]; t = a + b; fr = a / np.maximum(t, 1); PI = np.zeros((NP, len(S.GRID)))
    for j in range(NP): PI[j] = np.histogram(fr[t[:, j] >= 10, j], np.linspace(0, 1, len(S.GRID) + 1))[0] + 2.0
    PI /= PI.sum(1, keepdims=True); lw_ = sa[:, None] * np.log(S.GRID) + sb[:, None] * np.log(1 - S.GRID); WS = np.exp(lw_ - lw_.max(1, keepdims=True)); WS = WS / WS.sum(1, keepdims=True) * 0.9 + 0.1 / len(S.GRID); WS = np.where(use[:, None], WS, PI)
    X = np.array([d[4] for d in D], np.int32).reshape(-1, S.K); L, tot = S.loglr(X, WS, PI); rng = np.random.default_rng(0); words = " \n\n ".join(docs[i] for i in rng.permutation(len(docs))).split(" "); rows = []
    for lo, hi, n in ((120, 400, 250), (400, 1500, 800), (1500, 10 ** 9, 3000)):
        samp = np.array([S.count(" ".join(words[s:s + n])) for s in range(0, len(words) - n, max(n // 2, 120))][:300]); _, ts = S.loglr(samp, WS, PI); m = np.flatnonzero((X[:, 0] >= lo) & (X[:, 0] < hi)); thr = float(np.quantile(ts, 0.25)); o = m[np.argsort(-tot[m])]
        print(f"\nposts of {lo}-{hi} words: {len(m)} | Satoshi's own {n}-word samples q25 {thr:.2f}, median {np.median(ts):.2f} | posts at or above his q25: {int((tot[m] >= thr).sum())} ({(tot[m] >= thr).mean() * 100 if len(m) else 0:.2f} %), above his median: {int((tot[m] >= np.median(ts)).sum())}", flush=True)
        for i in o[:int(os.environ.get("TOP", "40"))]:
            v, au, ym, grp, c, snip = D[i]; rows.append({"band": f"{lo}-{hi}", "venue": v, "author": au, "ym": ym, "group": grp, "words": int(c[0]), "habit_loglr": round(float(tot[i]), 2), "topics": {S.TOPICS[k][0]: int(c[T0 + k]) for k in range(len(S.TOPICS)) if c[T0 + k]}, "start": snip})
            print(f"   {tot[i]:6.2f} {v:8s} {ym} {str(au)[:34]:34s} {str(grp)[:28]:28s} words {int(c[0]):5d} | " + " ".join(f"{S.TOPICS[k][0]} {int(c[T0 + k])}" for k in range(len(S.TOPICS)) if c[T0 + k]) + " | " + " ".join(snip[:150].split()), flush=True)
    S.RES.mkdir(parents=True, exist_ok=True); json.dump(rows, open(S.RES / "doc_screen.json", "w"), indent=1)
