"""Prepared (NOT switched) fusion input for the upgraded prose verifier.  (27 Nov 2026, follow-up of 265-270)
215_fusion.py prep reads the production verifier's Satoshi score vectors from satoshis_ssd/fusion/v4run/analysis/results/verifier_v4/ (written by
`LRDUMP=1 WL=0.3 143_apply.py`):  lr_scores_wl0.3.npz (one float32 vector per "query -> pool" key, aligned with np.unique(ident[pool mask])),
lr_cal_wl0.3.json (true same-person score samples under four conditions) and satoshi_v10_wl0.3.json (v10 top lists and nulls; 215 uses only the
"null: list member -> ..." true scores).  This script writes the SAME files, same key names, same pool definitions, cohorts and alignment, for the chosen
verifier of 265-269 (spec JSON as 269), under analysis/results/prose_upgrade/fusion_input/verifier_v4/ - production fusion files are never touched.
`compare` recomputes, exactly as 215 step 4 does, each unit's verifier LR (f1 / f0 of 156, max over keys) from the production files and from the new ones,
combines it with the unit's habit LR (215's notes in satoshis_ssd/fusion/extras.json) into the raw prose family (max), applies 215's disguise mixture
(max(1, (1 - Q) LR + Q), Q 0.8) and reports the top-20 units of analysis/results/fusion/ranking.json before / after.  No ranking is rebuilt here.
usage (box): python 271_fusion_input.py dump SPEC.json | compare
env: FI_OUT=<repo-relative output dir> (default analysis/results/prose_upgrade/fusion_input/verifier_v4); EXTRA_KEYS=1 adds "list member -> comment sites pre" and
     "list member -> usenet+lists pre" with their own null / true-pair sample (era-3 list members; v77b); LISTCAL_ERA3=1 calibrates every list-member key with
     era-3 list members only (v77c; fixes the self-matches of "list member -> cryptography + cypherpunks lists before Nov 2008")
     keydiff DIR_A DIR_B   unit-key LRs of A (215 default) vs B with 215's PROSE_LR_FLOOR=median: changes per key"""
import importlib.util, json, math, os, re, sys, time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; SSD = Path(os.path.expanduser("~/satoshis_ssd"))
OUTD = ROOT / os.environ.get("FI_OUT", "analysis/results/prose_upgrade/fusion_input/verifier_v4"); PROD = SSD / "fusion/v4run/analysis/results/verifier_v4"; WL = "0.3"
XV = "forum member -> own comment-site profile, any year"; X2 = "forum member -> own 2011-14 comment profile (cross-venue true pairs)"
IM = "mail writer 2009-12 -> own earlier mail profile (in-family true pairs)"; IC = "comment writer 2009-12 -> own earlier comment profile (in-family true pairs)"


def mod(name, file):
    if name in sys.modules: return sys.modules[name]
    sp = importlib.util.spec_from_file_location(name, HERE / file); m = importlib.util.module_from_spec(sp); sys.modules[name] = m; sp.loader.exec_module(m); return m


