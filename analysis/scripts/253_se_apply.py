#!/usr/bin/env python3
"""Satoshi against the Server Fault + Super User pool (venues sf, su; 2009-10) with the production verifier (S+L, WL=0.3, no neural view), the 143 way.

Loads the backend written by 252 (production training + extra venues projected).  Scoring functions are copied from 143_apply.py (pool_cache / fused / _null)
so that scores are on exactly the same scale as every earlier list.
  1  Satoshi queries -> pool: own e-mail corpus (cohort mail 2009-12), own forum corpus (cohort comment sites 2009-12), forum account (cohort forum members).
     Top list with score, rank, gap to the next.
  2  positive control: his other-genre profile hidden in the same pool (e-mail query -> his forum corpus; forum queries -> his e-mail corpus), scored with the
     same normalisation as a pool member (143 'named test' mechanism).  Plus 143's classic e-mail <-> forum control on the old pools for scale.
  3  NULLCAL: unrelated queries of the same genre family, own identity removed: 800 mail profiles 2009-12 (>= 20 chunks) for the e-mail query, 800 comment-site
     profiles 2009-12 (>= 20 chunks) for the forum corpus, 600 forum members (>= 10 chunks) for the forum account.  Best-stranger and gap quantiles; per top
     member the null percentile of its score.
  4  same-network true pairs: Stack Overflow profiles whose network account id also owns an sf / su profile (251 links) as queries against the pool.
  5  LRDUMP for 156: score vectors, top lists, nulls and the cross-venue true-pair material (forum member -> own comment-site profile), written to RUN/analysis/
     results/verifier_v4/ so that 156 run from RUN reads only this run's files.
  6  probes for every pool member: forward (member hidden in Satoshi's classic pre-Nov-2008 comment-site pool, scored from his three query profiles) and reverse
     (member as query against the forum population: rank of Satoshi's forum account), as 143's PROBE_FILE battery does.
usage: VIEWS_DIR=... BACKEND_TAG=_sfsu WL=0.3 RUN=<dir> python 253_se_apply.py [MINCH]
"""
import importlib.util, json, os, sys, time
from pathlib import Path
import numpy as np, torch

HERE = Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location("b142", HERE / "142_backend.py"); B = importlib.util.module_from_spec(sp); sys.modules["b142"] = B
_argv = sys.argv; sys.argv = [_argv[0], "apply"]; sp.loader.exec_module(B); sys.argv = _argv
DEV = B.DEV; minch = int(sys.argv[1]) if len(sys.argv) > 1 else 5; BTAG = os.environ.get("BACKEND_TAG", "_sfsu"); RUN = Path(os.environ["RUN"]); OUT = RUN / "analysis/results/verifier_v4"; OUT.mkdir(parents=True, exist_ok=True)
Z = torch.load(B.VIEWS / f"backend_minch{minch}{BTAG}.pt", weights_only=False); EXTRA = list(Z["extra_venues"])
Y = {k: v.float().to(DEV) for k, v in Z["Y"].items()}; models = {k: tuple(t.to(DEV) for t in m) for k, m in Z["models"].items()}
venue, author, era, n, ident = Z["venue"], Z["author"], Z["era"], Z["n"], Z["ident"]; NT = {k: torch.from_numpy(v).to(DEV) for k, v in Z["nv"].items()}; WL = float(os.environ.get("WL", "0.3")); FUSE = {k: (WL if k == "L" else (2.0 - WL if k == "S" else 1.0)) for k in Y}
class Dlite: pass
D = Dlite(); D.ident = ident; D.n = n; D.nv = Z["nv"]
COMMENT = np.isin(venue, ["slashdot", "reddit", "hn"]); MAIL = np.isin(venue, ["usenet", "lists", "usenet2", "lists2"]); PRE = era <= 2; E3 = era == 3
BTm = venue == "btalk"; SO = venue == "so"; NEW = np.isin(venue, EXTRA); named = np.flatnonzero(venue == "named"); A = np.array(author, dtype=object)
rng = np.random.default_rng(0); t0 = time.time(); POOL = "Server Fault + Super User 2009-10"


