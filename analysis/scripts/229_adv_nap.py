"""Disguise-robust verifier: nuisance attribute projection (NAP) learned from deliberately disguised writing.  (24 Nov 2026, report next step 5)
Why: on the Riddell-Juola corpus the verifier's syntax view keeps 0.89 top-1 on ordinary passages but 0.07 on disguised ones (chance 0.04-0.06; 223).  Speaker
recognition removes channel effects by projecting out the directions along which one speaker's recordings vary most with the channel (NAP, Solomonoff et al.
2005).  Here the "channel" is the disguise: the directions along which an author's disguised (and same-task) passages move away from their ordinary ones, beyond
ordinary sample-to-sample variation, are estimated from authors who wrote both, and projected out.  Learned and tested in the verifier's own 1,536-dim S / L
view space (141 pipeline unchanged), so the projection can be applied inside the backend (142, env NAP=...).
  data    EBG (45 authors: ~14 ordinary passages, 1 obfuscation, 2 imitation) and Riddell-Juola (83 authors: ordinary samples; control, obfuscation, imitation,
          back-translation via de / ja / de+ja, special English) written as store venue `advx`, one slot per passage, embedded by `141_views.py embed advx`
  eval    author-fold cross-validation (5 folds over all 128 authors): the projection is learned on 4 folds and every test author's attack passages are ranked
          against the ordinary-passage centroids of the authors of the SAME corpus (EBG 45; RJ the authors of that attack group); also ordinary passages
          leave-one-out, to see what the projection costs on normal text.  Variants: none | NAP-k (k = 2..80) | WCCN (within-author scatter incl. disguise)
  export  the projection learned on all authors (chosen k) -> VIEWS/nap_{S,L}.npz for 142 (raw-space affine map A, applied to slot means and chunk scatter)
usage: python3 229_adv_nap.py build | eval | export K      (box; then: VIEWS_DIR=... python3 141_views.py embed advx between build and eval)"""
import glob, json, os, re, sys, zlib
from math import comb
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; VIEWS = Path(os.environ.get("VIEWS_DIR", os.path.expanduser("~/satoshis_ssd/sat_views")))
STORE = Path("/mnt/usb/satoshis_data/claude_ml/store"); SSD = Path(os.path.expanduser("~/satoshis_ssd"))
EBG = SSD / "bg_corpus/jstylo-master/jsan_resources/corpora/amt"; RJ = SSD / "rj_corpus/x/rr_bundle/resource/defending-against-authorship-attribution-corpus/corpus"
KS = [0, 2, 5, 10, 20, 40, 80]


def rd(f):
    b = open(f, "rb").read()
    for enc in ("utf-8", "cp1252", "latin-1"):
        try: return b.decode(enc)
        except UnicodeDecodeError: pass


def build():
    import pyarrow as pa, pyarrow.parquet as pq
    rows = []
    for a in sorted(os.listdir(EBG)):
        for f in sorted(glob.glob(str(EBG / a / "*.txt"))):
            n = os.path.basename(f)
            kind = "reg" if re.search(r"_\d\d_[\d_]+\.txt$", n) else "obfuscation" if "obfuscation" in n else "imitation" if "imitation" in n else None
            if kind: rows.append((f"ebg:{a}|{kind}|{n}", rd(f)))
    for d in sorted(os.listdir(RJ)):
        p = RJ / d
        if d.startswith("attacks_"):
            for f in sorted(glob.glob(str(p / "*.txt"))): rows.append((f"rj:{Path(f).stem}|{d[8:]}|0", rd(f)))
        elif p.is_dir():
            for f in sorted(glob.glob(str(p / "*.txt"))): rows.append((f"rj:{d}|reg|{Path(f).stem}", rd(f)))
    od = STORE / "advx"; od.mkdir(exist_ok=True)
    t = pa.table({"author": [a for a, _ in rows], "era": [1] * len(rows), "n_words": [len(x.split()) for _, x in rows], "n_docs": [1] * len(rows),
                  "ym_min": [0] * len(rows), "ym_max": [0] * len(rows), "docs": [[x] for _, x in rows]})
    pq.write_table(t, od / "part-00.parquet"); print(f"advx: {len(rows)} passages written to {od}", flush=True)


