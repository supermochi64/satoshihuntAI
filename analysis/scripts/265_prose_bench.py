"""Prose-verifier upgrade, part 1: benchmark harness, baseline reproduction and the score-normalisation grid (variant V1).  (27 Nov 2026)
Pre-registered benchmarks (research_notes/Identification upgrade/prose.md, section 1):
  B1 disguise      advx (EBG 45 + Riddell-Juola 83 authors): attack passages ranked among the ordinary-passage centroids of their corpus (229 protocol)
  B2 named check   143's named loop: one profile of a named person -> his other-genre / other-era profile hidden in the pre-Nov-2008 pool of that genre family
  B3 venue tests   142's bench: test-split identities, every profile of the target venue as pool (also on dev split, for choosing hyper-parameters)
  B4 control+null  SATOSHI|email <-> SATOSHI|forum inside B2; NULLCAL as 143 (800 era-3 mail queries vs comment pool, 800 comment queries vs mail pool)
This file is also the library of 266-269 (load with importlib): Ctx = backend profiles + any extra view ("plda" views from 142, "cos" views such as LUAR),
pool caches with per-view cohort statistics for several normalisations, and the four benchmarks for any score combiner (a function of the per-view
normalised scores).  Production files are only read; nothing in 140-144 is changed.
usage (box; PYTHONPATH=<usb libs> VIEWS_DIR=~/satoshis_ssd/sat_views):
  python 265_prose_bench.py extract    rebuild the production LDA/PLDA with 142's own code, check it reproduces backend_minch5.pt, keep P + stats,
                                       project advx into the backend space  -> $PU_DIR/base_proj.pt
  python 265_prose_bench.py baseline   B1-B4 for V0 and the normalisation grid (V1)  -> analysis/results/prose_upgrade/baseline.json"""
import importlib.util, json, os, sys, time, zlib
from pathlib import Path
import numpy as np, torch
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
_sp = importlib.util.spec_from_file_location("b142", HERE / "142_backend.py"); B = importlib.util.module_from_spec(_sp); sys.modules["b142"] = B
_argv = sys.argv; sys.argv = [_argv[0], "apply"]; _sp.loader.exec_module(B); sys.argv = _argv
DEV = B.DEV; VIEWS = B.VIEWS
PU = Path(os.environ.get("PU_DIR", os.path.expanduser("~/satoshis_ssd/prose_upgrade"))); PU.mkdir(parents=True, exist_ok=True)
RES = ROOT / "analysis/results/prose_upgrade"; RES.mkdir(parents=True, exist_ok=True)
COMMENT_V = ["slashdot", "reddit", "hn"]; MAIL_V = ["usenet", "lists", "usenet2", "lists2"]
KS = {"as50": 50, "as100": 100, "as200": 200, "as400": 400}; ALL_MODES = ["as200", "as50", "as100", "as400", "snorm", "none"]
seed_of = lambda s: zlib.crc32(s.encode())


def lin(w):
    """linear combiner as in 143: sum_k w_k * normalised_k / sum_k w_k"""
    W = sum(w.values())
    return lambda per: sum(wk * per[k] for k, wk in w.items()) / W
V0 = {"S": 1.7, "L": 0.3}                                                     # production: WL = 0.3, syntax 2 - WL


def cstats(R):
    """cohort statistics of every row of R (rows x cohort): top-K mean/std for each AS-norm K, full mean/std for S-norm"""
    out = {}; t = torch.topk(R, min(400, R.shape[1]), dim=1).values
    for m, K in KS.items(): x = t[:, :min(K, t.shape[1])]; out[m] = (x.mean(1), x.std(1) + 1e-6)
    out["snorm"] = (R.mean(1), R.std(1) + 1e-6); return out


def apply_norm(S, sq, sp, m):
    """symmetric adaptive normalisation of S (Q x P) with query-side stats sq (over Q) and pool-side stats sp (over P)"""
    if m == "none": return S
    return 0.5 * ((S - sq[m][0][:, None]) / sq[m][1][:, None] + (S - sp[m][0][None]) / sp[m][1][None])


