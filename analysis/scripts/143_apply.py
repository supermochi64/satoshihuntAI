"""Apply the v4 verifier: (1) reality check on named people across genres and eras, (2) rank every pre-Nov-2008 profile against Satoshi.
Loads the projected profiles written by 142 (backend_minch<k>.pt); all scoring on the GPU (or CPU threads if the GPU is busy).
  named test : query = one named profile (e.g. Finney's 2009-11 forum posts); target = another profile of the same person (other genre or era),
               hidden in the full pool of that genre (comment sites for forum/comment/blog text, Usenet + lists for e-mail). Rank of the target.
  Satoshi    : forum profile vs Slashdot / Reddit / Hacker News (pre Nov 2008); e-mail profile vs Usenet / lists (pre Nov 2008); and the two crossed.
usage: PYTHONPATH=<usb libs> python 143_apply.py [MINCH]  -> analysis/results/verifier_v4/named_tests.json, satoshi_top.json"""
import importlib.util, json, os, sys
from pathlib import Path
import numpy as np, torch
sp = importlib.util.spec_from_file_location("b142", Path(__file__).parent / "142_backend.py"); sys.argv_saved = sys.argv; B = importlib.util.module_from_spec(sp); sys.modules["b142"] = B
_argv = sys.argv; sys.argv = [_argv[0], "apply"]; sp.loader.exec_module(B); sys.argv = _argv
DEV = B.DEV; OUT = B.OUT; minch = int(sys.argv[1]) if len(sys.argv) > 1 else 5
BTAG = os.environ.get("BACKEND_TAG", ""); Z = torch.load(B.VIEWS / f"backend_minch{minch}{BTAG}.pt", weights_only=False)      # BACKEND_TAG=_v11n: backend with the style-embedding view N
Y = {k: v.float().to(DEV) for k, v in Z["Y"].items()}; models = {k: tuple(t.to(DEV) for t in m) for k, m in Z["models"].items()}
venue, author, era, n, ident = Z["venue"], Z["author"], Z["era"], Z["n"], Z["ident"]; NT = {k: torch.from_numpy(v).to(DEV) for k, v in Z["nv"].items()}; WL = float(os.environ.get("WL", "0.3")); FUSE = {k: (WL if k == "L" else (2.0 - WL if k == "S" else 1.0)) for k in Y}   # layout weight; syntax gets 2 - WL (named check: top-1 best at 0.6, top-10 best at 0.15-0.3; inside one venue 0.75-1.0)


class Dlite: pass
D = Dlite(); D.ident = ident; D.n = n; D.nv = Z["nv"]
COMMENT = np.isin(venue, ["slashdot", "reddit", "hn"]); MAIL = np.isin(venue, ["usenet", "lists", "usenet2", "lists2"]); PRE = era <= 2
rng = np.random.default_rng(0)


_pc = {}
def pool_cache(name, pool_mask, coh_mask):
    """merged pool + per-view target-side normalisation statistics (computed once per pool / cohort pair)"""
    if name not in _pc:
        up, Yp, npl = B.merge_profiles(D, Y, pool_mask); ci = torch.from_numpy(rng.choice(len(up), min(3000, len(up)), replace=False)).to(DEV)
        cq = torch.from_numpy(rng.choice(np.flatnonzero(coh_mask), min(3000, int(coh_mask.sum())), replace=False)).to(DEV); st = {}
        for k in Y:
            psi, s_, e = models[k]; Sp = B.plda_scores(Yp[k], npl[k], Y[k][cq], NT[k][cq], psi, s_, e); tp = torch.topk(Sp, min(200, Sp.shape[1]), dim=1).values; st[k] = (tp.mean(1), tp.std(1) + 1e-6)
        _pc[name] = (up, Yp, npl, ci, cq, st)
    return _pc[name]


def fused(q, name, pool_mask, coh_mask, target=None):
    """AS-normalised S+L score of profile row q against the cached pool; optionally also against one extra target row (same normalisation)"""
    up, Yp, npl, ci, cq, st = pool_cache(name, pool_mask, coh_mask); qi = torch.as_tensor([q], device=DEV); tot = 0; tt = 0
    for k in Y:
        psi, s_, e = models[k]; S = B.plda_scores(Y[k][qi], NT[k][qi], Yp[k], npl[k], psi, s_, e); tq = torch.topk(S[:, ci], min(200, len(ci)), dim=1).values; mq, sq = tq.mean(), tq.std() + 1e-6
        tot = tot + FUSE[k] * 0.5 * ((S[0] - mq) / sq + (S[0] - st[k][0]) / st[k][1])
        if target is not None:
            ti = torch.as_tensor([target], device=DEV); x = B.plda_scores(Y[k][qi], NT[k][qi], Y[k][ti], NT[k][ti], psi, s_, e)[0, 0]
            tp = torch.topk(B.plda_scores(Y[k][ti], NT[k][ti], Y[k][cq], NT[k][cq], psi, s_, e), min(200, len(cq)), dim=1).values; tt = tt + FUSE[k] * 0.5 * ((x - mq) / sq + (x - tp.mean()) / (tp.std() + 1e-6))
    W = sum(FUSE[k] for k in Y); return tot / W, up, (float(tt) / W if target is not None else None)


