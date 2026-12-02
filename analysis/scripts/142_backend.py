"""Verification backend v4 (all linear algebra on the GPU), modelled on speaker-recognition practice:
  slot vector = mean of ~1,000-word chunk vectors (per view S / L from 141)  ->  per-venue mean/variance normalisation
  ->  LDA trained on identities seen in several eras / venues (so era and platform variation is treated as nuisance and projected out)
  ->  count-aware two-covariance PLDA: x_slot = identity + session + noise/n_chunks, likelihood ratio in closed form (small samples are automatically trusted less)
  ->  adaptive symmetric score normalisation against a cohort (removes "hub" profiles that are close to everybody)
  ->  logistic fusion of the views.
Identities: same author key inside a venue; same distinctive handle across Slashdot / Reddit / Hacker News; same e-mail address across lists / Usenet.
Identities are split train / dev / test; every number reported is on test identities, searched among ALL profiles of the target venue.
usage: PYTHONPATH=<usb libs> python 142_backend.py prep            (slot means + chunk-noise covariance per venue)
       PYTHONPATH=<usb libs> python 142_backend.py eval [MINCH]    (train, benchmark, write results)"""
import json, os, re, sys, time
from collections import defaultdict
from pathlib import Path
import numpy as np, torch
ROOT = Path(__file__).resolve().parents[2]; USB = Path("/mnt/usb/satoshis_data/claude_ml"); VIEWS = Path(os.environ.get("VIEWS_DIR", "/dev/shm/sat_views")); OUT = ROOT / "analysis/results/verifier_v4"; OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(Path(__file__).parent)); import gpu_pick
DEV = gpu_pick.pick(3000) if len(sys.argv) > 1 else "cpu"; VENUES = ["slashdot", "reddit", "hn", "usenet", "lists", "btalk", "reddit2", "hn2", "usenet2", "lists2", "crypto", "so", "named"]; HANDLE_V = {"slashdot", "reddit", "hn", "btalk", "reddit2", "hn2"}; COMMENT = {"slashdot", "reddit", "hn"}; MAILISH = {"usenet", "lists", "usenet2", "lists2", "crypto"}; TAG = os.environ.get("TAG", "")   # reddit2 / hn2 = 2011-14 text of BitcoinTalk members only (forum <-> comment training pairs)
torch.manual_seed(0); rng = np.random.default_rng(0)


def prep():
    for v in VENUES:
        d = VIEWS / v
        if not (d / "S.npy").exists(): continue
        soc = torch.from_numpy(np.load(d / "slot_of_chunk.npy").astype(np.int64)).to(DEV); ns = int(soc.max()) + 1; cnt = torch.bincount(soc, minlength=ns).float()
        np.save(d / "n_chunks.npy", cnt.cpu().numpy().astype(np.int32))
        for k in "SL":
            X = np.load(d / f"{k}.npy", mmap_mode="r"); M = torch.zeros(ns, X.shape[1], device=DEV); E = torch.zeros(X.shape[1], X.shape[1], device=DEV, dtype=torch.float64); B = 200_000
            for i in range(0, len(X), B): M.index_add_(0, soc[i:i + B], torch.from_numpy(np.ascontiguousarray(X[i:i + B])).to(DEV).float())
            M /= cnt[:, None]
            for i in range(0, len(X), B):                                         # chunk scatter around the slot mean = sampling noise of one chunk
                R = torch.from_numpy(np.ascontiguousarray(X[i:i + B])).to(DEV).float() - M[soc[i:i + B]]; E += (R.T @ R).double()
            dof = max(len(X) - ns, 1); np.save(d / f"{k}_slot.npy", M.cpu().numpy()); np.save(d / f"{k}_E.npy", (E / dof).float().cpu().numpy())
        print(v, "slots", ns, "chunks", len(soc), flush=True)


NAPD = {k: dict(np.load(VIEWS / f"nap_{k}.npz")) for k in os.environ.get("NAP", "") if k in "SL" and (VIEWS / f"nap_{k}.npz").exists()}   # NAP=S or NAP=SL: disguise projection of 229 (off by default)
if NAPD: print("disguise NAP applied to views", {k: int(v["k"]) for k, v in NAPD.items()}, flush=True)


