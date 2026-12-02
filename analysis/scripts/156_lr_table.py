"""Calibrated evidence table: turn verifier scores into likelihood ratios and posteriors, so 'is there a stand-out?' gets a number instead of a rank.

For every Satoshi ranking list (143 LRDUMP=1 -> lr_scores_wl*.npz = his score against EVERY profile of the pool; lr_cal_wl*.json = scores of known same-person pairs
scored by the same procedure, plus the v10 nulls):
    f0(s) = density of his scores over the pool (all but at most one profile are other people): kernel estimate, exponential tail above the 95th percentile
    f1(s) = density of true same-person scores under the closest matching condition (kernel estimate)
    LR(s) = f1(s) / f0(s)
    posterior(i) = (pi / N) * LR_i / ((pi / N) * sum_j LR_j + 1 - pi)      pi = prior that he is in this pool at all (0.5 shown; 0.1 and 0.9 in the JSON)
The table shows, per list, the leading accounts with LR and posterior, the LR a profile would need to reach 50 % / 95 %, and the share of true pairs that reach it
(= the power of this channel to produce a stand-out if he is in the pool).
usage: python 156_lr_table.py [WL]   (reads analysis/results/verifier_v4/; writes analysis/results/shortlist/lr_table_wl<WL>.{json,md})"""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; RES = ROOT / "analysis/results/verifier_v4"; OUT = ROOT / "analysis/results/shortlist"; WL = sys.argv[1] if len(sys.argv) > 1 else "0.3"
S = np.load(RES / f"lr_scores_wl{WL}.npz"); CAL = json.load(open(RES / f"lr_cal_wl{WL}.json")); V10 = json.load(open(RES / f"satoshi_v10_wl{WL}.json")); TOP = json.load(open(RES / f"satoshi_top_wl{WL}.json")); BT = json.load(open(RES / f"satoshi_btalk_top_wl{WL}.json"))
XV = "forum member -> own comment-site profile, any year"; X2 = "forum member -> own 2011-14 comment profile (cross-venue true pairs)"; IM = "mail writer 2009-12 -> own earlier mail profile (in-family true pairs)"; IC = "comment writer 2009-12 -> own earlier comment profile (in-family true pairs)"
cross = sorted(set(CAL.get(XV, {}).get("true_scores", []) + CAL.get(X2, {}).get("true_scores", [])))
NAMES = {"forum account -> comment sites pre": BT.get("comment sites pre-Nov-2008"), "forum account -> usenet+lists pre": BT.get("usenet + lists pre-Nov-2008"), "own e-mail corpus -> usenet+lists pre": TOP.get("satoshi_email_vs_usenet_lists"),
         "own e-mail corpus -> comment sites pre": TOP.get("satoshi_email_vs_comment_sites")}
H1 = {"forum account -> comment sites pre": ("cross-venue pairs (forum member -> own comment-site profile)", cross), "forum account -> usenet+lists pre": ("cross-venue pairs (forum -> comment site; no forum -> mail pairs exist)", cross),
      "own e-mail corpus -> usenet+lists pre": ("same-family pairs (mail 2009-12 -> own earlier mail; optimistic for him)", CAL.get(IM, {}).get("true_scores", [])), "own e-mail corpus -> comment sites pre": ("cross-venue pairs (forum -> comment site, borrowed)", cross)}
for k in S.files:
    if k not in NAMES: NAMES[k] = V10.get(k)
    if k not in H1:
        nk = "null: " + k
        if k.startswith("list member") and V10.get(nk, {}).get("true_scores"): H1[k] = ("same-venue pairs (list member 2005-12 -> own earlier list profile)", V10[nk]["true_scores"])
        elif "crypto" in k and k.startswith("own e-mail"): H1[k] = ("same-family mail pairs (optimistic)", CAL.get(IM, {}).get("true_scores", []))
        else: H1[k] = ("cross-venue pairs (forum -> comment site, borrowed)", cross)


def kde(x, pts, bw):
    x = np.asarray(x, float)[:, None]; pts = np.asarray(pts, float)[None, :]
    return np.exp(-0.5 * ((x - pts) / bw) ** 2).sum(1) / (pts.shape[1] * bw * np.sqrt(2 * np.pi))


