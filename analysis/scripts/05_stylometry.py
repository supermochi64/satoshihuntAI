"""Computational stylometry lens (v2 – size-equalised).

Question: whose writing style is closest to Satoshi's, and is that closeness larger than expected
among same-era / same-genre authors?

Design decisions (fixed before candidate results were inspected, except the v1->v2 size fix, which
was motivated by v1 showing that bigger corpora won regardless of author):
  * Every author (and Satoshi) is represented by PROFILES of exactly W words (default 5000) drawn
    as random 1000-word chunks; R resamples.  All comparisons are profile-vs-profile, so corpus size
    cannot inflate similarity.
  * Text pre-processing: URLs/emails/numbers/code lines removed; optional topic masking (DV-MA text
    distortion, Stamatatos 2017) keeps only the 300 most common function words + punctuation.
  * Methods: (1) Burrows' Delta on function words; (2) cosine on char 4-grams (masked & raw);
    (3) General Impostors with the impostor pool = 18+ BitcoinTalk 2009-11 authors + all other
    candidates; (4) unmasking (Koppel 2007).
  * Controls: positive (held-out half of Satoshi must win when included); calibration (distractor
    authors split in half: accuracy of re-identification); CROSS-GENRE known-author tests (an
    author's forum posts as query vs. their mailing-list/blog writing in the pool), which is the
    realistic situation for every candidate.
Usage:  05_stylometry.py [genres|all] [era_from] [era_to]
"""
import re, json, sys, random
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from common import *
from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer
from sklearn.svm import LinearSVC
from sklearn.model_selection import cross_val_score

CHUNK = 1000
W = 5000            # words per profile
R = 30              # resamples per author
MIN_WORDS = 5000

FUNCTION_WORDS = """a about above after again against all almost alone along already also although always am among an
and another any anybody anyone anything anyway anywhere are around as at back be became because become been before
behind being below beside besides between beyond both but by can cannot could did do does doing done down during each
either else enough even ever every everything few for from further had has have having he her here hers herself him
himself his how however i if in indeed instead into is it its itself just least less like likely many may maybe me
might mine more moreover most mostly much must my myself neither never nevertheless next no nobody none nor not nothing
now of off often on once one only onto or other others otherwise our ours ourselves out over own perhaps quite rather
really same several shall she should since so some somebody someone something sometimes somewhat soon still such than
that the their theirs them themselves then there therefore these they this those though through throughout thus to
together too toward towards under unless until up upon us very was we well were what whatever when whenever where
whereas whether which while who whoever whole whom whose why will with within without would yet you your yours yourself
yourselves i'm it's don't doesn't can't won't isn't wasn't i'd i've i'll you're that's there's let's didn't wouldn't
couldn't shouldn't aren't haven't hasn't we'd we'll they're actually probably simply easily certainly basically
generally usually especially exactly particularly pretty fairly""".split()
FUNCTION_WORDS = list(dict.fromkeys(FUNCTION_WORDS))
FW_SET = set(FUNCTION_WORDS)


def preprocess(t):
    t = re.sub(r"https?://\S+|www\.\S+|\S+@\S+", " ", t)
    lines = []
    for line in t.splitlines():
        s = line.strip()
        if not s:
            continue
        sym = sum(c in "{};=<>[]()#*&|_" for c in s)
        if sym / max(len(s), 1) > 0.06 or "::" in s:
            continue
        if re.match(r"^(-----BEGIN|Version:|Hash:|-----END|iQ|[A-Za-z0-9+/=]{40,}$)", s):
            continue
        lines.append(s)
    t = " ".join(lines)
    t = re.sub(r"\d+([.,]\d+)*", "0", t)
    return re.sub(r"\s+", " ", t).strip()


def distort(t):
    return re.sub(r"[A-Za-z']+", lambda m: m.group(0) if m.group(0).lower() in FW_SET else "*" * len(m.group(0)), t)


def to_chunks(docs):
    toks = []
    for d in sorted(docs, key=lambda d: d.get("date") or ""):
        toks.extend(preprocess(d["text"]).split(" "))
    return [" ".join(toks[i:i + CHUNK]) for i in range(0, len(toks) - CHUNK + 1, CHUNK)]


