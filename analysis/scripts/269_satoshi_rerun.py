"""Prose-verifier upgrade, part 5: Satoshi's queries with the validated variant only, with likelihood ratios and null percentiles.  (27 Nov 2026)
The variant is given as a JSON spec (chosen by the pre-registered adoption rule in research_notes/Identification upgrade/prose.md):
   {"tag": "...", "backend": "backend_minch5.pt", "weights": {"S": 1.7, "L": 0.3, "U": 1.0},
    "u": {"model": "LUAR-CRUD", "variant": "canon_ne", "transform": null | "realnap" | "lnap" | "lhead", "k": 10}}       ("u": null = S/L only)
Queries (as 143): Satoshi's own e-mail corpus (SATOSHI|email), own forum corpus (SATOSHI|forum), his cryptography-list member profile (crypto 'satoshi-list').
Pools (before Nov 2008, as 143): comment sites (Slashdot / Reddit / HN), Usenet + mailing lists, cryptography + cypherpunks lists.  Cohorts as 143.
For every query x pool:
  top 10 (handles exactly as stored), score, rank, gap to the next;
  empirical null: unrelated era-3 profiles of the query's genre family (own identity removed) scored against the same pool and cohort; the null percentile of a
     score s is the share of null queries whose BEST stranger reaches s (so it already accounts for taking the maximum over the pool);
  likelihood ratio as 156: f1 = density of true same-person scores under the closest matching condition (cross-venue: forum member -> own comment-site
     profile; in-family mail: 2009-12 mail -> own earlier mail; list member 2005-12 -> own earlier list profile), f0 = density of his scores over the pool
     (binned, smoothed, exponential tail above the 95th percentile); posterior for prior 0.5 that he is in the pool at all.
usage (box): python 269_satoshi_rerun.py SPEC.json      -> analysis/results/prose_upgrade/satoshi_rerun_<tag>.json"""
import importlib.util, json, os, sys, time
from pathlib import Path
import numpy as np, torch
HERE = Path(__file__).resolve().parent


def mod(name, file):
    sp = importlib.util.spec_from_file_location(name, HERE / file); m = importlib.util.module_from_spec(sp); sys.modules[name] = m; sp.loader.exec_module(m); return m
E7 = mod("e267", "267_luar_eval.py"); H = E7.H; DEV = H.DEV


def kde(x, pts, bw):
    x = np.asarray(x, float)[:, None]; pts = np.asarray(pts, float)[None, :]; return np.exp(-0.5 * ((x - pts) / bw) ** 2).sum(1) / (pts.shape[1] * bw * np.sqrt(2 * np.pi))


def f0_fn(pool):
    """156: binned density smoothed with a 0.25-wide Gaussian; exponential tail above the 95th percentile"""
    u = np.quantile(pool, 0.95); exc = pool[pool > u] - u; lam = 1.0 / max(exc.mean(), 1e-3); w = 0.05; edges = np.arange(pool.min() - 2, pool.max() + 2 + w, w); h = np.histogram(pool, edges)[0] / (len(pool) * w)
    g = np.exp(-0.5 * (np.arange(-20, 21) * w / 0.25) ** 2); g /= g.sum(); hs = np.convolve(h, g, mode="same"); mid = (edges[:-1] + edges[1:]) / 2
    def f(s):
        s = np.asarray(s, float); out = np.interp(s, mid, hs, left=0, right=0); hi = s > u; out[hi] = 0.05 * lam * np.exp(-lam * (s[hi] - u)); return np.maximum(out, 1e-300)
    return f