genre = lambda a: a.split("|")[-1]
mailish = lambda g: g in ("email", "essay", "x")
named = np.flatnonzero(venue == "named"); res = []
by = {}
for i in named: by.setdefault(author[i].split("|")[0], []).append(i)
for who, rows in by.items():
    if len(rows) < 2 or who.startswith("bt:"): continue
    for q in rows:
        for t in rows:
            if q == t or not (era[t] <= era[q]): continue
            gq, gt = genre(author[q]), genre(author[t])
            if era[t] == era[q] and gq == gt: continue
            pm, cm = mailish(gt), mailish(gq); sc, up, st_ = fused(q, f"{pm}{cm}", (MAIL if pm else COMMENT) & PRE, (MAIL if cm else COMMENT) & (era == 3), target=t)
            res.append({"who": who, "query": f"{gq}:{era[q]}", "target": f"{gt}:{era[t]}", "same_genre": gq == gt, "pool": int(len(up)) + 1, "rank": int((sc > st_).sum()) + 1, "score": round(st_, 2),
                        "best_other": round(float(sc.max()), 2), "n_q": int(n[q]), "n_t": int(n[t])})
json.dump(res, open(OUT / f"named_tests{BTAG}.json", "w"), indent=1)
def summ(rows, lab):
    if not rows: return
    r = np.array([x["rank"] for x in rows]); pools = np.array([x["pool"] for x in rows])
    print(f"{lab}: tests {len(r)} | median rank {int(np.median(r))} | top1 {np.mean(r <= 1):.2f} top10 {np.mean(r <= 10):.2f} top100 {np.mean(r <= 100):.2f} top1% {np.mean(r <= pools // 100):.2f}", flush=True)
real = [x for x in res if not x["who"].startswith("SATOSHI")]
summ([x for x in real if x["same_genre"]], "named, same genre, different era"); summ([x for x in real if not x["same_genre"]], "named, different genre")
for x in sorted(res, key=lambda x: (x["who"], x["query"], x["target"])): print("  ", x["who"][:22], x["query"], "->", x["target"], "rank", x["rank"], "of", x["pool"], "score", x["score"], "best other", x["best_other"], "chunks", x["n_q"], x["n_t"], flush=True)

# ---------------- Satoshi
top = {}
for qname, pool_mask, coh in (("forum", COMMENT & PRE, COMMENT & (era == 3)), ("email", MAIL & PRE, MAIL & (era == 3)), ("forum", MAIL & PRE, COMMENT & (era == 3)), ("email", COMMENT & PRE, MAIL & (era == 3))):
    q = [i for i in named if author[i] == f"SATOSHI|{qname}"]
    if not q: continue
    pm = bool(pool_mask[MAIL].any()); key = f"satoshi_{qname}_vs_{'usenet_lists' if pm else 'comment_sites'}"
    sc, up, _ = fused(q[0], f"{pm}{qname == 'email'}", pool_mask, coh); o = torch.argsort(sc, descending=True)[:int(os.environ.get('TOPN', '300'))].cpu().numpy(); first = {}
    for i in np.flatnonzero(pool_mask): first.setdefault(int(ident[i]), i)
    top[key] = [{"venue": str(venue[first[int(up[j])]]), "author": author[first[int(up[j])]], "score": round(float(sc[j]), 2)} for j in o]
    print(f"{key}: pool {len(up)} | best {float(sc.max()):.2f} second {float(torch.topk(sc, 2).values[1]):.2f} | pool median {float(sc.median()):.2f} 99.9th pct {float(torch.quantile(sc[torch.randperm(len(sc), device=sc.device)[:100000]], 0.999)):.2f}", flush=True)
    for r in top[key][:12]: print("    ", r, flush=True)
if not BTAG: json.dump(top, open(OUT / "satoshi_top.json", "w"), indent=1)
json.dump(top, open(OUT / f"satoshi_top_wl{WL}{BTAG}.json", "w"), indent=1)

