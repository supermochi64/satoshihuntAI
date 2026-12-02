"""Habit screen with markers weighted by how well they survive the years  (follow-up of 176: the plain sum of 163 finds only 35-59 % of a person's earlier writing).
163 adds the log likelihood ratios of 52 either/or habits with equal weight.  Some habits are stable for decades (sentence spacing, a spelling), others follow the
venue, the mail program or the year.  Here the weights are LEARNED on stand-ins: people with a large late sample (playing Satoshi's 2008-10 text) and early text.
  train VENUE EARLY_TO LATE_FROM [EARLY_FROM] [N]:
      for every stand-in the 163 model is built from his late text; per-marker log LRs are computed for his own EARLY samples (positives) and for strangers'
      samples of the same size (negatives).  Half of the stand-ins train a logistic model  logit = b + sum_j w_j * LLR_j  with w_j >= 0; the other half tests it:
      share of early samples found at 1 % and 0.1 % false positives, plain sum vs weighted sum.   -> analysis/results/small_screen/stable_weights.json
  apply: rescore every author of the 163 caches against Satoshi with the learned weights -> analysis/results/small_screen/scores_w.npz (same layout as scores.npz;
      `SCORES=scores_w.npz python 179_summed_rank.py` then ranks with it)
usage: PYTHONPATH=<libs> SAMP=3000 python 182_stable_habits.py train usenet 200512 200701 200301 800   |   python 182_stable_habits.py apply      (GPU)"""
import glob, importlib.util, json, multiprocessing as mp, os, sys
from pathlib import Path
import numpy as np, torch
def imp(n, f):
    sp = importlib.util.spec_from_file_location(n, Path(__file__).parent / f); m = importlib.util.module_from_spec(sp); sys.modules[n] = m; sp.loader.exec_module(m); return m
R = imp("r176", "176_habit_recall.py"); S = R.S; NP = S.NP; DEV = "cuda" if torch.cuda.is_available() else "cpu"; WF = S.RES / "stable_weights.json"


def population():
    Cs = [np.load(f, allow_pickle=True) for f in sorted(glob.glob(str(S.OUT / "*.npz")))]; C = np.concatenate([z["C"] for z in Cs]); a = C[:, 1:1 + 2 * NP:2]; b = C[:, 2:2 + 2 * NP:2]; t = a + b; fr = a / np.maximum(t, 1); PI = np.zeros((NP, len(S.GRID)))
    for j in range(NP): PI[j] = np.histogram(fr[t[:, j] >= 10, j], np.linspace(0, 1, len(S.GRID) + 1))[0] + 2.0
    return Cs, C, PI / PI.sum(1, keepdims=True)


def model(sa, sb, PI):
    use = (sa + sb) >= 4; lw_ = sa[:, None] * np.log(S.GRID) + sb[:, None] * np.log(1 - S.GRID); WS = np.exp(lw_ - lw_.max(1, keepdims=True)); WS = WS / WS.sum(1, keepdims=True) * 0.9 + 0.1 / len(S.GRID); return np.where(use[:, None], WS, PI)