def dump(specf):
    import torch
    R9 = mod("r269", "269_satoshi_rerun.py"); H = R9.H; DEV = H.DEV; spec = json.load(open(specf)); ctx, views, f = R9.build(spec); t0 = time.time()
    V, E, A, n, ident, split = ctx.venue, ctx.era, ctx.author, ctx.n, ctx.ident, ctx.split; C, M, PRE = ctx.COMMENT, ctx.MAIL, ctx.PRE; CR = V == "crypto"; SO = V == "so"; BTm = V == "btalk"
    rng = np.random.default_rng(0)
    Q = {"list member": [i for i in np.flatnonzero(CR) if A[i] == "satoshi-list"], "own e-mail corpus": [i for i in ctx.named if A[i] == "SATOSHI|email"],
         "own forum corpus": [i for i in ctx.named if A[i] == "SATOSHI|forum"], "forum account": [i for i in np.flatnonzero(BTm) if A[i].lower() == "satoshi"]}
    COH = {"list member": CR, "own e-mail corpus": M & (E == 3), "own forum corpus": C & (E == 3), "forum account": BTm}
    def score(q, name, pool, coh):
        per, up = ctx.score_one(int(q), name, pool, coh, views, ("as200",)); return f(per["as200"]), up
    def toplist(sc, up, pool, k=300):
        first = {}
        for i in np.flatnonzero(pool & ctx.avail): first.setdefault(int(ident[i]), i)
        return [{"venue": str(V[first[int(up[j])]]), "author": A[first[int(up[j])]], "score": round(float(sc[j]), 2)} for j in torch.argsort(sc, descending=True)[:k].cpu().numpy()]
    def null(qs, name, pool, coh):
        mx = []; hit = []; ts = []
        for i in qs:
            s2, up = score(i, name, pool, coh); own = torch.from_numpy(up == ident[i]).to(DEV)
            if own.any(): hit.append(int((s2 > s2[own][0]).sum()) + 1); ts.append(float(s2[own][0])); s2 = s2.clone(); s2[own] = -1e9
            mx.append(float(s2.max()))
        mx = np.array(mx) if mx else np.zeros(1)
        return {"n": len(qs), "best_q": [float(x) for x in np.quantile(mx, [.5, .9, .95, .99, 1])], "true_scores": [round(x, 3) for x in ts], "true_ranks": hit, "best_stranger_scores": [round(float(x), 3) for x in mx]}
    SCV = {}; v10 = {}; top = {}; bt = {}
    for plab, pool in (("cryptography + cypherpunks lists before Nov 2008", CR & PRE), ("cryptography + cypherpunks lists Nov 2008-2012 (his contemporaries)", CR & (E == 3) & (np.array(A) != "satoshi-list")), ("Stack Overflow 2008-12", SO & (E <= 3))):
        for qlab, qr in Q.items():
            if not qr: continue
            key = f"{qlab} -> {plab}"; sc, up = score(qr[0], "fi_" + key, pool, COH[qlab]); SCV[key] = sc.cpu().numpy().astype(np.float32); v10[key] = toplist(sc, up, pool)
            if qlab == "list member": qs = [i for i in np.flatnonzero(CR & ((E == 3) if os.environ.get("LISTCAL_ERA3") else (E >= 2)) & (n >= 4) & ctx.avail) if A[i] != "satoshi-list"]   # LISTCAL_ERA3=1 (v77c): no era-2 query whose own slot is in the pre-2008 pool (self-matches)
            elif qlab == "forum account": qs = [i for i in np.flatnonzero(BTm & (n >= 10) & ctx.avail) if A[i].lower() != "satoshi"]; qs = list(rng.choice(qs, min(600, len(qs)), replace=False))
            else: continue
            v10["null: " + key] = null(qs, "fi_" + key, pool, COH[qlab])
            print(key, "pool", len(up), "best", round(float(sc.max()), 2), f"({time.time() - t0:.0f}s)", flush=True)
    for key, qlab, pool, coh in (("forum account -> comment sites pre", "forum account", C & PRE, BTm), ("forum account -> usenet+lists pre", "forum account", M & PRE, BTm),
                                 ("own e-mail corpus -> usenet+lists pre", "own e-mail corpus", M & PRE, M & (E == 3)), ("own e-mail corpus -> comment sites pre", "own e-mail corpus", C & PRE, M & (E == 3))):
        sc, up = score(Q[qlab][0], "fi_" + key, pool, coh); SCV[key] = sc.cpu().numpy().astype(np.float32); tl = toplist(sc, up, pool)
        if qlab == "forum account": bt["comment sites pre-Nov-2008" if "comment" in key else "usenet + lists pre-Nov-2008"] = tl
        else: top["satoshi_email_vs_usenet_lists" if "usenet" in key else "satoshi_email_vs_comment_sites"] = tl
        print(key, "pool", len(up), flush=True)
    if os.environ.get("EXTRA_KEYS"):                               # v77b: the list-member profile against the two classic pools (absent from 143's LRDUMP too)
        for key, pool in (("list member -> comment sites pre", C & PRE), ("list member -> usenet+lists pre", M & PRE)):
            sc, up = score(Q["list member"][0], "fi_" + key, pool, CR); SCV[key] = sc.cpu().numpy().astype(np.float32); v10[key] = toplist(sc, up, pool)
            # own calibration: other list members of Nov 2008-12 only (era 3), so no query shares messages with its own pre-2008 pool slot; true pair =
            # the same address in the pool.  Comment sites: no list address is linked to a handle -> no true pairs -> 215 falls back to the cross-venue pairs
            qs = [i for i in np.flatnonzero(CR & (E == 3) & (n >= 4) & ctx.avail) if A[i] != "satoshi-list"]; v10["null: " + key] = null(qs, "fi_" + key, pool, CR)
            print(key, "pool", len(up), "best", round(float(sc.max()), 2), "| calibration true pairs", len(v10["null: " + key]["true_scores"]), flush=True)
    R2 = np.isin(V, ["reddit2", "hn2"]); cal = {}
    for lab, qmask, pool, coh in ((X2, BTm & (n >= 5), R2, BTm), (XV, BTm & (n >= 5), C, BTm), (IM, M & (E == 3) & (n >= 5) & (split >= 1), M & PRE, M & (E == 3)), (IC, C & (E == 3) & (n >= 5) & (split >= 1), C & PRE, C & (E == 3))):
        ids_pool = set(ident[pool & ctx.avail].tolist()); qs = [i for i in np.flatnonzero(qmask & ctx.avail) if int(ident[i]) in ids_pool and split[i] >= 1 and A[i].lower() != "satoshi"]
        qs = list(rng.choice(qs, min(500, len(qs)), replace=False)) if qs else []; cal[lab] = null(qs, "fical_" + lab, pool, coh); print("calibration", lab, len(cal[lab]["true_scores"]), "true pairs", flush=True)
    OUTD.mkdir(parents=True, exist_ok=True); np.savez(OUTD / f"lr_scores_wl{WL}.npz", **{k.replace("/", "_"): v for k, v in SCV.items()}); json.dump(cal, open(OUTD / f"lr_cal_wl{WL}.json", "w"))
    json.dump(v10, open(OUTD / f"satoshi_v10_wl{WL}.json", "w"), indent=1); json.dump(top, open(OUTD / f"satoshi_top_wl{WL}.json", "w"), indent=1); json.dump(bt, open(OUTD / f"satoshi_btalk_top_wl{WL}.json", "w"), indent=1)
    json.dump({"spec": spec, "written": time.strftime("%Y-%m-%d %H:%M"), "keys": list(SCV), "note": "drop-in replacement for satoshis_ssd/fusion/v4run/analysis/results/verifier_v4 (NOT switched)"}, open(OUTD / "README.json", "w"), indent=1)
    print(f"fusion input written to {OUTD} in {time.time() - t0:.0f}s", flush=True)


