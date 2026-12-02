"""Code metric upgrade, step 2: deduplication, training-pair construction, linear metric variants, score normalisation and the pre-registered benchmarks
(protocol: research_notes/Identification upgrade/code.md, section 1).  Reads the file-level features of 260_code_metric.py.

  dedupe      MinHash LSH over all gh + sf files: near-duplicates across owners (vendored / copied / forked code), within a program, and between two
              programs of one owner (pair overlap)                                     -> code_metric/dedupe.npz, pair_overlap.json
  bench CFG   train a metric configuration (JSON string or file) on the train owners and run every benchmark; MODE=val (train 0-5, evaluate owners 6)
              or MODE=test (train 0-6, evaluate owners 7-9, the 150 test owners)      -> analysis/results/code_metric/<name>_<mode>.json
Configuration keys (defaults in DEF): name, pool (orig|clean), fams, pairs {source: weight} with sources gh_x (cross-program, same owner), gh_h (file-split
halves of one program), sf_x, sf_h, gcj (two problem halves of a GCJ author), mail (two-period posted code); allpairs (all program pairs of an owner, not
only last/first); onepair_orig (150's exact pair rule); topk, pca, lda, reg, mu (pool|train); norm (z | s | as), K (AS-norm cohort size), cohort (gh | gh+mail).
Families are the robust ones only (P2 T2 S2 X V M; layout Y and naming N never enter).

usage (box): PYTHONPATH=/mnt/usb/satoshis_data/claude_ml/libs python analysis/scripts/261_code_metric_bench.py dedupe
             PYTHONPATH=... MODE=val python analysis/scripts/261_code_metric_bench.py bench '{"name":"B0"}'"""
import json, math, os, sys, time, zlib
from collections import defaultdict
from pathlib import Path
import numpy as np, scipy.sparse as ss

ROOT = Path(__file__).resolve().parents[2]; SSD = Path(os.path.expanduser("~")) / "satoshis_ssd"; CM = SSD / "code_metric"; CV = ROOT / "analysis/cache/codeviews"
RES = ROOT / "analysis/results/code_metric"; D = 1 << 14; FAMS6 = ["P2", "T2", "S2", "X", "V", "M"]
ROBUST = {"P2": 1.0, "T2": 1.0, "S2": 1.0, "X": 1.0, "V": 1.0, "M": 0.5}
CONTROLS = ["gc_g", "gc_g_own", "cogswell_cpp", "russinovich_c", "finney_rpow", "back_hashcash", "dai_cryptopp", "sassaman_mixmaster", "leroux_e4m", "donald_kong", "selbie_stun",
            "bohnke_flexconf", "greyfox_code", "kundor_code", "u9_code", "u9_myjis", "u9_mysc", "u9_mytinfo", "ctl_gnucleus", "ctl_mute", "ctl_wxfb", "fh_ul2006", "fh_ul2010"]
DEF = {"name": "B0", "pool": "orig", "fams": ROBUST, "pairs": {"gh_x": 1.0}, "allpairs": False, "onepair_orig": True, "topk": 3000, "pca": 300, "lda": 150, "reg": 1e-3, "mu": "pool",
       "norm": "z", "K": 300, "cohort": "gh", "minhalf": 150}
split_of = lambda a: zlib.crc32(a.encode()) % 10


# ----------------------------------------------------------------------------------------------------------------------------------- data access
def files(pop, var=0, fams=FAMS6):
    od = CM / f"files_{pop}"; meta = json.load(open(od / "meta.json")); arr = np.load(od / "arrays.npz"); n = len(arr["proj"]); F = {}
    for f in fams:
        d = np.load(od / f"{f}_{var}.npz"); F[f] = ss.csr_matrix((d["v"].astype(np.float32), (d["r"], d["c"].astype(np.int64))), shape=(n, D))
    return meta, arr, F


def agg(F, groups, n_files):
    """groups: list of file-index arrays -> CSR (len(groups), D) of summed counts"""
    r = np.concatenate([np.full(len(g), i, np.int64) for i, g in enumerate(groups)]) if groups else np.zeros(0, np.int64); c = np.concatenate(groups) if groups else np.zeros(0, np.int64)
    A = ss.csr_matrix((np.ones(len(r), np.float32), (r, c)), shape=(len(groups), n_files)); return {f: (A @ X).tocsr() for f, X in F.items()}


def hell(X):
    X = X.tocsr(copy=True).astype(np.float32); s = np.asarray(X.sum(1)).ravel(); s[s == 0] = 1; X = ss.diags(1 / s) @ X; X.data = np.sqrt(X.data); return X.tocsr()