def load():
    meta = json.load(open(VIEWS / "advx" / "slots.json")); X = {k: np.load(VIEWS / "advx" / f"{k}_slot.npy").astype(np.float64) for k in "SL"}
    recs = []
    for i, (a, e, nw) in enumerate(meta):
        who, kind, _ = a.split("|"); recs.append((who.split(":")[0], who, kind, i))
    return recs, X


def zstd(X, rows):
    mu = X[rows].mean(0); sd = X[rows].std(0) + 1e-6; return mu, sd


def nuisance(Z, recs, authors, kinds):
    """E[d d'] - E[o o']: attack deviations from the author's ordinary centroid vs ordinary leave-one-out deviations"""
    D, O = [], []
    for au in authors:
        reg = [i for c, w, k, i in recs if w == au and k == "reg"]; att = [i for c, w, k, i in recs if w == au and k in kinds]
        if len(reg) < 3: continue
        R = Z[reg]; m = R.mean(0)
        for i in att: D.append(Z[i] - m)
        for j in range(len(R)): O.append(R[j] - np.delete(R, j, 0).mean(0))
    D, O = np.array(D), np.array(O)
    C = D.T @ D / max(len(D), 1) - O.T @ O / max(len(O), 1); return C, len(D), len(O)


def nap(C, k):
    if k == 0: return None
    w, V = np.linalg.eigh(C); return V[:, np.argsort(-w)[:k]]


def wccn(Z, recs, authors, kinds, beta=1.0, shrink=0.2):
    Ws = []
    for au in authors:
        reg = [i for c, w, k, i in recs if w == au and k == "reg"]; att = [i for c, w, k, i in recs if w == au and k in kinds]
        if len(reg) < 3: continue
        m = Z[reg].mean(0); Ws += [Z[i] - m for i in reg] + [np.sqrt(beta) * (Z[i] - m) for i in att]
    W = np.array(Ws); S = W.T @ W / len(W); S = (1 - shrink) * S + shrink * np.trace(S) / len(S) * np.eye(len(S))
    w, V = np.linalg.eigh(S); return V @ np.diag(w ** -0.5) @ V.T


def rank_eval(Zp, recs, test_authors):
    """attack passages of test authors ranked against the ordinary centroids of their corpus' authors (all authors of that corpus / attack group)"""
    out = {}
    def unit(x): return x / (np.linalg.norm(x, axis=-1, keepdims=True) + 1e-9)
    for corpus in ("ebg", "rj"):
        authors = sorted({w for c, w, k, i in recs if c == corpus})
        cent = {}
        for au in authors:
            reg = [i for c, w, k, i in recs if w == au and k == "reg"]
            if reg: cent[au] = Zp[reg].mean(0)
        kinds = sorted({k for c, w, k, i in recs if c == corpus and k != "reg"})
        for kind in kinds:
            group = [w for c, w, k, i in recs if c == corpus and k == kind and w in cent] if corpus == "rj" else list(cent)     # RJ: the authors who wrote this attack
            G = sorted(set(group)); Cm = unit(np.array([cent[a] for a in G])); pos = {a: j for j, a in enumerate(G)}; rk = []
            for c, w, k, i in recs:
                if c != corpus or k != kind or w not in test_authors or w not in pos: continue
                s = Cm @ unit(Zp[i]); rk.append(int((s > s[pos[w]]).sum()) + 1)
            if rk: out[f"{corpus}:{kind}"] = (rk, len(G))
        # ordinary passages, leave-one-out against centroids of the corpus
        G = sorted(cent); Cm0 = np.array([cent[a] for a in G]); pos = {a: j for j, a in enumerate(G)}; rk = []
        for au in G:
            if au not in test_authors: continue
            reg = [i for c, w, k, i in recs if w == au and k == "reg"]
            if len(reg) < 3: continue
            for i in reg[:4]:
                C2 = Cm0.copy(); C2[pos[au]] = Zp[[r for r in reg if r != i]].mean(0); s = unit(C2) @ unit(Zp[i]); rk.append(int((s > s[pos[au]]).sum()) + 1)
        out[f"{corpus}:ordinary"] = (rk, len(G))
    return out