def handle_ok(h):
    h = h.lower(); return len(h) >= 6 and (len(h) >= 9 or bool(re.search(r"[\d_\-]", h))) and not re.match(r"^(anonymous|unknown|deleted|nobody)", h)


class Data:
    """slot-level table over all venues with identity ids, per-venue normalised vectors.  Views: S, L and (if the neural encoder has been run) N."""
    def __init__(self, minch):
        have = [v for v in VENUES if (VIEWS / v / "S_slot.npy").exists()]
        self.views = ["S", "L"] + (["N"] if all((VIEWS / v / "N_slot.npy").exists() for v in have) and not os.environ.get("NO_NEURAL") else [])
        self.venue, self.author, self.era, self.n, X = [], [], [], [], {k: [] for k in self.views}; self.E = {k: {} for k in self.views}; nv = {k: [] for k in self.views}
        for v in have:
            d = VIEWS / v; meta = json.load(open(d / "slots.json")); n = np.load(d / "n_chunks.npy"); keep = n >= (int(os.environ.get("MINCH_" + v.upper(), minch)) if v != "named" else 2)        # MINCH_CRYPTO=2: also the light posters of his own lists
            if "N" in self.views:
                nm = {(a, e): i for i, (a, e) in enumerate(json.load(open(d / "N_slots.json")))}; row = np.array([nm.get((a, e), -1) for a, e, _ in meta]); keep &= row >= 0
                X["N"].append(np.load(d / "N_slot.npy")[row[keep]].astype(np.float32)); self.E["N"][v] = np.load(d / "N_E.npy"); nv["N"].append(np.load(d / "N_n.npy")[row[keep]].astype(np.float32))
            for k in "SL":
                x = np.load(d / f"{k}_slot.npy")[keep].astype(np.float32); E_ = np.load(d / f"{k}_E.npy")
                if k in NAPD:                                              # disguise NAP (229): x' = A x + b on slot means; chunk scatter A E A' plus ordinary noise along the removed directions
                    A_, b_ = NAPD[k]["A"], NAPD[k]["b"]; x = x @ A_.T + b_; W_, _ = np.linalg.qr(NAPD[k]["sd"][:, None] * NAPD[k]["U"]); E_ = A_ @ E_ @ A_.T + (np.trace(E_) / len(E_)) * (W_ @ W_.T)
                X[k].append(x); self.E[k][v] = E_.astype(np.float32); nv[k].append(n[keep].astype(np.float32))
            for (a, e, _), kp in zip(meta, keep):
                if kp: self.venue.append(v); self.author.append(a); self.era.append(e)
            self.n.append(n[keep])
        self.nv = {k: np.concatenate(x) for k, x in nv.items()}
        self.venue = np.array(self.venue); self.era = np.array(self.era); self.n = np.concatenate(self.n).astype(np.float32); self.X = {k: np.concatenate(x) for k, x in X.items()}
        self.N = len(self.venue)
        # ---- genre group used for normalisation: named slots are normalised with the population of their own genre
        self.group = self.venue.astype(object); self.group[self.venue == "hn2"] = "hn"
        if os.environ.get("MERGE_GROUPS"):                                  # default: reddit2 / usenet2 / lists2 keep their own mean and std (merging them shifted the lists statistics that Satoshi's e-mail is normalised with)
            self.group[self.venue == "reddit2"] = "reddit"; self.group[self.venue == "usenet2"] = "usenet"; self.group[self.venue == "lists2"] = "lists"                                # object dtype: a fixed-width '<U8' array silently truncated 'named_forum' to 'named_fo', so named rows were never normalised (bug until 16 Nov 06:20)
        for i in np.flatnonzero(self.venue == "named"):
            g = self.author[i].split("|")[-1]; self.group[i] = "named_forum" if g in ("forum", "comment") else "named_mail"
            if self.author[i].startswith("cand:un7_sd_"): self.group[i] = "slashdot"          # held-out remainder of a Slashdot account: normalise like Slashdot
            if self.author[i].startswith("cand:un7_rd_"): self.group[i] = "reddit"
        # ---- identities (union-find over author keys)
        par = {}
        def find(x):
            while par.setdefault(x, x) != x: par[x] = par[par[x]]; x = par[x]
            return x
        LINK = int(os.environ.get("LINKMAIL", "0"))                    # 1/2: an e-mail address whose local part is a distinctive handle that also exists on a comment site is the same identity (1 = test only, 2 = also train)
        handles = {(a.split(":", 1)[1] if v == "slashdot" else a).lower() for v, a in zip(self.venue, self.author) if v in COMMENT} if LINK else set()
        key = []; linked = set()
        for v, a in zip(self.venue, self.author):
            if v in HANDLE_V:                              # BitcoinTalk handles link to the same distinctive handle on the comment sites
                h = a.split(":", 1)[1] if v == "slashdot" else a
                k = ("h", h.lower()) if handle_ok(h) else (v, a)
            elif v in MAILISH:
                k = ("m", a) if "@" in a else (v, a); lp = a.split("@")[0].lower()
                if LINK and "@" in a and handle_ok(lp) and lp in handles: k = ("h", lp); linked.add(k)
            else: k = ("n", a.split("|")[0])
            key.append(k)
        ids = {}; self.ident = np.array([ids.setdefault(k, len(ids)) for k in key]); self.key = key
        import zlib
        h = np.array([zlib.crc32(repr(kk).encode()) % 1000 for kk in key]); self.split = np.where(h < 700, 0, np.where(h < 800, 1, 2))   # 0 train, 1 dev, 2 test, by identity (same rule as 144)
        self.split[self.venue == "named"] = 2
        self.split[(self.venue == "btalk") & (np.array([a.lower() for a in self.author]) == "satoshi")] = 2
        self.split[(self.venue == "crypto") & (np.array(self.author) == "satoshi-list")] = 2
        if LINK:
            lm = np.array([kk in linked for kk in key]); print("mail<->comment handle links:", len(linked), "identities,", int(lm.sum()), "profiles", flush=True)
            if LINK == 1: self.split[lm] = 2

    def normalise(self):
        """per-venue (per-genre for named) mean and std; named genres borrow the std of the closest big venue"""
        self.Z = {}
        for k in self.views:
            X = torch.from_numpy(self.X[k]).to(DEV); Z = torch.full_like(X, float('nan')); st = {}
            for g in np.unique(self.group):
                m = torch.from_numpy(self.group == g).to(DEV)
                if g.startswith("named"): continue
                mu, sd = X[m].mean(0), X[m].std(0) + 1e-5; st[g] = (mu, sd); Z[m] = (X[m] - mu) / sd
            hasbt = "btalk" in st
            for g, ref in (("named_forum", "btalk" if hasbt else "reddit"), ("named_mail", "lists")):
                m = torch.from_numpy(self.group == g).to(DEV)
                if m.any():
                    pop = m & torch.from_numpy(np.array([a.startswith(("bt:", "corr:", "cand:")) for a in self.author])).to(DEV)
                    mu = X[pop].mean(0) if (g == "named_forum" and not hasbt) else st[ref][0]                                    # forum mean from the BitcoinTalk control authors
                    Z[m] = (X[m] - mu) / st[ref][1]
            assert not torch.isnan(Z).any(), 'rows left un-normalised: ' + str(set(self.group[torch.isnan(Z).any(1).cpu().numpy()]))
            self.Z[k] = Z.cpu(); del X, Z; self.stats = getattr(self, 'stats', {}); self.stats[k] = st                # Z kept in host RAM: only one view on the GPU at a time