def npz_profiles(label, fams=FAMS6, sumall=False):
    z = np.load(CV / f"{label}.npz"); keys = [tuple(json.loads(k)) for k in z["keys"]]; n = len(keys); out = {}
    for f in fams:
        X = ss.csr_matrix((z["v_" + f].astype(np.float32), (z["r_" + f], z["c_" + f].astype(np.int64))), shape=(n, D)); out[f] = ss.csr_matrix(X.sum(0)) if sumall else X
    return keys, z["variant"], out


# ----------------------------------------------------------------------------------------------------------------------------------- dedupe
def dedupe():
    t0 = time.time(); allmh = []; own = []; prog = []; lines = []; base = 0; progs_meta = []
    for pop in ("gh", "sf"):
        od = CM / f"files_{pop}"; meta = json.load(open(od / "meta.json")); arr = np.load(od / "arrays.npz")
        allmh.append(arr["minhash"]); prog.append(arr["proj"] + base); lines.append(arr["lines"]); own += [meta[p]["owner"] for p in arr["proj"]]; base += len(meta); progs_meta += [(pop, m["project"], m["owner"]) for m in meta]
    MH = np.concatenate(allmh); P = np.concatenate(prog); L = np.concatenate(lines); oi = {o: i for i, o in enumerate(sorted(set(own)))}; O = np.array([oi[o] for o in own], np.int64); n = len(MH)
    valid = ~(MH == 0xFFFFFFFF).all(1); print(f"dedupe: {n} files, {base} programs, {len(oi)} owners", flush=True)
    cross = np.zeros(n, bool); within_drop = np.zeros(n, bool); same_owner = defaultdict(set)       # (prog a, prog b) -> files of a with a partner in b
    est = lambda i, j: (MH[i] == MH[j]).mean(1) if np.ndim(j) else float((MH[i] == MH[j]).mean())
    for b in range(16):
        key = MH[:, 4 * b:4 * b + 4].astype(np.uint64); k = (key[:, 0] << np.uint64(32) | key[:, 1]) ^ (key[:, 2] * np.uint64(0x9E3779B97F4A7C15) + key[:, 3])
        idx = np.flatnonzero(valid); o = idx[np.argsort(k[idx], kind="stable")]; ks = k[o]; cuts = np.flatnonzero(np.diff(ks)) + 1; groups = np.split(o, cuts)
        for g in groups:
            if len(g) < 2: continue
            reps = g if len(g) <= 60 else g[:8]
            for a in reps:
                js = g[g > a] if len(g) <= 60 else g[g != a]
                if not len(js): continue
                e = est(np.full(len(js), a), js)
                for j, ej in zip(js, e):
                    if ej >= 0.5 and O[a] != O[j]: cross[a] = cross[j] = True
                    elif O[a] == O[j] and P[a] == P[j] and ej >= 0.8: within_drop[max(a, j)] = True
                    elif O[a] == O[j] and P[a] != P[j] and ej >= 0.5: same_owner[(int(P[a]), int(P[j]))].add(int(a)); same_owner[(int(P[j]), int(P[a]))].add(int(j))
        print(f"  band {b}: cross-owner near-dup files {int(cross.sum())}, within-program dups {int(within_drop.sum())}, same-owner program pairs with shared files {len(same_owner) // 2} | {time.time() - t0:.0f}s", flush=True)
    plines = np.bincount(P, weights=L, minlength=base)
    ov = {f"{a},{b}": round(float(L[list(fs)].sum() / max(plines[a], 1)), 4) for (a, b), fs in same_owner.items()}
    np.savez(CM / "dedupe.npz", cross=cross, within=within_drop, prog=P, owner=O); json.dump({"programs": progs_meta, "overlap": ov}, open(CM / "pair_overlap.json", "w"))
    print(f"dedupe done: {int(cross.sum())} cross-owner near-dup files ({L[cross].sum() / L.sum() * 100:.1f} % of lines), {int(within_drop.sum())} within-program dups, {time.time() - t0:.0f}s", flush=True)


