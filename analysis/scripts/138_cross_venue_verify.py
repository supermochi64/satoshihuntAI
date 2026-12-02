"""Cross-venue verifier for e-mail-like text (mailing lists <-> Usenet), with per-venue standardisation and GPU scoring.
Why: 136 showed that a verifier trained inside one platform does not transfer to another.  Here the positives include the same e-mail address
seen on two venues, each profile is z-scored against ITS OWN venue population, and the honest test is cross-venue on held-out people.
Inputs: analysis/cache/stylefeat3/{usenet,lists,named}.npz (137).
  train: Usenet same-address early(<=Oct 2008) vs 2009-11 pairs + half of the list<->Usenet same-address pairs
  tests: (a) Usenet held-out cross-era  (b) list -> Usenet held-out cross-venue  (c) named people: list e-mail of one era vs another, searched in the full pool
  query: Satoshi's e-mails (standardised as list e-mail) against every Usenet and list profile from before Nov 2008.
usage: PYTHONPATH=<usb libs> python 138_cross_venue_verify.py [MINW] [KEEP_FAMS]  -> analysis/results/robust_verify/cross_venue*.json"""
import json, re, sys
from pathlib import Path
import numpy as np, torch
from sklearn.linear_model import LogisticRegression
ROOT = Path(__file__).resolve().parents[2]; C = ROOT / "analysis/cache/stylefeat3"; OUT = ROOT / "analysis/results/robust_verify"; OUT.mkdir(parents=True, exist_ok=True)
MINW = int(sys.argv[1]) if len(sys.argv) > 1 else 3000; KEEP = sys.argv[2] if len(sys.argv) > 2 else ""
rng = np.random.default_rng(5); DEV = "cuda" if torch.cuda.is_available() else "cpu"


def load(n):
    z = np.load(C / f"{n}.npz", allow_pickle=True); return [tuple(k.split("\t")) for k in z["keys"]], z["X"].astype(np.float64), list(z["names"]), np.array(z["fam"])
UK, UX, names, fam = load("usenet"); LK, LX, _, _ = load("lists"); NK, NX, _, _ = load("named")
nm = {n: i for i, n in enumerate(names)}; iW, iS, iP, iT = nm["WORDS"], nm["SENTS"], nm["PARS"], nm["TOKS"]; use = fam != "META"; F = fam[use]
sl = np.array([bool(re.fullmatch(r"sl\d+", n)) for n in names]); par = np.array([bool(re.fullmatch(r"par\d+", n)) for n in names]); sk = fam == "SKEL"
GM = np.array([(f in KEEP.split(",")) if KEEP else True for f in F], float); TAG = ("_" + KEEP.replace(",", "-")) if KEEP else ""
BAD = re.compile(r"^(nobody|anonymous|noreply|me@privacy|invalid|nospam|spam|none)|@(example|invalid|nospam|nowhere)")


def rates(M):
    M = np.atleast_2d(M); R = M / np.maximum(M[:, [iW]], 1)
    R[:, sl] = M[:, sl] / np.maximum(M[:, [iS]], 1); R[:, par] = M[:, par] / np.maximum(M[:, [iP]], 1); R[:, sk] = M[:, sk] / np.maximum(M[:, [iT]], 1)
    d, g = nm["dbl"], nm["sgl"]; R[:, d] = M[:, d] / np.maximum(M[:, d] + M[:, g], 1); R[:, g] = (M[:, d] + M[:, g]) / np.maximum(M[:, iW], 1)
    return np.sqrt(R[:, use]) * GM


def merge(keys, X, slots):
    d = {}
    for (a, s), x in zip(keys, X):
        if s in slots and not BAD.search(a): d[a] = d.get(a, 0) + x
    return {a: x for a, x in d.items() if x[iW] >= MINW}
U_early, U_late, U_all = merge(UK, UX, {"1", "2"}), merge(UK, UX, {"3"}), merge(UK, UX, {"1", "2", "3"})
L_early, L_all = merge(LK, LX, {"1", "2"}), merge(LK, LX, {"1", "2", "3"})
def stats(d):
    R = rates(np.stack(list(d.values()))); return R.mean(0), R.std(0) + 1e-6