class Ctx:
    """backend profiles (142 output) plus optional extra views; every view is a matrix aligned with the backend rows"""
    def __init__(self, backend="backend_minch5.pt"):
        Z = torch.load(VIEWS / backend, weights_only=False)
        self.venue = np.asarray(Z["venue"]); self.author = list(Z["author"]); self.era = np.asarray(Z["era"]); self.n = np.asarray(Z["n"], np.float32)
        self.ident = np.asarray(Z["ident"]); self.split = np.asarray(Z["split"]); self.views = {}; self._pc = {}
        for k in Z["Y"]: self.views[k] = {"Y": Z["Y"][k].float().to(DEV), "kind": "plda", "model": tuple(t.to(DEV) for t in Z["models"][k]), "nv": torch.from_numpy(np.asarray(Z["nv"][k], np.float32)).to(DEV)}
        V, E = self.venue, self.era
        self.COMMENT = np.isin(V, COMMENT_V); self.MAIL = np.isin(V, MAIL_V); self.PRE = E <= 2; self.named = np.flatnonzero(V == "named")
        self.key = [f"{v}\t{a}\t{int(e)}" for v, a, e in zip(V, self.author, E)]; self.avail = np.ones(len(V), bool)

    def set_avail(self, mask):
        """restrict every pool, cohort and null query to rows available in all views (views embedded on a subset); resets the caches"""
        self.avail = np.asarray(mask, bool).copy(); self._pc = {}

    def add_view(self, name, Y, kind="cos", model=None):
        Y = torch.as_tensor(Y).float().to(DEV)
        if kind == "cos": Y = torch.nn.functional.normalize(Y, dim=1)
        self.views[name] = {"Y": Y, "kind": kind, "model": model, "nv": torch.from_numpy(self.n).to(DEV)}
        for c in self._pc.values(): c[1].pop(name, None); c[2].pop(name, None); c[5].pop(name, None)

    def raw(self, k, Yq, nq, Yp, np_):
        v = self.views[k]
        if v["kind"] == "plda": psi, s, e = v["model"]; return B.plda_scores(Yq, nq, Yp, np_, psi, s, e)
        return Yq @ Yp.T

    def merge(self, mask, k):
        """identities under mask merged into one profile (chunk-weighted mean, as 142 merge_profiles); returns identity ids, matrix, sample counts"""
        idx = np.flatnonzero(mask); u, inv = np.unique(self.ident[idx], return_inverse=True)
        n = torch.from_numpy(self.n[idx]).to(DEV); invt = torch.from_numpy(inv).to(DEV); it = torch.from_numpy(idx).to(DEV); v = self.views[k]
        tot = torch.zeros(len(u), device=DEV).index_add_(0, invt, n); M = torch.zeros(len(u), v["Y"].shape[1], device=DEV).index_add_(0, invt, v["Y"][it] * n[:, None]) / tot[:, None]
        if v["kind"] == "cos": M = torch.nn.functional.normalize(M, dim=1)
        return u, M, torch.zeros(len(u), device=DEV).index_add_(0, invt, v["nv"][it])

    def pool_cache(self, name, pool_mask, coh_mask, views):
        if name not in self._pc:
            pool_mask = pool_mask & self.avail; coh_mask = coh_mask & self.avail; rng = np.random.default_rng(seed_of(name)); u, _, _ = self.merge(pool_mask, "S")
            ci = torch.from_numpy(rng.choice(len(u), min(3000, len(u)), replace=False)).to(DEV)
            cq = torch.from_numpy(rng.choice(np.flatnonzero(coh_mask), min(3000, int(coh_mask.sum())), replace=False)).to(DEV)
            self._pc[name] = [u, {}, {}, ci, cq, {}, pool_mask]
        c = self._pc[name]
        for k in views:
            if k in c[5]: continue
            _, c[1][k], c[2][k] = self.merge(c[6], k); Yk, nk = self.views[k]["Y"], self.views[k]["nv"]; parts = []
            for i in range(0, len(c[0]), 4096): parts.append(cstats(self.raw(k, c[1][k][i:i + 4096], c[2][k][i:i + 4096], Yk[c[4]], nk[c[4]])))
            c[5][k] = {m: (torch.cat([p[m][0] for p in parts]), torch.cat([p[m][1] for p in parts])) for m in parts[0]}
        return c

    def score_one(self, q, name, pool_mask, coh_mask, views, modes, target=None):
        """normalised per-view scores of profile row q against the cached pool (+ the target row appended last, same normalisation)"""
        up, Yp, npl, ci, cq, pst, _ = self.pool_cache(name, pool_mask, coh_mask, views); qi = torch.as_tensor([int(q)], device=DEV); per = {m: {} for m in modes}
        for k in views:
            Yk, nk = self.views[k]["Y"], self.views[k]["nv"]; S = self.raw(k, Yk[qi], nk[qi], Yp[k], npl[k]); qst = cstats(S[:, ci]); sp = pst[k]
            if target is not None:
                ti = torch.as_tensor([int(target)], device=DEV); S = torch.cat([S, self.raw(k, Yk[qi], nk[qi], Yk[ti], nk[ti])], 1); tst = cstats(self.raw(k, Yk[ti], nk[ti], Yk[cq], nk[cq]))
                sp = {m: (torch.cat([sp[m][0], tst[m][0]]), torch.cat([sp[m][1], tst[m][1]])) for m in sp}
            for m in modes: per[m][k] = apply_norm(S, qst, sp, m)[0]
        return per, up


