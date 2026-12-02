"""Prose-verifier upgrade, part 3: LUAR as a verifier view (alone and fused with S+L), its LDA projection, and learned score fusion.  (27 Nov 2026)
Reads the LUAR embeddings of 266 ($PU_DIR/luar/{model}_{variant}.full.npy + done mask) and scores them with the 265 harness (same pools, cohorts, AS-norm).
  view U     LUAR embedding, mean-centred per venue group as 142 normalises S/L (named forum/comment text with the BitcoinTalk mean, named mail with the
             lists mean), cosine, AS-norm (same cohorts as S/L: everything is restricted to rows embedded in every view of the run)
  view UL    U after an LDA trained on train-split identities seen in >= 2 slots (era / venue variation = nuisance), whitened (W = I), cosine
  fusion     fixed: (1.7 S + 0.3 L + w U) / (2 + w), w in 0.5 / 1 / 2;  learned: logistic regression on DEV-split identities (true target vs the 30 hardest
             and 30 random strangers of each query, 142 fit_fusion style), all venue tests or cross-venue tests only; never named people, never Satoshi
usage (box; PYTHONPATH=<usb libs> VIEWS_DIR=... PU_DIR=...):
  python 267_luar_eval.py b1 MODEL VARIANTS            disguise benchmark for LUAR variants, alone and fused with the backend S/L
  python 267_luar_eval.py core MODEL VARIANTS          B2 named check + B4 null (+ Satoshi control) for each variant, alone and fused
  python 267_luar_eval.py b3 MODEL VARIANTS            venue benchmarks dev + test split, alone and fused
  python 267_luar_eval.py lda MODEL VARIANT [DIM]      LDA projection on train identities (needs WHICH=all embeddings), then B1-B4
  python 267_luar_eval.py fuse MODEL VARIANT [U|UL]    learned fusion on dev split, evaluated on B1-B4 (test split)  (HARD=mean: negatives by all views)
  python 267_luar_eval.py topicfree MODEL VARIANT       B2 with named profiles rebuilt under the pools' Bitcoin-topic filter (no topic the pool lacks)"""
import importlib.util, json, os, sys, time
from pathlib import Path
import numpy as np, torch
HERE = Path(__file__).resolve().parent
_sp = importlib.util.spec_from_file_location("h265", HERE / "265_prose_bench.py"); H = importlib.util.module_from_spec(_sp); sys.modules["h265"] = H; _sp.loader.exec_module(H)
DEV = H.DEV; PU = H.PU; RES = H.RES; OUTD = PU / "luar"; ALL_VARIANTS = ["raw", "canon", "canon_ne", "canon_cw"]


def load(model, variant):
    arr = np.load(OUTD / f"{model}_{variant}.full.npy", mmap_mode="r"); done = np.load(OUTD / f"{model}_done.npy")[ALL_VARIANTS.index(variant)]; N = json.load(open(OUTD / "keys.json"))["backend_rows"]
    X = np.asarray(arr[:N], np.float32); A = np.asarray(arr[N:], np.float32); nz = np.abs(X).sum(1) > 0; nza = np.abs(A).sum(1) > 0     # a row counts as done only if it was saved (embedding may still be running)
    return X, done[:N] & nz, A, done[N:] & nza


def groups(ctx):
    g = ctx.venue.astype(object).copy(); g[ctx.venue == "hn2"] = "hn"
    for i in ctx.named:
        a = ctx.author[i]; gg = a.split("|")[-1]; g[i] = "btalk" if gg in ("forum", "comment") else "lists"          # 142: named forum/comment -> BitcoinTalk statistics, named mail -> lists
        if a.startswith("cand:un7_sd_"): g[i] = "slashdot"
        if a.startswith("cand:un7_rd_"): g[i] = "reddit"
    return g