def profiles(chs, seed, r=R, w=W):
    k = w // CHUNK
    rng = random.Random(seed)
    if len(chs) < k:
        return []
    return [" ".join(rng.sample(chs, k)) for _ in range(r)]


class Space:
    """Fits feature spaces on a balanced sample of all profiles."""
    def __init__(self, P):
        sample = [p for ps in P.values() for p in ps[:3]]
        self.cm = TfidfVectorizer(analyzer="char", ngram_range=(4, 4), sublinear_tf=True, max_features=20000).fit([distort(s) for s in sample])
        self.cr = TfidfVectorizer(analyzer="char", ngram_range=(4, 4), sublinear_tf=True, max_features=20000, lowercase=True).fit(sample)
        self.fw = CountVectorizer(vocabulary=FUNCTION_WORDS, token_pattern=r"(?u)\b[\w']+\b")
        self.cache = {}

    def vec(self, kind, author, P):
        key = (kind, author)
        if key not in self.cache:
            ps = P[author]
            if kind == "cm":
                X = self.cm.transform([distort(p) for p in ps]).toarray()
            elif kind == "cr":
                X = self.cr.transform(ps).toarray()
            else:
                X = self.fw.transform(ps).toarray().astype(float)
                X = X / np.array([len(p.split()) for p in ps])[:, None]
            if kind != "fw":
                X = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-12)
            self.cache[key] = X
        return self.cache[key]


def cosine_scores(S, P, q, keys):
    out = {}
    for kind in ["cm", "cr"]:
        Q = S.vec(kind, q, P)
        out[kind] = {a: float((S.vec(kind, a, P) @ Q.T).mean()) for a in keys}
    return out


def delta_scores(S, P, q, keys):
    allX = np.vstack([S.vec("fw", a, P) for a in keys + [q]])
    mu, sd = allX.mean(0), allX.std(0) + 1e-9
    top = np.argsort(-allX.mean(0))[:150]
    Q = ((S.vec("fw", q, P) - mu) / sd)[:, top].mean(0)
    return {a: float(np.abs(((S.vec("fw", a, P) - mu) / sd)[:, top].mean(0) - Q).mean()) for a in keys}


def impostors(S, P, q, keys, iters=300, frac=0.5, kind="cm", seed=0):
    """Each iteration: random feature subset, random profile per author; who is most similar to q?"""
    rng = np.random.default_rng(seed)
    Q = S.vec(kind, q, P); dim = Q.shape[1]
    wins = {a: 0 for a in keys}
    for _ in range(iters):
        f = rng.random(dim) < frac
        qv = Q[rng.integers(len(Q))][f]; qv = qv / (np.linalg.norm(qv) + 1e-12)
        best, bs = None, -1
        for a in keys:
            M = S.vec(kind, a, P); v = M[rng.integers(len(M))][f]
            s = v @ qv / (np.linalg.norm(v) + 1e-12)
            if s > bs:
                best, bs = a, s
        wins[best] += 1
    return {a: wins[a] / iters for a in keys}


def unmasking(a_chs, b_chs, rounds=10, drop=3):
    def split(cs):
        out = []
        for c in cs:
            w = distort(c).split(); out += [" ".join(w[i:i + 500]) for i in range(0, len(w) - 499, 500)]
        return out
    a, b = split(a_chs), split(b_chs)
    m = min(len(a), len(b), 40)
    if m < 8:
        return None
    a, b = random.Random(1).sample(a, m), random.Random(2).sample(b, m)
    v = CountVectorizer(token_pattern=r"[^\s]+", max_features=250)
    X = v.fit_transform(a + b).toarray().astype(float); X /= X.sum(1, keepdims=True)
    y = np.array([0] * m + [1] * m); alive = np.ones(X.shape[1], bool); curve = []
    for _ in range(rounds):
        Xa = (X[:, alive] - X[:, alive].mean(0)) / (X[:, alive].std(0) + 1e-9)
        clf = LinearSVC(C=1.0, dual="auto", max_iter=5000)
        curve.append(round(float(cross_val_score(clf, Xa, y, cv=8).mean()), 3))
        clf.fit(Xa, y); w = clf.coef_[0]; idx = np.where(alive)[0]
        for j in list(np.argsort(w)[-drop:]) + list(np.argsort(w)[:drop]):
            alive[idx[j]] = False
    return curve