_pc = {}
def pool_cache(name, pool_mask, coh_mask):
    if name not in _pc:
        up, Yp, npl = B.merge_profiles(D, Y, pool_mask); ci = torch.from_numpy(rng.choice(len(up), min(3000, len(up)), replace=False)).to(DEV)
        cq = torch.from_numpy(rng.choice(np.flatnonzero(coh_mask), min(3000, int(coh_mask.sum())), replace=False)).to(DEV); st = {}
        for k in Y:
            psi, s_, e = models[k]; Sp = B.plda_scores(Yp[k], npl[k], Y[k][cq], NT[k][cq], psi, s_, e); tp = torch.topk(Sp, min(200, Sp.shape[1]), dim=1).values; st[k] = (tp.mean(1), tp.std(1) + 1e-6)
        _pc[name] = (up, Yp, npl, ci, cq, st)
    return _pc[name]


def fused(q, name, pool_mask, coh_mask, target=None):
    up, Yp, npl, ci, cq, st = pool_cache(name, pool_mask, coh_mask); qi = torch.as_tensor([q], device=DEV); tot = 0; tt = 0
    for k in Y:
        psi, s_, e = models[k]; S = B.plda_scores(Y[k][qi], NT[k][qi], Yp[k], npl[k], psi, s_, e); tq = torch.topk(S[:, ci], min(200, len(ci)), dim=1).values; mq, sq = tq.mean(), tq.std() + 1e-6
        tot = tot + FUSE[k] * 0.5 * ((S[0] - mq) / sq + (S[0] - st[k][0]) / st[k][1])
        if target is not None:
            ti = torch.as_tensor([target], device=DEV); x = B.plda_scores(Y[k][qi], NT[k][qi], Y[k][ti], NT[k][ti], psi, s_, e)[0, 0]
            tp = torch.topk(B.plda_scores(Y[k][ti], NT[k][ti], Y[k][cq], NT[k][cq], psi, s_, e), min(200, len(cq)), dim=1).values; tt = tt + FUSE[k] * 0.5 * ((x - mq) / sq + (x - tp.mean()) / (tp.std() + 1e-6))
    W = sum(FUSE[k] for k in Y); return tot / W, up, (float(tt) / W if target is not None else None)


def fused_many(qrows, name, pool_mask, coh_mask):
    """fused scores of many query rows against one cached pool (rows x pool); identical arithmetic to fused(), batched"""
    up, Yp, npl, ci, cq, st = pool_cache(name, pool_mask, coh_mask); qi = torch.as_tensor(np.asarray(qrows), device=DEV); tot = 0
    for k in Y:
        psi, s_, e = models[k]; S = B.plda_scores(Y[k][qi], NT[k][qi], Yp[k], npl[k], psi, s_, e); tq = torch.topk(S[:, ci], min(200, len(ci)), dim=1).values
        tot = tot + FUSE[k] * 0.5 * ((S - tq.mean(1, keepdim=True)) / (tq.std(1, keepdim=True) + 1e-6) + (S - st[k][0][None]) / st[k][1][None])
    return tot / sum(FUSE[k] for k in Y), up


def targets_score(q, name, pool_mask, coh_mask, trows):
    """score of query q against extra target rows (each normalised on the target side with the query-side cohort), as fused(target=...) does, batched"""
    up, Yp, npl, ci, cq, st = pool_cache(name, pool_mask, coh_mask); qi = torch.as_tensor([q], device=DEV); ti = torch.as_tensor(np.asarray(trows), device=DEV); tt = 0
    for k in Y:
        psi, s_, e = models[k]; S = B.plda_scores(Y[k][qi], NT[k][qi], Yp[k], npl[k], psi, s_, e); tq = torch.topk(S[:, ci], min(200, len(ci)), dim=1).values; mq, sq = tq.mean(), tq.std() + 1e-6
        x = B.plda_scores(Y[k][qi], NT[k][qi], Y[k][ti], NT[k][ti], psi, s_, e)[0]; tp = torch.topk(B.plda_scores(Y[k][ti], NT[k][ti], Y[k][cq], NT[k][cq], psi, s_, e), min(200, len(cq)), dim=1).values
        tt = tt + FUSE[k] * 0.5 * ((x - mq) / sq + (x - tp.mean(1)) / (tp.std(1) + 1e-6))
    return (tt / sum(FUSE[k] for k in Y)).cpu().numpy()


def toplist(sc, up, pool_mask, k):
    first = {}
    for i in np.flatnonzero(pool_mask): first.setdefault(int(ident[i]), i)
    o = torch.argsort(sc, descending=True)[:k + 1].cpu().numpy(); s = sc[o].cpu().numpy()
    return [{"rank": r + 1, "venue": str(venue[first[int(up[j])]]), "author": author[first[int(up[j])]], "chunks": int(n[first[int(up[j])]]), "score": round(float(s[r]), 2),
             "gap_to_next": round(float(s[r] - s[r + 1]), 2) if r + 1 < len(s) else None} for r, j in enumerate(o[:k])]