def centre(ctx, X, avail, how=None):
    """subtract the mean of the available non-named rows of each venue group (named rows take their reference group's mean)"""
    how = how or os.environ.get("CENTRE", "group"); X = X.copy(); g = groups(ctx); real = avail & (ctx.venue != "named")
    if how == "named_pool":                                                                  # named rows centred like the pool family they are compared with (comment sites / mail)
        X[ctx.venue != "named"] = centre(ctx, X, avail, "group")[ctx.venue != "named"]; nm = ctx.venue == "named"; gen = np.array([a.split("|")[-1] for a in ctx.author], dtype=object)
        mailish = nm & np.isin(gen, ["email", "essay", "x"]); X[mailish] -= X[real & ctx.MAIL].mean(0); X[nm & ~mailish] -= X[real & ctx.COMMENT].mean(0); return X
    if how == "global": return X - X[real].mean(0)
    if how == "named_global": g = g.copy(); g[ctx.venue == "named"] = "__named__"                 # diagnostic: named rows take the global mean (no forum / lists population mean)
    for gg in np.unique(g):
        src = real & (g == gg); dst = g == gg
        if src.sum() >= 50: X[dst] -= X[src].mean(0)
        else: X[dst] -= X[real].mean(0)
    return X


def advx_U(model, variant):
    _, _, A, d = load(model, variant); recs = H.advx_records(json.load(open(H.VIEWS / "advx" / "slots.json"))); reg = [i for c, w, k, i in recs if k == "reg"]
    assert d.all(), "advx not embedded"; A = A - A[reg].mean(0); return recs, torch.from_numpy(A).to(DEV)


def combos(wus=(0.5, 1.0, 2.0), u="U"):
    c = {"V0": H.lin(H.V0), u: H.lin({u: 1})}
    for w in wus: c[f"V0+{w}{u}"] = H.lin({"S": 1.7, "L": 0.3, u: w})
    return c


def b1(model, variants):
    ctx = H.Ctx(); recs, vd = H.advx_backend_views(ctx); out = {}
    for v in variants:
        recs2, U = advx_U(model, v); n = vd["S"][3]; vd2 = dict(vd, U=(U, "cos", None, n)); d = H.disguise_eval(recs, vd2, combos()); out[v] = {c: H.disguise_summary(x) for c, x in d.items()}
        print(model, v, json.dumps({c: (s["primary_top1"], s["all177_top1"], s["backtrans_top1"], s["ordinary_top1"]) for c, s in out[v].items()}), flush=True)
    json.dump(out, open(RES / f"b1_luar_{model}.json", "w"), indent=1)


def setup(model, variants, how="group"):
    ctx = H.Ctx(); avail = np.ones(len(ctx.venue), bool); Us = {}
    for v in variants: X, d, _, _ = load(model, v); avail &= d; Us[v] = X
    ctx.set_avail(avail); print(f"rows available in all views: {int(avail.sum())} of {len(avail)}", flush=True)
    for v in variants: Us[v] = centre(ctx, Us[v], avail, how)
    return ctx, Us


def core(model, variants, how="group"):
    ctx, Us = setup(model, variants, how); out = {}
    for v in variants:
        ctx.add_view("U", Us[v]); nc = H.named_check(ctx, ["S", "L", "U"], combos()); nl = H.null_cal(ctx, ["S", "L", "U"], combos())
        out[v] = {"B2": {c: H.named_summary(x) for c, x in nc["as200"].items()}, "B4": {c: {lab: {k: y for k, y in z.items() if k != "best"} for lab, z in x.items()} for c, x in nl["as200"].items()}}
        json.dump(nc["as200"], open(RES / f"named_tests_{model}_{v}.json", "w"))
        for c, s in out[v]["B2"].items(): print(model, v, c, "B2", json.dumps(s["diff_genre"]), "| same-genre top1", s["same_genre"]["top1"], "| control", [(x["rank"], x["score"], x["best_other"]) for x in s["satoshi_control"]], "| null q99", [z["best_q50_90_95_99_max"][3] for z in out[v]["B4"][c].values()], flush=True)
    json.dump(out, open(RES / f"core_luar_{model}_{how}.json", "w"), indent=1)


