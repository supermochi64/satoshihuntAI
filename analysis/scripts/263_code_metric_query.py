"""Code metric upgrade, step 4: the real query with the chosen (validated) configuration only.

Bitcoin v0.1 (codeviews/satoshi_v010.npz) is scored against the whole-program pools (gh = ghearly GitHub programs before 2011, sf = SourceForge solo
projects) and against every lead / control code base that has a codeview cache.  The metric is the configuration chosen on validation owners, trained on
owners 0-6 (as in the test run).  Calibration comes from the held-out test owners 7-9 only (clean pairs): an LR = KDE density ratio true pairs / strangers
at the observed score, in a window of target profiles 0.5-2x the target's lines (LR_t) and additionally queries 0.5-2x the query's lines (LR_tq).  The
null 'best stranger' share is the fraction of held-out programs (>= 150 lines) whose best stranger in the pool scores at least as high.
These are research leads, never identifications.  Obfuscation rule: only robust families; nothing here rejects anyone.

usage (box): PYTHONPATH=/mnt/usb/satoshis_data/claude_ml/libs python analysis/scripts/263_code_metric_query.py linear '<261 cfg json>' OUTNAME
             PYTHONPATH=... python analysis/scripts/263_code_metric_query.py mlp '<262 cfg json>' OUTNAME        (uses code_metric/mlp_<name>_test.pt)"""
import importlib.util, json, math, os, sys, time
from collections import defaultdict
from pathlib import Path
import numpy as np, scipy.sparse as ss

ROOT = Path(__file__).resolve().parents[2]
def mod(name, file):
    sp = importlib.util.spec_from_file_location(name, ROOT / "analysis/scripts" / file); m = importlib.util.module_from_spec(sp); sys.modules[name] = m; sp.loader.exec_module(m); return m
B = mod("b261", "261_code_metric_bench.py"); import torch
DEV = B.DEV
NAMED = ["satoshi_full", "back_hashcash", "bohnke_flexconf", "cogswell_cpp", "ctl_gnucleus", "ctl_mute", "ctl_wxfb", "dai_cryptopp", "donald_kong", "fh_ul2006", "fh_ul2010", "finney_rpow",
         "gc_cb", "gc_cb_all", "gc_cb_all2", "gc_cb_ggate", "gc_cb_more", "gc_cb_nextboot", "gc_cb_nextboot_notab", "gc_cb_user", "gc_ck", "gc_g", "gc_g_own", "greyfox_code", "kundor_code",
         "leroux_e4m", "russinovich_c", "sassaman_mixmaster", "selbie_stun", "u9_code", "u9_myjis", "u9_mysc", "u9_mytinfo"]
NAMED += [x for x in os.environ.get("NAMED_EXTRA", "").split(",") if x]
V010 = ROOT / "corpus/satoshi/supplementary/code/v0.1.0_2009-01-08/src"


class Calib:
    def __init__(s, own, tl, ql, sv, spl, sql):
        s.own, s.tl, s.ql, s.sv, s.spl, s.sql = own, tl, ql, sv, spl, sql
    def lr(s, x, lt, lq=None):
        tm = (s.tl >= lt / 2) & (s.tl < lt * 2); cm = (s.spl >= lt / 2) & (s.spl < lt * 2)
        if lq is not None: tm &= (s.ql >= lq / 2) & (s.ql < lq * 2); cm &= (s.sql >= lq / 2) & (s.sql < lq * 2)
        tv = s.own[tm]; sv = s.sv[cm]
        if len(tv) < 8 or len(sv) < 200: return None, int(len(tv)), int(len(sv))
        h = 1.06 * tv.std() * len(tv) ** -0.2; ft = B.kde(tv, x, h); fs = B.kde(sv, x, h); return round(ft / max(fs, 1e-12), 3), int(len(tv)), int(len(sv))