def rank(scores, key, higher=True):
    s = sorted(scores, key=lambda k: -scores[k] if higher else scores[k])
    return s.index(key) + 1


def build_chunks(genres, era):
    C = {}
    sat = load_satoshi()
    sc = to_chunks(sat)
    C["SATOSHI_QUERY"], C["SATOSHI_HOLDOUT"] = sc[0::2], sc[1::2]
    for s in candidate_slugs():
        d = load_candidate(s, genres)
        if era:
            d = [x for x in d if x.get("date") and era[0] <= x["date"][:4] <= era[1]]
        if words(d) >= MIN_WORDS:
            C[s] = to_chunks(d)
    for a, d in load_distractors(MIN_WORDS).items():
        C["bt:" + a] = to_chunks(d)
    if "--devctl" in sys.argv:
        for a, d in load_dev_controls().items():
            if era:
                d = [x for x in d if x.get("date") and era[0] <= x["date"][:4] <= era[1]]
            C["bt:" + a] = to_chunks(d)
    return {k: v for k, v in C.items() if len(v) >= W // CHUNK}


def run(C, q, keys, seed=0):
    P = {k: profiles(C[k], seed + i) for i, k in enumerate(sorted(C))}
    S = Space(P)
    cs = cosine_scores(S, P, q, keys)
    return {"delta": delta_scores(S, P, q, keys), "cos_masked": cs["cm"], "cos_raw": cs["cr"],
            "imp_masked": impostors(S, P, q, keys, kind="cm"), "imp_raw": impostors(S, P, q, keys, kind="cr")}


def known_author_test(C, query_chunks, true_key, pool_keys):
    C2 = {k: C[k] for k in pool_keys}; C2["Q"] = query_chunks
    r = run(C2, "Q", pool_keys, seed=11)
    out = {m: rank(v, true_key, m != "delta") for m, v in r.items()}
    out["imp_masked_share"] = r["imp_masked"][true_key]
    out["imp_raw_share"] = r["imp_raw"][true_key]
    # full rank/share info for every pool member (non-author distributions for likelihood ratios)
    out["all_ranks"] = {m: {k: rank(v, k, m != "delta") for k in v} for m, v in r.items()}
    out["all_imp_masked"] = r["imp_masked"]
    out["n_pool"] = len(pool_keys)
    return out


def main():
    g = [a for a in sys.argv[1:] if not a.startswith("--")][0] if len(sys.argv) > 1 else "all"
    genres = None if g == "all" else set(g.split(","))
    pos = [a for a in sys.argv[1:] if not a.startswith("--")]
    era = (pos[1], pos[2]) if len(pos) > 2 else None
    tag = g.replace(",", "_") + (f"_{era[0]}-{era[1]}" if era else "") + ("_devctl" if "--devctl" in sys.argv else "")
    C = build_chunks(genres, era)
    cands = [k for k in C if not k.startswith(("bt:", "SATOSHI"))]
    dis = [k for k in C if k.startswith("bt:")]
    print("authors:", {k: len(v) * CHUNK for k, v in C.items() if not k.startswith("bt:")}, "distractors:", len(dis))
    R_ = {"tag": tag, "sizes": {k: len(v) * CHUNK for k, v in C.items()}}
    # main run: candidates + distractors, NO holdout
    R_["main"] = run(C, "SATOSHI_QUERY", cands + dis)
    # positive control: holdout included
    R_["positive_control"] = {m: rank(v, "SATOSHI_HOLDOUT", m != "delta") for m, v in
                              run(C, "SATOSHI_QUERY", cands + dis + ["SATOSHI_HOLDOUT"]).items()}
    # verification: each candidate alone vs distractors
    R_["verification"] = {c: run({k: C[k] for k in dis + [c, "SATOSHI_QUERY"]}, "SATOSHI_QUERY", dis + [c])["imp_masked"][c] for c in cands}
    R_["verification_baseline_bt"] = {d: run({k: C[k] for k in dis + ["SATOSHI_QUERY"]}, "SATOSHI_QUERY", dis)["imp_masked"][d] for d in dis[:1]}
    # unmasking
    R_["unmasking"] = {k: unmasking(C["SATOSHI_QUERY"] + C["SATOSHI_HOLDOUT"], C[k]) for k in cands + ["SATOSHI_HOLDOUT"] + [d for d in dis if len(C[d]) >= 8]}
    # calibration: distractors split in half
    cal = {}
    rng = random.Random(3)
    for d in [d for d in dis if len(C[d]) >= 10]:
        Cq = dict(C); Cq[d] = C[d][1::2]
        cal[d] = known_author_test(Cq, C[d][0::2], d, [k for k in cands + dis])
    R_["calibration_same_genre"] = cal
    # cross-genre known-author tests (forum posts of a candidate vs their non-forum writing)
    xg = {}
    for c in cands:
        full = load_candidate(c)
        for qg in ["forum", "comment", "blog", "email"]:
            fq = [x for x in full if x["genre"] == qg]
            rest = [x for x in full if x["genre"] != qg and (genres is None or x["genre"] in genres)]
            if words(fq) >= W and words(rest) >= W:
                Cx = dict(C); Cx[c] = to_chunks(rest)
                xg[f"{c}:{qg}->rest"] = known_author_test(Cx, to_chunks(fq), c, cands + dis)
    # Satoshi's own cross-genre test: his e-mails (public+private) vs his forum posts
    sat = load_satoshi()
    se, sf = [x for x in sat if x["genre"] == "email"], [x for x in sat if x["genre"] == "forum"]
    if words(se) >= W:
        Cx = {k: v for k, v in C.items() if not k.startswith("SATOSHI")}; Cx["SAT_FORUM"] = to_chunks(sf)
        xg["satoshi:email->forum"] = known_author_test(Cx, to_chunks(se), "SAT_FORUM", cands + dis + ["SAT_FORUM"])
    R_["calibration_cross_genre"] = xg
    out = ROOT / "analysis/results/stylometry"; out.mkdir(parents=True, exist_ok=True)
    json.dump(R_, open(out / f"stylometry_{tag}.json", "w"), indent=1)

    for m, sc in R_["main"].items():
        hb = m != "delta"
        print(f"\n== {m} ({'higher' if hb else 'lower'} = closer) ==")
        for i, k in enumerate(sorted(sc, key=lambda k: -sc[k] if hb else sc[k])[:10]):
            print(f"  {i+1:2d} {k:28s} {sc[k]:.4f}")
        print("   candidate ranks:", {c: rank(sc, c, hb) for c in cands}, "of", len(sc))
    print("\npositive control rank of holdout:", R_["positive_control"])
    print("verification (candidate vs distractors only):", {k: round(v, 3) for k, v in R_["verification"].items()})
    print("\nunmasking final accuracies:")
    for k, v in sorted(R_["unmasking"].items(), key=lambda kv: (kv[1] or [9])[-1]):
        if v: print(f"  {k:28s} {v[0]:.2f} -> {v[-1]:.2f}  mean={np.mean(v):.3f}")
    for name in ["calibration_same_genre", "calibration_cross_genre"]:
        print(f"\n{name}:")
        cal = R_[name]
        for m in ["delta", "cos_masked", "cos_raw", "imp_masked", "imp_raw"]:
            rs = [v[m] for v in cal.values()]
            if m.startswith("imp"): print(f"  {m}_share true-author: ", [round(v[m + '_share'], 3) for v in cal.values()])
            if rs: print(f"  {m:11s} top1={np.mean([r == 1 for r in rs]):.2f} top3={np.mean([r <= 3 for r in rs]):.2f} ranks={rs}")
        if name.endswith("cross_genre"): print("  per author:", cal)


if __name__ == "__main__":
    main()