def b3(model, variants, how="group"):
    ctx, Us = setup(model, variants, how); out = {}
    for v in variants:
        ctx.add_view("U", Us[v]); out[v] = {}
        for sp in (1, 2):
            r = H.venue_bench(ctx, ["S", "L", "U"], combos(), ("as200",), split=sp); out[v][f"split{sp}"] = {c: H.bench_summary(x) for c, x in r["as200"].items()}
            for c, s in out[v][f"split{sp}"].items(): print(model, v, f"split{sp}", c, json.dumps(s["POOLED CROSS"]), {k: x["top1"] for k, x in s.items() if k != "POOLED CROSS"}, flush=True)
    json.dump(out, open(RES / f"b3_luar_{model}_{how}.json", "w"), indent=1)


def lda_fit(ctx, X, dim=200, shrink=0.05):
    """LDA on train-split identities with >= 2 available slots; returns projection (d x dim) applied after per-group z-normalisation"""
    tr = (ctx.split == 0) & ctx.avail & (ctx.venue != "named"); ids = ctx.ident[tr]; u, inv, cnt = np.unique(ids, return_inverse=True, return_counts=True); multi = cnt[inv] >= 2
    Xt = torch.from_numpy(X[tr][multi]).to(DEV).double(); it = torch.from_numpy(inv[multi]).to(DEV); C = int(it.max()) + 1
    M = torch.zeros(C, X.shape[1], device=DEV, dtype=torch.float64).index_add_(0, it, Xt) / torch.bincount(it, minlength=C).double().clamp(min=1)[:, None]
    R = Xt - M[it]; Wm = R.T @ R / max(len(Xt) - len(torch.unique(it)), 1); Xa = torch.from_numpy(X[tr]).to(DEV).double(); Bt = torch.cov(Xa.T)
    Wm = Wm + shrink * torch.trace(Wm) / len(Wm) * torch.eye(len(Wm), device=DEV, dtype=torch.float64); Bm = Bt - Wm
    L = torch.linalg.cholesky(Wm); Li = torch.linalg.inv(L); ev, V = torch.linalg.eigh(Li @ Bm @ Li.T); o = torch.argsort(ev, descending=True)[:dim]
    P = (Li.T @ V[:, o]).float(); print(f"LDA on {len(torch.unique(it))} identities / {len(Xt)} slots | top eigenvalues {[round(float(x), 2) for x in ev[o][:5]]} | dim {dim}", flush=True)
    return P


def lda(model, variant, dim=200):
    ctx, Us = setup(model, [variant]); X = Us[variant]; g = groups(ctx); real = ctx.avail & (ctx.venue != "named")
    for gg in np.unique(g):
        src = real & (g == gg); X[g == gg] /= (X[src].std(0) + 1e-4) if src.sum() >= 50 else (X[real].std(0) + 1e-4)
    P = lda_fit(ctx, X, dim); Y = (torch.from_numpy(X).to(DEV) @ P).cpu().numpy(); torch.save({"P": P.cpu(), "dim": dim}, PU / f"lda_{model}_{variant}_{dim}.pt")
    ctx.add_view("UL", Y); out = {}
    nc = H.named_check(ctx, ["S", "L", "UL"], combos(u="UL")); out["B2"] = {c: H.named_summary(x) for c, x in nc["as200"].items()}
    nl = H.null_cal(ctx, ["S", "L", "UL"], combos(u="UL")); out["B4"] = {c: {lab: {k: y for k, y in z.items() if k != "best"} for lab, z in x.items()} for c, x in nl["as200"].items()}
    for sp in (1, 2): r = H.venue_bench(ctx, ["S", "L", "UL"], combos(u="UL"), ("as200",), split=sp); out[f"B3_split{sp}"] = {c: H.bench_summary(x) for c, x in r["as200"].items()}
    # B1: advx through the same centring / scaling cannot reuse venue statistics; use the advx ordinary mean/std, then P
    recs, vd = H.advx_backend_views(ctx); _, _, A, _ = load(model, variant); reg = [i for c, w, k, i in recs if k == "reg"]; A = (A - A[reg].mean(0)) / (A[reg].std(0) + 1e-4)
    vd["UL"] = (torch.from_numpy(A).to(DEV) @ P.to(DEV), "cos", None, vd["S"][3]); out["B1"] = {c: H.disguise_summary(x) for c, x in H.disguise_eval(recs, vd, combos(u="UL")).items()}
    for c in out["B2"]: print("LDA", model, variant, c, "B2", json.dumps(out["B2"][c]["diff_genre"]), "control", [(x["rank"], x["score"]) for x in out["B2"][c]["satoshi_control"]], "| B1 primary", out["B1"][c]["primary_top1"], "| B3 test cross", out["B3_split2"][c]["POOLED CROSS"], flush=True)
    json.dump(out, open(RES / f"lda_luar_{model}_{variant}_{dim}.json", "w"), indent=1)