def main(kind, cfgj, outname):
    t0 = time.time(); c = json.loads(cfgj)
    if kind == "linear":
        cfg = dict(B.DEF); cfg.update(c); data = B.load_data(cfg); models = B.train(cfg, data, set(range(7)))
    else:
        M = mod("m262", "262_code_metric_mlp.py"); mc = dict(M.DEFM); mc.update(c); base = dict(B.DEF); base.update(mc["base"]); data = B.load_data(base); lin = B.train(base, data, set(range(7)))
        probe = torch.cat([lin[f].std(data["gh"].X[f][:2000]) @ lin[f].Pm for f in B.FAMS6], 1); scale = float(1.0 / probe.std())
        net = M.Net(len(B.FAMS6) * lin[B.FAMS6[0]].Pm.shape[1], mc["hid"], mc["out"], mc["drop"]).to(DEV); net.load_state_dict(torch.load(B.CM / f"mlp_{mc['name']}_test.pt")); models = {"MLP": M.Wrap(lin, net, scale)}; fams = {"MLP": 1.0}
        if mc["fuse_linear"] > 0:
            for f, w in base["fams"].items(): models[f] = lin[f]; fams[f] = w * mc["fuse_linear"] / sum(base["fams"].values())
        cfg = dict(base); cfg.update({"name": mc["name"], "fams": fams, "norm": mc["norm"], "K": mc["K"]})
    gh = data["gh"]; E = B.embed_all(models, gh.X); trrows = np.array([k for k, o in enumerate(gh.owner) if B.split_of(o) < 7]); EC = {f: E[f][torch.tensor(trrows, device=DEV)] for f in E}
    if cfg["cohort"] == "gh+mail":
        auth, era, nl, MX = data["mail"]; mr = np.array([i for i, a in enumerate(auth) if B.split_of(a) < 7]); EMc = B.embed_all(models, {f: MX[f][mr] for f in B.FAMS6}); EC = {f: torch.cat([EC[f], EMc[f]]) for f in E}
    # ---- calibration on test owners 7-9
    tp = gh.testpairs({7, 8, 9}); q = np.array([a for a, _, cl in tp if cl]); t = np.array([b for _, b, cl in tp if cl])
    S = B.fused({f: E[f][torch.tensor(q, device=DEV)] for f in E}, E, cfg, EC); S[torch.arange(len(q), device=DEV), torch.tensor(q, device=DEV)] = -1e9
    own = S[torch.arange(len(q), device=DEV), torch.tensor(t, device=DEV)].cpu().numpy(); same = gh.owner[q][:, None] == gh.owner[None, :]; Sm = S.cpu().numpy(); Sm[same] = np.nan
    rng = np.random.RandomState(0); qi, pi = np.nonzero(np.isfinite(Sm)); pk = rng.choice(len(qi), min(400000, len(qi)), replace=False); qi, pi = qi[pk], pi[pk]
    cal = Calib(own, gh.lines[t], gh.lines[q], Sm[qi, pi], gh.lines[pi], gh.lines[q][qi])
    trow = np.array([k for k, o in enumerate(gh.owner) if B.split_of(o) >= 7 and gh.lines[k] >= 150]); Sn = B.fused({f: E[f][torch.tensor(trow, device=DEV)] for f in E}, E, cfg, EC)
    Sn[torch.tensor(gh.owner[trow][:, None] == gh.owner[None, :], device=DEV)] = -1e9; nullbest = Sn.max(1).values.cpu().numpy(); del Sn, S
    # ---- query and named code bases
    zk = np.load(B.CV / "satoshi_v010.npz")["keys"]; files = [json.loads(k)[1] for k in zk]; qlines = sum(open(V010 / f, errors="replace").read().count("\n") for f in files if (V010 / f).exists())
    sat = {f: B.hell(v) for f, v in B.npz_profiles("satoshi_v010", sumall=True)[2].items()}; ES = B.embed_all(models, sat)
    # lines of named code bases are not stored in their caches: estimate from the P2 node count with a fit on the gh programs (log-log), report as estimate
    raw = B.files("gh", 0, ["P2"]); cnt = np.asarray(B.agg(raw[2], gh.groups, len(raw[1]["proj"]))["P2"].sum(1)).ravel(); fit = np.polyfit(np.log(cnt + 1), np.log(gh.lines), 1); del raw
    est_lines = lambda X: int(np.exp(np.polyval(fit, np.log(float(X.sum()) + 1))))
    named = {}; NX = {}
    for lab in NAMED:
        if (B.CV / f"{lab}.npz").exists(): r = B.npz_profiles(lab, sumall=True)[2]; NX[lab] = r; named[lab] = est_lines(r["P2"])
    satP2 = B.npz_profiles("satoshi_v010", sumall=True)[2]["P2"]; res = {"cfg": {k: v for k, v in cfg.items() if not k.startswith("_")}, "kind": kind, "query_lines": qlines, "query_lines_estimate_check": est_lines(satP2),
                                                                         "calibration": {"test_clean_pairs": int(len(q)), "true_q10_q50_q90": [round(float(x), 2) for x in np.quantile(own, [.1, .5, .9])]}}
    pools = [("gh", gh)] + ([("sf", data["sf"])] if "sf" in data else [])
    if "sf" not in data: data["sf"] = B.Pop("sf", cfg["pool"], cfg["minhalf"], need_obf=False); pools.append(("sf", data["sf"]))
    for pname, P in pools:
        EP = E if pname == "gh" else B.embed_all(models, P.X)
        lab_named = list(NX); EN = B.embed_all(models, {f: B.vstack([NX[l][f] for l in lab_named]) for f in B.FAMS6}) if lab_named else None
        allp = {f: torch.cat([EP[f], EN[f]]) for f in EP}; Sq = B.fused(ES, allp, cfg, EC)[0].cpu().numpy(); n0 = len(P.owner); sp_ = Sq[:n0]; o = np.argsort(-sp_)
        best = float(sp_[o[0]]); top = []
        for rk, i in enumerate(o[:25], 1):
            m = P.meta[P.idx[i]]; lr_t = cal.lr(sp_[i], P.lines[i]); lr_tq = cal.lr(sp_[i], P.lines[i], qlines)
            top.append({"rank": rk, "owner": P.owner[i], "project": m["project"], "lines": int(P.lines[i]), "pushed": m.get("pushed"), "score": round(float(sp_[i]), 3), "lr_t": lr_t[0], "lr_tq": lr_tq[0], "lr_tq_n_true": lr_tq[1],
                        "null_share_best_stranger_ge": round(float((nullbest >= sp_[i]).mean()), 4)})
        res[pname] = {"pool": n0, "best": round(best, 3), "gap": round(float(sp_[o[0]] - sp_[o[1]]), 3), "null_share_best_ge": round(float((nullbest >= best).mean()), 4), "top": top}
        print(f"\n== Bitcoin v0.1 ({qlines} lines) vs {pname} ({n0} programs): best {best:.2f} (null best-stranger >= in {res[pname]['null_share_best_ge'] * 100:.1f} % of held-out programs)", flush=True)
        for r in top[:12]: print(f"   {r['rank']:2d} {r['score']:6.2f}  LR_t {r['lr_t']}  LR_tq {r['lr_tq']}  {r['owner']}  {r['project']}  {r['lines']} lines  pushed {r['pushed']}", flush=True)
        if pname == "gh":
            res["named"] = {}
            for j, lab in enumerate(lab_named):
                s = float(Sq[n0 + j]); rk = int((sp_ > s).sum()) + 1; lt = cal.lr(s, named[lab]); ltq = cal.lr(s, named[lab], qlines)
                res["named"][lab] = {"score": round(s, 3), "rank_in_gh": rk, "of": n0, "lines_est": named[lab], "lr_t": lt[0], "lr_tq": ltq[0]}
            for lab, r in sorted(res["named"].items(), key=lambda x: -x[1]["score"]): print(f"   named {lab:22s} score {r['score']:6.2f} rank {r['rank_in_gh']:5d}/{n0}  LR_t {r['lr_t']}  LR_tq {r['lr_tq']}  (~{r['lines_est']} lines)", flush=True)
    B.RES.mkdir(parents=True, exist_ok=True); json.dump(res, open(B.RES / f"query_{outname}.json", "w"), indent=1); print("wrote", B.RES / f"query_{outname}.json", f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