def unit_lrs(vroot, Z, floor=False, perkey=None):
    """215 step 4, verbatim logic: per unit key the max verifier LR over all score vectors, plus which key gave it"""
    F = mod("f215", "215_fusion.py"); S = np.load(vroot / f"lr_scores_wl{WL}.npz"); CAL = json.load(open(vroot / f"lr_cal_wl{WL}.json")); V10 = json.load(open(vroot / f"satoshi_v10_wl{WL}.json"))
    venue, author, era, ident = np.asarray(Z["venue"]), list(Z["author"]), np.asarray(Z["era"]), np.asarray(Z["ident"])
    COMMENT = np.isin(venue, ["slashdot", "reddit", "hn"]); MAIL = np.isin(venue, ["usenet", "lists", "usenet2", "lists2"]); PRE = era <= 2; CR = venue == "crypto"; SO = venue == "so"
    cross = sorted(set(CAL.get(XV, {}).get("true_scores", []) + CAL.get(X2, {}).get("true_scores", [])))
    def pool_of(k):
        if "his contemporaries" in k: return CR & (era == 3) & (np.array([str(a) != "satoshi-list" for a in author]))
        return COMMENT & PRE if "comment sites pre" in k else MAIL & PRE if "usenet+lists pre" in k else CR & PRE if "cypherpunks lists before Nov 2008" in k else SO & (era <= 3) if "Stack Overflow" in k else None
    def h1(k):
        if k.startswith("own e-mail corpus") and "comment sites" not in k and "Stack Overflow" not in k: return CAL.get(IM, {}).get("true_scores", [])
        if k.startswith("list member") and V10.get("null: " + k, {}).get("true_scores"): return V10["null: " + k]["true_scores"]
        return cross
    def kde(x, pts, bw):
        x = np.asarray(x, float)[:, None]; pts = np.asarray(pts, float)[None, :]; return np.exp(-0.5 * ((x - pts) / bw) ** 2).sum(1) / (pts.shape[1] * bw * np.sqrt(2 * np.pi))
    R9 = mod("r269", "269_satoshi_rerun.py"); best = {}; info = {}
    for k in S.files:
        m = pool_of(k); vec = S[k].astype(float)
        if m is None or len(vec) < 500: continue
        ids = np.unique(ident[m]); assert len(ids) == len(vec), f"alignment failed for {k}"; first = {}
        for i in np.flatnonzero(m): first.setdefault(int(ident[i]), i)
        tp = np.array(h1(k), float); keep = vec > -1e8; f0 = R9.f0_fn(vec[keep]); bw = max(0.5, 1.06 * tp.std() * len(tp) ** -0.2); lr = kde(vec, tp, bw) / f0(vec); lr[~keep] = 1.0
        if floor: lr[vec < np.median(vec[keep])] = 1.0                 # 215 PROSE_LR_FLOOR=median
        info[k] = {"pool": int(len(vec)), "true_pairs": int(len(tp)), "max_LR": float(lr.max()), "true_pair_LR_median": float(np.median(kde(tp, tp, bw) / f0(tp)))}
        if perkey is not None: perkey[k] = (ids, lr)
        for j in range(len(vec)):
            i = first[int(ids[j])]; name = F.unit_key(venue[i], author[i])
            if lr[j] > best.get(name, (1.0, None, None))[0]: best[name] = (float(lr[j]), k, float(vec[j]))
    return best, info