def fit_lr(X, y, l2=1e-3):
    """logistic regression (LBFGS), balanced classes; returns weights and bias"""
    X = X.to(DEV); y = y.to(DEV); w = torch.zeros(X.shape[1], device=DEV, requires_grad=True); b = torch.zeros(1, device=DEV, requires_grad=True); pw = (y == 0).sum() / (y == 1).sum()
    opt = torch.optim.LBFGS([w, b], max_iter=300)
    def closure():
        opt.zero_grad(); l = torch.nn.functional.binary_cross_entropy_with_logits(X @ w + b, y, pos_weight=pw) + l2 * (w * w).sum(); l.backward(); return l
    opt.step(closure); return w.detach(), b.detach()


def fuse(model, variant, uview="U", dim=200):
    ctx, Us = setup(model, [variant]); X = Us[variant]
    if uview == "UL":
        g = groups(ctx); real = ctx.avail & (ctx.venue != "named")
        for gg in np.unique(g):
            src = real & (g == gg); X[g == gg] /= (X[src].std(0) + 1e-4) if src.sum() >= 50 else (X[real].std(0) + 1e-4)
        P = torch.load(PU / f"lda_{model}_{variant}_{dim}.pt")["P"].to(DEV); X = (torch.from_numpy(X).to(DEV) @ P).cpu().numpy()
    ctx.add_view(uview, X); views = ["S", "L", uview]; feats = {"all": [], "cross": []}; r2 = np.random.default_rng(11)
    def collect(name, allper, tgt):
        per = allper["as200"]; M = torch.stack([per[k] for k in views], -1); nq = M.shape[0]; ar = torch.arange(nq, device=DEV); own = M[ar, tgt]
        base = ((per["S"] + per["L"] + per[uview]) / 3 if os.environ.get("HARD") == "mean" else (1.7 * per["S"] + 0.3 * per["L"])).clone(); base[ar, tgt] = -1e9; hard = torch.topk(base, 30, dim=1).indices; rnd = torch.from_numpy(r2.integers(0, M.shape[1], (nq, 30))).to(DEV)     # HARD=mean: hard strangers by all views (V0-selected negatives bias the fit against S/L)
        neg = torch.cat([M[ar[:, None], hard].reshape(-1, len(views)), M[ar[:, None], rnd].reshape(-1, len(views))]); xs = torch.cat([own, neg]); ys = torch.cat([torch.ones(nq), torch.zeros(len(neg))])
        feats["all"].append((xs.cpu(), ys))
        if name.startswith("CROSS"): feats["cross"].append((xs.cpu(), ys))
    H.venue_bench(ctx, views, {"V0": H.lin(H.V0)}, ("as200",), split=1, collect=collect); out = {"weights": {}}; cmb = dict(combos(u=uview))       # fixed-weight fusions re-scored on all rows too
    for lab, ff in feats.items():
        Xf = torch.cat([a for a, _ in ff]); yf = torch.cat([b for _, b in ff]); w, b = fit_lr(Xf, yf); out["weights"][lab] = {"w": dict(zip(views, [round(float(x), 4) for x in w])), "b": float(b), "pairs": int(len(yf)), "true": int(yf.sum())}
        wd = {k: float(x) for k, x in zip(views, w)}; cmb[f"LR_{lab}"] = (lambda wd: (lambda per: sum(wd[k] * per[k] for k in wd)))(wd)
        wd2 = {k: max(float(x), 0.0) for k, x in zip(views, w[:2])}; wd2 = {k: x / max(sum(wd2.values()), 1e-9) * 2 for k, x in wd2.items()}; cmb[f"LR_{lab}_SLonly"] = (lambda wd: (lambda per: sum(wd[k] * per[k] for k in wd)))(wd2)
        print("fusion", lab, out["weights"][lab], flush=True)
    recs, vd = H.advx_backend_views(ctx); _, _, A, _ = load(model, variant); reg = [i for c, w, k, i in recs if k == "reg"]; A = A - A[reg].mean(0)
    if uview == "U": vd["U"] = (torch.from_numpy(A).to(DEV), "cos", None, vd["S"][3]); out["B1"] = {c: H.disguise_summary(x) for c, x in H.disguise_eval(recs, vd, cmb).items()}
    nc = H.named_check(ctx, views, cmb); out["B2"] = {c: H.named_summary(x) for c, x in nc["as200"].items()}
    nl = H.null_cal(ctx, views, cmb); out["B4"] = {c: {lab: {k: y for k, y in z.items() if k != "best"} for lab, z in x.items()} for c, x in nl["as200"].items()}
    r = H.venue_bench(ctx, views, cmb, ("as200",), split=2); out["B3_split2"] = {c: H.bench_summary(x) for c, x in r["as200"].items()}
    for c in cmb: print("FUSE", c, "B1 primary", out.get("B1", {}).get(c, {}).get("primary_top1"), "B2", json.dumps(out["B2"][c]["diff_genre"]), "control", [(x["rank"], x["score"]) for x in out["B2"][c]["satoshi_control"]], "| B3 cross", out["B3_split2"][c]["POOLED CROSS"], "| null q99", [z["best_q50_90_95_99_max"][3] for z in out["B4"][c].values()], flush=True)
    json.dump(out, open(RES / f"fuse_{model}_{variant}_{uview}{os.environ.get('HARD', '')}.json", "w"), indent=1)


