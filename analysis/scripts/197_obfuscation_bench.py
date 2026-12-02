"""Do our writing methods survive DELIBERATE human obfuscation?  Known-answer test on the Extended Brennan-Greenstadt adversarial corpus.
The project assumes Satoshi disguised his writing and calls the verifier's syntax view "obfuscation-robust", but that was only ever tested against changes of
venue and years, never against people who were TRYING to hide.  This corpus (Brennan, Afroz, Greenstadt 2012; public in the JStylo repository,
jsan_resources/corpora/amt) has 45 authors, each with about 14 ordinary 500-word passages, ONE passage written while deliberately hiding their style
("obfuscation") and two written imitating another writer ("imitation").  For each representation the author profile is built from the ordinary passages and
   regular      one held-out ordinary passage -> right author?   (leave one passage out)
   obfuscation  the disguised passage         -> right author?
   imitation    the imitation passages        -> right author?
Representations:
   S   the verifier's syntax stream, exactly the token mapping of 141 (500 kept words, shape classes, punctuation; 1-3-grams, hashed, Hellinger)
   L   the verifier's layout stream (case shapes, punctuation, spacing; 1-5-grams)
   S+L fused z-scores
   M   the 52 either/or habit markers of 163 (likelihood ratio, author model from the ordinary passages)
   FW  the 500 kept words alone (unigrams) - the classic function-word baseline
Nearest author by cosine on standardised features (no PLDA: 45 authors, tiny texts); chance is 2.2 %.  Read the DROP from regular to obfuscation.
usage: PYTHONPATH=<libs> VIEWS_DIR=<sat_views> python 197_obfuscation_bench.py CORPUS_DIR   (CORPUS_DIR = .../jsan_resources/corpora/amt)   numpy, seconds"""
import glob, importlib.util, json, os, re, sys, zlib
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent
sp = importlib.util.spec_from_file_location("v141", HERE / "141_views.py"); V = importlib.util.module_from_spec(sp); sp.loader.exec_module(V)
sp = importlib.util.spec_from_file_location("p188", HERE / "188_planted_rank.py"); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P); S = P.S
DS, DL = 1 << 15, 1 << 13


def streams(text):
    """S ids and L ids of a text, as 141 packs them (sentence-first variant of the S id after a sentence end)"""
    pk = streams.pk; s = []; l = []; first = True
    for tok in V.TOKRX.findall(V.unwrap(text)):
        v = pk[tok]; l.append((v >> 22) & 63)
        if v & (1 << 30): continue                                                    # whitespace: layout only
        s.append((v >> 11) & 2047 if first else v & 2047); first = bool(v & (1 << 29)) or (first and not (v & (1 << 28)))
    return s, l


def ngram_vec(ids, nmax, D):
    x = np.zeros(D, np.float32); a = np.array(ids, np.int64)
    for n in range(1, nmax + 1):
        if len(a) < n: break
        h = np.zeros(len(a) - n + 1, np.int64)
        for k in range(n): h = (h * 1000003 + a[k:len(a) - n + 1 + k] + 1) & 0xFFFFFFFF
        np.add.at(x, (h * 2654435761 + n) % D, 1.0)
    return np.sqrt(x / max(x.sum(), 1))


def rank_true(Q, C, true):
    """rows of Q against author centroids C (cosine); 1-based rank of the true author"""
    Qn = Q / np.maximum(np.linalg.norm(Q, axis=1, keepdims=True), 1e-9); Cn = C / np.maximum(np.linalg.norm(C, axis=1, keepdims=True), 1e-9); Sc = Qn @ Cn.T
    return np.array([int((Sc[i] > Sc[i, t]).sum()) + 1 for i, t in enumerate(true)]), Sc