def null(qs, cname, pool_mask, coh, lab):
    mx = []; gp = []; hit = []; ts = []; up0 = None
    for i in qs:
        s2, up0, _ = fused(int(i), cname, pool_mask, coh); own = torch.from_numpy(up0 == ident[i]).to(DEV)
        if own.any(): hit.append(int((s2 > s2[own][0]).sum()) + 1); ts.append(float(s2[own][0])); s2 = s2.clone(); s2[own] = -1e9
        t = torch.topk(s2, 2).values; mx.append(float(t[0])); gp.append(float(t[0] - t[1]))
    mx = np.array(mx); gp = np.array(gp)
    out = {"label": lab, "n": len(mx), "best_q50_90_95_99_max": [round(float(x), 2) for x in np.quantile(mx, [.5, .9, .95, .99, 1])], "gap_q50_90_95_99_max": [round(float(x), 2) for x in np.quantile(gp, [.5, .9, .95, .99, 1])],
           "best_stranger_scores": [round(float(x), 3) for x in mx], "gaps": [round(float(x), 3) for x in gp], "true_scores": [round(x, 3) for x in ts], "true_ranks": hit}
    msg = f"   NULL {lab} ({len(mx)} queries): best-stranger q50/q90/q95/q99/max {out['best_q50_90_95_99_max']} | gap q50/q90/q95/q99/max {out['gap_q50_90_95_99_max']}"
    if hit: r = np.array(hit); msg += f" | own profile in pool for {len(r)}: rank1 {np.mean(r <= 1):.2f} top10 {np.mean(r <= 10):.2f} top1% {np.mean(r <= max(len(up0) // 100, 1)):.2f} true q50 {np.median(ts):.2f}"
    print(msg, flush=True); return out


def pct(x, arr): return round(float((np.asarray(arr) < x).mean()) * 100, 2)


row = lambda lab: [i for i in named if author[i] == lab]
Q = {"own e-mail corpus": (row("SATOSHI|email"), MAIL & E3), "own forum corpus": (row("SATOSHI|forum"), COMMENT & E3), "forum account": ([i for i in np.flatnonzero(BTm) if author[i].lower() == "satoshi"], BTm)}
print("pool", POOL, "profiles", int(NEW.sum()), {v: int((venue == v).sum()) for v in EXTRA}, "| queries", {k: (int(n[v[0]]) if v else None) for k, (v, _) in Q.items()}, flush=True)
RES = {"pool": POOL, "pool_profiles": {v: int((venue == v).sum()) for v in EXTRA}, "WL": WL}; SCV = {}; V10 = {}

# ---- 0 scale check: the classic e-mail <-> forum control on the old pools (143 named test)
ctrl = {}
for qlab, tlab, pm, cm, cn in (("SATOSHI|email", "SATOSHI|forum", COMMENT & PRE, MAIL & E3, "FalseTrue"), ("SATOSHI|forum", "SATOSHI|email", MAIL & PRE, COMMENT & E3, "TrueFalse")):
    q, t = row(qlab), row(tlab)
    if q and t:
        sc, up, st_ = fused(q[0], cn, pm, cm, target=t[0]); ctrl[f"{qlab} -> {tlab} hidden in classic pool"] = {"score": round(st_, 2), "rank": int((sc > st_).sum()) + 1, "pool": int(len(up)) + 1, "best_other": round(float(sc.max()), 2)}
print("classic control (143 named test):", ctrl, flush=True); RES["classic_control"] = ctrl

# ---- 1 + 2 + 3
NULLQ = {"own e-mail corpus": (MAIL & E3 & (n >= 20), 800, "mail profiles 2009-12 (>= 20 chunks)"), "own forum corpus": (COMMENT & E3 & (n >= 20), 800, "comment-site profiles 2009-12 (>= 20 chunks)"),
         "forum account": (BTm & (n >= 10) & (A != "satoshi"), 600, "other forum members (>= 10 chunks)")}