def build(spec):
    ctx = H.Ctx(backend=spec.get("backend", "backend_minch5.pt")); u = spec.get("u")
    if u:
        X, d, _, _ = E7.load(u["model"], u["variant"]); tr = u.get("transform")
        if tr == "lnap": z = np.load(H.PU / f"lnap_{u['model']}_{u['variant']}.npz"); X = (X - ((X - z["mu"]) @ z["U"]) @ z["U"].T).astype(np.float32)
        elif tr == "realnap": z = np.load(H.PU / f"realnap_{u['model']}_{u['variant']}_k{u.get('k', 10)}.npz"); X = (X - ((X - z["mu"]) @ z["U"]) @ z["U"].T).astype(np.float32)   # NAP learned from real disguise (268 realnap_apply)
        elif tr == "lhead": z = np.load(H.PU / f"lhead_{u['model']}_{u['variant']}.npz"); X = ((X - z["mu"]) @ z["W"]).astype(np.float32)
        ctx.set_avail(d); ctx.add_view("U", E7.centre(ctx, X, d))
    w = spec["weights"]; return ctx, [k for k in w], H.lin(w)


def scores(ctx, views, f, q, name, pool, coh):
    per, up = ctx.score_one(int(q), name, pool, coh, views, ("as200",)); return f(per["as200"]), up


