"""Best-fit ranking as an optimisation problem: one learned score that combines the writer verifier with the small fixed writing habits.

Training data: held-out people (not used to train the verifier) whose 2009-12 profile is paired with (a) their own pre-Nov-2008 profile, (b) the stranger the verifier likes
best for them, (c) two random strangers  (143 FITDUMP=1 -> fit_pairs_wl0.3.jsonl).  For every pair: the verifier score plus habit features (agreement on each either/or
marker, double-spacing difference, misspelling-rate difference, 'actually' rate difference, topic similarity).  A logistic regression learns the weights that best separate
"same person" from "different person"; its log-odds is the fit score.  Evaluation on held-out queries: does the right person now beat the verifier's favourite stranger?
Then Satoshi (habits from his e-mails + forum account) is scored against the top TOPN candidates of each of his ranking lists and the candidates are sorted by fit.

usage: python 152_fit_model.py        (needs 143 run with FITDUMP=1 TOPN=1500 at WL=0.3)  -> analysis/results/shortlist/fit_ranking.{json,md}"""
import glob, gzip, importlib.util, json, os, re, sys, zlib
from collections import defaultdict
from pathlib import Path
import multiprocessing as mp
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; RES = ROOT / "analysis/results/verifier_v4"; OUT = ROOT / "analysis/results/shortlist"; STORE = "/mnt/usb/satoshis_data/claude_ml/store"
sp = importlib.util.spec_from_file_location("b151", Path(__file__).parent / "151_shortlist_battery.py"); B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
MK = [l for l, _, _ in B.MRX]


def part_job(args):
    """habits for the wanted (author, era) slots of one store part; era None = all pre-Nov-2008 eras merged"""
    venue, part, want = args; import pyarrow.parquet as pq
    f = f"{STORE}/{venue}/part-{part:02d}.parquet"; out = {}
    if not os.path.exists(f): return out
    wa = {a for a, _ in want}; t = pq.read_table(f, columns=["author", "era", "docs"]).to_pylist(); merged = defaultdict(list)
    for r in t:
        if r["author"] not in wa: continue
        d = r["docs"]; d = json.loads(gzip.decompress(d)) if isinstance(d, bytes) else d; txt = "\n\n".join(d) if isinstance(d, list) else str(d)
        if (r["author"], int(r["era"])) in want: out[(venue, r["author"], int(r["era"]))] = B.habits(txt)
        if (r["author"], None) in want and int(r["era"]) <= 2: merged[r["author"]].append(txt)
    for a, tx in merged.items(): out[(venue, a, None)] = B.habits("\n\n".join(tx))
    return out


def habits_for(keys):
    jobs = defaultdict(set)
    for v, a, e in keys: jobs[(v, zlib.crc32(a.encode("utf-8", "replace")) % 64)].add((a, e))
    H = {}
    with mp.Pool(12) as pool:
        for o in pool.imap_unordered(part_job, [(v, p, w) for (v, p), w in jobs.items()]): H.update(o)
    return H


def pair_features(ha, hb, score):
    ag = df = 0; mk = []
    for l in MK:
        a, b = ha["marks"][l], hb["marks"][l]
        if sum(a) >= 3 and sum(b) >= 3:
            same = (a[0] >= a[1]) == (b[0] >= b[1]); ag += same; df += not same; mk.append(1.0 if same else -1.0)
        else: mk.append(0.0)
    ta = np.array(list(ha["topics_per_10k"].values())); tb = np.array(list(hb["topics_per_10k"].values())); tc = float(ta @ tb / (np.linalg.norm(ta) * np.linalg.norm(tb) + 1e-9))
    return [score, ag, df, abs(ha["double_space"] - hb["double_space"]), min(ha["double_space"], hb["double_space"]), abs(np.log1p(ha["misspell_per_10k"]) - np.log1p(hb["misspell_per_10k"])),
            abs(np.log1p(ha["actually_per_10k"]) - np.log1p(hb["actually_per_10k"])), tc] + mk