def compare():
    import torch
    F = mod("f215", "215_fusion.py"); Z = torch.load(SSD / "sat_views/backend_minch5.pt", weights_only=False)
    old, iold = unit_lrs(PROD, Z); new, inew = unit_lrs(OUTD, Z); ex = json.load(open(SSD / "fusion/extras.json")); notes = ex["notes"]; persons = json.load(open(SSD / "fusion/named.json")).get("persons", {})
    hab = {}
    for u, ns in notes.items():
        for s in ns:
            m = re.match(r"(?:\[([^\]]+)\] )?prose: habit .*-> LR ([0-9.e+]+)$", s)
            if m: hab[m.group(1) or u] = max(hab.get(m.group(1) or u, 1.0), float(m.group(2)))
    rank = json.load(open(ROOT / "analysis/results/fusion/ranking.json")); Qd = 0.8; damp = lambda x: max(1.0, (1 - Qd) * x + Qd); rows = []
    def ver(d, u):
        mem = persons.get(u[len("person|"):], []) if u.startswith("person|") else [u]; c = [d[x] for x in mem if x in d]; return max(c, key=lambda t: t[0]) if c else (1.0, None, None)
    def habit(u):
        mem = persons.get(u[len("person|"):], []) if u.startswith("person|") else [u]; return max([hab.get(x, 1.0) for x in mem] + [hab.get(u, 1.0)])
    for r in rank[:20]:
        u = r["unit"]; vo = ver(old, u); vn = ver(new, u); h = habit(u); po = max(h, vo[0]); pn = max(h, vn[0])
        rows.append({"rank_215": r["rank"], "unit": u, "log10_LR_215": r["log10_LR"], "LR_prose_eff_215": r["LR_prose"], "habit_LR": round(h, 3), "verifier_LR_before": round(vo[0], 3), "verifier_key_before": vo[1], "score_before": vo[2],
                     "verifier_LR_after": round(vn[0], 3), "verifier_key_after": vn[1], "score_after": vn[2], "prose_eff_before": round(damp(po), 4), "prose_eff_after": round(damp(pn), 4),
                     "delta_log10_LR_unit": round(math.log10(damp(pn)) - math.log10(damp(po)), 4)})
    # universe-wide effect on the denominator: sum over units of the damped verifier-driven prose factor change (habit kept)
    allu = set(old) | set(new); d_sum = sum(damp(max(hab.get(u, 1.0), new.get(u, (1.0,))[0])) / damp(max(hab.get(u, 1.0), old.get(u, (1.0,))[0])) - 1 for u in allu)
    top_new = sorted(new.items(), key=lambda kv: -kv[1][0])[:20]; top_old = sorted(old.items(), key=lambda kv: -kv[1][0])[:20]
    out = {"top20_of_ranking_215": rows, "verifier_keys_before": iold, "verifier_keys_after": inew, "units_with_verifier_LR_gt_1": {"before": sum(1 for v in old.values() if v[0] > 1), "after": sum(1 for v in new.values() if v[0] > 1)},
           "approx_change_in_universe_sum_from_prose_only": d_sum, "top20_units_by_verifier_LR_before": [[u, round(v[0], 2), v[1]] for u, v in top_old], "top20_units_by_verifier_LR_after": [[u, round(v[0], 2), v[1]] for u, v in top_new]}
    json.dump(out, open(OUTD.parent / "compare_top20.json", "w"), indent=1)
    for r in rows: print(f"{r['rank_215']:3d} {r['unit'][:46]:46s} habit {r['habit_LR']:7.2f} | verifier {r['verifier_LR_before']:9.2f} -> {r['verifier_LR_after']:9.2f} | prose_eff {r['prose_eff_before']:8.3f} -> {r['prose_eff_after']:8.3f} | d log10 {r['delta_log10_LR_unit']:+.3f}", flush=True)
    print("units with verifier LR > 1:", out["units_with_verifier_LR_gt_1"]); print("top by verifier LR after:", out["top20_units_by_verifier_LR_after"][:10]); print("top by verifier LR before:", out["top20_units_by_verifier_LR_before"][:10])


