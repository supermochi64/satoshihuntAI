"""GPU stylometry engine (same design as 05_stylometry.py, but fast).

Speed design
  * All texts -> 1000-word chunks once (12 processes); every chunk vectorised ONCE into raw count
    rows (char-4 masked, char-4 raw, function words), cached as sparse .npz.
  * A 5000-word profile = sum of 5 chunk count rows (exact for counts); sublinear-tf * idf * L2 norm
    are applied on the GPU (CuPy).  Calibration tests only re-index chunk rows -> no re-vectorising.
  * General Impostors fully vectorised: for all I iterations x all query profiles the masked dot products
    and norms are batched matrix products on the GPU.
  * Unmasking (small linear SVMs) runs in a 12-process pool.
Same outputs/JSON schema as 05_stylometry.py (consumed by 06_bayes.py).
Usage: 05b_stylometry_gpu.py <genres|all> [era_from era_to] [--devctl]
"""
import os, re, sys, json, random, hashlib, time
os.environ.setdefault("CUDA_PATH", "/opt/cuda")
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import scipy.sparse as sp
import cupy as cp
import cupyx.scipy.sparse as csp
sys.path.insert(0, str(Path(__file__).parent))
from common import *
import importlib.util
_spec = importlib.util.spec_from_file_location("05_stylometry", Path(__file__).parent / "05_stylometry.py")
sty = importlib.util.module_from_spec(_spec); sys.modules[_spec.name] = sty; _spec.loader.exec_module(sty)
from sklearn.feature_extraction.text import CountVectorizer

CHUNK, W, R, MIN_WORDS, ITERS = 1000, 5000, 30, 5000, 300
K = W // CHUNK
NPROC = 6   # memory-safe (18 GB RAM, /tmp is RAM-backed)
CACHE = ROOT / "analysis/cache"; CACHE.mkdir(parents=True, exist_ok=True)
METHODS = ["delta", "cos_masked", "cos_raw", "imp_masked", "imp_raw"]


# ----------------------------------------------------------------------------- chunking
def _chunk_group(args):
    key, docs = args
    toks, years = [], []
    for d in sorted(docs, key=lambda d: d.get("date") or ""):
        t = sty.preprocess(d["text"]).split(" ")
        toks.extend(t); years.extend([(d.get("date") or "0000")[:4]] * len(t))
    out = []
    for i in range(0, len(toks) - CHUNK + 1, CHUNK):
        out.append((key, years[i], " ".join(toks[i:i + CHUNK])))
    return out


def build_chunks(genres, devctl):
    groups = []
    sat = load_satoshi()
    for g in ["email", "forum"]:
        groups.append((("SATOSHI", g), [d for d in sat if d["genre"] == g]))
    for s in candidate_slugs():
        d = load_candidate(s, genres)
        if words(d) < MIN_WORDS:
            continue
        for g in sorted({x["genre"] for x in d}):
            groups.append(((s, g), [x for x in d if x["genre"] == g]))
    for a, d in load_distractors(MIN_WORDS).items():
        groups.append((("bt:" + a, "forum"), d))
    if devctl:
        for a, d in load_dev_controls().items():
            groups.append((("bt:" + a, "email"), d))
    if "--leads" in sys.argv:            # population-screen leads: pre-Nov-2008 writing only (no accommodation)
        for f in sorted((ROOT / "corpus/leads").glob(os.environ.get("LEADS_GLOB", "*") + "/docs.jsonl")):
            d = [dict(json.loads(l)) for l in open(f)]
            d = [dict(x, text=x["text"].replace("\xa0", " ")) for x in d if os.environ.get("LEADS_ALLDATES") or (x.get("date") or "9") < "2008-11"]
            cap = int(os.environ.get("LEAD_MAX_WORDS", "0"))
            if cap and words(d) > cap:          # evenly spaced subsample of docs (GPU memory); keeps time spread
                step = words(d) / cap; d = d[::max(1, int(step))]
            if words(d) >= MIN_WORDS:
                groups.append(((f.parent.name, "email"), d))
    if "--leads" in sys.argv and not os.environ.get("LEADS_GLOB"):     # legacy loader (unfiltered, duplicates the one above) -- skipped when a glob is set
        for s in lead_slugs():
            d = load_lead(s)
            if words(d) >= MIN_WORDS:
                groups.append(((s, "email"), d))
    with ProcessPoolExecutor(NPROC) as ex:
        res = list(ex.map(_chunk_group, groups, chunksize=1))
    rows = [r for rr in res for r in rr]
    meta = [{"author": k[0], "genre": k[1], "year": y} for k, y, _ in rows]
    texts = [t for _, _, t in rows]
    return meta, texts