# ---------------- empirical null (NULLCAL=1): what is the highest score a query reaches against a pool that cannot contain its author's own genre profile?
# queries = big era-3 profiles of the other genre family (e-mail-like vs comment pool, comment-like vs mail pool); own identity removed from the pool scores.
if os.environ.get("NULLCAL"):
    nul = {}
    for lab, qmask, pool_mask, coh, cname in (("mail query vs comment pool", MAIL & (era == 3), COMMENT & PRE, MAIL & (era == 3), "FalseTrue"), ("comment query vs mail pool", COMMENT & (era == 3), MAIL & PRE, COMMENT & (era == 3), "TrueFalse")):
        qs = np.flatnonzero(qmask & (n >= 20)); qs = rng.choice(qs, min(800, len(qs)), replace=False); mx = []; sec = []
        for q in qs:
            sc, up, _ = fused(int(q), cname, pool_mask, coh); sc = sc.clone(); sc[torch.from_numpy(up == ident[q]).to(DEV)] = -1e9; t2 = torch.topk(sc, 2).values; mx.append(float(t2[0])); sec.append(float(t2[0] - t2[1]))
        mx = np.array(mx); sec = np.array(sec); nul[lab] = {"n": len(mx), "max_score_quantiles_50_90_95_99_max": [round(float(x), 2) for x in np.quantile(mx, [.5, .9, .95, .99, 1])], "gap_to_second_quantiles_50_90_95_99_max": [round(float(x), 2) for x in np.quantile(sec, [.5, .9, .95, .99, 1])], "max_scores": [round(float(x), 2) for x in mx], "gaps": [round(float(x), 2) for x in sec]}
        print("NULL", lab, "| queries", len(mx), "| best-stranger score q50/q90/q95/q99/max", nul[lab]["max_score_quantiles_50_90_95_99_max"], "| gap first-second", nul[lab]["gap_to_second_quantiles_50_90_95_99_max"], flush=True)
    json.dump(nul, open(OUT / f"null_wl{WL}.json", "w"))

# ---------------- BitcoinTalk venue (figshare dump): Satoshi's forum account as an ordinary member of a real forum population
BT = venue == "btalk"
if BT.any():
    sat = [i for i in np.flatnonzero(BT) if author[i].lower() == "satoshi"]; bt_out = {}
    if sat:
        q = sat[0]; print(f"\nBTALK satoshi profile: chunks {int(n[q])} | forum population {int(BT.sum())} profiles", flush=True)
        # sanity: our own copies of Satoshi's text must find the forum account among all forum members, and vice versa
        for qname in ("forum", "email"):
            qq = [i for i in named if author[i] == f"SATOSHI|{qname}"]
            if qq:
                sc, up, _ = fused(qq[0], f"btpool_{qname}", BT, (MAIL if qname == "email" else BT) & (era == 3)); own = float(sc[torch.from_numpy(up == ident[q]).to(DEV)][0]); print(f"  SATOSHI|{qname} (own corpus) -> forum population: rank {int((sc > own).sum()) + 1} of {len(up)} | score {own:.2f} | best other {float(sc[torch.from_numpy(up != ident[q]).to(DEV)].max()):.2f}", flush=True)
                fi = {}
                for i in np.flatnonzero(BT): fi.setdefault(int(ident[i]), i)
                print("      top forum members:", [(author[fi[int(up[j])]], round(float(sc[j]), 2)) for j in torch.argsort(sc, descending=True)[:8].cpu().numpy()], flush=True)
        for lab, pool_mask, cname in (("comment sites pre-Nov-2008", COMMENT & PRE, "bt_c"), ("usenet + lists pre-Nov-2008", MAIL & PRE, "bt_m")):
            sc, up, _ = fused(q, cname, pool_mask, BT); o = torch.argsort(sc, descending=True)[:int(os.environ.get('TOPN', '300'))].cpu().numpy(); first = {}
            for i in np.flatnonzero(pool_mask): first.setdefault(int(ident[i]), i)
            bt_out[lab] = [{"venue": str(venue[first[int(up[j])]]), "author": author[first[int(up[j])]], "score": round(float(sc[j]), 2)} for j in o]
            t2 = torch.topk(sc, 2).values; print(f"  satoshi (forum account) vs {lab}: pool {len(up)} | best {float(t2[0]):.2f} second {float(t2[1]):.2f} gap {float(t2[0] - t2[1]):.2f}", flush=True)
            for r in bt_out[lab][:10]: print("      ", r, flush=True)
            # null: every other sizeable forum member against the same pool, own identity removed
            if os.environ.get("BT_NONULL"): continue
            qs = [i for i in np.flatnonzero(BT & (n >= 10)) if i != q]; mx = []; gp = []; pos = {int(u): j for j, u in enumerate(up)}; hit = []
            for i in qs:
                s2, _, _ = fused(int(i), cname, pool_mask, BT); j = pos.get(int(ident[i]))
                if j is not None: hit.append((author[i], int((s2 > s2[j]).sum()) + 1, round(float(s2[j]), 2))); s2 = s2.clone(); s2[j] = -1e9
                t = torch.topk(s2, 2).values; mx.append(float(t[0])); gp.append(float(t[0] - t[1]))
            mx = np.array(mx); gp = np.array(gp); sb = float(t2[0]); sg = float(t2[0] - t2[1])
            print(f"      NULL {len(mx)} other forum members: best-stranger q50/q90/q95/q99/max {[round(float(x), 2) for x in np.quantile(mx, [.5, .9, .95, .99, 1])]} | gap q50/q90/q95/q99 {[round(float(x), 2) for x in np.quantile(gp, [.5, .9, .95, .99])]}", flush=True)
            print(f"      Satoshi's best score is exceeded by {float((mx >= sb).mean()) * 100:.1f} % of forum members; his gap by {float((gp >= sg).mean()) * 100:.1f} %", flush=True)
            if hit:
                r = np.array([h[1] for h in hit]); print(f"      forum members with a linked profile in this pool: {len(hit)} | rank 1: {np.mean(r <= 1):.2f} top10 {np.mean(r <= 10):.2f} top1% {np.mean(r <= len(up) // 100):.2f} | true-pair score median {np.median([h[2] for h in hit]):.2f}", flush=True)
        json.dump(bt_out, open(OUT / f"satoshi_btalk_top_wl{WL}{BTAG}.json", "w"), indent=1)