def lda_plda(D, k, dim=300, pca=500):
    """1) whiten by the chunk-noise covariance E (estimated from millions of chunks, so chunk noise becomes the identity and slot noise is I/n)
       2) PCA of slot means to `pca` dims   3) LDA on train identities with >= 2 slots (their scatter = session/era/platform variation + noise)
       4) diagonal two-covariance PLDA with separate session (s) and chunk-noise (e/n) terms, all in one consistent space."""
    Z = D.Z[k].to(DEV); tr = torch.from_numpy(D.split == 0).to(DEV); ident = torch.from_numpy(D.ident).to(DEV)
    ST = D.stats[k]; big = [v for v in ST if (D.venue == v).sum() > 2000] or list(ST)
    E = torch.stack([torch.from_numpy(D.E[k][v]).to(DEV).double() / (ST[v][1][:, None] * ST[v][1][None, :]).double() for v in big]).mean(0)
    ev, U = torch.linalg.eigh(E); ev = ev.clamp(min=ev.max() * 1e-6); T = (U / ev.sqrt()) @ U.T                           # E^(-1/2)
    Zw = Z @ T.float(); del Z
    def cov64(A, bs=20000):                                                                                              # float64 covariance accumulated in batches (no full float64 copy on the GPU)
        mu = A.double().mean(0) if len(A) < bs else torch.stack([A[i:i + bs].double().sum(0) for i in range(0, len(A), bs)]).sum(0) / len(A); G = torch.zeros(A.shape[1], A.shape[1], device=DEV, dtype=torch.float64)
        for i in range(0, len(A), bs): B_ = A[i:i + bs].double() - mu; G += B_.T @ B_
        return G / (len(A) - 1)
    C0 = cov64(Zw[tr]); ev0, U0 = torch.linalg.eigh(C0); U0 = U0[:, torch.argsort(ev0, descending=True)[:pca]].float()
    Y0 = Zw @ U0; del Zw; torch.cuda.empty_cache()
    A = {}
    if os.environ.get("CORAL"):                                                                                          # CORAL: give every big venue the pooled covariance (unsupervised domain alignment); named genres borrow their reference venue
        def msqrt(C, inv=False):
            w, V_ = torch.linalg.eigh(C); w = w.clamp(min=w.max() * 1e-5); return (V_ * (w.rsqrt() if inv else w.sqrt())) @ V_.T
        Cs = msqrt(cov64(Y0[tr])); eye = torch.eye(pca, device=DEV)
        for g in np.unique(D.group):
            m = torch.from_numpy(D.group == g).to(DEV)
            if int(m.sum()) > 2000: A[g] = (msqrt(cov64(Y0[m]), inv=True) @ Cs).float()
        for g in np.unique(D.group): A.setdefault(g, A.get({"named_forum": "reddit", "named_mail": "lists"}.get(g, ""), eye))
        for g, Ag in A.items(): m = torch.from_numpy(D.group == g).to(DEV); Y0[m] = Y0[m] @ Ag
    cnt = torch.bincount(ident[tr], minlength=int(ident.max()) + 1); multi = tr & (cnt[ident] >= 2)
    Yt, it = Y0[multi], ident[multi]; uid, inv = torch.unique(it, return_inverse=True); C = len(uid)
    M = torch.zeros(C, pca, device=DEV).index_add_(0, inv, Yt) / torch.bincount(inv).float()[:, None]
    R = Yt - M[inv]; W = (R.T @ R).double() / max(len(Yt) - C, 1)
    xw = float(os.environ.get("XW", "0"))                                                     # XW in (0, 1]: blend in the scatter of one identity's per-venue means (the nuisance of a cross-venue comparison: platform + era + sampling), estimated only from identities seen on >= 2 venues
    if xw > 0:
        gl = sorted(set(D.group)); gc = torch.from_numpy(np.array([gl.index(g) for g in D.group])).to(DEV)[multi]; pk = inv * len(gl) + gc; up_, pinv = torch.unique(pk, return_inverse=True)
        Mg = torch.zeros(len(up_), pca, device=DEV).index_add_(0, pinv, Yt) / torch.bincount(pinv).float()[:, None]; cid = up_ // len(gl); ng = torch.bincount(cid, minlength=C); kx = ng[cid] >= 2
        Mx, cx = Mg[kx], cid[kx]; ux, ix = torch.unique(cx, return_inverse=True); Mi = torch.zeros(len(ux), pca, device=DEV).index_add_(0, ix, Mx) / torch.bincount(ix).float()[:, None]
        Rx = Mx - Mi[ix]; Wx = (Rx.T @ Rx).double() / max(len(Mx) - len(ux), 1); print(k, "cross-venue scatter from", len(ux), "identities /", len(Mx), "venue means | trace ratio Wx/W %.2f" % float(torch.trace(Wx) / torch.trace(W)), flush=True)
        W = (1 - xw) * W + xw * Wx
    Bt = cov64(Y0[tr])                                                                        # total covariance of slot means; B = total - W
    W = W + 0.05 * torch.trace(W) / pca * torch.eye(pca, device=DEV, dtype=torch.float64); B = Bt - W
    Lc = torch.linalg.cholesky(W); Li = torch.linalg.inv(Lc); evb, Ub = torch.linalg.eigh(Li @ B @ Li.T)
    o = torch.argsort(evb, descending=True)[:dim]; P2 = (Li.T @ Ub[:, o]).float(); psi = evb[o].float().clamp(min=1e-3)
    e = (P2 * P2).sum(0)                                                                                                  # chunk noise per projected dim (it was the identity before P2)
    nbar = torch.from_numpy(D.nv[k]).to(DEV)[multi]; s = (1.0 - e * (1.0 / nbar).mean()).clamp(min=0.02)
    P = (T.float() @ U0 @ P2) if not A else {g: T.float() @ U0 @ Ag @ P2 for g, Ag in A.items()}
    return P, psi, s, e, int(C), int(multi.sum())