# ----------------------------------------------------------------------------- vectorising
def _vec(args):
    kind, vocab, texts = args
    if kind == "cm":
        v = CountVectorizer(analyzer="char", ngram_range=(4, 4), vocabulary=vocab, lowercase=True)
        return v.transform([sty.distort(t) for t in texts])
    if kind == "cr":
        v = CountVectorizer(analyzer="char", ngram_range=(4, 4), vocabulary=vocab, lowercase=True)
        return v.transform(texts)
    v = CountVectorizer(vocabulary=vocab, token_pattern=r"(?u)\b[\w']+\b")
    return v.transform(texts)


def vectorise(meta, texts):
    h = hashlib.sha1(("\n".join(t[:64] + str(len(t)) for t in texts)).encode()).hexdigest()[:16]
    cf = CACHE / f"chunks_{h}.npz"
    if cf.exists():
        z = np.load(cf, allow_pickle=True)
        return {k: sp.csr_matrix((z[k + "_d"], z[k + "_i"], z[k + "_p"]), shape=tuple(z[k + "_s"])) for k in ["cm", "cr", "fw"]}
    # vocabularies from a balanced sample (<=12 chunks per author)
    rng = random.Random(0); per = {}
    for i, m in enumerate(meta):
        per.setdefault(m["author"], []).append(i)
    samp = [i for a, ids in per.items() for i in rng.sample(ids, min(12, len(ids)))]
    vocab = {}
    for kind in ["cm", "cr"]:
        cv = CountVectorizer(analyzer="char", ngram_range=(4, 4), max_features=20000, lowercase=True)
        cv.fit([sty.distort(texts[i]) if kind == "cm" else texts[i] for i in samp])
        vocab[kind] = cv.vocabulary_
    vocab["fw"] = {w: i for i, w in enumerate(sty.FUNCTION_WORDS)}
    parts = np.array_split(np.arange(len(texts)), NPROC * 2)
    out = {}
    with ProcessPoolExecutor(NPROC) as ex:
        for kind in ["cm", "cr", "fw"]:
            mats = list(ex.map(_vec, [(kind, vocab[kind], [texts[i] for i in p]) for p in parts]))
            out[kind] = sp.vstack(mats).tocsr().astype(np.float32)
    np.savez(cf, **{f"{k}_{a}": getattr(m, attr) for k, m in out.items()
                    for a, attr in [("d", "data"), ("i", "indices"), ("p", "indptr")]},
             **{f"{k}_s": np.array(m.shape) for k, m in out.items()})
    return out


# ----------------------------------------------------------------------------- GPU engine
class Engine:
    def __init__(self, meta, X):
        self.meta = meta
        self.X = {k: csp.csr_matrix(v) for k, v in X.items()}       # chunk count rows on GPU
        self.words = cp.asarray(np.asarray(X["fw"].sum(1)).ravel() * 0 + CHUNK, dtype=cp.float32)
        df = {k: cp.asarray((v > 0).sum(0)).ravel().astype(cp.float32) for k, v in self.X.items() if k != "fw"}
        n = X["cm"].shape[0]
        self.idf = {k: cp.log((1 + n) / (1 + d)) + 1 for k, d in df.items()}

    def profiles(self, idx_lists, kind):
        """idx_lists: list of arrays of chunk ids (each length K) -> dense normalised profile matrix on GPU."""
        n = len(idx_lists); B = 64                                     # row-chunked + in-place transform to fit 4 GB GPU
        C = cp.empty((n, self.X[kind].shape[1]), dtype=cp.float32)
        for s0 in range(0, n, B):
            sub = idx_lists[s0:s0 + B]; m = len(sub)
            rows = np.repeat(np.arange(m), K); cols = np.concatenate(sub)
            S = csp.csr_matrix((cp.ones(len(cols), dtype=cp.float32), (cp.asarray(rows), cp.asarray(cols))),
                               shape=(m, self.X[kind].shape[0]))
            c = (S @ self.X[kind]).toarray().astype(cp.float32, copy=False); del S
            if kind == "fw":
                c /= (K * CHUNK)
            else:
                pos = c > 0
                cp.log(cp.maximum(c, 1e-9, out=c), out=c); c += 1; c *= pos; del pos
                c *= self.idf[kind]
                c /= (cp.linalg.norm(c, axis=1, keepdims=True) + 1e-12)
            C[s0:s0 + m] = c; del c
            cp.get_default_memory_pool().free_all_blocks()
        return C


def sample_profiles(chunk_ids, seed, r=R):
    rng = np.random.default_rng(seed)
    if len(chunk_ids) < K:
        return None
    return [rng.choice(chunk_ids, K, replace=False) for _ in range(r)]