# ---------------- null for "e-mail text -> forum population" (BT_MAILNULL=1): how high does an unrelated post-2008 e-mail writer score against his best forum member?
if os.environ.get("BT_MAILNULL") and BT.any():
    qs = np.flatnonzero(MAIL & (era == 3) & (n >= 15)); qs = rng.choice(qs, min(600, len(qs)), replace=False); mx = []; gp = []
    for i in qs:
        s2, up2, _ = fused(int(i), "btpool_email", BT, MAIL & (era == 3)); s2 = s2.clone(); s2[torch.from_numpy(up2 == ident[i]).to(DEV)] = -1e9; t = torch.topk(s2, 2).values; mx.append(float(t[0])); gp.append(float(t[0] - t[1]))
    print(f"NULL e-mail writer -> forum population ({len(mx)} queries): best member q50/q90/q95/q99/max {[round(float(x), 2) for x in np.quantile(mx, [.5, .9, .95, .99, 1])]} | gap q50/q90/q95/q99 {[round(float(x), 2) for x in np.quantile(gp, [.5, .9, .95, .99])]}", flush=True)

# ---------------- reverse probe (PROBE=substring): each profile of a lead as the QUERY against the forum population - where does Satoshi's account rank?
if os.environ.get("PROBE") and BT.any():
    sub = os.environ["PROBE"].lower(); fi = {}
    for i in np.flatnonzero(BT): fi.setdefault(int(ident[i]), i)
    sid = [int(ident[i]) for i in np.flatnonzero(BT) if author[i].lower() == "satoshi"][0]
    for i in [i for i in range(len(author)) if sub in author[i].lower() and venue[i] != "btalk"]:
        coh_i = (MAIL & PRE) if venue[i] == "named" else np.isin(venue, [venue[i]])
        sc, up, _ = fused(int(i), "probe_" + str(venue[i]), BT, coh_i); j = int(np.flatnonzero(up == sid)[0]); o = torch.argsort(sc, descending=True)[:6].cpu().numpy()
        for qlab, qrow in [("forum account", sat[0])] + [("own corpus " + author[x].split("|")[1], x) for x in named if author[x].startswith("SATOSHI|") and author[x].split("|")[1] in ("forum", "email")]:
            is_mail = bool(MAIL[i]) or (venue[i] == "named" and author[i].endswith("|email")); pm_ = (MAIL if is_mail else COMMENT) & PRE; em_ = qlab.endswith("email")
            cn_ = ("bt_m" if is_mail else "bt_c") if qlab == "forum account" else f"{is_mail}{em_}"; coh_ = BT if qlab == "forum account" else ((MAIL if em_ else COMMENT) & (era == 3))
            fsc, fup, ft = fused(int(qrow), cn_, pm_, coh_, target=int(i)); print(f"PROBE forward: Satoshi {qlab} vs {len(fup)} pre-Nov-2008 {'mail' if is_mail else 'comment-site'} profiles + this one: {author[i]} era {era[i]} scores {ft:.2f} -> rank {int((fsc > ft).sum()) + 1} (pool best {float(fsc.max()):.2f})", flush=True)
        print(f"PROBE {venue[i]} {author[i]} era {era[i]} chunks {int(n[i])} -> forum population {len(up)}: satoshi rank {int((sc > sc[j]).sum()) + 1} score {float(sc[j]):.2f} | top {[(author[fi[int(up[x])]], round(float(sc[x]), 2)) for x in o]}", flush=True)
    if os.environ.get("PROBE_NULL"):                              # hubness check: how often does Satoshi's account rank this high for unrelated writers of the same venues and size?
        for v, lo, hi in (("usenet", 5, 8), ("lists2", 5, 10)):
            qs = np.flatnonzero((venue == v) & PRE & (n >= lo) & (n <= hi)); qs = rng.choice(qs, min(1500, len(qs)), replace=False); rk = []; scs = []
            for i in qs:
                sc, up, _ = fused(int(i), "probe_" + v, BT, np.isin(venue, [v])); j = int(np.flatnonzero(up == sid)[0]); rk.append(int((sc > sc[j]).sum()) + 1); scs.append(float(sc[j]))
            rk = np.array(rk); scs = np.array(scs)
            print(f"PROBE NULL {v} ({len(rk)} unrelated profiles, {lo}-{hi} chunks): satoshi rank 1 in {np.mean(rk <= 1) * 100:.2f} % | top 5 in {np.mean(rk <= 5) * 100:.2f} % | top 50 in {np.mean(rk <= 50) * 100:.2f} % | top 80 in {np.mean(rk <= 80) * 100:.2f} % | median rank {int(np.median(rk))} | satoshi score q50/q95/q99/max {[round(float(x), 2) for x in np.quantile(scs, [.5, .95, .99, 1])]}", flush=True)
    if os.environ.get("PROBE_MUTUAL"):                            # the right null for "mutual nearest neighbours": take other forum members, find each one's best pre-2009 Usenet/list match, and ask where the member ranks for that match
        pm = MAIL & PRE; rows_of = {}
        for i in np.flatnonzero(pm): rows_of.setdefault(int(ident[i]), []).append(i)
        qs = [i for i in np.flatnonzero(BT & (n >= 10)) if author[i].lower() != "satoshi"]; qs = rng.choice(qs, min(500, len(qs)), replace=False); rr = []; fs = []; rs = []
        for i in qs:
            sc, up, _ = fused(int(i), "bt_m", pm, BT); j = int(torch.argmax(sc)); y = max(rows_of[int(up[j])], key=lambda r: n[r])
            s2, up2, _ = fused(int(y), "probe_" + str(venue[y]), BT, np.isin(venue, [venue[y]])); k = np.flatnonzero(up2 == ident[i])
            if len(k): rr.append(int((s2 > s2[int(k[0])]).sum()) + 1); fs.append(float(sc[j])); rs.append(float(s2[int(k[0])]))
        rr = np.array(rr); fs = np.array(fs); rs = np.array(rs)
        print(f"PROBE MUTUAL ({len(rr)} forum members, each with his best pre-2009 mail match): member is rank 1 for that match in {np.mean(rr <= 1) * 100:.1f} % | top 5 in {np.mean(rr <= 5) * 100:.1f} % | median reverse rank {int(np.median(rr))} | reverse score q50/q90/q95/q99 {[round(float(x), 2) for x in np.quantile(rs, [.5, .9, .95, .99])]}", flush=True)
        hi = fs >= np.quantile(fs, 0.9); print(f"   among the 10 % with the highest forward score (>= {np.quantile(fs, 0.9):.2f}): rank 1 in {np.mean(rr[hi] <= 1) * 100:.1f} % | top 5 in {np.mean(rr[hi] <= 5) * 100:.1f} % | reverse score median {np.median(rs[hi]):.2f}", flush=True)