if __name__ == "__main__":
    if sys.argv[1] == "train":
        v, e_to, l_from = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); e_from = int(sys.argv[5]) if len(sys.argv) > 5 else 0; ntar = int(sys.argv[6]) if len(sys.argv) > 6 else 800
        import pickle; ck = Path(__import__('os').path.expanduser('~') + f"/satoshis_ssd/logs/standins_{v}_{e_from}_{e_to}_{l_from}_{R.SAMP}_{ntar}.pkl")      # stand-in samples cached: the shard pass takes an hour
        fs = sorted(glob.glob(f"{S.SH[v]}/{v}/shard-*.jsonl.gz")) if not ck.exists() else []; per = max(ntar // max(len(fs), 1) + 1, 2); T = pickle.load(open(ck, "rb")) if ck.exists() else []
        with mp.Pool(int(os.environ.get("NPROC", "4"))) as pool:
            for o in pool.imap_unordered(R.shard, [(f, e_from, e_to, l_from, per) for f in fs]): T += o
        if not ck.exists(): pickle.dump(T, open(ck, "wb"))
        T = T[:ntar]; _, C, PI = population(); rng = np.random.default_rng(0); lo, hi = R.SAMP // 2, int(R.SAMP * 1.7); pool_ = C[(C[:, 0] >= lo) & (C[:, 0] < hi)]; pool_ = pool_[rng.permutation(len(pool_))[:40000]]
        print(f"{v}: stand-ins {len(T)} (>= {R.LATE_MIN} words from {l_from}, >= {R.SAMP} words in {e_from}-{e_to}) | stranger samples {len(pool_)}", flush=True); D = []
        for k, (name, late, es, ls) in enumerate(T):
            late = np.array(late); WS = model(late[1:1 + 2 * NP:2], late[2:2 + 2 * NP:2], PI); Le, _ = S.loglr(np.array(es), WS, PI); Ll, _ = S.loglr(np.array(ls[:12]), WS, PI); L0, _ = S.loglr(pool_[rng.permutation(len(pool_))[:3000]], WS, PI); D.append((Le, Ll, L0))
        bad = sum(1 for e, l, n in D if not (np.isfinite(e).all() and np.isfinite(n).all())); print(f"stand-ins with non-finite log LRs: {bad}", flush=True); D = [d for d in D if np.isfinite(d[0]).all() and np.isfinite(d[1]).all() and np.isfinite(d[2]).all()]
        tr, te = D[0::2], D[1::2]; X = torch.tensor(np.concatenate([np.concatenate([e, n[:600]]) for e, _, n in tr]), device=DEV); y = torch.tensor(np.concatenate([np.concatenate([np.ones(len(e)), np.zeros(600)]) for e, _, n in tr]), device=DEV, dtype=torch.float32)
        raw = torch.zeros(NP, device=DEV, requires_grad=True); b = torch.zeros(1, device=DEV, requires_grad=True); opt = torch.optim.Adam([raw, b], lr=0.05); pw = (y == 0).sum() / (y == 1).sum()
        for it in range(600):
            w = torch.nn.functional.softplus(raw + 0.5413); loss = torch.nn.functional.binary_cross_entropy_with_logits(X @ w + b, y, pos_weight=pw) + 1e-3 * ((w - 1) ** 2).sum(); opt.zero_grad(); loss.backward(); opt.step()
        w = torch.nn.functional.softplus(raw + 0.5413).detach().cpu().numpy()
        def recall(D_, w_):
            out = {0.01: [], 0.001: [], "late0.01": []}
            for Le, Ll, L0 in D_:
                h0 = L0 @ w_; te_ = Le @ w_
                for fp in (0.01, 0.001): out[fp].append(float((te_ >= np.quantile(h0, 1 - fp)).mean()))
                out["late0.01"].append(float(((Ll @ w_) >= np.quantile(h0, 0.99)).mean()))
            return {k: float(np.mean(x)) for k, x in out.items()}
        one = np.ones(NP); r0, r1 = recall(te, one), recall(te, w); names = [n for n, *_ in S.PAIRS]
        # per-marker persistence: mean LLR of a person's own early text minus strangers', per unit of spread (how much one marker alone separates across years)
        dm = np.mean([e.mean(0) - n.mean(0) for e, _, n in D], 0); ds = np.std(np.concatenate([n[:300] for _, _, n in D]), 0) + 1e-9
        print(f"held-out stand-ins {len(te)}: early samples found at 1 % false positives: plain {r0[0.01]:.3f} -> weighted {r1[0.01]:.3f} | at 0.1 %: plain {r0[0.001]:.3f} -> weighted {r1[0.001]:.3f} | same-years samples at 1 %: plain {r0['late0.01']:.3f} -> weighted {r1['late0.01']:.3f}", flush=True)
        print("weights (1 = as before), with each marker's own early-vs-stranger separation:")
        for j in np.argsort(-w): print(f"   w {w[j]:5.2f} | sep {dm[j] / ds[j]:+.3f} | {names[j]}")
        json.dump({"venue": v, "samp": R.SAMP, "standins": len(T), "recall_plain": {str(k): x for k, x in r0.items()}, "recall_weighted": {str(k): x for k, x in r1.items()}, "weights": {names[j]: float(w[j]) for j in range(NP)}}, open(WF, "w"), indent=1); sys.exit()
    # ---------------- apply to Satoshi
    W = json.load(open(WF)); names = [n for n, *_ in S.PAIRS]; w = np.array([W["weights"][n] for n in names]); Cs, C, PI = population(); keys = np.concatenate([z["keys"] for z in Cs]); ven = np.concatenate([[Path(f).stem] * len(z["keys"]) for f, z in zip(sorted(glob.glob(str(S.OUT / "*.npz"))), Cs)])
    docs = S.satoshi_text(); Sx = np.array(S.count("\n\n".join(docs))); sa = Sx[1:1 + 2 * NP:2].copy(); sb = Sx[2:2 + 2 * NP:2].copy(); jd = names.index("double space after a sentence : single")
    Se = np.array(S.count("\n\n".join(json.loads(l).get("clean") or "" for l in open(S.ROOT / "corpus/satoshi/emails.jsonl")))); sa[jd] = Se[1 + 2 * jd]; sb[jd] = Se[2 + 2 * jd]; WS = model(sa, sb, PI)
    L, tot = S.loglr(C, WS, PI); tw = L.astype(np.float64) @ w; rng = np.random.default_rng(0); words = " \n\n ".join(docs[i] for i in rng.permutation(len(docs))).split(" ")
    print(f"authors {len(keys)} | weights from {W['venue']} ({W['standins']} stand-ins): held-out recall at 1 % false positives {W['recall_plain']['0.01']:.3f} -> {W['recall_weighted']['0.01']:.3f}")
    for lo, hi, n in ((1500, 5000, 3000), (5000, 10 ** 9, 8000)):
        samp = np.array([S.count(" ".join(words[s:s + n])) for s in range(0, len(words) - n, max(n // 2, 150))][:300]); Ls, _ = S.loglr(samp, WS, PI); ts = Ls.astype(np.float64) @ w; m = np.flatnonzero((C[:, 0] >= lo) & (C[:, 0] < hi)); h = tw[m]
        print(f"\nband {lo}-{hi} words: {len(m)} authors | weighted score: strangers 99 % {np.quantile(h, .99):.2f}, 99.9 % {np.quantile(h, .999):.2f}, max {h.max():.2f} | Satoshi's own {n}-word samples q10 {np.quantile(ts, .1):.2f}, q25 {np.quantile(ts, .25):.2f}, median {np.median(ts):.2f} | authors at or above his q25: {int((h >= np.quantile(ts, .25)).sum())}, his q10: {int((h >= np.quantile(ts, .1)).sum())}, the 1 % cut: {int((h >= np.quantile(h, .99)).sum())}", flush=True)
        for i in m[np.argsort(-h)][:int(os.environ.get("TOP", "30"))]: print(f"   {tw[i]:6.2f} (plain {tot[i]:6.2f}) {ven[i]:8s} {str(keys[i])[:44]:44s} words {int(C[i, 0]):7d}", flush=True)
    T0 = 1 + 2 * NP; np.savez_compressed(S.RES / "scores_w.npz", keys=keys, venue=ven, words=C[:, 0], score=tw.astype(np.float32), topics=C[:, T0:])