def run(E, pool, q, seed=0):
    """pool: {name: chunk-id array} incl. query q.  Returns {method: {name: score}} for all names != q."""
    names = [k for k in pool if k != q]
    idx = {k: sample_profiles(pool[k], seed + i) for i, k in enumerate(sorted(pool))}
    names = [k for k in names if idx[k] is not None]
    out = {}
    for kind, m in [("cm", "cos_masked"), ("cr", "cos_raw")]:
        Q = E.profiles(idx[q], kind)
        A = E.profiles([p for k in names for p in idx[k]], kind)            # (len(names)*R, D)
        sims = (A @ Q.T).mean(1).reshape(len(names), R).mean(1)
        out[m] = dict(zip(names, cp.asnumpy(sims).tolist()))
        out["imp_" + m.split("_")[1]] = impostors(Q, A, len(names), names, seed)
        del A, Q, sims; cp.get_default_memory_pool().free_all_blocks()
    F = E.profiles([p for k in names + [q] for p in idx[k]], "fw").reshape(len(names) + 1, R, -1)
    allX = F.reshape(-1, F.shape[-1]); mu, sd = allX.mean(0), allX.std(0) + 1e-9
    top = cp.argsort(-allX.mean(0))[:150]
    Z = ((F - mu) / sd)[:, :, top].mean(1)
    d = cp.abs(Z[:-1] - Z[-1]).mean(1)
    out["delta"] = dict(zip(names, cp.asnumpy(d).tolist()))
    return out


def impostors(Q, A, n_auth, names, seed, iters=ITERS, frac=0.5):
    """Vectorised GI: each iteration = random feature half, random query profile, random profile per author."""
    rs = cp.random.RandomState(seed)
    D = Q.shape[1]
    M = (rs.random_sample((iters, D)) < frac).astype(cp.float32)          # (I, D)
    qi = rs.randint(0, Q.shape[0], iters)                                   # query profile per iteration
    pi = rs.randint(0, R, (iters, n_auth))                                  # profile per author per iteration
    qn = (M * Q[qi] ** 2).sum(1)                                            # (I,)
    best = cp.full((iters,), -1.0, dtype=cp.float32); arg = cp.zeros(iters, dtype=cp.int32)
    A3 = A.reshape(n_auth, R, D)
    for a in range(n_auth):                                                 # n_auth small; inner work batched
        V = A3[a][pi[:, a]]                                                 # (I, D)
        num = (M * V * Q[qi]).sum(1)
        den = cp.sqrt((M * V * V).sum(1) * qn) + 1e-12
        s = num / den
        upd = s > best; best = cp.where(upd, s, best); arg = cp.where(upd, a, arg)
    counts = cp.bincount(arg, minlength=n_auth)
    return dict(zip(names, (cp.asnumpy(counts) / iters).tolist()))


def rank(scores, key, higher=True):
    s = sorted(scores, key=lambda k: -scores[k] if higher else scores[k])
    return s.index(key) + 1


def known_author_test(E, pool, q_ids, true_key):
    p = dict(pool); p["Q"] = q_ids
    r = run(E, p, "Q", seed=11)
    out = {m: rank(v, true_key, m != "delta") for m, v in r.items()}
    out["imp_masked_share"], out["imp_raw_share"] = r["imp_masked"][true_key], r["imp_raw"][true_key]
    out["all_ranks"] = {m: {k: rank(v, k, m != "delta") for k in v} for m, v in r.items()}
    out["all_imp_masked"] = r["imp_masked"]; out["n_pool"] = len(pool)
    return out


def _unmask(args):
    a, b = args
    return sty.unmasking(a, b)