# ---------------------------------------------------------------- B2 named people across genres (143 loop)
def named_check(ctx, views, combiners, modes=("as200",)):
    V, E, A = ctx.venue, ctx.era, ctx.author; by = {}
    for i in ctx.named: by.setdefault(A[i].split("|")[0], []).append(i)
    genre = lambda a: a.split("|")[-1]; mailish = lambda g: g in ("email", "essay", "x"); out = {m: {c: [] for c in combiners} for m in modes}
    for who, rows in by.items():
        if len(rows) < 2 or who.startswith("bt:"): continue
        for q in rows:
            for t in rows:
                if q == t or not (E[t] <= E[q]): continue
                gq, gt = genre(A[q]), genre(A[t])
                if E[t] == E[q] and gq == gt: continue
                pm, cm = mailish(gt), mailish(gq); pool = (ctx.MAIL if pm else ctx.COMMENT) & ctx.PRE; coh = (ctx.MAIL if cm else ctx.COMMENT) & (E == 3)
                per, _ = ctx.score_one(q, f"named_{pm}{cm}", pool, coh, views, modes, target=t)
                for m in modes:
                    for c, f in combiners.items():
                        s = f(per[m]); st = float(s[-1]); sp = s[:-1]
                        out[m][c].append({"who": who, "query": f"{gq}:{E[q]}", "target": f"{gt}:{E[t]}", "same_genre": gq == gt, "pool": int(len(sp)) + 1, "rank": int((sp > st).sum()) + 1,
                                          "score": round(st, 3), "best_other": round(float(sp.max()), 3)})
    return out