# ----------------------------------------------------------------------------------------------------------------------------------- population build
class Pop:
    """program profiles of one file population (gh or sf) for one pool version, plus halves and obfuscated twins"""
    def __init__(self, pop, pool, minhalf=150, need_obf=True):
        self.pop = pop; meta, arr, F = files(pop, 0); self.meta = meta; n = len(arr["proj"]); self.lines_f = arr["lines"]
        keep = np.ones(n, bool)
        if pool == "clean":
            dd = np.load(CM / "dedupe.npz"); off = 0 if pop == "gh" else int(np.load(CM / "files_gh/arrays.npz")["proj"].shape[0])     # files are concatenated gh, then sf
            keep = ~(dd["cross"][off:off + n] | dd["within"][off:off + n])
        groups = []; self.idx = []
        for pi, m in enumerate(meta):
            g = np.arange(m["f0"], m["f1"]); g = g[keep[g]]
            if pool == "clean" and (len(g) < 2 or self.lines_f[g].sum() < 300): continue
            groups.append(g); self.idx.append(pi)
        self.groups = groups; self.owner = np.array([meta[p]["owner"] for p in self.idx]); self.j = np.array([meta[p]["j"] for p in self.idx]); self.lines = np.array([int(self.lines_f[g].sum()) for g in groups])
        self.X = {f: hell(v) for f, v in agg(F, groups, n).items()}
        # file-split halves: files in crc32(name) order, each file to the lighter half; both halves >= minhalf lines
        names = json.load(open(CM / f"files_{pop}/files.json")); ha = []; hb = []; self.hprog = []
        for k, g in enumerate(groups):
            if len(g) < 2: continue
            o = sorted(g, key=lambda i: zlib.crc32((meta[self.idx[k]]["project"] + "/" + names[i]).encode())); A = []; B = []; la = lb = 0
            for i in o:
                if la <= lb: A.append(i); la += self.lines_f[i]
                else: B.append(i); lb += self.lines_f[i]
            if min(la, lb) >= minhalf: ha.append(np.array(A)); hb.append(np.array(B)); self.hprog.append(k)
        self.hprog = np.array(self.hprog, np.int64); HA = agg(F, ha, n); HB = agg(F, hb, n); self.HA = {f: hell(v) for f, v in HA.items()}; self.HB = {f: hell(v) for f, v in HB.items()}
        if os.environ.get("KEEPFILES"): self.FH = {f: hell(v) for f, v in F.items()}
        del F
        if need_obf:
            _, _, F1 = files(pop, 1); self.XO = {f: hell(v) for f, v in agg(F1, groups, n).items()}; self.HAO = {f: hell(v) for f, v in agg(F1, ha, n).items()}
            if os.environ.get("KEEPFILES"): self.FHO = {f: hell(v) for f, v in F1.items()}
            del F1
        by = defaultdict(list)
        for k, o in enumerate(self.owner): by[o].append(k)
        self.by = by
        ov = json.load(open(CM / "pair_overlap.json"))["overlap"] if (CM / "pair_overlap.json").exists() else {}; off = 0 if pop == "gh" else len(json.load(open(CM / "files_gh/meta.json")))
        self.ov = lambda a, b: max(ov.get(f"{self.idx[a] + off},{self.idx[b] + off}", 0.0), ov.get(f"{self.idx[b] + off},{self.idx[a] + off}", 0.0))

    def xpairs(self, splits, allpairs, clean=True):
        out = []
        for o, r in self.by.items():
            if split_of(o) not in splits or len(r) < 2: continue
            cand = [(a, b) for ii, a in enumerate(r) for b in r[ii + 1:]] if allpairs else [(max(r, key=lambda i: self.j[i]), min(r, key=lambda i: self.j[i]))]
            for a, b in cand:
                if not clean or self.ov(a, b) < 0.1: out.append((a, b, 1.0 / len(cand) if allpairs else 1.0))
        return out

    def testpairs(self, splits):
        """150 rule: last-indexed program -> first-indexed program; flag self-copies"""
        out = []
        for o, r in self.by.items():
            if split_of(o) in splits and len(r) >= 2:
                a, b = max(r, key=lambda i: self.j[i]), min(r, key=lambda i: self.j[i]); out.append((a, b, self.ov(a, b) < 0.1))
        return out


def gcj_profiles(fams=FAMS6):
    keys, variant, M = npz_profiles("gcj", fams); auth = sorted({k[0] for k in keys}); ai = {a: i for i, a in enumerate(auth)}
    half = np.array([zlib.crc32((k[0] + "|" + k[1]).encode()) & 1 for k in keys]); a_of = np.array([ai[k[0]] for k in keys]); A = len(auth); out = {}
    for name, msk in (("a0", (variant == 0) & (half == 0)), ("a1", (variant == 1) & (half == 0)), ("b0", (variant == 0) & (half == 1))):
        rows = np.flatnonzero(msk); G = ss.csr_matrix((np.ones(len(rows), np.float32), (a_of[rows], rows)), shape=(A, len(keys))); out[name] = {f: hell(G @ M[f]) for f in fams}
    return np.array(auth), out