def f0_fn(pool):
    """binned density smoothed with a 0.25-wide Gaussian (cheap for any pool size); exponential tail above the 95th percentile"""
    u = np.quantile(pool, 0.95); exc = pool[pool > u] - u; lam = 1.0 / max(exc.mean(), 1e-3); w = 0.05; edges = np.arange(pool.min() - 2, pool.max() + 2 + w, w); h = np.histogram(pool, edges)[0] / (len(pool) * w)
    g = np.exp(-0.5 * (np.arange(-20, 21) * w / 0.25) ** 2); g /= g.sum(); hs = np.convolve(h, g, mode="same"); mid = (edges[:-1] + edges[1:]) / 2
    def f(s):
        s = np.asarray(s, float); out = np.interp(s, mid, hs, left=0, right=0); hi = s > u; out[hi] = 0.05 * lam * np.exp(-lam * (s[hi] - u)); return np.maximum(out, 1e-300)
    return f


res = {}; md = [f"# Calibrated evidence table (layout weight {WL}; 0.0 = syntax only, the obfuscation-proof view)\n"]
for k in S.files:
    pool = S[k].astype(float); pool = pool[pool > -1e8]; N = len(pool); lab, tp = H1[k]; tp = np.array(tp, float)
    if len(tp) < 8: md.append(f"\n## {k}\nno calibration pairs available ({len(tp)}); skipped\n"); continue
    f0 = f0_fn(pool); f1 = lambda s: kde(s, tp, max(0.5, 1.06 * tp.std() * len(tp) ** -0.2)); LR = f1(pool) / f0(pool); meanLR = float(LR.mean()); o = np.argsort(-pool)[:15]; names = NAMES.get(k) or []
    post = lambda lr, pi: (pi / N) * lr / ((pi / N) * LR.sum() + 1 - pi)
    need = {p: p / (1 - p) * ((0.5 / N) * LR.sum() + 0.5) / (0.5 / N) for p in (0.5, 0.95)}                         # LR needed for posterior p at pi = 0.5 (others unchanged)
    lr_true = f1(tp) / f0(tp); power = {p: float((lr_true >= need[p]).mean()) for p in need}
    rows = []
    for r_, j in enumerate(o):
        nm = names[r_] if r_ < len(names) else {}; rows.append({"rank": r_ + 1, "venue": nm.get("venue"), "author": nm.get("author"), "score": round(float(pool[j]), 2), "LR": float(LR[j]), "posterior": {str(pi): float(post(LR[j], pi)) for pi in (0.1, 0.5, 0.9)}})
    res[k] = {"pool": N, "h1": lab, "true_pairs": len(tp), "true_score_q10_q50_q90": [float(x) for x in np.quantile(tp, [.1, .5, .9])], "pool_q50_q99_max": [float(x) for x in np.quantile(pool, [.5, .99, 1])], "mean_LR_over_pool": meanLR,
              "LR_needed": need, "share_of_true_pairs_reaching_it": power, "p_none_of_pool_given_prior_half": float(0.5 / ((0.5 / N) * LR.sum() + 0.5)), "top": rows}
    md += [f"\n## {k}", f"pool {N} profiles | same-person calibration: {lab}, {len(tp)} pairs, score q10/q50/q90 {np.quantile(tp, .1):.2f}/{np.quantile(tp, .5):.2f}/{np.quantile(tp, .9):.2f} | pool median {np.median(pool):.2f}, 99th pct {np.quantile(pool, .99):.2f}, max {pool.max():.2f}",
           f"LR needed for a 50 % posterior: {need[0.5]:,.0f} (reached by {power[0.5] * 100:.0f} % of true pairs) | for 95 %: {need[0.95]:,.0f} (reached by {power[0.95] * 100:.0f} %) | probability that he is none of the {N} (prior one half): {res[k]['p_none_of_pool_given_prior_half'] * 100:.0f} %\n",
           "| rank | account | score | LR | posterior (prior 0.5) |", "|---|---|---|---|---|"]
    for r in rows[:8]: md.append(f"| {r['rank']} | {r['venue']} `{str(r['author'])[:44]}` | {r['score']:.2f} | {r['LR']:,.1f} | {r['posterior']['0.5'] * 100:.2f} % |")