FN = ["verifier score", "habits agreeing", "habits differing", "double-space difference", "double-space both high", "misspelling-rate difference", "'actually'-rate difference", "topic similarity"] + ["habit: " + l for l in MK]


if __name__ == "__main__":
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    P = [json.loads(l) for l in open(RES / "fit_pairs_wl0.3.jsonl")]; print("training queries:", len(P), flush=True)
    cand = {}
    for fn, pre in (("satoshi_top_wl0.3.json", ""), ("satoshi_btalk_top_wl0.3.json", "forum_account_vs_")):
        for key, rows in json.load(open(RES / fn)).items():
            for r in rows:
                if r["venue"] in ("named", "btalk") or B.COLLECTIVE.search(r["author"]): continue
                cand.setdefault((r["venue"], r["author"]), {})[pre + key] = r["score"]
    print("Satoshi candidates (union of list tops):", len(cand), flush=True)
    keys = set()
    for p in P:
        for k in [p["q"], p["t"], p["hard"]] + [r[0] for r in p["rand"]]: keys.add(tuple(k))
    for v, a in cand: keys.add((v, a, None))
    keys.add(("btalk", "satoshi", 3)); H = habits_for(keys); print("habit profiles computed:", len(H), flush=True)
    # ---- training matrix
    X = []; y = []; g = []
    for qi, p in enumerate(P):
        hq = H.get(tuple(p["q"]))
        if hq is None: continue
        for lab, k, s in [(1, p["t"], p["t_score"]), (0, p["hard"], p["hard_score"])] + [(0, r[0], r[1]) for r in p["rand"]]:
            hb = H.get(tuple(k))
            if hb is None: continue
            X.append(pair_features(hq, hb, s)); y.append(lab); g.append((qi, "hard" if (lab == 0 and k == p["hard"]) else "t" if lab else "rand"))
    X = np.array(X, float); y = np.array(y); qid = np.array([a for a, _ in g]); kind = np.array([b for _, b in g]); te = (qid % 10) >= 7; mu = X[~te].mean(0); sd = X[~te].std(0) + 1e-9; Xs = (X - mu) / sd
    full = LogisticRegression(C=0.5, max_iter=2000, class_weight="balanced").fit(Xs[~te], y[~te]); ver = LogisticRegression(C=0.5, max_iter=2000, class_weight="balanced").fit(Xs[~te][:, :1], y[~te])
    lf = full.decision_function(Xs); lv = ver.decision_function(Xs[:, :1])
    def beats(l):
        w = t = 0
        for q in np.unique(qid[te]):
            m = te & (qid == q); a = l[m & (kind == "t")]; b = l[m & (kind == "hard")]
            if len(a) and len(b): t += 1; w += a[0] > b[0]
        return w / max(t, 1), t
    print(f"held-out: AUC verifier only {roc_auc_score(y[te], lv[te]):.3f} | verifier + habits {roc_auc_score(y[te], lf[te]):.3f}", flush=True)
    print(f"held-out: true earlier profile beats the verifier's favourite stranger: verifier only {beats(lv)[0] * 100:.1f} % | verifier + habits {beats(lf)[0] * 100:.1f} % ({beats(lf)[1]} queries)", flush=True)
    w = full.coef_[0]; print("largest weights:", [(FN[i], round(float(w[i]), 2)) for i in np.argsort(-np.abs(w))[:12]], flush=True)
    # ---- Satoshi: habits from his e-mails plus the forum account (same processing as the forum population)
    em = "\n\n".join(json.loads(l).get("clean") or "" for l in open(ROOT / "corpus/satoshi/emails.jsonl")); hs = B.habits(em); hf = H.get(("btalk", "satoshi", 3))
    if hf:
        for l in MK: hs["marks"][l] = [hs["marks"][l][0] + hf["marks"][l][0], hs["marks"][l][1] + hf["marks"][l][1]]
        wt = hs["words"] + hf["words"]
        for k in ("misspell_per_10k", "actually_per_10k"): hs[k] = (hs[k] * hs["words"] + hf[k] * hf["words"]) / wt
        hs["topics_per_10k"] = {k: (hs["topics_per_10k"][k] * hs["words"] + hf["topics_per_10k"][k] * hf["words"]) / wt for k in hs["topics_per_10k"]}; hs["double_space"] = max(hs["double_space"], hf["double_space"])
    FL = {"forum": ["satoshi_forum_vs_comment_sites", "satoshi_forum_vs_usenet_lists", "forum_account_vs_comment sites pre-Nov-2008", "forum_account_vs_usenet + lists pre-Nov-2008"], "email": ["satoshi_email_vs_comment_sites", "satoshi_email_vs_usenet_lists"]}
    allsc = defaultdict(list)
    for c in cand.values():
        for k, v in c.items(): allsc[k].append(v)
    floor = {k: min(v) - 0.5 for k, v in allsc.items()}; rows = []
    for (v, a), sc in cand.items():
        hb = H.get((v, a, None))
        if hb is None or hb["words"] < 3000: continue
        mail = v in ("usenet", "usenet2", "lists", "lists2"); fl = [k for k in FL["forum"] if ("usenet" in k) == mail]; el = [k for k in FL["email"] if ("usenet" in k) == mail]
        sf = max(sc.get(k, floor.get(k, -3.0)) for k in fl); se = max(sc.get(k, floor.get(k, -3.0)) for k in el); x = np.array(pair_features(hs, hb, (sf + se) / 2), float); xs = (x - mu) / sd; lo = float(full.decision_function(xs[None])[0]); contrib = w * xs
        rows.append({"venue": v, "author": a, "fit": round(lo, 2), "verifier_forum": round(sf, 2), "verifier_email": round(se, 2), "from_verifier": round(float(contrib[0]), 2), "from_habits": round(float(contrib[1:].sum()), 2), "words": hb["words"],
                     "habits_agree": int(x[1]), "habits_differ": int(x[2]), "double_space": hb["double_space"], "misspell_per_10k": hb["misspell_per_10k"], "topics": hb["topics_per_10k"],
                     "differing": [MK[i] for i in range(len(MK)) if x[8 + i] < 0], "agreeing": [MK[i] for i in range(len(MK)) if x[8 + i] > 0]})
    rows.sort(key=lambda r: -r["fit"]); json.dump({"weights": dict(zip(FN, map(float, w))), "ranking": rows}, open(OUT / "fit_ranking.json", "w"), indent=1)
    md = ["# Best fit for Satoshi: combined score (verifier + fixed writing habits)\n", "| rank | account | fit (log-odds) | from verifier | from habits | verifier forum / e-mail | habits agree : differ | double space | misspell /10k | words |", "|---|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rows[:40], 1): md.append("| %d | %s `%s` | %.2f | %.2f | %.2f | %.2f / %.2f | %d : %d | %.2f | %.1f | %d |" % (i, r["venue"], r["author"][:46], r["fit"], r["from_verifier"], r["from_habits"], r["verifier_forum"], r["verifier_email"], r["habits_agree"], r["habits_differ"], r["double_space"], r["misspell_per_10k"], r["words"]))
    open(OUT / "fit_ranking.md", "w").write("\n".join(md) + "\n"); print("\n".join(md[:34]), flush=True)
    fits = np.array([r["fit"] for r in rows]); print(f"\ncandidates scored {len(rows)} | fit of rank 1 {fits[0]:.2f}, rank 2 {fits[1]:.2f}, rank 10 {fits[9]:.2f}, median {np.median(fits):.2f} | true pairs in training (held-out) median fit {np.median(lf[te & (kind == 't')]):.2f}, strangers median {np.median(lf[te & (kind != 't')]):.2f}, hard strangers 95th pct {np.quantile(lf[te & (kind == 'hard')], 0.95):.2f}", flush=True)