def mail_profiles(fams=FAMS6):
    keys, _, M = npz_profiles("mailcode", fams); auth = np.array([k[0] for k in keys]); era = np.array([k[1] for k in keys]); nl = np.array([k[2] for k in keys])
    return auth, era, nl, {f: hell(M[f]) for f in fams}


# ----------------------------------------------------------------------------------------------------------------------------------- the metric
import torch
DEV = os.environ.get("DEV") or ("cuda" if torch.cuda.is_available() else "cpu")      # DEV=cpu when the shared GPU is full


def colstats(X, rows, w):
    """weighted column mean and E[x^2] of the CSR rows"""
    W = ss.csr_matrix((w.astype(np.float64), (np.zeros(len(rows), np.int64), np.arange(len(rows)))), shape=(1, len(rows))); Xr = X[rows].astype(np.float64)
    m = np.asarray((W @ Xr).todense()).ravel() / w.sum(); X2 = Xr.copy(); X2.data **= 2; m2 = np.asarray((W @ X2).todense()).ravel() / w.sum(); return m, m2


class Fam:
    """150's linear pipeline, generalised to weighted pairs from several sources: F-ratio dims -> standardise -> PCA -> LDA (within = pair differences)"""
    def fit(self, A, B, w, mu_rows, cfg):
        """A, B: CSR of pair sides (n_pairs, D) Hellinger; w: weights; mu_rows: CSR whose mean centres the features"""
        w = np.asarray(w, np.float64); Dd = (A - B).tocsr(); within = colstats(Dd, np.arange(Dd.shape[0]), w)[1] / 2; Mm = ((A + B) / 2).tocsr(); m, m2 = colstats(Mm, np.arange(Mm.shape[0]), w); between = m2 - m ** 2
        F = between / (within + 1e-9) * (between > 1e-10); self.top = np.argsort(-F)[:cfg["topk"]]; self.mu = np.asarray(mu_rows.mean(0)).ravel()[self.top].astype(np.float32); self.sd = np.sqrt(within[self.top] + 1e-8).astype(np.float32)
        ya0 = self.std(A); yb0 = self.std(B); wt = torch.tensor(w / w.mean(), dtype=torch.float32, device=DEV)
        Y = torch.cat([ya0, yb0]); ww = torch.cat([wt, wt]); mean = (Y * ww[:, None]).sum(0) / ww.sum(); Yc = (Y - mean) * ww.sqrt()[:, None]
        U, Sg, Vh = torch.linalg.svd(Yc, full_matrices=False); k = min(cfg["pca"], Vh.shape[0]); self.Pm = Vh[:k].T.contiguous()
        ya, yb = ya0 @ self.Pm, yb0 @ self.Pm; d = (ya - yb) * wt.sqrt()[:, None]; Wc = d.T @ d / (2 * wt.sum()) + cfg["reg"] * torch.eye(k, device=DEV)
        mm = (ya + yb) / 2; mmc = mm - (mm * wt[:, None]).sum(0) / wt.sum(); Bc = (mmc * wt[:, None]).T @ mmc / wt.sum()
        Li = torch.linalg.inv(torch.linalg.cholesky(Wc)); ev, Ub = torch.linalg.eigh(Li @ Bc @ Li.T); self.P2 = (Li.T @ Ub[:, torch.argsort(ev, descending=True)[:min(cfg["lda"], k)]]).contiguous()
        del Y, Yc, U, Vh; return self

    def std(self, X):
        Xd = torch.tensor(X[:, self.top].toarray(), dtype=torch.float32, device=DEV); return (Xd - torch.tensor(self.mu, device=DEV)) / torch.tensor(self.sd, device=DEV) / math.sqrt(len(self.top))

    def emb(self, X, bs=8192):
        out = [torch.nn.functional.normalize(self.std(X[i:i + bs]) @ self.Pm @ self.P2, dim=1) for i in range(0, X.shape[0], bs)]
        return torch.cat(out) if out else torch.zeros(0, self.P2.shape[1], device=DEV)


def vstack(L): return ss.vstack(L).tocsr()