def main():
    t0 = time.time()
    pos = [a for a in sys.argv[1:] if not a.startswith("--")]
    g = pos[0] if pos else "all"
    genres = None if g == "all" else set(g.split(","))
    era = (pos[1], pos[2]) if len(pos) > 2 else None
    devctl = "--devctl" in sys.argv
    tag = g.replace(",", "_") + (f"_{era[0]}-{era[1]}" if era else "") + ("_devctl" if devctl else "") + ("_leads" if "--leads" in sys.argv else "") + ("_leads" if "--leads" in sys.argv else "")
    meta, texts = build_chunks(genres, devctl)
    t1 = time.time()
    X = vectorise(meta, texts)
    t2 = time.time()
    E = Engine(meta, X)
    ids = np.arange(len(meta))
    def sel(f):
        return ids[[f(m) for m in meta]]
    inera = (lambda m: era[0] <= m["year"] <= era[1]) if era else (lambda m: True)
    sat = sel(lambda m: m["author"] == "SATOSHI")
    pool = {"SATOSHI_QUERY": sat[0::2], "SATOSHI_HOLDOUT": sat[1::2]}
    authors = sorted({m["author"] for m in meta if m["author"] != "SATOSHI"})
    for a in authors:
        c = sel(lambda m, a=a: m["author"] == a and (a.startswith("bt:") or inera(m)))
        if len(c) >= K:
            pool[a] = c
    cands = [k for k in pool if not k.startswith(("bt:", "SATOSHI"))]
    dis = [k for k in pool if k.startswith("bt:")]
    print("authors:", {k: len(v) * CHUNK for k, v in pool.items() if not k.startswith("bt:")}, "distractors:", len(dis))
    q = "SATOSHI_QUERY"
    Rs = {"tag": tag, "sizes": {k: int(len(v) * CHUNK) for k, v in pool.items()}}
    Rs["main"] = run(E, {k: v for k, v in pool.items() if k != "SATOSHI_HOLDOUT"}, q)
    pc = run(E, pool, q)
    Rs["positive_control"] = {m: rank(v, "SATOSHI_HOLDOUT", m != "delta") for m, v in pc.items()}
    Rs["verification"] = {c: run(E, {k: pool[k] for k in dis + [c, q]}, q)["imp_masked"][c] for c in cands}
    # calibration: same genre (distractor halves) and cross-genre (candidate genre -> rest)
    base = {k: v for k, v in pool.items() if not k.startswith("SATOSHI")}
    cal = {}
    for d in [d for d in dis if len(pool[d]) >= 10]:
        p = dict(base); p[d] = pool[d][1::2]
        cal[d] = known_author_test(E, p, pool[d][0::2], d)
    Rs["calibration_same_genre"] = cal
    xg = {}
    for c in cands:
        for qg in ["forum", "comment", "blog", "email"]:
            qi = sel(lambda m, c=c, qg=qg: m["author"] == c and m["genre"] == qg)
            rest = sel(lambda m, c=c, qg=qg: m["author"] == c and m["genre"] != qg)
            if len(qi) >= K and len(rest) >= K:
                p = dict(base); p[c] = rest
                xg[f"{c}:{qg}->rest"] = known_author_test(E, p, qi, c)
    se, sf = sel(lambda m: m["author"] == "SATOSHI" and m["genre"] == "email"), sel(lambda m: m["author"] == "SATOSHI" and m["genre"] == "forum")
    if len(se) >= K:
        p = dict(base); p["SAT_FORUM"] = sf
        xg["satoshi:email->forum"] = known_author_test(E, p, se, "SAT_FORUM")
    Rs["calibration_cross_genre"] = xg
    t3 = time.time()
    # unmasking in a process pool
    um_keys = cands + ["SATOSHI_HOLDOUT"] + [d for d in dis if len(pool[d]) >= 8]
    satc = [texts[i] for i in np.concatenate([pool[q], pool["SATOSHI_HOLDOUT"]])]
    with ProcessPoolExecutor(NPROC) as ex:
        satq = [texts[i] for i in pool[q]]                             # the holdout must not sit on its own reference side (audit 16 Nov 2026): it is compared with the query half only
        res = list(ex.map(_unmask, [((satq if k == "SATOSHI_HOLDOUT" else satc), [texts[i] for i in pool[k]]) for k in um_keys]))
    Rs["unmasking"] = dict(zip(um_keys, res))
    t4 = time.time()
    Rs["timing_s"] = {"chunking": round(t1 - t0, 1), "vectorise": round(t2 - t1, 1), "gpu_runs": round(t3 - t2, 1), "unmasking": round(t4 - t3, 1)}
    out = ROOT / "analysis/results/stylometry"; out.mkdir(parents=True, exist_ok=True)
    json.dump(Rs, open(out / f"stylometry_{tag}.json", "w"), indent=1)
    for m, sc in Rs["main"].items():
        hb = m != "delta"
        top = sorted(sc, key=lambda k: -sc[k] if hb else sc[k])
        print(f"== {m}: top5 {top[:5]}\n   candidate ranks: { {c: rank(sc, c, hb) for c in cands} } of {len(sc)}")
    print("positive control:", Rs["positive_control"])
    print("verification:", {k: round(v, 3) for k, v in Rs["verification"].items()})
    for name in ["calibration_same_genre", "calibration_cross_genre"]:
        cal = Rs[name]
        for m in METHODS:
            rs_ = [v[m] for v in cal.values()]
            if rs_:
                print(f"  {name[12:]:12s} {m:11s} top1={np.mean([r == 1 for r in rs_]):.2f} top3={np.mean([r <= 3 for r in rs_]):.2f}")
    print("unmasking final:", {k: v[-1] for k, v in sorted(Rs["unmasking"].items(), key=lambda kv: (kv[1] or [9])[-1]) if v})
    print("timing (s):", Rs["timing_s"], "total", round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