def named_summary(rows):
    def s(rr):
        if not rr: return None
        r = np.array([x["rank"] for x in rr]); p = np.array([x["pool"] for x in rr])
        return {"tests": len(r), "top1": int((r <= 1).sum()), "top10": int((r <= 10).sum()), "top1pct": int((r <= p // 100).sum()), "median_rank": float(np.median(r)), "mrr": round(float(np.mean(1 / r)), 4)}
    real = [x for x in rows if not x["who"].startswith("SATOSHI")]; sat = [x for x in rows if x["who"].startswith("SATOSHI")]
    return {"diff_genre": s([x for x in real if not x["same_genre"]]), "same_genre": s([x for x in real if x["same_genre"]]),
            "satoshi_control": [{k: x[k] for k in ("query", "target", "rank", "score", "best_other")} for x in sat]}


# ---------------------------------------------------------------- B3 venue benchmarks (142 bench)
def venue_tests(ctx):
    V, E3 = ctx.venue, ctx.era; pre = E3 <= 2; post = E3 == 3; C = ctx.COMMENT; M = np.isin(V, ["usenet", "lists", "usenet2", "lists2", "crypto"])
    return [("slashdot 2009-12 -> pre", (V == "slashdot") & post, (V == "slashdot") & pre), ("reddit 2009-10 -> pre", (V == "reddit") & post, (V == "reddit") & pre),
            ("hn 2009-10 -> pre", (V == "hn") & post, (V == "hn") & pre), ("usenet 2009-12 -> pre", (V == "usenet") & post, (V == "usenet") & pre),
            ("CROSS reddit post -> slashdot pre", (V == "reddit") & post, (V == "slashdot") & pre), ("CROSS hn post -> reddit pre", (V == "hn") & post, (V == "reddit") & pre),
            ("CROSS reddit any -> hn any", V == "reddit", V == "hn"), ("CROSS btalk -> reddit 2011-14", V == "btalk", V == "reddit2"), ("CROSS reddit 2011-14 -> btalk", V == "reddit2", V == "btalk"),
            ("CROSS crypto any -> usenet+lists any", V == "crypto", np.isin(V, ["usenet", "lists", "usenet2", "lists2"])),
            ("CROSS mail any -> comment any", M, C), ("CROSS comment any -> mail any", C, M)]


def venue_bench(ctx, views, combiners, modes=("as200",), split=2, tests=None, collect=None, maxq=1500):
    """per test, mode and combiner: top-1 / top-10 / top-1 % and counts.  collect(name, per_mode_dict, tgt) is called with the normalised matrices (fusion training)."""
    res = {}
    for name, qm, pm in (tests or venue_tests(ctx)):
        qm = qm & ctx.avail; pm = pm & ctx.avail
        uq, _, _ = ctx.merge(qm, "S"); up, _, _ = ctx.merge(pm, "S"); ids = set(ctx.ident[ctx.split == split].tolist()); pos = {int(u): i for i, u in enumerate(up)}
        qi = [i for i, u in enumerate(uq) if int(u) in ids and int(u) in pos]
        if len(qi) < 8: continue
        qi = qi[:maxq]; rng = np.random.default_rng(seed_of(name)); ci = torch.from_numpy(rng.choice(len(up), min(3000, len(up)), replace=False)).to(DEV); cq = torch.from_numpy(rng.choice(len(uq), min(3000, len(uq)), replace=False)).to(DEV)
        qt = torch.tensor(qi, device=DEV); tgt = torch.tensor([pos[int(uq[i])] for i in qi], device=DEV); ar = torch.arange(len(qi), device=DEV); Sraw = {}; sq = {}; sp = {}
        for k in views:
            _, Yq, nq = ctx.merge(qm, k); _, Yp, npl = ctx.merge(pm, k); S = ctx.raw(k, Yq[qt], nq[qt], Yp, npl); parts = []
            for i in range(0, len(up), 4096): parts.append(cstats(ctx.raw(k, Yp[i:i + 4096], npl[i:i + 4096], Yq[cq], nq[cq])))
            sp[k] = {m: (torch.cat([p[m][0] for p in parts]), torch.cat([p[m][1] for p in parts])) for m in parts[0]}; sq[k] = cstats(S[:, ci]); Sraw[k] = S
        allper = {}
        for m in modes:
            per = {k: apply_norm(Sraw[k], sq[k], sp[k], m) for k in views}; allper[m] = per
            for c, f in combiners.items():
                s = f(per); own = s[ar, tgt]; r = (s > own[:, None]).sum(1) + 1; N = len(up)
                res.setdefault(m, {}).setdefault(c, {})[name] = {"queries": len(qi), "pool": N, "top1": int((r <= 1).sum()), "top10": int((r <= 10).sum()), "top1pct": int((r <= max(N // 100, 1)).sum()), "median_rank": float(r.float().median())}
        if collect: collect(name, allper, tgt)
        del Sraw, allper; torch.cuda.empty_cache()
    return res


def bench_summary(r):
    out = {k: {"q": v["queries"], "top1": round(v["top1"] / v["queries"], 3), "top10": round(v["top10"] / v["queries"], 3), "top1pct": round(v["top1pct"] / v["queries"], 3)} for k, v in r.items()}
    cr = [v for k, v in r.items() if k.startswith("CROSS")]
    out["POOLED CROSS"] = {"q": sum(v["queries"] for v in cr), "top1": round(sum(v["top1"] for v in cr) / max(sum(v["queries"] for v in cr), 1), 3), "top1pct": round(sum(v["top1pct"] for v in cr) / max(sum(v["queries"] for v in cr), 1), 3)}
    return out


# ---------------------------------------------------------------- B4 empirical null (143 NULLCAL)
def null_cal(ctx, views, combiners, modes=("as200",), nq=800):
    E, n = ctx.era, ctx.n; out = {}
    for lab, qmask, pool, coh, cname in (("mail query vs comment pool", ctx.MAIL & (E == 3), ctx.COMMENT & ctx.PRE, ctx.MAIL & (E == 3), "named_FalseTrue"),
                                         ("comment query vs mail pool", ctx.COMMENT & (E == 3), ctx.MAIL & ctx.PRE, ctx.COMMENT & (E == 3), "named_TrueFalse")):
        qs = np.flatnonzero(qmask & (n >= 20) & ctx.avail); qs = np.random.default_rng(seed_of(lab)).choice(qs, min(nq, len(qs)), replace=False); acc = {}
        for q in qs:
            per, up = ctx.score_one(int(q), cname, pool, coh, views, modes); own = torch.from_numpy(up == ctx.ident[q]).to(DEV)
            for m in modes:
                for c, f in combiners.items():
                    s = f(per[m]).clone(); s[own] = -1e9; t2 = torch.topk(s, 2).values; acc.setdefault((m, c), []).append((float(t2[0]), float(t2[0] - t2[1])))
        for (m, c), v in acc.items():
            a = np.array(v); out.setdefault(m, {}).setdefault(c, {})[lab] = {"n": len(a), "best_q50_90_95_99_max": [round(float(x), 3) for x in np.quantile(a[:, 0], [.5, .9, .95, .99, 1])],
                                                                             "gap_q50_90_95_99": [round(float(x), 3) for x in np.quantile(a[:, 1], [.5, .9, .95, .99])], "best": [round(float(x), 3) for x in a[:, 0]]}
    return out


# ---------------------------------------------------------------- B1 disguise (advx)
def advx_records(meta):
    recs = []
    for i, (a, e, nw) in enumerate(meta): who, kind, _ = a.split("|"); recs.append((who.split(":")[0], who, kind, i))
    return recs
PRIMARY = ["ebg:obfuscation", "ebg:imitation", "rj:obfuscation", "rj:imitation"]; SECOND = PRIMARY + ["rj:control", "rj:special_english"]; BT = ["rj:backtranslation_de", "rj:backtranslation_ja", "rj:backtranslation_de_ja"]


def disguise_eval(recs, vd, combiners, test_authors=None):
    """vd[k] = (X (N x d) tensor, kind 'cos'|'plda', model, n (N,)).  For every combiner: key -> (ranks, line-up size).  Scores are z-normalised per query row
    across the line-up before combination (as 223)."""
    out = {c: {} for c in combiners}
    def cents(k, rows_by_author):
        X, kind, model, n = vd[k]; C = []; nc = []
        for rows in rows_by_author:
            w = n[rows][:, None]; m = (X[rows] * w).sum(0) / w.sum(); C.append(m); nc.append(float(n[rows].sum()))
        C = torch.stack(C); nc = torch.tensor(nc, device=C.device)
        if kind == "cos": C = torch.nn.functional.normalize(C, dim=1)
        return C, nc
    def score(k, qrows, C, nc):
        X, kind, model, n = vd[k]; Q = X[qrows]
        if kind == "cos": return torch.nn.functional.normalize(Q, dim=1) @ C.T
        psi, s, e = model; return B.plda_scores(Q, n[qrows], C, nc, psi, s, e)
    def zrow(S): return (S - S.mean(1, keepdim=True)) / (S.std(1, keepdim=True) + 1e-9)
    for corpus in ("ebg", "rj"):
        authors = sorted({w for c, w, k, i in recs if c == corpus}); reg = {a: [i for c, w, k, i in recs if w == a and k == "reg"] for a in authors}; reg = {a: r for a, r in reg.items() if r}
        kinds = sorted({k for c, w, k, i in recs if c == corpus and k != "reg"})
        for kind in kinds:
            G = sorted({w for c, w, k, i in recs if c == corpus and k == kind and w in reg}) if corpus == "rj" else sorted(reg); pos = {a: j for j, a in enumerate(G)}
            qq = [(i, pos[w]) for c, w, k, i in recs if c == corpus and k == kind and w in pos and (test_authors is None or w in test_authors)]
            if not qq: continue
            per = {}
            for k in vd: C, nc = cents(k, [reg[a] for a in G]); per[k] = zrow(score(k, [i for i, _ in qq], C, nc))
            t = torch.tensor([j for _, j in qq], device=per[next(iter(vd))].device)
            for cn, f in combiners.items():
                s = f(per); own = s[torch.arange(len(qq)), t]; out[cn][f"{corpus}:{kind}"] = ([int(x) for x in ((s > own[:, None]).sum(1) + 1).tolist()], len(G))
        G = sorted(reg); qq = [(i, a) for a in G if (test_authors is None or a in test_authors) and len(reg[a]) >= 3 for i in reg[a][:4]]; rk = {c: [] for c in combiners}
        base = {k: cents(k, [reg[a] for a in G]) for k in vd}
        for i, a in qq:
            per = {}
            for k in vd:
                C, nc = base[k]; C = C.clone(); nc = nc.clone(); c1, n1 = cents(k, [[r for r in reg[a] if r != i]]); C[G.index(a)] = c1[0]; nc[G.index(a)] = n1[0]; per[k] = zrow(score(k, [i], C, nc))
            for cn, f in combiners.items(): s = f(per)[0]; rk[cn].append(int((s > s[G.index(a)]).sum()) + 1)
        for cn in combiners: out[cn][f"{corpus}:ordinary"] = (rk[cn], len(G))
    return out


def disguise_summary(d):
    def cnt(keys): return int(sum(sum(1 for r in d[k][0] if r == 1) for k in keys if k in d)), int(sum(len(d[k][0]) for k in keys if k in d))
    def mrr(keys): rr = [1 / r for k in keys if k in d for r in d[k][0]]; return round(float(np.mean(rr)), 4) if rr else None
    p, pn = cnt(PRIMARY); s, sn = cnt(SECOND); b, bn = cnt(BT)
    return {"primary_top1": p, "primary_n": pn, "primary_mrr": mrr(PRIMARY), "all177_top1": s, "all177_n": sn, "all177_mrr": mrr(SECOND), "backtrans_top1": b, "backtrans_n": bn,
            "ordinary_top1": {k: round(float(np.mean(np.array(d[k][0]) == 1)), 3) for k in ("ebg:ordinary", "rj:ordinary") if k in d},
            "per_kind_top1": {k: [int(sum(1 for r in v[0] if r == 1)), len(v[0]), v[1]] for k, v in d.items()}}


def advx_raw_views():
    """229 space: raw 1,536-dim S / L slot vectors z-scored with the ordinary passages (cosine)"""
    meta = json.load(open(VIEWS / "advx" / "slots.json")); recs = advx_records(meta); reg = [i for c, w, k, i in recs if k == "reg"]; vd = {}; n = torch.from_numpy(np.load(VIEWS / "advx" / "n_chunks.npy").astype(np.float32)).to(DEV)
    for k in "SL":
        X = torch.from_numpy(np.load(VIEWS / "advx" / f"{k}_slot.npy").astype(np.float32)).to(DEV); mu = X[reg].mean(0); sd = X[reg].std(0) + 1e-6; vd[k] = ((X - mu) / sd, "cos", None, n)
    return recs, vd


def advx_backend_views(ctx):
    bp = torch.load(PU / "base_proj.pt", weights_only=False); recs = advx_records(bp["advx_meta"]); n = torch.from_numpy(np.asarray(bp["advx_n"], np.float32)).to(DEV)
    return recs, {k: (bp["advx_Y"][k].float().to(DEV), "plda", ctx.views[k]["model"], n) for k in "SL"}


# ---------------------------------------------------------------- modes
def extract():
    Z0 = torch.load(VIEWS / "backend_minch5.pt", weights_only=False); D = B.Data(5); D.normalise()
    assert list(D.author) == list(Z0["author"]), "profile order differs from the production backend"
    out = {"P": {}, "stats": {}, "models": {}, "check": {}}
    for k in "SL":
        P, psi, s, e, nid, nsl = B.lda_plda(D, k, dim=min(300, D.X[k].shape[1] - 4), pca=min(500, D.X[k].shape[1])); Y = B.project(D, k, P)
        dY = float((Y.cpu() - Z0["Y"][k].float()).abs().max()); dpsi = float((psi.cpu() - Z0["models"][k][0]).abs().max()); out["check"][k] = {"max_abs_dY": dY, "max_abs_dpsi": dpsi, "Y_abs_mean": float(Y.abs().mean())}
        print(k, "rebuilt projection: max |Y - production Y|", round(dY, 4), "| max |psi diff|", round(dpsi, 5), flush=True)
        out["P"][k] = P.cpu(); out["models"][k] = [t.cpu() for t in (psi, s, e)]; out["stats"][k] = {g: (mu.cpu(), sd.cpu()) for g, (mu, sd) in D.stats[k].items()}; del Y; torch.cuda.empty_cache()
    meta = json.load(open(VIEWS / "advx" / "slots.json")); n = np.load(VIEWS / "advx" / "n_chunks.npy"); reg = np.array(["|reg|" in a for a, e, w in meta])
    out["advx_meta"] = meta; out["advx_n"] = n; out["advx_Y"] = {}
    for k in "SL":
        X = torch.from_numpy(np.load(VIEWS / "advx" / f"{k}_slot.npy").astype(np.float32)).to(DEV); mu = X[reg].mean(0); sd = X[reg].std(0) + 1e-5
        out["advx_Y"][k] = (((X - mu) / sd) @ out["P"][k].to(DEV)).cpu()
    torch.save(out, PU / "base_proj.pt"); json.dump(out["check"], open(RES / "extract_check.json", "w"), indent=1); print("saved", PU / "base_proj.pt", flush=True)


def baseline():
    t0 = time.time(); ctx = Ctx(); R = {}
    # B1, raw space (reproduces 229 nap0) and backend space
    recs, vd = advx_raw_views(); combs = {"S": lin({"S": 1}), "L": lin({"L": 1}), "S+0.3L": lambda p: p["S"] + 0.3 * p["L"]}
    R["B1_raw"] = {c: disguise_summary(d) for c, d in disguise_eval(recs, vd, combs).items()}; print("B1 raw", json.dumps({c: (v["primary_top1"], v["all177_top1"], v["ordinary_top1"]) for c, v in R["B1_raw"].items()}), flush=True)
    recs, vd = advx_backend_views(ctx); combs = {"wL0.3": lin(V0), "S": lin({"S": 1}), "L": lin({"L": 1})}
    R["B1_backend"] = {c: disguise_summary(d) for c, d in disguise_eval(recs, vd, combs).items()}; print("B1 backend", json.dumps({c: (v["primary_top1"], v["all177_top1"], v["ordinary_top1"]) for c, v in R["B1_backend"].items()}), flush=True)
    # B2 named check, every normalisation
    combs = {"wL0.3": lin(V0), "S": lin({"S": 1}), "L": lin({"L": 1})}; nc = named_check(ctx, ["S", "L"], combs, ALL_MODES)
    R["B2"] = {m: {c: named_summary(v) for c, v in d.items()} for m, d in nc.items()}; json.dump(nc["as200"]["wL0.3"], open(RES / "named_tests_V0.json", "w"), indent=1)
    for m in ALL_MODES: print("B2", m, json.dumps(R["B2"][m]["wL0.3"]), flush=True)
    # B3 venue tests on dev (choosing K) and test split
    for sp in (1, 2):
        vb = venue_bench(ctx, ["S", "L"], {"wL0.3": lin(V0)}, ALL_MODES, split=sp); R[f"B3_split{sp}"] = {m: {c: bench_summary(v) for c, v in d.items()} for m, d in vb.items()}
        for m in ALL_MODES: print(f"B3 split{sp}", m, json.dumps(R[f"B3_split{sp}"][m]["wL0.3"]["POOLED CROSS"]), {k: v["top1"] for k, v in R[f"B3_split{sp}"][m]["wL0.3"].items()}, flush=True)
    # B4 null
    R["B4_null"] = null_cal(ctx, ["S", "L"], {"wL0.3": lin(V0)}, ALL_MODES)
    for m in ALL_MODES: print("B4", m, {lab: v["best_q50_90_95_99_max"] for lab, v in R["B4_null"][m]["wL0.3"].items()}, flush=True)
    json.dump(R, open(RES / "baseline.json", "w"), indent=1); print(f"baseline done in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    {"extract": extract, "baseline": baseline}[sys.argv[1]]()