def train(cfg, data, splits):
    """data: dict with gh, sf (Pop), gcj (auth, profiles), mail (auth, era, nl, X); returns {fam: Fam}"""
    models = {}; src = cfg["pairs"]; mode_one = cfg.get("onepair_orig") and set(src) == {"gh_x"}
    for f in cfg["fams"]:
        A = []; B = []; W = []
        for s, wt in src.items():
            if wt <= 0: continue
            if s[:2] in ("gh", "sf") and s[:2] not in data: continue
            if s in ("gh_x", "sf_x"):
                P = data[s[:2]]; pr = P.xpairs(splits, cfg["allpairs"], clean=not mode_one)
                if not pr: continue
                a, b, w = zip(*pr); A.append(P.X[f][list(a)]); B.append(P.X[f][list(b)]); w = np.array(w); W.append(w * wt * (len(pr) / w.sum()))
            elif s in ("gh_h", "sf_h"):
                P = data[s[:2]]; sel = [k for k, p in enumerate(P.hprog) if split_of(P.owner[p]) in splits]
                if not sel: continue
                A.append(P.HA[f][sel]); B.append(P.HB[f][sel]); W.append(np.full(len(sel), wt))
            elif s == "gcj":
                auth, G = data["gcj"]; sel = [i for i, a in enumerate(auth) if split_of(a) in splits]; A.append(G["a0"][f][sel]); B.append(G["b0"][f][sel]); W.append(np.full(len(sel), wt))
            elif s == "mail":
                auth, era, nl, X = data["mail"]; by = defaultdict(list)
                for i, a in enumerate(auth): by[a].append(i)
                pr = [(max(r, key=lambda i: era[i]), min(r, key=lambda i: era[i])) for a, r in by.items() if len(r) >= 2 and split_of(a) in splits]
                A.append(X[f][[p for p, _ in pr]]); B.append(X[f][[q for _, q in pr]]); W.append(np.full(len(pr), wt))
        A = vstack(A); B = vstack(B); W = np.concatenate(W)
        mu_rows = data["gh"].X[f] if cfg["mu"] == "pool" else data["mail"][3][f] if cfg["mu"] == "mail" else vstack([A, B])     # mail: 150 rank() on mailcode centres on the mailcode pool
        models[f] = Fam().fit(A, B, W, mu_rows, cfg)
        if f == list(cfg["fams"])[0]: print(f"  trained on {A.shape[0]} pairs (weight {W.sum():.0f}) per family", flush=True)
        torch.cuda.empty_cache()
    return models


# ----------------------------------------------------------------------------------------------------------------------------------- scoring
def fam_scores(Q, Pz):
    return Q @ Pz.T


def normed(Sraw, cfg, cq=None, ct=None):
    """Sraw (q, p) raw cosine for one family.  z: per-query z over the pool row.  s: 0.5 (z over the pool row + z of the target column over the cohort of queries).
    as: AS-norm, top-K of query vs cohort and of target vs cohort.  cq, ct: (q, c) and (p, c) cohort score matrices"""
    if cfg["norm"] == "z": return (Sraw - Sraw.mean(1, keepdim=True)) / Sraw.std(1, keepdim=True)
    K = cfg["K"]
    if cfg["norm"] == "s":
        nstd = lambda x: torch.sqrt(torch.nanmean((x - torch.nanmean(x, 1, keepdim=True)) ** 2, 1))
        mq, sq, mt, st = torch.nanmean(cq, 1), nstd(cq), torch.nanmean(ct, 1), nstd(ct)
    else:
        tq = torch.topk(cq, min(K, cq.shape[1]), dim=1).values; tt = torch.topk(ct, min(K, ct.shape[1]), dim=1).values; mq, sq, mt, st = tq.mean(1), tq.std(1), tt.mean(1), tt.std(1)
    return 0.5 * ((Sraw - mq[:, None]) / sq[:, None] + (Sraw - mt[None, :]) / st[None, :])


def fused(EQ, EP, cfg, EC=None, maskself=None):
    """EQ, EP: {fam: (n, d) embeddings}; EC cohort embeddings -> fused normalised score matrix (q, p)"""
    tot = 0; W = sum(cfg["fams"].values())
    for f, w in cfg["fams"].items():
        S = EQ[f] @ EP[f].T
        if cfg["norm"] == "z": Sn = normed(S, cfg)
        else:
            cq = (EQ[f] @ EC[f].T); ct = (EP[f] @ EC[f].T)
            cq = cq.masked_fill(cq > 0.9995, -2.0); ct = ct.masked_fill(ct > 0.9995, -2.0)      # a pool program that is itself a cohort member: drop the self-match
            if cfg["norm"] == "s": cq = cq.masked_fill(cq < -1.5, float("nan")); ct = ct.masked_fill(ct < -1.5, float("nan"))
            Sn = normed(S, cfg, cq, ct)
        tot = tot + w * Sn
    return tot / W


def kde(x, at, h):
    x = x[np.isfinite(x)]
    if len(x) < 5: return np.nan
    return float(np.exp(-0.5 * ((at - x) / h) ** 2).sum() / (len(x) * h * math.sqrt(2 * math.pi)))