# ---------------- shortlist battery (PROBE_FILE=json list of [venue, author]): every profile of every shortlisted account, forward from Satoshi's three query profiles and reverse
if os.environ.get("PROBE_FILE") and BT.any():
    want = {tuple(x) for x in json.load(open(os.environ["PROBE_FILE"]))}; sid = [int(ident[i]) for i in np.flatnonzero(BT) if author[i].lower() == "satoshi"][0]; satrow = [i for i in np.flatnonzero(BT) if author[i].lower() == "satoshi"][0]
    qrows = {"forum_account": int(satrow)}
    for x in named:
        if author[x] in ("SATOSHI|forum", "SATOSHI|email"): qrows["own_" + author[x].split("|")[1]] = int(x)
    with open(OUT / f"shortlist_probe_wl{WL}.jsonl", "w") as fo:
        for i in range(len(author)):
            if (str(venue[i]), author[i]) not in want: continue
            mail = bool(MAIL[i]) or venue[i] in ("usenet2", "lists2"); pool = (MAIL if mail else COMMENT) & PRE; rec = {"venue": str(venue[i]), "author": author[i], "era": int(era[i]), "chunks": int(n[i])}
            for ql, qr in qrows.items():
                em = ql == "own_email"; cname = "bt_m" if (ql == "forum_account" and mail) else "bt_c" if ql == "forum_account" else f"{mail}{em}"; coh = BT if ql == "forum_account" else ((MAIL if em else COMMENT) & (era == 3))
                fsc, fup, ft = fused(qr, cname, pool, coh, target=int(i)); rec["fwd_" + ql] = [round(ft, 2), int((fsc > ft).sum()) + 1, int(len(fup))]
            sc, up, _ = fused(int(i), "probe_" + str(venue[i]), BT, np.isin(venue, [venue[i]])); j = int(np.flatnonzero(up == sid)[0]); rec["rev"] = [round(float(sc[j]), 2), int((sc > sc[j]).sum()) + 1, int(len(up))]
            fo.write(json.dumps(rec) + "\n"); fo.flush()
    print("shortlist probe written", flush=True)