def project(D, k, P):
    Z = D.Z[k].to(DEV)
    if isinstance(P, dict):
        Y = torch.empty(len(Z), next(iter(P.values())).shape[1], device=DEV)
        for g, Pg in P.items(): m = torch.from_numpy(D.group == g).to(DEV); Y[m] = Z[m] @ Pg
    else: Y = Z @ P
    del Z; torch.cuda.empty_cache(); return Y


def plda_scores(Yq, nq, Yp, np_, psi, s, e, bs=64):
    """LLR matrix (queries x pool) under x = y + session + noise/n, per-dimension diagonal model."""
    out = []; b = psi + s + e / np_[:, None]                                         # (P, d) total variance of pool items
    free = torch.cuda.mem_get_info()[0] if Yp.is_cuda else 4e9                                                       # the GPU is shared: size batches from what is free right now
    bs = max(1, int(min(1.2e8, free / 40) / (Yp.shape[0] * Yp.shape[1])))                                            # ~8 float32 temporaries of bs x P x d must fit
    for i in range(0, len(Yq), bs):
        x1 = Yq[i:i + bs, None, :]; a = (psi + s + e / nq[i:i + bs, None])[:, None, :]; x2 = Yp[None]; bb = b[None]
        det = a * bb - psi * psi
        llr = -0.5 * torch.log(det) + 0.5 * torch.log(a * bb) - 0.5 * (bb * x1 * x1 - 2 * psi * x1 * x2 + a * x2 * x2) / det + 0.5 * (x1 * x1 / a + x2 * x2 / bb)
        out.append(llr.sum(-1))
    return torch.cat(out)