def metrics(S, qrows, trows, qowner, powner, qlines, tlines, plines, clean, rng=np.random.RandomState(0)):
    """S: (q, pool) fused scores on device, query rows masked already where needed"""
    n0 = S.shape[1]; ar = torch.arange(len(qrows), device=S.device); own = S[ar, torch.tensor(trows, device=S.device)]; r = ((S > own[:, None]).sum(1) + 1).cpu().numpy(); own = own.cpu().numpy()
    same = torch.tensor(qowner[:, None] == powner[None, :], device=S.device); Sm = S.masked_fill(same, float("nan")).cpu().numpy(); st = Sm[np.isfinite(Sm)]
    p99, p999 = np.quantile(st, [.99, .999]); out = {}
    for lab, msk in (("clean", clean), ("all", np.ones(len(clean), bool))):
        rr = r[msk]; oo = own[msk]
        if not len(rr): continue
        out[lab] = {"n": int(msk.sum()), "top1": round(float((rr <= 1).mean()), 4), "top10": round(float((rr <= 10).mean()), 4), "top1pct": round(float((rr <= n0 // 100).mean()), 4), "median_rank": int(np.median(rr)),
                    "true_q10_q50_q90": [round(float(x), 2) for x in np.quantile(oo, [.1, .5, .9])], "share_ge_stranger_p99": round(float((oo >= p99).mean()), 4), "share_ge_stranger_p999": round(float((oo >= p999).mean()), 4)}
    out["stranger_p99_p999"] = [round(float(p99), 2), round(float(p999), 2)]
    # size-matched LR (leave-one-out KDE), target-size window and target+query-size window, on clean pairs; strangers from a fixed random sample of 300k entries
    ci = np.flatnonzero(clean); LR = {"t": [], "tq": []}; SL = {"t": [], "tq": []}
    sq_idx, sp_idx = np.nonzero(np.isfinite(Sm)); pick = rng.choice(len(sq_idx), min(300000, len(sq_idx)), replace=False); sq_idx, sp_idx = sq_idx[pick], sp_idx[pick]
    sv_all = Sm[sq_idx, sp_idx]; sv_pl = plines[sp_idx]; sv_ql = qlines[sq_idx]; ev = rng.choice(len(sv_all), min(3000, len(sv_all)), replace=False)
    def lr_at(s, lt, lq, exclude, mode):
        tm = (tlines[ci] >= lt / 2) & (tlines[ci] < lt * 2); cm = (sv_pl >= lt / 2) & (sv_pl < lt * 2)
        if mode == "tq": tm &= (qlines[ci] >= lq / 2) & (qlines[ci] < lq * 2); cm &= (sv_ql >= lq / 2) & (sv_ql < lq * 2)
        tv = own[ci][tm & (ci != exclude)]; sv = sv_all[cm]
        if len(tv) < 8 or len(sv) < 200: return np.nan
        h = 1.06 * tv.std() * len(tv) ** -0.2; ft = kde(tv, s, h); fs = kde(sv, s, h); return ft / max(fs, 1e-12)
    for mode in ("t", "tq"):
        for i in ci: LR[mode].append(lr_at(own[i], tlines[i], qlines[i], i, mode))
        for e in ev: SL[mode].append(lr_at(sv_all[e], sv_pl[e], sv_ql[e], -1, mode))
        lt = np.log10(np.clip(np.array(LR[mode], float), 1e-6, 1e6)); ls = np.log10(np.clip(np.array(SL[mode], float), 1e-6, 1e6)); lt = lt[np.isfinite(lt)]; ls = ls[np.isfinite(ls)]
        out["lr_" + mode] = {"true_n": int(len(lt)), "true_log10_q10_q50_q90": [round(float(x), 2) for x in np.quantile(lt, [.1, .5, .9])] if len(lt) else None, "true_share_lr_gt10": round(float((lt > 1).mean()), 4) if len(lt) else None,
                             "true_share_lr_gt100": round(float((lt > 2).mean()), 4) if len(lt) else None, "stranger_n": int(len(ls)), "stranger_log10_q50_q99": [round(float(x), 2) for x in np.quantile(ls, [.5, .99])] if len(ls) else None,
                             "stranger_share_lr_gt10": round(float((ls > 1).mean()), 5) if len(ls) else None, "stranger_share_lr_gt100": round(float((ls > 2).mean()), 5) if len(ls) else None}
    return out


def embed_all(models, Xd):
    """a linear family model embeds its own family's matrix; a multi-family model (262's MLP) gets the whole dict"""
    return {f: models[f].emb(Xd[f] if f in Xd else Xd) for f in models}


def file_emb(models, P, FH, wpow):
    """variant d: embed every FILE with the program-trained projection, average the (unnormalised) file embeddings per program with weight lines**wpow"""
    fi = np.concatenate(P.groups); pr = np.concatenate([np.full(len(g), k, np.int64) for k, g in enumerate(P.groups)]); w = torch.tensor(P.lines_f[fi].astype(np.float32) ** wpow, device=DEV); out = {}
    for f, m in models.items():
        acc = torch.zeros(len(P.groups), m.P2.shape[1], device=DEV); prt = torch.tensor(pr, device=DEV)
        for i in range(0, len(fi), 16384):
            z = m.std(FH[f][fi[i:i + 16384]]) @ m.Pm @ m.P2; acc.index_add_(0, prt[i:i + 16384], z * w[i:i + 16384, None])
        out[f] = torch.nn.functional.normalize(acc, dim=1)
    return out


def run_bench(cfg, data, mode, models=None):
    splits_tr = set(range(6)) if mode == "val" else set(range(7)); splits_ev = {6} if mode == "val" else {7, 8, 9}; t0 = time.time()
    models = models or train(cfg, data, splits_tr); res = {"cfg": {k: v for k, v in cfg.items() if not k.startswith("_")}, "mode": mode}; gh = data["gh"]
    E = embed_all(models, gh.X); EO = embed_all(models, gh.XO)
    if cfg.get("agg") == "file": E = file_emb(models, gh, gh.FH, cfg.get("wpow", 1.0)); EO = file_emb(models, gh, gh.FHO, cfg.get("wpow", 1.0))
    # cohort: training-side programs (and training-side posted code)
    trrows = np.array([k for k, o in enumerate(gh.owner) if split_of(o) in splits_tr]); EC = {f: E[f][torch.tensor(trrows, device=DEV)] for f in E}
    if cfg["cohort"] == "gh+mail":
        auth, era, nl, MX = data["mail"]; mr = np.array([i for i, a in enumerate(auth) if split_of(a) in splits_tr]); EMc = embed_all(models, {f: MX[f][mr] for f in FAMS6}); EC = {f: torch.cat([EC[f], EMc[f]]) for f in E}
    tp = gh.testpairs(splits_ev); q = np.array([a for a, _, _ in tp]); t = np.array([b for _, b, _ in tp]); clean = np.array([c for _, _, c in tp])
    for lab, EQs in (("gh", E), ("gh_obfuscated_query", EO)):
        EQ = {f: EQs[f][torch.tensor(q, device=DEV)] for f in E}
        S = fused(EQ, E, cfg, EC); S[torch.arange(len(q), device=DEV), torch.tensor(q, device=DEV)] = -1e9
        res[lab] = metrics(S, q, t, gh.owner[q], gh.owner, gh.lines[q], gh.lines[t], gh.lines, clean)
        print(f"  {lab}: " + json.dumps({k: v for k, v in res[lab]["clean"].items()}) + f" | all: top-1 {res[lab]['all']['top1']} top-1% {res[lab]['all']['top1pct']} | LR_t {res[lab]['lr_t']['true_log10_q10_q50_q90']} strangers>10 {res[lab]['lr_t']['stranger_share_lr_gt10']}", flush=True)
        del S
    # GCJ
    auth, G = data["gcj"]; ev = np.array([i for i, a in enumerate(auth) if split_of(a) in splits_ev]); qkey = "a1" if mode == "test" else "a0"
    EQ = embed_all(models, {f: G[qkey][f][ev] for f in FAMS6}); EP = embed_all(models, G["b0"])
    S = fused(EQ, EP, cfg, EC); own = S[torch.arange(len(ev), device=DEV), torch.tensor(ev, device=DEV)]; r = ((S > own[:, None]).sum(1) + 1).cpu().numpy()
    res["gcj"] = {"query": "obfuscated half-0" if mode == "test" else "plain half-0 (no obfuscated copies for validation authors)", "n": len(ev), "pool": len(auth), "top1": round(float((r <= 1).mean()), 4), "top10": round(float((r <= 10).mean()), 4), "median_rank": int(np.median(r))}
    print(f"  gcj: {res['gcj']}", flush=True)
    # mailcode in-genre benchmark + outside-control artefact
    auth, era, nl, MX = data["mail"]; EM = embed_all(models, MX); by = defaultdict(list)
    for i, a in enumerate(auth): by[a].append(i)
    pr = [(max(r_, key=lambda i: era[i]), min(r_, key=lambda i: era[i])) for a, r_ in by.items() if len(r_) >= 2 and split_of(a) in splits_ev]; mq = np.array([a for a, _ in pr]); mt = np.array([b for _, b in pr])
    S = fused({f: EM[f][torch.tensor(mq, device=DEV)] for f in EM}, EM, cfg, EC); S[torch.arange(len(mq), device=DEV), torch.tensor(mq, device=DEV)] = -1e9
    own = S[torch.arange(len(mq), device=DEV), torch.tensor(mt, device=DEV)]; r = ((S > own[:, None]).sum(1) + 1).cpu().numpy(); n0 = len(auth)
    res["mailcode"] = {"n": len(mq), "pool": n0, "top1": round(float((r <= 1).mean()), 4), "top10": round(float((r <= 10).mean()), 4), "top1pct": round(float((r <= n0 // 100).mean()), 4), "median_rank": int(np.median(r))}
    print(f"  mailcode: {res['mailcode']}", flush=True); del S
    pre = torch.tensor(era <= 2, device=DEV); ctl = data["controls"]; ECt = embed_all(models, ctl["X"])
    def place(EQ1):
        """EQ1: (m, d) query embeddings -> per query the percentile rank of each control among the pre-Nov-2008 mailcode profiles"""
        allp = {f: torch.cat([EM[f], ECt[f]]) for f in EM}; S = fused(EQ1, allp, cfg, EC); Sp = S[:, :n0][:, pre]; Sc = S[:, n0:]
        return ((Sp[:, None, :] > Sc[:, :, None]).sum(2) + 1).cpu().numpy() / int(pre.sum())
    sat = place(embed_all(models, data["satoshi"]))[0]
    res["artefact_satoshi"] = {"controls_top1pct": int((sat <= 0.01).sum()), "median_percentile": round(float(np.median(sat)) * 100, 2), "ranks": {c: int(round(p * int(pre.sum()))) for c, p in zip(CONTROLS, sat)}}
    rng = np.random.RandomState(1); gq = rng.choice(np.flatnonzero(np.isin(np.arange(len(gh.owner)), q)), min(200, len(q)), replace=False)   # held-out whole programs as queries (selection-safe version)
    P = place({f: E[f][torch.tensor(gq, device=DEV)] for f in E})
    res["artefact_ghqueries"] = {"n_queries": len(gq), "share_controls_top1pct": round(float((P <= 0.01).mean()), 4), "median_percentile": round(float(np.median(P)) * 100, 2)}
    print(f"  artefact (Satoshi query): {res['artefact_satoshi']['controls_top1pct']}/23 controls in top 1 %, median percentile {res['artefact_satoshi']['median_percentile']} | gh queries: {res['artefact_ghqueries']} | {time.time() - t0:.0f}s", flush=True)
    return res, models


def load_data(cfg, need=("gh", "sf", "gcj", "mail")):
    t0 = time.time(); data = {}
    data["gh"] = Pop("gh", cfg["pool"], cfg["minhalf"])
    if (CM / "files_sf/meta.json").exists(): data["sf"] = Pop("sf", cfg["pool"], cfg["minhalf"], need_obf=False)
    data["gcj"] = gcj_profiles(); data["mail"] = mail_profiles()
    data["satoshi"] = {f: hell(v) for f, v in npz_profiles("satoshi_v010", sumall=True)[2].items()}
    cx = [npz_profiles(c, sumall=True)[2] for c in CONTROLS]; data["controls"] = {"X": {f: hell(vstack([c[f] for c in cx])) for f in FAMS6}}
    print(f"data loaded in {time.time() - t0:.0f}s: gh {len(data['gh'].owner)} programs ({len(data['gh'].hprog)} with halves)" + (f", sf {len(data['sf'].owner)}" if "sf" in data else ""), flush=True)
    return data


if __name__ == "__main__":
    if sys.argv[1] == "dedupe": dedupe()
    elif sys.argv[1] == "bench":
        arg = sys.argv[2]; cfgs = json.load(open(arg)) if os.path.exists(arg) else json.loads(arg); cfgs = cfgs if isinstance(cfgs, list) else [cfgs]; mode = os.environ.get("MODE", "val"); RES.mkdir(parents=True, exist_ok=True)
        cache = {}
        for c in cfgs:
            cfg = dict(DEF); cfg.update(c); outp = RES / f"{cfg['name']}_{mode}.json"
            if outp.exists() and not os.environ.get("FORCE"): print("exists, skipped:", outp, flush=True); continue
            dk = (cfg["pool"], cfg["minhalf"])
            if dk not in cache: cache.clear(); cache[dk] = load_data(cfg)
            print(f"== {cfg['name']} ({mode}): {json.dumps(cfg)}", flush=True); res, _ = run_bench(cfg, cache[dk], mode); json.dump(res, open(outp, "w"), indent=1); torch.cuda.empty_cache()