# ---------------- pairs for the fit model (FITDUMP=1): held-out people's 2009-12 profile vs their own earlier profile, the hardest stranger and two random strangers
if os.environ.get("FITDUMP"):
    r2 = np.random.default_rng(123); split = Z["split"]
    with open(OUT / f"fit_pairs_wl{WL}.jsonl", "w") as fo:
        for fam, FM in (("comment", COMMENT), ("mail", MAIL)):
            pool = FM & PRE; up, Yp, npl, ci, cq, st = pool_cache("fit_" + fam, pool, FM & (era == 3)); pos = {int(u): j for j, u in enumerate(up)}; rows_of = {}
            for i in np.flatnonzero(pool): rows_of.setdefault(int(ident[i]), []).append(int(i))
            qs = np.array([i for i in np.flatnonzero(FM & (era == 3) & (split >= 1) & (n >= 5)) if int(ident[i]) in pos]); qs = r2.choice(qs, min(1800, len(qs)), replace=False); big = lambda u: max(rows_of[int(u)], key=lambda r: n[r])
            for q in qs:
                sc, _, _ = fused(int(q), "fit_" + fam, pool, FM & (era == 3)); j = pos[int(ident[q])]; own = float(sc[j]); s2 = sc.clone(); s2[j] = -1e9; h = int(torch.argmax(s2)); rnd = [int(x) for x in r2.choice(len(up), 2, replace=False) if int(x) != j]
                key = lambda r: [str(venue[r]), author[r], int(era[r])]
                fo.write(json.dumps({"fam": fam, "q": key(int(q)), "t": key(big(up[j])), "t_score": round(own, 3), "t_rank": int((sc > own).sum()) + 1, "hard": key(big(up[h])), "hard_score": round(float(sc[h]), 3),
                                     "rand": [[key(big(up[x])), round(float(sc[x]), 3)] for x in rnd]}) + "\n")
    print("fit pairs written", flush=True)


# ---------------- v10: Satoshi inside his own venue (cryptography + cypherpunks lists, where he is the ordinary member 'satoshi-list') and against Stack Overflow 2008-12
def _toplist(sc, up, pool_mask, k):
    first = {}
    for i in np.flatnonzero(pool_mask): first.setdefault(int(ident[i]), i)
    return [{"venue": str(venue[first[int(up[j])]]), "author": author[first[int(up[j])]], "score": round(float(sc[j]), 2)} for j in torch.argsort(sc, descending=True)[:k].cpu().numpy()]
def _null(qs, cname, pool_mask, coh, lab, sb, sg):
    """every query row against the pool with its own identity removed: best-stranger score and gap; true-pair rank where the identity has a pool profile"""
    mx = []; gp = []; hit = []; ts = []; up0 = None
    for i in qs:
        s2, up0, _ = fused(int(i), cname, pool_mask, coh); own = torch.from_numpy(up0 == ident[i]).to(DEV)
        if own.any(): hit.append(int((s2 > s2[own][0]).sum()) + 1); ts.append(float(s2[own][0])); s2 = s2.clone(); s2[own] = -1e9
        t = torch.topk(s2, 2).values; mx.append(float(t[0])); gp.append(float(t[0] - t[1]))
    mx = np.array(mx); gp = np.array(gp); msg = f"      NULL {lab} ({len(mx)} queries): best-stranger q50/q90/q95/q99/max {[round(float(x), 2) for x in np.quantile(mx, [.5, .9, .95, .99, 1])]} | Satoshi's best ({sb:.2f}) exceeded by {float((mx >= sb).mean()) * 100:.1f} % | his gap ({sg:.2f}) by {float((gp >= sg).mean()) * 100:.1f} %"
    if hit: r = np.array(hit); msg += f" | queries with an own pool profile: {len(r)}, rank 1 {np.mean(r <= 1):.2f}, top10 {np.mean(r <= 10):.2f}, top 1 % {np.mean(r <= max(len(up0) // 100, 1)):.2f}"
    print(msg, flush=True); return {"n": len(mx), "best_q": [float(x) for x in np.quantile(mx, [.5, .9, .95, .99, 1])], "exceed_best": float((mx >= sb).mean()), "exceed_gap": float((gp >= sg).mean()), "true_scores": [round(x, 3) for x in ts], "true_ranks": hit, "best_stranger_scores": [round(float(x), 3) for x in mx]}