def asnorm(S, Sq_coh, Sp_coh, K=200):
    """adaptive s-norm: S (Q x P); Sq_coh (Q x C) queries vs cohort drawn from the pool venue; Sp_coh (P x C2) pool vs cohort drawn from the query venue"""
    tq = torch.topk(Sq_coh, min(K, Sq_coh.shape[1]), dim=1).values; tp = torch.topk(Sp_coh, min(K, Sp_coh.shape[1]), dim=1).values
    return 0.5 * ((S - tq.mean(1, keepdim=True)) / (tq.std(1, keepdim=True) + 1e-6) + (S - tp.mean(1)[None]) / (tp.std(1)[None] + 1e-6))


def merge_profiles(D, Y, mask, group_by_ident=True):
    """merge several slots of one identity (e.g. eras 1+2) into one profile: chunk-weighted mean; per-view n = total samples of that view"""
    idx = np.flatnonzero(mask); key = D.ident[idx]; u, inv = np.unique(key, return_inverse=True)
    n = torch.from_numpy(D.n[idx].astype(np.float32)).to(DEV); invt = torch.from_numpy(inv).to(DEV); it = torch.from_numpy(idx).to(DEV)
    out = {}; nn = {}; tot = torch.zeros(len(u), device=DEV).index_add_(0, invt, n)
    for k in Y:
        M = torch.zeros(len(u), Y[k].shape[1], device=DEV).index_add_(0, invt, Y[k][it] * n[:, None]); out[k] = M / tot[:, None]
        nn[k] = torch.zeros(len(u), device=DEV).index_add_(0, invt, torch.from_numpy(D.nv[k][idx]).to(DEV))
    return u, out, nn