def main(specf):
    spec = json.load(open(specf)); tag = spec["tag"]; t0 = time.time(); ctx, views, f = build(spec); V, E, A, n, ident, split = ctx.venue, ctx.era, ctx.author, ctx.n, ctx.ident, ctx.split
    C, M, PRE = ctx.COMMENT, ctx.MAIL, ctx.PRE; CR = V == "crypto"; rng = np.random.default_rng(2026)
    Q = {"own e-mail corpus": [i for i in ctx.named if A[i] == "SATOSHI|email"], "own forum corpus": [i for i in ctx.named if A[i] == "SATOSHI|forum"], "list member": [i for i in np.flatnonzero(CR) if A[i] == "satoshi-list"]}
    COH = {"own e-mail corpus": M & (E == 3), "own forum corpus": C & (E == 3), "list member": CR}
    POOLS = {"comment sites pre-Nov-2008": C & PRE, "usenet + lists pre-Nov-2008": M & PRE, "cryptography + cypherpunks lists pre-Nov-2008": CR & PRE}
    # true-pair calibration sets (143 LRDUMP conditions; held-out identities only)
    BTm = V == "btalk"; R2 = np.isin(V, ["reddit2", "hn2"])
    CAL = {"cross": [("forum member -> own comment-site profile, any year", BTm & (n >= 5), C, BTm), ("forum member -> own 2011-14 comment profile", BTm & (n >= 5), R2, BTm)],
           "mail": [("mail 2009-12 -> own earlier mail profile", M & (E == 3) & (n >= 5), M & PRE, M & (E == 3))],
           "list": [("list member 2005-12 -> own earlier list profile", CR & (E >= 2) & (n >= 4), CR & PRE, CR)]}
    tp = {}
    for fam, conds in CAL.items():
        vals = []
        for lab, qm, pm, coh in conds:
            qm = qm & ctx.avail; pm = pm & ctx.avail; ids_pool = set(ident[pm].tolist()); qs = [i for i in np.flatnonzero(qm) if int(ident[i]) in ids_pool and split[i] >= 1 and A[i].lower() not in ("satoshi", "satoshi-list")]
            qs = list(rng.choice(qs, min(500, len(qs)), replace=False)) if qs else []
            for q in qs:
                s, up = scores(ctx, views, f, q, "cal_" + lab, pm, coh); own = torch.from_numpy(up == ident[q]).to(DEV); vals.append(float(s[own][0]))
            print(f"calibration {lab}: {len(qs)} true pairs", flush=True)
        tp[fam] = np.array(vals); print(f"  true-pair scores [{fam}] n={len(vals)} q10/q50/q90 {np.round(np.quantile(vals, [.1, .5, .9]), 2) if vals else None}", flush=True)
    H1 = {("own e-mail corpus", "usenet + lists pre-Nov-2008"): "mail", ("list member", "cryptography + cypherpunks lists pre-Nov-2008"): "list", ("own e-mail corpus", "cryptography + cypherpunks lists pre-Nov-2008"): "mail"}
    out = {"spec": spec, "true_pairs": {k: {"n": int(len(v)), "q10_q50_q90": [float(x) for x in np.quantile(v, [.1, .5, .9])] if len(v) else None} for k, v in tp.items()}, "results": {}}
    for qlab, qr in Q.items():
        if not qr: continue
        q = qr[0]; qfam_mail = qlab in ("own e-mail corpus", "list member")
        for plab, pm in POOLS.items():
            name = f"sat_{qlab}_{plab}"; s, up = scores(ctx, views, f, q, name, pm, COH[qlab]); sc = s.cpu().numpy().astype(np.float64); o = np.argsort(-sc)
            first = {}
            for i in np.flatnonzero(pm & ctx.avail): first.setdefault(int(ident[i]), i)
            # null: unrelated era-3 profiles of the query's genre family (list member: other list members 2005-12), same pool and cohort, own identity removed
            if qlab == "list member": nq = [i for i in np.flatnonzero(CR & (E >= 2) & (n >= 4) & ctx.avail) if A[i] != "satoshi-list"]
            else: nq = list(np.flatnonzero(((M if qfam_mail else C) & (E == 3) & (n >= 20) & ctx.avail)))
            nq = list(rng.choice(nq, min(600, len(nq)), replace=False)); best = []
            for i in nq:
                s2, up2 = scores(ctx, views, f, i, name, pm, COH[qlab]); s2 = s2.clone(); s2[torch.from_numpy(up2 == ident[i]).to(DEV)] = -1e9; best.append(float(s2.max()))
            best = np.array(best)
            fam = H1.get((qlab, plab), "cross"); t = tp[fam]; f0 = f0_fn(sc); bw = max(0.5, 1.06 * t.std() * len(t) ** -0.2) if len(t) > 7 else 1.0
            LR = kde(sc, t, bw) / f0(sc) if len(t) > 7 else np.full(len(sc), np.nan); N = len(sc); post = lambda lr: (0.5 / N) * lr / ((0.5 / N) * np.nansum(LR) + 0.5)
            need50 = ((0.5 / N) * np.nansum(LR) + 0.5) / (0.5 / N); lr_true = kde(t, t, bw) / f0(t) if len(t) > 7 else np.array([]); power = float((lr_true >= need50).mean()) if len(lr_true) else None
            rows = []
            for r_, j in enumerate(o[:10]):
                i0 = first[int(up[j])]; rows.append({"rank": r_ + 1, "venue": str(V[i0]), "author": A[i0], "score": round(float(sc[j]), 3), "gap_to_next": round(float(sc[j] - sc[o[r_ + 1]]), 3),
                                                     "null_percentile": round(float((best >= sc[j]).mean()) * 100, 2), "LR": float(LR[j]), "posterior_prior_half": float(post(LR[j]))})
            out["results"][f"{qlab} -> {plab}"] = {"pool": N, "calibration": fam, "true_pairs": int(len(t)), "null_queries": len(best), "null_best_q50_90_95_99_max": [round(float(x), 3) for x in np.quantile(best, [.5, .9, .95, .99, 1])],
                                                   "best_score_null_percentile": rows[0]["null_percentile"], "LR_needed_for_50pct": float(need50), "share_true_pairs_reaching_it": power,
                                                   "p_none_prior_half": float(0.5 / ((0.5 / N) * np.nansum(LR) + 0.5)), "top10": rows}
            print(f"\n{qlab} -> {plab}: pool {N} | null best q50/q90/q99 {np.round(np.quantile(best, [.5, .9, .99]), 2)} | his best {sc[o[0]]:.2f} (exceeded by {rows[0]['null_percentile']:.1f} % of null queries) | LR needed for 50 %: {need50:,.0f}", flush=True)
            for r in rows: print("   ", r, flush=True)
    H.RES.mkdir(parents=True, exist_ok=True); json.dump(out, open(H.RES / f"satoshi_rerun_{tag}.json", "w"), indent=1); print(f"done in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
