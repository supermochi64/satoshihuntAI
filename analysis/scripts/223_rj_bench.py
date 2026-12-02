"""Our writing methods on the Riddell-Juola replication corpus, which has the same-topic control group the Brennan-Greenstadt corpus lacked.  (23 Nov 2026)
Why: 197 measured the verifier's syntax stream at 84.5 % top-1 on ordinary passages and 6.7 % on deliberately disguised ones (EBG, 45 authors).  Wang, Juola &
Riddell (arXiv 2208.07395; Zenodo 10.5281/zenodo.18729526, CC0) point out that every EBG disguised essay has one topic while the ordinary samples do not, and built
a corpus with a control group writing the same task without disguise.  Here each task group (control, obfuscation, imitation, Google round trips via German /
Japanese / both) is ranked among its own authors with profiles from their ordinary samples; the comparison control vs obfuscation separates the disguise
effect from the topic effect for OUR representations (197's S, L, S+0.3L, FW).  Group sizes differ, so top-1 is also given for random k-author line-ups
(exact: P = C(N-r, k-1) / C(N-1, k-1) for true rank r among N), as in the paper.
usage: python3 223_rj_bench.py CORPUS_DIR   (CORPUS_DIR = .../defending-against-authorship-attribution-corpus/corpus)"""
import glob, importlib.util, json, os, sys
from math import comb
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent; ROOT = HERE.parents[1]
sp = importlib.util.spec_from_file_location("b197", HERE / "197_obfuscation_bench.py"); B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
TASKS = ["control", "obfuscation", "imitation", "backtranslation_de", "backtranslation_ja", "backtranslation_de_ja"]


def rd(f):
    b = open(f, "rb").read()
    for enc in ("utf-8", "cp1252", "latin-1"):
        try: return b.decode(enc)
        except UnicodeDecodeError: pass


def main(root):
    root = Path(root); B.streams.pk = B.V.Packer(); nv = len(B.V.vocab())
    def feats(text):
        s, l = B.streams(text); fw = np.zeros(nv, np.float32)
        for i in s:
            if i < nv: fw[i] += 1
        return {"S": B.ngram_vec(s, 3, B.DS), "L": B.ngram_vec(l, 5, B.DL), "FW": np.sqrt(fw / max(fw.sum(), 1))}
    groups = {}
    for t in TASKS:
        d = root / f"attacks_{t}"
        if not d.exists(): continue
        au = sorted(Path(f).stem for f in glob.glob(str(d / "*.txt")) if (root / Path(f).stem).is_dir() and glob.glob(str(root / Path(f).stem / "*.txt")))
        groups[t] = au
    allau = sorted({a for g in groups.values() for a in g})
    TR = {a: [feats(rd(f)) for f in sorted(glob.glob(str(root / a / "*.txt")))] for a in allau}
    QF = {(t, a): feats(rd(root / f"attacks_{t}" / f"{a}.txt")) for t, g in groups.items() for a in g}
    print(f"authors {len(allau)} | training passages {sum(len(v) for v in TR.values())} | groups " + ", ".join(f"{t} {len(g)}" for t, g in groups.items()), flush=True)
    res = {}
    for rep in ("S", "L", "FW", "S+0.3L"):
        reps = ["S", "L"] if rep == "S+0.3L" else [rep]; Z = {}
        for r_ in reps:
            allreg = np.array([f[r_] for a in allau for f in TR[a]]); mu = allreg.mean(0); sd = allreg.std(0) + 1e-4; Z[r_] = (mu, sd)
        for t, g in groups.items():
            ranks = []; Ssum = None
            for r_ in reps:
                mu, sd = Z[r_]; cent = np.array([(np.mean([f[r_] for f in TR[a]], 0) - mu) / sd for a in g]); Q = np.array([(QF[(t, a)][r_] - mu) / sd for a in g])
                _, Sc = B.rank_true(Q, cent, list(range(len(g)))); Sc = (Sc - Sc.mean(1, keepdims=True)) / Sc.std(1, keepdims=True); w = 0.3 if r_ == "L" else 1.0
                Ssum = w * Sc if Ssum is None else Ssum + w * Sc
            ranks = np.array([int((Ssum[i] > Ssum[i, i]).sum()) + 1 for i in range(len(g))]); N = len(g)
            topk = {k: float(np.mean([comb(N - r, k - 1) / comb(N - 1, k - 1) for r in ranks])) for k in (5, 15) if k <= N}
            res[f"{rep}:{t}"] = {"authors": N, "top1": float(np.mean(ranks == 1)), "chance_top1": 1 / N, "median_rank": float(np.median(ranks)), "top1_of_5": topk.get(5), "top1_of_15": topk.get(15)}
    # ordinary passages, leave one out, inside the control group (same pool size as the control test)
    for rep in ("S", "FW"):
        g = groups.get("control", []); allreg = np.array([f[rep] for a in allau for f in TR[a]]); mu = allreg.mean(0); sd = allreg.std(0) + 1e-4; z = lambda x: (np.asarray(x) - mu) / sd
        cent = np.array([z(np.mean([f[rep] for f in TR[a]], 0)) for a in g]); rk = []
        for ai, a in enumerate(g):
            X = np.array([f[rep] for f in TR[a]])
            for j in range(len(X)):
                C2 = cent.copy(); C2[ai] = z(np.delete(X, j, 0).mean(0)); r, _ = B.rank_true(z(X[j:j + 1]), C2, [ai]); rk.append(r[0])
        rk = np.array(rk); N = len(g); res[f"{rep}:ordinary_loo_control_pool"] = {"authors": N, "top1": float(np.mean(rk == 1)), "chance_top1": 1 / N, "median_rank": float(np.median(rk)),
                                                                              "top1_of_5": float(np.mean([comb(N - r, 4) / comb(N - 1, 4) for r in rk])), "top1_of_15": float(np.mean([comb(N - r, 14) / comb(N - 1, 14) for r in rk]))}
    print(f"\n{'rep:test':34s} {'N':>3s} {'top1':>6s} {'chance':>7s} {'top1|5':>7s} {'top1|15':>8s} {'median':>7s}")
    for k, v in res.items(): print(f"{k:34s} {v['authors']:3d} {v['top1']:6.2f} {v['chance_top1']:7.2f} {v['top1_of_5'] or 0:7.2f} {v['top1_of_15'] or 0:8.2f} {v['median_rank']:7.1f}", flush=True)
    o = ROOT / "analysis/results/deobf/rj_bench.json"; o.parent.mkdir(parents=True, exist_ok=True); json.dump(res, open(o, "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