def evaluate():
    recs, X = load(); authors = sorted({w for c, w, k, i in recs}); print(f"passages {len(recs)} | authors {len(authors)} | kinds {sorted({k for _, _, k, _ in recs})}", flush=True)
    fold = {a: zlib.crc32(a.encode()) % 5 for a in authors}; NUIS = {"obfuscation", "imitation", "control"}       # back-translation kept out of training: a test of transfer
    res = {}
    for view in "SL":
        acc = {}
        for f in range(5):
            tr = [a for a in authors if fold[a] != f]; te = {a for a in authors if fold[a] == f}
            regtr = [i for c, w, k, i in recs if w in tr and k == "reg"]; mu, sd = zstd(X[view], regtr); Z = (X[view] - mu) / sd
            C, nd, no = nuisance(Z, recs, tr, NUIS)
            variants = {f"nap{k}": nap(C, k) for k in KS}; variants["wccn"] = wccn(Z, recs, tr, NUIS)
            for name, U in variants.items():
                if name == "wccn": Zp = Z @ U
                elif U is None: Zp = Z
                else: Zp = Z - (Z @ U) @ U.T
                for key, (rk, n) in rank_eval(Zp, recs, te).items():
                    a = acc.setdefault(name, {}).setdefault(key, [[], n]); a[0] += rk
        res[view] = {}
        for name, d in acc.items():
            res[view][name] = {key: {"n": len(rk), "authors": n, "top1": round(float(np.mean(np.array(rk) == 1)), 3), "chance": round(1 / n, 3),
                                     "top1_of_5": round(float(np.mean([comb(n - r, 4) / comb(n - 1, 4) for r in rk])), 3) if n >= 5 else None,   # random 5-author line-ups (223)
                                     "median_rank": float(np.median(rk))} for key, (rk, n) in d.items()}
        keys = sorted({k for d in acc.values() for k in d})
        print(f"\n=== view {view} (top-1 on held-out authors; chance in brackets)", flush=True)
        print(f"{'variant':8s} " + " ".join(f"{k[:22]:>22s}" for k in keys), flush=True)
        for name in [f"nap{k}" for k in KS] + ["wccn"]:
            print(f"{name:8s} " + " ".join(f"{res[view][name][k]['top1']:>14.3f} ({res[view][name][k]['chance']:.3f})" for k in keys), flush=True)
    o = ROOT / "analysis/results/deobf/adv_nap.json"; json.dump(res, open(o, "w"), indent=1)


def export(k):
    recs, X = load(); authors = sorted({w for c, w, kk, i in recs}); out = {}
    for view in "SL":
        regs = [i for c, w, kk, i in recs if kk == "reg"]; mu, sd = zstd(X[view], regs); Z = (X[view] - mu) / sd
        C, nd, no = nuisance(Z, recs, authors, {"obfuscation", "imitation", "control"}); U = nap(C, k)
        # raw-space affine map: x' = x - sd * U U' ((x - mu) / sd)  ->  A = I - diag(sd) U U' diag(1/sd), offset b = diag(sd) U U' (mu / sd)
        A = np.eye(len(mu)) - (sd[:, None] * U) @ (U.T / sd[None, :]); b = (sd[:, None] * U) @ (U.T @ (mu / sd))
        np.savez(VIEWS / f"nap_{view}.npz", A=A.astype(np.float32), b=b.astype(np.float32), k=k, mu=mu, sd=sd, U=U)
        out[view] = {"k": k, "attack_deviations": nd, "ordinary_deviations": no}
    print("exported", out, "->", VIEWS, flush=True)


if __name__ == "__main__":
    {"build": lambda: build(), "eval": lambda: evaluate(), "export": lambda: export(int(sys.argv[2]))}[sys.argv[1]]()