mu_u, sd_u = stats(U_all); mu_l, sd_l = stats(L_all)
zu = lambda x: ((rates(x) - mu_u) / sd_u)[0]; zl = lambda x: ((rates(x) - mu_l) / sd_l)[0]
UE = sorted(U_early); ZUE = np.stack([zu(U_early[a]) for a in UE]); iu = {a: i for i, a in enumerate(UE)}
LE = sorted(L_early); ZLE = np.stack([zl(L_early[a]) for a in LE]); il = {a: i for i, a in enumerate(LE)}
# positives
era = [a for a in UE if a in U_late]; rng.shuffle(era); era_tr, era_te = era[: len(era) // 2], era[len(era) // 2:]
xv = [a for a in L_all if a in U_all]; rng.shuffle(xv); xv_tr, xv_te = xv[: len(xv) // 2], xv[len(xv) // 2:]
UA = sorted(U_all); ZUA = np.stack([zu(U_all[a]) for a in UA]); iua = {a: i for i, a in enumerate(UA)}
Xp, yp = [], []
def add(q, pool, j, nneg=8):
    Xp.append(np.abs(pool[j] - q)); yp.append(1)
    for k in rng.integers(0, len(pool), nneg):
        if k != j: Xp.append(np.abs(pool[k] - q)); yp.append(0)
for a in era_tr: add(zu(U_late[a]), ZUE, iu[a])
for a in xv_tr:
    for _ in range(4): add(zl(L_all[a]), ZUA, iua[a])                     # cross-venue pairs are few: weight them up
Xp = np.array(Xp); yp = np.array(yp)
FAMS = ["FW", "PUNC", "LEN", "SKEL", "CHOICE"]; fmask = {f: (F == f) for f in FAMS}
for i in np.where(rng.random(len(Xp)) < 0.4)[0]: Xp[i, fmask[FAMS[rng.integers(0, 5)]]] = 0
clf = LogisticRegression(C=0.05, max_iter=400, class_weight="balanced").fit(Xp, yp); w, b = clf.coef_[0], float(clf.intercept_[0])
tw = torch.tensor(w, dtype=torch.float32, device=DEV)


def score_many(Q, Z, bs=6):
    Zt = torch.tensor(Z, dtype=torch.float32, device=DEV); Qt = torch.tensor(np.asarray(Q), dtype=torch.float32, device=DEV); out = []
    for i in range(0, len(Qt), bs): out.append(((Zt[None] - Qt[i:i + bs, None]).abs() @ tw + b).cpu())
    return torch.cat(out).numpy()


def ranks(Q, Z, idx):
    S = score_many(Q, Z); own = S[np.arange(len(Q)), idx]; return (S > own[:, None]).sum(1) + 1, own, S
def summ(r, N): return {"n": int(len(r)), "pool": int(N), "median_rank": int(np.median(r)), "top1": round(float((r <= 1).mean()), 3), "top10": round(float((r <= 10).mean()), 3), "top100": round(float((r <= 100).mean()), 3), "top1pct": round(float((r <= max(N // 100, 1)).mean()), 3)}
ev = {"min_words": MINW, "keep": KEEP or "all", "usenet_early_pool": len(UE), "usenet_all_pool": len(UA), "lists_early_pool": len(LE), "era_pairs_train": len(era_tr), "cross_venue_pairs_train": len(xv_tr)}
r, tp_era, _ = ranks(np.stack([zu(U_late[a]) for a in era_te]), ZUE, [iu[a] for a in era_te]); ev["usenet_cross_era_heldout"] = summ(r, len(UE))
r, tp_xv, Sx = ranks(np.stack([zl(L_all[a]) for a in xv_te]), ZUA, [iua[a] for a in xv_te]); ev["list_to_usenet_cross_venue_heldout"] = summ(r, len(UA))
Sx[np.arange(len(xv_te)), [iua[a] for a in xv_te]] = -1e9; best_stranger = Sx.max(1)
ev["cross_venue_true_score_p10_p50_p90"] = np.percentile(tp_xv, [10, 50, 90]).round(2).tolist(); ev["cross_venue_best_stranger_p10_p50_p90"] = np.percentile(best_stranger, [10, 50, 90]).round(2).tolist()
# named people: e-mail of one era against e-mail of another (list standardisation), searched among Usenet-all + lists-early
POOL = np.vstack([ZUA, ZLE]); PK = [("usenet", a) for a in UA] + [("lists", a) for a in LE]
named = {(a, s): x for (a, s), x in zip(NK, NX) if x[iW] >= 2500}; nt = []
for (a, s1) in named:
    for (a2, s2) in named:
        if a != a2 or not a.startswith("cand:") or not (s1.startswith("email:") and s2.startswith("email:") and s1 < s2): continue
        q, t = zl(named[(a, s2)]), zl(named[(a, s1)]); S = score_many(q[None], POOL)[0]; st = float(score_many(q[None], t[None])[0, 0])
        nt.append({"who": a[5:], "target": s1, "query": s2, "rank": int((S > st).sum()) + 1, "score": round(st, 2)})
ev["named_email_cross_era"] = nt
if nt:
    rr = np.array([x["rank"] for x in nt]); ev["named_summary"] = summ(rr, len(POOL))
sat = {s: x for (a, s), x in zip(NK, NX) if a == "SATOSHI"}
qf, qe = zl(sat["forum"]), zl(sat["email"]); ev["satoshi_email_vs_forum_score"] = round(float(score_many(qe[None], qf[None])[0, 0]), 2)
S = score_many(qe[None], POOL)[0]; ev["satoshi_email_rank_of_own_forum_profile"] = int((S > ev["satoshi_email_vs_forum_score"]).sum()) + 1
o = np.argsort(-S)
top = [{"venue": PK[i][0], "author": PK[i][1], "score": round(float(S[i]), 2), "share_true_cross_venue_pairs_scoring_lower": round(float((tp_xv < S[i]).mean()), 3),
        "share_best_strangers_scoring_higher": round(float((best_stranger > S[i]).mean()), 3)} for i in o[:300]]
ev["satoshi_email_best_score"] = top[0]["score"]
json.dump(ev, open(OUT / f"cross_venue{TAG}.json", "w"), indent=1); json.dump(top, open(OUT / f"cross_venue_top_satoshi_email{TAG}.json", "w"), indent=1)
print(json.dumps({k: v for k, v in ev.items() if k != "named_email_cross_era"}, indent=1))
for x in nt: print("  named:", x)
print("Satoshi e-mail profile, closest:"); [print("  ", t) for t in top[:12]]