CR = venue == "crypto"; SO = venue == "so"; v10 = {}; SCV = {}; TOPN = int(os.environ.get("TOPN", "300")); BTm = venue == "btalk"
Q = {"list member": [i for i in np.flatnonzero(CR) if author[i] == "satoshi-list"], "own e-mail corpus": [i for i in named if author[i] == "SATOSHI|email"], "own forum corpus": [i for i in named if author[i] == "SATOSHI|forum"],
     "forum account": [i for i in np.flatnonzero(BTm) if author[i].lower() == "satoshi"]}
COH = {"list member": CR, "own e-mail corpus": MAIL & (era == 3), "own forum corpus": COMMENT & (era == 3), "forum account": BTm}
for plab, pool_mask in (("cryptography + cypherpunks lists before Nov 2008", CR & PRE), ("cryptography + cypherpunks lists Nov 2008-2012 (his contemporaries)", CR & (era == 3) & (np.array(author) != "satoshi-list")), ("Stack Overflow 2008-12", SO & (era <= 3))):
    if not pool_mask.any(): continue
    print(f"\nV10 pool: {plab}", flush=True)
    for qlab, qr in Q.items():
        if not qr: continue
        cname = f"v10_{plab[:5]}{len(plab)}_{qlab}"; sc, up, _ = fused(qr[0], cname, pool_mask, COH[qlab]); t2 = torch.topk(sc, 2).values; SCV[f"{qlab} -> {plab}"] = sc.cpu().numpy().astype(np.float32); rowsout = _toplist(sc, up, pool_mask, TOPN); v10[f"{qlab} -> {plab}"] = rowsout
        print(f"  Satoshi ({qlab}, {int(n[qr[0]])} chunks) vs {len(up)} profiles: best {float(t2[0]):.2f} second {float(t2[1]):.2f} gap {float(t2[0] - t2[1]):.2f} | pool median {float(sc.median()):.2f}", flush=True)
        for r in rowsout[:12]: print("      ", r, flush=True)
        if os.environ.get("BT_NONULL"): continue
        if qlab == "list member": qs = [i for i in np.flatnonzero(CR & (era >= 2) & (n >= 4)) if author[i] != "satoshi-list"]; nl = "other list members 2005-12"
        elif qlab == "forum account": qs = [i for i in np.flatnonzero(BTm & (n >= 10)) if author[i].lower() != "satoshi"]; qs = list(rng.choice(qs, min(600, len(qs)), replace=False)); nl = "other forum members"
        else: continue
        v10[f"null: {qlab} -> {plab}"] = _null(qs, cname, pool_mask, COH[qlab], nl, float(t2[0]), float(t2[0] - t2[1]))
if v10: json.dump(v10, open(OUT / f"satoshi_v10_wl{WL}{BTAG}.json", "w"), indent=1)

# ---------------- v10 calibration material for likelihood ratios: Satoshi's complete score vectors over the classic pools, and true-pair scores under matching conditions
if os.environ.get("LRDUMP"):
    cal = {}
    for key, qlab, pool_mask, coh, cname in (("forum account -> comment sites pre", "forum account", COMMENT & PRE, BTm, "bt_c"), ("forum account -> usenet+lists pre", "forum account", MAIL & PRE, BTm, "bt_m"),
                                             ("own e-mail corpus -> usenet+lists pre", "own e-mail corpus", MAIL & PRE, MAIL & (era == 3), "TrueTrue"), ("own e-mail corpus -> comment sites pre", "own e-mail corpus", COMMENT & PRE, MAIL & (era == 3), "FalseTrue")):
        if Q[qlab]: sc, up, _ = fused(Q[qlab][0], cname, pool_mask, coh); SCV[key] = sc.cpu().numpy().astype(np.float32)
    R2 = np.isin(venue, ["reddit2", "hn2"]); split = Z["split"]
    for lab, qmask, pool_mask, coh, cname in (("forum member -> own 2011-14 comment profile (cross-venue true pairs)", BTm & (n >= 5), R2, BTm, "lr_bt_r2"), ("forum member -> own comment-site profile, any year", BTm & (n >= 5), COMMENT, BTm, "lr_bt_c"),
                                              ("mail writer 2009-12 -> own earlier mail profile (in-family true pairs)", MAIL & (era == 3) & (n >= 5) & (split >= 1), MAIL & PRE, MAIL & (era == 3), "lr_m"),
                                              ("comment writer 2009-12 -> own earlier comment profile (in-family true pairs)", COMMENT & (era == 3) & (n >= 5) & (split >= 1), COMMENT & PRE, COMMENT & (era == 3), "lr_c")):
        ids_pool = set(ident[pool_mask].tolist()); qs = [i for i in np.flatnonzero(qmask) if int(ident[i]) in ids_pool and split[i] >= 1 and author[i].lower() != "satoshi"]; qs = list(rng.choice(qs, min(500, len(qs)), replace=False)) if len(qs) else []
        if qs: cal[lab] = _null(qs, cname, pool_mask, coh, lab, 0.0, 0.0)
    np.savez(OUT / f"lr_scores_wl{WL}.npz", **{k.replace("/", "_"): v for k, v in SCV.items()}); json.dump(cal, open(OUT / f"lr_cal_wl{WL}.json", "w")); print("LR calibration material written", flush=True)