def topicfree(model, variant, nap_k=10):
    """B2 with the named profiles rebuilt under the POOLS' ingest filter (140 SKIP: documents mentioning bitcoin / satoshi / nakamoto / block chain dropped),
    so that a named target no longer shares a topic the pool cannot have.  S/L: new named slots embedded by the unchanged 141 (VIEWS_DIR=$PU_DIR/views_ns),
    normalised as 142 normalises named slots and projected with the production LDA/PLDA (265 base_proj).  U: same windows sampler / transforms as 266,
    real-disguise NAP of 268 (k 10), centred with the rule in env CENTRE.  Satoshi's own slots vanish (all his text mentions Bitcoin) - no control here."""
    import glob, re, subprocess, pyarrow as pa, pyarrow.parquet as pq
    SKIP = re.compile(r"(?i)bitcoin|satoshi|nakamoto|block ?chain"); st = Path("/mnt/usb/satoshis_data/claude_ml/store"); od = st / "named_skip"; vs = PU / "views_ns"
    if not (vs / "named_skip" / "slots.json").exists():
        rows = {k: [] for k in ("author", "era", "n_words", "n_docs", "ym_min", "ym_max", "docs")}
        for f in sorted(glob.glob(str(st / "named" / "*.parquet"))):
            t = pq.read_table(f).to_pylist()
            for r in t:
                d = [x for x in r["docs"] if not SKIP.search(x)]; nw = sum(len(x.split()) for x in d)
                if nw < 2000: continue
                rows["author"].append(r["author"]); rows["era"].append(r["era"]); rows["n_words"].append(nw); rows["n_docs"].append(len(d)); rows["ym_min"].append(r["ym_min"]); rows["ym_max"].append(r["ym_max"]); rows["docs"].append(d)
        od.mkdir(exist_ok=True); pq.write_table(pa.table(rows), od / "part-00.parquet"); vs.mkdir(exist_ok=True)
        for f in ("stats.npz", "vocab500.json"):
            if not (vs / f).exists(): os.symlink(H.VIEWS / f, vs / f)
        r = subprocess.run([sys.executable, str(HERE / "141_views.py"), "embed", "named_skip"], env=dict(os.environ, VIEWS_DIR=str(vs), NWORK="4")); assert r.returncode == 0
        print("named_skip slots:", len(rows["author"]), flush=True)
    meta = json.load(open(vs / "named_skip" / "slots.json")); nch = np.load(vs / "named_skip" / "n_chunks.npy").astype(np.float32); bp = torch.load(PU / "base_proj.pt", weights_only=False)
    ctx = H.Ctx(); pos = {(ctx.author[i], int(ctx.era[i])): i for i in ctx.named}; keep = [(j, pos[(a, int(e))]) for j, (a, e, _) in enumerate(meta) if (a, int(e)) in pos and nch[j] >= 2]
    def grp(a):
        if a.startswith("cand:un7_sd_"): return "slashdot"
        if a.startswith("cand:un7_rd_"): return "reddit"
        return "btalk" if a.split("|")[-1] in ("forum", "comment") else "lists"
    for k in "SL":
        X = np.load(vs / "named_skip" / f"{k}_slot.npy").astype(np.float32); P = bp["P"][k].to(DEV)
        for j, i in keep:
            mu, sd = bp["stats"][k][grp(meta[j][0])]; z = (torch.from_numpy(X[j]).to(DEV) - mu.to(DEV)) / sd.to(DEV); ctx.views[k]["Y"][i] = z @ P; ctx.views[k]["nv"][i] = float(nch[j])
    for j, i in keep: ctx.n[i] = nch[j]
    ctx.named = np.array(sorted(i for _, i in keep)); print(f"named rows kept with topic-free text: {len(ctx.named)} (of 144)", flush=True)
    # LUAR for the topic-free named slots
    L6 = sys.modules.get("l266");
    if L6 is None:
        sp = importlib.util.spec_from_file_location("l266", HERE / "266_luar_embed.py"); L6 = importlib.util.module_from_spec(sp); sys.modules["l266"] = L6; sp.loader.exec_module(L6)
    t = {r["author"] + "|" + str(r["era"]): r["docs"] for r in pq.read_table(od / "part-00.parquet").to_pylist()}; m = L6.load_model(model, DEV); segs = [L6.windows(t[f"{meta[j][0]}|{int(meta[j][1])}"], f"named|{meta[j][0]}|{int(meta[j][1])}") for j, _ in keep]
    with torch.inference_mode():
        E_ = []
        for s0 in range(0, len(segs), 16):
            ids = torch.from_numpy(L6.encode(model, segs[s0:s0 + 16], [variant])[variant].astype(np.int64)).to(DEV); msk = (ids != L6.PAD).long()
            with torch.autocast("cuda", dtype=torch.float16, enabled=(DEV == "cuda")): E_.append(m(ids, msk).float().cpu().numpy())
    E_ = np.concatenate(E_); del m; torch.cuda.empty_cache()
    X, d, _, _ = load(model, variant)
    for (j, i), e in zip(keep, E_): X[i] = e
    z = np.load(PU / f"realnap_{model}_{variant}_k{nap_k}.npz"); out = {}
    for rule in ("group", "named_pool"):
        for tr in ("plain", "nap"):
            Xt = X.astype(np.float64); Xt = Xt - ((Xt - z["mu"]) @ z["U"]) @ z["U"].T if tr == "nap" else Xt
            ctx.set_avail(d); ctx.add_view("U", centre(ctx, Xt.astype(np.float32), d, rule)); nc = H.named_check(ctx, ["S", "L", "U"], combos())
            out[f"{rule}_{tr}"] = {c: H.named_summary(x) for c, x in nc["as200"].items()}
            for c, v in out[f"{rule}_{tr}"].items(): print("TOPICFREE", rule, tr, c, json.dumps(v["diff_genre"]), "| same genre", (v["same_genre"] or {}).get("top1"), flush=True)
    json.dump(out, open(RES / f"topicfree_named_{model}_{variant}.json", "w"), indent=1)


if __name__ == "__main__":
    md = sys.argv[1]
    if md == "b1": b1(sys.argv[2], sys.argv[3].split(","))
    elif md == "core": core(sys.argv[2], sys.argv[3].split(","), os.environ.get("CENTRE", "group"))
    elif md == "b3": b3(sys.argv[2], sys.argv[3].split(","), os.environ.get("CENTRE", "group"))
    elif md == "lda": lda(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 200)
    elif md == "topicfree": topicfree(sys.argv[2], sys.argv[3])
    elif md == "fuse": fuse(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "U")