if __name__ == "__main__":
    streams.pk = V.Packer(); root = Path(sys.argv[1]); A = sorted(p.name for p in root.iterdir() if p.is_dir()); R = {}; nv = len(V.vocab())
    for a in A:
        fs = sorted(glob.glob(str(root / a / "*.txt"))); rd = lambda f: open(f, encoding="utf-8", errors="replace").read()
        R[a] = {"reg": [rd(f) for f in fs if re.search(r"_\d\d_[\d_]+\.txt$", f)], "obf": [rd(f) for f in fs if "obfuscation" in f], "imi": [rd(f) for f in fs if "imitation" in f]}
    A = [a for a in A if len(R[a]["reg"]) >= 6 and R[a]["obf"]]; print(f"authors {len(A)} | ordinary passages {sum(len(R[a]['reg']) for a in A)} (median words {int(np.median([len(t.split()) for a in A for t in R[a]['reg']]))}) | obfuscation {sum(len(R[a]['obf']) for a in A)} | imitation {sum(len(R[a]['imi']) for a in A)}", flush=True)

    def feats(text):
        s, l = streams(text); fw = np.zeros(nv, np.float32)
        for i in s:
            if i < nv: fw[i] += 1
        return {"S": ngram_vec(s, 3, DS), "L": ngram_vec(l, 5, DL), "FW": np.sqrt(fw / max(fw.sum(), 1)), "M": np.array(S.count(text), np.float64)}
    F = {a: {k: [feats(t) for t in R[a][k]] for k in ("reg", "obf", "imi")} for a in A}; out = {}
    PI = np.load(S.RES / "PI.npy") if (S.RES / "PI.npy").exists() else None
    for rep in ("S", "L", "FW"):
        allreg = np.array([f[rep] for a in A for f in F[a]["reg"]]); mu = allreg.mean(0); sd = allreg.std(0) + 1e-4; z = lambda x: (np.asarray(x) - mu) / sd; res = {}
        cent = np.array([z(np.mean([f[rep] for f in F[a]["reg"]], 0)) for a in A])
        # regular: leave the passage out of its author's centroid
        q = []; tr = []; rk = []
        for ai, a in enumerate(A):
            X = np.array([f[rep] for f in F[a]["reg"]])
            for j in range(len(X)):
                C2 = cent.copy(); C2[ai] = z(np.delete(X, j, 0).mean(0)); r, _ = rank_true(z(X[j:j + 1]), C2, [ai]); rk.append(r[0])
        res["regular"] = np.array(rk)
        for kind, lab in (("obf", "obfuscation"), ("imi", "imitation")):
            Q = np.array([f[rep] for a in A for f in F[a][kind]]); tr = [ai for ai, a in enumerate(A) for _ in F[a][kind]]; res[lab], Sc = rank_true(z(Q), cent, tr); out[(rep, lab)] = (Sc, tr)
        out[rep] = res
    # S+L: fused per-query z-scores
    res = {}
    for lab in ("obfuscation", "imitation"):
        (Ss, tr), (Sl, _) = out[("S", lab)], out[("L", lab)]; zz = lambda M_: (M_ - M_.mean(1, keepdims=True)) / M_.std(1, keepdims=True); Sf = zz(Ss) + 0.3 * zz(Sl); res[lab] = np.array([int((Sf[i] > Sf[i, t]).sum()) + 1 for i, t in enumerate(tr)])
    out["S+0.3L"] = res
    # M: habit markers, likelihood ratio as in 163/188 (needs the cached population prior)
    if PI is not None:
        res = {"regular": [], "obfuscation": [], "imitation": []}; models = []
        for a in A: models.append(np.sum([f["M"] for f in F[a]["reg"]], 0))
        def score_all(cnt, skip_author=None, minus=None):
            sc = []
            for ai in range(len(A)):
                m = models[ai] - (minus if (minus is not None and ai == skip_author) else 0); WS, _ = P.model(m, PI); L, _ = S.loglr(cnt[None, :].astype(np.int32), WS, PI); sc.append(float(P.variants(L)["all"][0]))
            return np.array(sc)
        for ai, a in enumerate(A):
            for f in F[a]["reg"][:4]: sc = score_all(f["M"], ai, f["M"]); res["regular"].append(int((sc > sc[ai]).sum()) + 1)
            for kind, lab in (("obf", "obfuscation"), ("imi", "imitation")):
                for f in F[a][kind]: sc = score_all(f["M"]); res[lab].append(int((sc > sc[ai]).sum()) + 1)
        out["M"] = {k: np.array(v) for k, v in res.items()}
    print(f"\n{'representation':16s} {'test':12s} {'n':>4s} {'top-1':>7s} {'top-5':>7s} {'median rank':>12s}   (chance: top-1 {100 / len(A):.1f} %, top-5 {500 / len(A):.1f} %, median {len(A) // 2})"); J = {}
    for rep in ("S", "L", "S+0.3L", "FW", "M"):
        if rep not in out: continue
        for lab in ("regular", "obfuscation", "imitation"):
            if lab not in out[rep]: continue
            r = out[rep][lab]; print(f"{rep:16s} {lab:12s} {len(r):4d} {np.mean(r == 1) * 100:6.1f}% {np.mean(r <= 5) * 100:6.1f}% {int(np.median(r)):12d}", flush=True); J[f"{rep}:{lab}"] = {"n": int(len(r)), "top1": float(np.mean(r == 1)), "top5": float(np.mean(r <= 5)), "median_rank": float(np.median(r))}
    json.dump(J, open(S.RES / "obfuscation_bench.json", "w"), indent=1)