# ---------------- DUALNULL=1: how consistent are two corpora of ONE person about strangers?  People with profiles on two venues (e.g. Reddit and HN, or the forum and Reddit) and
# none on Slashdot are scored, corpus by corpus, against the Slashdot pool.  If the same stranger tops both lists for them as well, "top of both of Satoshi's lists" is no evidence.
if os.environ.get("DUALNULL"):
    SD = (venue == "slashdot") & PRE; sd_ids = set(ident[venue == "slashdot"].tolist()); byid = {}
    for i in np.flatnonzero(np.isin(venue, ["reddit", "hn", "btalk", "reddit2", "hn2"]) & (n >= 5)): byid.setdefault(int(ident[i]), {}).setdefault(str(venue[i]).rstrip("2"), i)
    duo = [(d_["btalk"], d_.get("reddit", d_.get("hn"))) if "btalk" in d_ else (d_["reddit"], d_["hn"]) for k_, d_ in byid.items() if k_ not in sd_ids and len(d_) >= 2 and author[next(iter(d_.values()))].lower() != "satoshi"]
    duo = [duo[i] for i in rng.choice(len(duo), min(400, len(duo)), replace=False)]; mm = []; r1in2 = []; cor = []
    for a_, b_ in duo:
        sa, up_, _ = fused(int(a_), "dual_" + str(venue[a_]), SD, venue == venue[a_]); sb, _, _ = fused(int(b_), "dual_" + str(venue[b_]), SD, venue == venue[b_])
        ra = torch.argsort(torch.argsort(sa, descending=True)) + 1; rb = torch.argsort(torch.argsort(sb, descending=True)) + 1; mm.append(int(torch.maximum(ra, rb).min())); r1in2.append(int(rb[torch.argmax(sa)])); cor.append(float(torch.corrcoef(torch.stack([sa, sb]))[0, 1]))
    mm = np.array(mm); r1 = np.array(r1in2); out_ = {"pairs": len(mm), "pool": int(len(up_)), "best_joint_maxrank_quantiles_5_25_50_75": [float(x) for x in np.quantile(mm, [.05, .25, .5, .75])], "share_maxrank_le_2": float((mm <= 2).mean()), "share_maxrank_le_6": float((mm <= 6).mean()),
            "share_top1_of_A_in_top6_of_B": float((r1 <= 6).mean()), "share_top1_of_A_is_top1_of_B": float((r1 <= 1).mean()), "median_corr": float(np.median(cor))}
    print("DUALNULL", json.dumps(out_), flush=True); json.dump(out_, open(OUT / f"dualnull_wl{WL}.json", "w"))
    qa = Q["forum account"]; qb = Q["own e-mail corpus"]
    if qa and qb:
        sa, up_, _ = fused(qa[0], "dual_sat_f", SD, BTm); sb, _, _ = fused(qb[0], "dual_sat_e", SD, MAIL & (era == 3)); ra = torch.argsort(torch.argsort(sa, descending=True)) + 1; rb = torch.argsort(torch.argsort(sb, descending=True)) + 1; mx_ = torch.maximum(ra, rb); o_ = torch.argsort(mx_)[:6].cpu().numpy(); first = {}
        for i in np.flatnonzero(SD): first.setdefault(int(ident[i]), i)
        print("DUALNULL Satoshi forum account x e-mail corpus vs Slashdot pool: best joint max-rank", int(mx_.min()), "| top:", [(author[first[int(up_[j])]], int(ra[j]), int(rb[j])) for j in o_], "| top-1 of forum list has e-mail rank", int(rb[torch.argmax(sa)]), "| corr", round(float(torch.corrcoef(torch.stack([sa, sb]))[0, 1]), 3), flush=True)