HIDE = {"own e-mail corpus": "SATOSHI|forum", "own forum corpus": "SATOSHI|email", "forum account": "SATOSHI|email"}
for qlab, (qr, coh) in Q.items():
    if not qr: continue
    cname = f"new_{qlab}"; sc, up, _ = fused(qr[0], cname, NEW, coh); key = f"{qlab} -> {POOL}"; SCV[key] = sc.cpu().numpy().astype(np.float32)
    top = toplist(sc, up, NEW, int(os.environ.get("TOPN", "300"))); V10[key] = top; t2 = torch.topk(sc, 2).values
    print(f"\n{key}: pool {len(up)} | best {float(t2[0]):.2f} second {float(t2[1]):.2f} gap {float(t2[0] - t2[1]):.2f} | median {float(sc.median()):.2f}", flush=True)
    for r in top[:20]: print("    ", r, flush=True)
    t = row(HIDE[qlab]); pc = None
    if t:
        ts_ = float(targets_score(qr[0], cname, NEW, coh, [t[0]])[0]); pc = {"hidden": HIDE[qlab], "score": round(ts_, 2), "rank": int((sc > ts_).sum()) + 1, "pool": int(len(up)) + 1}
        print("   POSITIVE CONTROL", pc, flush=True)
    qm, nq, nl = NULLQ[qlab]; qs = rng.choice(np.flatnonzero(qm), min(nq, int(qm.sum())), replace=False); nu = null(qs, cname, NEW, coh, nl); V10["null: " + key] = nu
    for r in top[:20]: r["null_pct_best"] = pct(r["score"], nu["best_stranger_scores"]); r["null_pct_gap"] = pct(r["gap_to_next"] or 0, nu["gaps"]) if r["rank"] == 1 else None
    RES[key] = {"best": round(float(t2[0]), 2), "second": round(float(t2[1]), 2), "gap": round(float(t2[0] - t2[1]), 2), "positive_control": pc, "null": {k: nu[k] for k in ("label", "n", "best_q50_90_95_99_max", "gap_q50_90_95_99_max")},
                "satoshi_best_exceeded_by_pct_of_null": round(float((np.array(nu["best_stranger_scores"]) >= float(t2[0])).mean()) * 100, 2),
                "satoshi_gap_exceeded_by_pct_of_null": round(float((np.array(nu["gaps"]) >= float(t2[0] - t2[1])).mean()) * 100, 2), "top20": top[:20]}