OUT.mkdir(parents=True, exist_ok=True); json.dump(res, open(OUT / f"lr_table_wl{WL}.json", "w"), indent=1); open(OUT / f"lr_table_wl{WL}.md", "w").write("\n".join(md) + "\n"); print("\n".join(md))


# ---------------- joint evidence: his forum account AND his e-mail corpus against the same pool (score vectors are aligned profile by profile)
def joint(ka, kb, title):
    if ka not in S.files or kb not in S.files or len(S[ka]) != len(S[kb]): return
    a, b = S[ka].astype(float), S[kb].astype(float); N = len(a); La = None; out = []; LL = []
    for k, x in ((ka, a), (kb, b)):
        lab, tp = H1[k]; tp = np.array(tp, float); f0 = f0_fn(x); LL.append(kde(x, tp, max(0.5, 1.06 * tp.std() * len(tp) ** -0.2)) / f0(x))
    L = LL[0] * LL[1]; na = {int(j): n_ for j, n_ in zip(np.argsort(-a)[:1500], NAMES.get(ka) or [])}; nb = {int(j): n_ for j, n_ in zip(np.argsort(-b)[:1500], NAMES.get(kb) or [])}
    post = (0.5 / N) * L / ((0.5 / N) * L.sum() + 0.5); o = np.argsort(-L)[:12]; r = float(np.corrcoef(a, b)[0, 1])
    md2 = [f"\n## JOINT: {title}", f"pool {N} | correlation of the two score vectors over the pool {r:.2f} | probability that he is none of them (prior one half): {0.5 / ((0.5 / N) * L.sum() + 0.5) * 100:.0f} %",
           f"(the two likelihood ratios are multiplied; strangers who merely resemble both corpora are in the denominator, so shared 'Satoshi-likeness' is accounted for under the null, but independence is assumed for a true match)\n",
           "| rank | account | forum-account score (rank) | e-mail score (rank) | joint LR | posterior (prior 0.5) |", "|---|---|---|---|---|---|"]
    ra = np.argsort(np.argsort(-a)) + 1; rb = np.argsort(np.argsort(-b)) + 1
    for j in o:
        nm = na.get(int(j)) or nb.get(int(j)) or {}; md2.append(f"| {len(md2) - 4} | {nm.get('venue')} `{str(nm.get('author'))[:44]}` | {a[j]:.2f} ({ra[j]}) | {b[j]:.2f} ({rb[j]}) | {L[j]:,.0f} | {post[j] * 100:.2f} % |")
        out.append({"venue": nm.get("venue"), "author": nm.get("author"), "forum": float(a[j]), "forum_rank": int(ra[j]), "email": float(b[j]), "email_rank": int(rb[j]), "LR": float(L[j]), "posterior": float(post[j])})
    res["JOINT " + title] = {"pool": N, "corr": r, "p_none": float(0.5 / ((0.5 / N) * L.sum() + 0.5)), "top": out}; print("\n".join(md2)); md.extend(md2)
joint("forum account -> comment sites pre", "own e-mail corpus -> comment sites pre", "comment sites before Nov 2008")
joint("forum account -> usenet+lists pre", "own e-mail corpus -> usenet+lists pre", "Usenet + mailing lists before Nov 2008")
joint("forum account -> cryptography + cypherpunks lists before Nov 2008", "list member -> cryptography + cypherpunks lists before Nov 2008", "cryptography + cypherpunks lists (forum account x list member)")
joint("forum account -> Stack Overflow 2008-12", "own e-mail corpus -> Stack Overflow 2008-12", "Stack Overflow 2008-12")
json.dump(res, open(OUT / f"lr_table_wl{WL}.json", "w"), indent=1); open(OUT / f"lr_table_wl{WL}.md", "w").write("\n".join(md) + "\n")