def keydiff(a, b):
    """unit-key LRs of input dir a (as 215 by default) against input dir b with the median floor (215 PROSE_LR_FLOOR=median): counts per key"""
    import torch
    Z = torch.load(SSD / "sat_views/backend_minch5.pt", weights_only=False); pa, pb = {}, {}; ua, _ = unit_lrs(ROOT / a, Z, False, pa); ub, _ = unit_lrs(ROOT / b, Z, True, pb); out = {}
    for k in sorted(set(pa) | set(pb)):
        if k not in pa or k not in pb: out[k] = {"only_in": "a" if k in pa else "b", "LR_gt1": int(((pa.get(k) or pb.get(k))[1] > 1).sum())}; continue
        la, lb = pa[k][1], pb[k][1]; ch = ~np.isclose(la, lb, rtol=1e-6, atol=1e-9)
        out[k] = {"pool": int(len(la)), "changed": int(ch.sum()), "LR_gt1_before": int((la > 1).sum()), "LR_gt1_after": int((lb > 1).sum()), "gt1_to_1": int(((la > 1) & (lb <= 1)).sum()), "max_LR_before": float(la.max()), "max_LR_after": float(lb.max())}
    units = {"units_with_verifier_LR_gt1_before": sum(1 for v in ua.values() if v[0] > 1), "after": sum(1 for v in ub.values() if v[0] > 1),
             "units_whose_max_verifier_LR_changed": sum(1 for u in set(ua) | set(ub) if not np.isclose(ua.get(u, (1.0,))[0], ub.get(u, (1.0,))[0], rtol=1e-6))}
    json.dump({"per_key": out, "units": units}, open(ROOT / b / ".." / "keydiff_vs_previous.json", "w"), indent=1)
    for k, v in out.items(): print(k[:70], v, flush=True)
    print(units, flush=True)


if __name__ == "__main__":
    {"dump": lambda: dump(sys.argv[2]), "compare": compare, "keydiff": lambda: keydiff(sys.argv[2], sys.argv[3])}[sys.argv[1]]()