# ---- 4 same-network true pairs (Stack Overflow account -> own sf / su profile)
LK = Path(os.path.expanduser("~/satoshis_ssd/sfsu/account_links.json"))
if LK.exists():
    L = json.load(open(LK)); acc_new = {}
    for i in np.flatnonzero(NEW): acc_new.setdefault(L.get(author[i]), []).append(i)
    acc_new.pop(None, None); qs = [i for i in np.flatnonzero(SO & (n >= 5)) if L.get(author[i]) in acc_new]
    print(f"\nStack Overflow profiles whose account also has an sf/su pool profile: {len(qs)}", flush=True)
    if qs:
        qs = list(rng.choice(qs, min(600, len(qs)), replace=False)); hits = []; ts = []; best = []
        for i in qs:
            sc, up, _ = fused(int(i), "so_to_new", NEW, SO); tgt = np.isin(up, [ident[j] for j in acc_new[L[author[i]]]]); tt = torch.from_numpy(tgt).to(DEV)
            own = float(sc[tt].max()); hits.append(int((sc > own).sum()) + 1); ts.append(own); s2 = sc.clone(); s2[tt] = -1e9; best.append(float(s2.max()))
        r = np.array(hits); RES["se_true_pairs"] = {"queries": len(r), "pool": int(NEW.sum()), "rank1": float(np.mean(r <= 1)), "top10": float(np.mean(r <= 10)), "top1pct": float(np.mean(r <= max(int(NEW.sum()) // 100, 1))),
                                                     "median_rank": int(np.median(r)), "true_q10_50_90": [round(float(x), 2) for x in np.quantile(ts, [.1, .5, .9])], "best_stranger_q50_90_99": [round(float(x), 2) for x in np.quantile(best, [.5, .9, .99])], "true_scores": [round(x, 3) for x in ts]}
        print("   SE true pairs:", {k: v for k, v in RES["se_true_pairs"].items() if k != "true_scores"}, flush=True)

# ---- 5 LR material for 156 (cross-venue true pairs exactly as 143 LRDUMP builds them)
R2 = np.isin(venue, ["reddit2", "hn2"]); split = Z["split"]; cal = {}
for lab, qmask, pool_mask, coh, cname in (("forum member -> own 2011-14 comment profile (cross-venue true pairs)", BTm & (n >= 5), R2, BTm, "lr_bt_r2"), ("forum member -> own comment-site profile, any year", BTm & (n >= 5), COMMENT, BTm, "lr_bt_c")):
    ids_pool = set(ident[pool_mask].tolist()); qs = [i for i in np.flatnonzero(qmask) if int(ident[i]) in ids_pool and split[i] >= 1 and author[i].lower() != "satoshi"]; qs = list(rng.choice(qs, min(500, len(qs)), replace=False)) if qs else []
    if qs: cal[lab] = null(qs, cname, pool_mask, coh, lab)
np.savez(OUT / f"lr_scores_wl{WL}.npz", **{k: v for k, v in SCV.items()}); json.dump(cal, open(OUT / f"lr_cal_wl{WL}.json", "w")); json.dump(V10, open(OUT / f"satoshi_v10_wl{WL}.json", "w"))
for f in (f"satoshi_top_wl{WL}.json", f"satoshi_btalk_top_wl{WL}.json"): json.dump({}, open(OUT / f, "w"))
json.dump(RES, open(OUT / f"sfsu_results_wl{WL}.json", "w"), indent=1); print("LR material written", f"{time.time() - t0:.0f}s", flush=True)

# ---- 6 forward / reverse probes for every pool member
if not os.environ.get("NO_PROBE"):
    members = np.flatnonzero(NEW); sat_bt = Q["forum account"][0]; sid = int(ident[sat_bt[0]]) if sat_bt else None; pr = {}
    for ql, (qr, coh) in Q.items():                                         # forward: member hidden in his classic comment-site pool (all members are Q&A / comment-like)
        if not qr: continue
        cn = "bt_c" if ql == "forum account" else ("FalseTrue" if ql == "own e-mail corpus" else "FalseFalse"); sc, up, _ = fused(qr[0], cn, COMMENT & PRE, coh); scs = torch.sort(sc).values
        ts_ = np.concatenate([targets_score(qr[0], cn, COMMENT & PRE, coh, members[j:j + 2000]) for j in range(0, len(members), 2000)])
        rk = len(scs) - torch.searchsorted(scs, torch.from_numpy(ts_).to(DEV).float(), right=True).cpu().numpy() + 1; pr[ql] = (ts_, rk, len(up))
    rev = {}
    for v in EXTRA:                                                          # reverse: member as query against the forum population; cohort = the member's venue
        mv = np.flatnonzero(venue == v); S_, up = (None, None)
        if sid is None: break
        for j in range(0, len(mv), 500):
            sc, up = fused_many(mv[j:j + 500], "probe_" + v, BTm, venue == v); jj = int(np.flatnonzero(up == sid)[0]); own = sc[:, jj:jj + 1]
            rr = ((sc > own).sum(1) + 1).cpu().numpy(); ss = own[:, 0].cpu().numpy(); top1 = torch.argmax(sc, 1).cpu().numpy()
            for x, i in enumerate(mv[j:j + 500]): rev[int(i)] = (float(ss[x]), int(rr[x]), int(len(up)), int(up[top1[x]]) == sid)
    pos = {int(i): x for x, i in enumerate(members)}
    with open(OUT / f"sfsu_probe_wl{WL}.jsonl", "w") as fo:
        for i in members:
            x = pos[int(i)]; rec = {"venue": str(venue[i]), "author": author[i], "era": int(era[i]), "chunks": int(n[i])}
            for ql, (ts_, rk, N) in pr.items(): rec["fwd_" + ql.replace(" ", "_")] = [round(float(ts_[x]), 2), int(rk[x]), int(N) + 1]
            if int(i) in rev: s_, r_, N_, _ = rev[int(i)]; rec["rev"] = [round(s_, 2), r_, N_]
            fo.write(json.dumps(rec) + "\n")
    rr = np.array([rev[int(i)][1] for i in members if int(i) in rev])
    if len(rr): RES["reverse_probe_base_rates"] = {"members": len(rr), "satoshi_rank1_pct": round(float(np.mean(rr <= 1)) * 100, 2), "top5_pct": round(float(np.mean(rr <= 5)) * 100, 2), "median_rank": int(np.median(rr))}
    for ql, (ts_, rk, N) in pr.items(): RES[f"forward_probe {ql}"] = {"members": len(rk), "rank1_pct": round(float(np.mean(rk <= 1)) * 100, 3), "top10_pct": round(float(np.mean(rk <= 10)) * 100, 3), "best_rank": int(rk.min()), "classic_pool": int(N)}
    print("probes:", {k: v for k, v in RES.items() if k.startswith(("reverse", "forward"))}, flush=True)
    json.dump(RES, open(OUT / f"sfsu_results_wl{WL}.json", "w"), indent=1)
print(f"done in {time.time() - t0:.0f}s", flush=True)