def bench(D, Y, models, qmask, pmask, name, fuse=None, drop=None, cohort=3000, split=2, raw=False):
    """queries = identities of the given split under qmask; pool = all profiles under pmask; target = same identity in the pool."""
    uq, Yq, nq = merge_profiles(D, Y, qmask); up, Yp, npl = merge_profiles(D, Y, pmask)
    ids = set(D.ident[D.split == split].tolist()); pos = {int(u): i for i, u in enumerate(up)}
    qi = [i for i, u in enumerate(uq) if int(u) in ids and int(u) in pos]
    if len(qi) < 8: return None
    qi = qi[:1500]; qt = torch.tensor(qi, device=DEV); tgt = torch.tensor([pos[int(uq[i])] for i in qi], device=DEV)
    views = [k for k in Y if not (drop and k in drop)]; per = {}
    ci = torch.from_numpy(rng.choice(len(up), min(cohort, len(up)), replace=False)).to(DEV); cq = torch.from_numpy(rng.choice(len(uq), min(cohort, len(uq)), replace=False)).to(DEV)
    for k in views:
        psi, s, e = models[k]
        S = plda_scores(Yq[k][qt], nq[k][qt], Yp[k], npl[k], psi, s, e)
        Sp = plda_scores(Yp[k], npl[k], Yq[k][cq], nq[k][cq], psi, s, e)
        per[k] = asnorm(S, S[:, ci], Sp)
        QN = int(os.environ.get("QN", "0"))                                # query-adaptive pool normalisation: every pool profile is judged against the QN cohort writers who most resemble THIS query
        if QN:                                                             # (removes the factor "resembles this kind of writer in general", which made two different query corpora rank a pool almost identically)
            Sqc = plda_scores(Yq[k][qt], nq[k][qt], Yq[k][cq], nq[k][cq], psi, s, e); uqt = torch.from_numpy(uq).to(DEV); Sqc[uqt[qt][:, None] == uqt[cq][None, :]] = -1e9
            nb = torch.topk(Sqc, min(QN, Sqc.shape[1] - 1), dim=1).indices; SpT = Sp.T.contiguous(); Zq = torch.empty_like(S)
            for i in range(len(qt)): X = SpT[nb[i]]; Zq[i] = (S[i] - X.mean(0)) / (X.std(0) + 1e-6)
            wq = float(os.environ.get("QNW", "0.5")); tq_ = torch.topk(S[:, ci], min(200, len(ci)), dim=1).values; per[k] = (1 - wq) * (S - tq_.mean(1, keepdim=True)) / (tq_.std(1, keepdim=True) + 1e-6) + wq * Zq
    if raw: return per, tgt
    w = {k: (fuse[k] if fuse else 1.0) for k in views}; S = sum(w[k] * per[k] for k in views) / sum(w.values())
    own = S[torch.arange(len(qi)), tgt]; r = (S > own[:, None]).sum(1) + 1; N = len(up)
    S2 = S.clone(); S2[torch.arange(len(qi)), tgt] = -1e9; best = S2.max(1).values
    res = {"test": name, "queries": len(qi), "pool": N, "top1": round(float((r <= 1).float().mean()), 3), "top10": round(float((r <= 10).float().mean()), 3), "top100": round(float((r <= 100).float().mean()), 3),
           "top1pct": round(float((r <= max(N // 100, 1)).float().mean()), 3), "median_rank": int(r.median()),
           "true_p10_p50_p90": [round(float(x), 2) for x in torch.quantile(own, torch.tensor([.1, .5, .9], device=DEV))],
           "best_stranger_p50_p90_p99": [round(float(x), 2) for x in torch.quantile(best, torch.tensor([.5, .9, .99], device=DEV))]}
    res["top1_and_clear"] = round(float(((r <= 1) & (own > best + 2.0)).float().mean()), 3)                    # found first AND at least 2 score units above the best stranger
    return res, per, (own, best)


def fit_fusion(D, Y, models, tests):
    """view weights from dev identities: logistic regression separating the true target from the 30 strongest strangers of each query"""
    Xs, ys = [], []; views = list(Y)
    for name, q, p in tests:
        o = bench(D, Y, models, q, p, name, split=1, raw=True)
        if o is None: continue
        per, tgt = o; M = torch.stack([per[k] for k in views], -1); nq = M.shape[0]; own = M[torch.arange(nq), tgt]
        mean = M.mean(-1).clone(); mean[torch.arange(nq), tgt] = -1e9; top = torch.topk(mean, 30, dim=1).indices
        Xs += [own, M[torch.arange(nq)[:, None], top].reshape(-1, len(views))]; ys += [torch.ones(nq, device=DEV), torch.zeros(nq * 30, device=DEV)]
    X = torch.cat(Xs); y = torch.cat(ys); w = torch.zeros(len(views), device=DEV, requires_grad=True); b = torch.zeros(1, device=DEV, requires_grad=True)
    opt = torch.optim.LBFGS([w, b], max_iter=200); pw = (y == 0).sum() / (y == 1).sum()
    def closure():
        opt.zero_grad(); l = torch.nn.functional.binary_cross_entropy_with_logits(X @ torch.nn.functional.softplus(w) + b, y, pos_weight=pw); l.backward(); return l
    opt.step(closure); ww = torch.nn.functional.softplus(w).detach(); ww = ww / ww.sum() * len(views)
    return {k: round(float(x), 3) for k, x in zip(views, ww)}


if __name__ == "__main__":
    if sys.argv[1] == "prep": prep(); sys.exit()
    minch = int(sys.argv[2]) if len(sys.argv) > 2 else 5; t0 = time.time()
    D = Data(minch); D.normalise(); print("profiles", D.N, {v: int((D.venue == v).sum()) for v in VENUES}, "identities", int(D.ident.max()) + 1, flush=True)
    xs = defaultdict(set)
    for i, kk in enumerate(D.key):
        if kk[0] in ("h", "m"): xs[kk].add(D.venue[i])
    print("identities seen on >= 2 venues:", sum(1 for v in xs.values() if len(v) >= 2), flush=True)
    Y, models = {}, {}
    for k in D.views:
        P, psi, s, e, nid, nsl = lda_plda(D, k, dim=min(300, D.X[k].shape[1] - 4), pca=min(500, D.X[k].shape[1])); Y[k] = project(D, k, P); models[k] = (psi, s, e)
        print(k, "LDA on", nid, "identities /", nsl, "slots | dims", len(psi), "| psi max/median %.2f/%.3f | session share %.2f | chunk noise per chunk %.2f" % (float(psi.max()), float(psi.median()), float(s.mean()), float(e.mean())), flush=True)
    D.Z = None; torch.cuda.empty_cache()
    V, E3 = D.venue, D.era; pre = E3 <= 2; post = E3 == 3
    tests = [("slashdot  2009-12 -> pre", (V == "slashdot") & post, (V == "slashdot") & pre), ("reddit    2009-10 -> pre", (V == "reddit") & post, (V == "reddit") & pre),
             ("hn        2009-10 -> pre", (V == "hn") & post, (V == "hn") & pre), ("usenet    2009-12 -> pre", (V == "usenet") & post, (V == "usenet") & pre),
             ("CROSS reddit post -> slashdot pre", (V == "reddit") & post, (V == "slashdot") & pre), ("CROSS hn post -> slashdot pre", (V == "hn") & post, (V == "slashdot") & pre),
             ("CROSS hn post -> reddit pre", (V == "hn") & post, (V == "reddit") & pre), ("crypto lists 2005-12 -> pre 2005", (V == "crypto") & (E3 >= 2), (V == "crypto") & (E3 == 1)), ("crypto lists 2009-12 -> pre Nov 2008", (V == "crypto") & post, (V == "crypto") & pre),
             ("stack overflow 2009-12 -> Aug-Oct 2008", (V == "so") & post, (V == "so") & pre), ("CROSS crypto any -> usenet+lists any", V == "crypto", np.isin(V, ["usenet", "lists", "usenet2", "lists2"])), ("CROSS usenet+lists any -> crypto any", np.isin(V, ["usenet", "lists", "usenet2", "lists2"]), V == "crypto"), ("CROSS slashdot post -> reddit pre", (V == "slashdot") & post, (V == "reddit") & pre),
             ("CROSS reddit any -> hn any", (V == "reddit"), (V == "hn")), ("CROSS lists any -> usenet any", (V == "lists"), (V == "usenet")), ("CROSS usenet any -> lists any", (V == "usenet"), (V == "lists")),
             ("CROSS btalk -> slashdot pre", V == "btalk", (V == "slashdot") & pre), ("CROSS btalk -> reddit any", V == "btalk", V == "reddit"), ("CROSS btalk -> hn any", V == "btalk", V == "hn"),
             ("CROSS btalk -> reddit 2011-14", V == "btalk", V == "reddit2"), ("CROSS reddit 2011-14 -> btalk", V == "reddit2", V == "btalk"), ("CROSS btalk -> hn 2011-14", V == "btalk", V == "hn2"),
             ("CROSS btalk -> comment sites pre", V == "btalk", np.isin(V, list(COMMENT)) & pre), ("CROSS btalk -> comment sites any", V == "btalk", np.isin(V, list(COMMENT))),
             ("CROSS mail any -> comment any", np.isin(V, list(MAILISH)), np.isin(V, list(COMMENT))), ("CROSS comment any -> mail any", np.isin(V, list(COMMENT)), np.isin(V, list(MAILISH)))]
    fuse = fit_fusion(D, Y, models, tests); print("fusion weights (logistic, dev identities):", fuse, flush=True)
    print("layout-weight grid on dev identities (top-1 / top-10; syntax weight = 2 - wL):", flush=True)
    for name, q, p in tests:
        o = bench(D, Y, models, q, p, name, split=1, raw=True)
        if o is None: continue
        per, tgt = o; ar = torch.arange(len(tgt), device=DEV); row = []
        for wl in (0.0, 0.15, 0.3, 0.5, 0.75, 1.0, 1.3):
            S = (2 - wl) * per["S"] + wl * per["L"]; r = (S > S[ar, tgt][:, None]).sum(1) + 1; row.append("wL %.2f: %.3f/%.3f" % (wl, float((r <= 1).float().mean()), float((r <= 10).float().mean())))
        print("  ", name, "n", len(tgt), "|", "  ".join(row), flush=True)
    R = []; combos = [("+".join(D.views) + " equal", None, None), ("+".join(D.views) + " wL0.3", None, dict({k: 1.0 for k in D.views}, S=1.7, L=0.3))] + ([("S+L equal", {"N"}, None)] if "N" in D.views else []) + [("S only", set(D.views) - {"S"}, None), ("L only", set(D.views) - {"L"}, None)] + ([("N only", {"S", "L"}, None)] if "N" in D.views else [])
    for name, q, p in tests:
        for label, drop, fz in combos:
            o = bench(D, Y, models, q, p, name, drop=drop, fuse=fz)
            if o: o[0]["views"] = label; R.append(o[0]); print(json.dumps(o[0]), flush=True)
    json.dump({"min_chunks": minch, "views": D.views, "fusion": fuse, "results": R}, open(OUT / f"bench_minch{minch}{TAG}.json", "w"), indent=1)
    torch.save({"Y": {k: v.half().cpu() for k, v in Y.items()}, "models": {k: [t.cpu() for t in m] for k, m in models.items()}, "venue": D.venue, "author": D.author, "era": D.era, "n": D.n, "nv": D.nv, "ident": D.ident, "split": D.split, "fuse": fuse},
               VIEWS / f"backend_minch{minch}{TAG}.pt") if not TAG.startswith("_x") else None
    print(f"eval done in {time.time() - t0:.0f}s", flush=True)
