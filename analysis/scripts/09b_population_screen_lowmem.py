"""Open-population screen, low-memory GPU version (same pre-registered lenses and LR rules as
09_population_screen.py; see that file's docstring).

Architecture
  A. stream every corpus/population/*/messages.jsonl (+ candidates, dev controls) ONCE into an on-disk
     SQLite store (analysis/cache/population.sqlite) -> the main process never holds the text.
  B. workers (4 processes) each take one author: read rows from SQLite, cap at MAX_WORDS (deterministic
     sample), compute marker features (double spacing 2008-11 -> 2005-11 -> all, British spelling,
     London-clock Date offsets, UTC-hour histogram) and build R=8 random 5000-word profiles, vectorised
     with a fixed char-4 (topic-masked) vocabulary and the function-word list -> return ONLY small count
     vectors.
  C. GPU (CuPy): sublinear tf-idf + L2 on profiles, cosine to Satoshi profiles; Burrows' Delta on
     function words; percentiles -> LRs.
Run inside a memory cap:  systemd-run --user --scope -q -p MemoryMax=5G -p MemorySwapMax=0 <python> ...
"""
import os, re, sys, json, glob, math, random, sqlite3, zlib, time
os.environ.setdefault("CUDA_PATH", "/opt/cuda")
from pathlib import Path
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import scipy.sparse as sp
sys.path.insert(0, str(Path(__file__).parent))
from common import *
import importlib.util
def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).parent / fn)
    m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m
sty = _load("05_stylometry", "05_stylometry.py")
mk = _load("04_markers", "04_markers.py")
ps = _load("09_population_screen", "09_population_screen.py")      # reuse london_consistent, constants
from sklearn.feature_extraction.text import CountVectorizer

DB = ROOT / "analysis/cache/population.sqlite"
MIN_WORDS, MAX_WORDS, NPROC, R, K, CHUNK = 5000, 100000, 4, 8, 5, 1000
CAP, H = 20.0, 0.3
cap = lambda x: float(min(CAP, max(1 / CAP, x)))


# ------------------------------------------------------------------ A. store
def build_store():
    srcs = glob.glob(str(ROOT / "corpus/population/*/messages.jsonl"))
    newest = max(os.path.getmtime(f) for f in srcs)
    if DB.exists() and os.path.getmtime(DB) > newest:
        return
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    con.execute("CREATE TABLE m(author TEXT, name TEXT, list TEXT, date TEXT, dt TEXT, off TEXT, words INT, text TEXT)")
    batch = []
    def flush():
        con.executemany("INSERT INTO m VALUES (?,?,?,?,?,?,?,?)", batch); batch.clear()
    seen = set()
    for f in srcs:
        lst = Path(f).parent.name
        with open(f) as fh:
            for l in fh:
                try:
                    r = json.loads(l)
                except Exception:
                    continue
                a = (r.get("author_email") or "").lower().strip() or (r.get("author_name") or "").strip().lower()
                if not a or "satoshi" in a:
                    continue
                t = (r.get("text") or "").replace("\xa0", " ")
                key = (a, zlib.crc32(t[:300].encode()))      # de-duplicate cross-posted / re-harvested copies
                if key in seen:
                    continue
                seen.add(key)
                dt = r.get("datetime_utc")
                batch.append((a, r.get("author_name"), lst, (dt or "")[:10] or r.get("date"), dt, r.get("date_offset"), len(t.split()), t))
                if len(batch) >= 5000:
                    flush()
    for s in candidate_slugs():
        for d in load_candidate(s, {"email", "forum", "comment", "blog"}):
            batch.append(("CAND:" + s, s, "candidate", d.get("date"), d.get("datetime_utc"), None, len(d["text"].split()), d["text"]))
    for s, docs in load_dev_controls().items():
        for d in docs:
            batch.append(("CTRL:" + s, s, "devctl", d.get("date"), d.get("datetime_utc"), None, len(d["text"].split()), d["text"]))
    # POSITIVE CONTROL: Satoshi's e-mails hidden in the population; the query below uses only his forum posts
    for d in load_satoshi():
        if d["genre"] == "email":
            batch.append(("CTRL:SATOSHI_EMAILS", "SATOSHI_EMAILS", "posctl", d.get("date"), d.get("datetime_utc"), None, len(d["text"].split()), d["text"]))
    flush()
    con.execute("CREATE INDEX ia ON m(author)")
    con.commit(); con.close()


# ------------------------------------------------------------------ B. per-author worker
_V = {}


def _init(vocab):
    global _V
    _V["cm"] = CountVectorizer(analyzer="char", ngram_range=(4, 4), vocabulary=vocab, lowercase=True)
    _V["fw"] = CountVectorizer(vocabulary={w: i for i, w in enumerate(sty.FUNCTION_WORDS)}, token_pattern=r"(?u)\b[\w']+\b")


def _rows(author):
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    rows = con.execute("SELECT name,list,date,dt,off,words,text FROM m WHERE author=?", (author,)).fetchall()
    con.close()
    rows.sort(key=lambda r: zlib.crc32(((r[3] or r[2] or "") + r[6][:50]).encode()))   # deterministic shuffle
    out, n = [], 0
    for r in rows:
        out.append(r); n += r[5]
        if n >= MAX_WORDS:
            break
    out.sort(key=lambda r: r[2] or "")
    return [{"name": r[0], "list": r[1], "date": r[2] or "", "datetime_utc": r[3], "off": r[4], "text": r[6]} for r in out]


def _chunks(docs, seed):
    toks = []
    for d in docs:
        toks.extend(sty.preprocess(d["text"]).split(" "))
    cs = [" ".join(toks[i:i + CHUNK]) for i in range(0, len(toks) - CHUNK + 1, CHUNK)]
    return cs


def sample_worker(author):
    """pass 1: up to 3 random chunks per author for vocabulary fitting."""
    cs = _chunks(_rows(author), 0)
    rng = random.Random(zlib.crc32(author.encode()))
    return [sty.distort(c) for c in rng.sample(cs, min(3, len(cs)))]


def author_worker(author):
    docs = _rows(author)
    r, n, h = ps.dbl_rate(docs)
    p = mk.profile(docs)
    lc = [ps.london_consistent(x.get("datetime_utc"), x.get("off")) for x in docs]
    lc = [v for v in lc if v is not None]
    hours = np.zeros(24)
    for x in docs:
        t = x.get("datetime_utc")
        if t:
            try:
                hours[int(t[11:13])] += 1
            except Exception:
                pass
    feat = {"words": sum(len(x["text"].split()) for x in docs), "msgs": len(docs),
            "name": next((x["name"] for x in docs if x.get("name")), author),
            "lists": sorted({x["list"] for x in docs}),
            "first": min((x["date"] for x in docs if x["date"]), default=None),
            "last": max((x["date"] for x in docs if x["date"]), default=None),
            "dbl": r, "dbl_n": n, "dbl_h": h, "brit": p["british_spelling_prop"], "brit_n": p["british_n"] + p["american_n"],
            "london_share": (sum(lc) / len(lc)) if len(lc) >= 10 else None, "hours": hours.tolist()}
    cs = _chunks(docs, 0)
    if len(cs) < K:
        return author, feat, None, None
    rng = random.Random(zlib.crc32(author.encode()))
    prof = [" ".join(rng.sample(cs, K)) for _ in range(R)]
    cm = _V["cm"].transform([sty.distort(x) for x in prof]).astype(np.float32)
    fw = _V["fw"].transform(prof).astype(np.float32)
    return author, feat, cm, fw


# ------------------------------------------------------------------ C. main
def main():
    import cupy as cp
    t0 = time.time()
    build_store()
    con = sqlite3.connect(DB)
    authors = [a for a, w in con.execute("SELECT author, SUM(words) FROM m GROUP BY author HAVING SUM(words) >= ?", (MIN_WORDS,))]
    con.close()
    print(f"store ready ({time.time()-t0:.0f}s); authors >= {MIN_WORDS} words: {len(authors)}")
    sat = [d for d in load_satoshi() if d["genre"] == "forum"]      # query = forum only (cross-genre positive control)
    sat_chunks = _chunks(sat, 0)
    with ProcessPoolExecutor(NPROC) as ex:
        samp = [c for cs in ex.map(sample_worker, authors, chunksize=8) for c in cs]
    cv = CountVectorizer(analyzer="char", ngram_range=(4, 4), max_features=20000, lowercase=True)
    cv.fit(samp + [sty.distort(c) for c in sat_chunks]); del samp
    vocab = cv.vocabulary_
    feats, CM, FW, keys = {}, [], [], []
    with ProcessPoolExecutor(NPROC, initializer=_init, initargs=(vocab,)) as ex:
        for a, f, cm, fw in ex.map(author_worker, authors, chunksize=4):
            feats[a] = f
            if cm is not None:
                CM.append(cm); FW.append(fw); keys.append(a)
    t1 = time.time()
    print(f"workers done ({t1-t0:.0f}s); authors with profiles: {len(keys)}")
    # Satoshi profiles
    _init(vocab)
    rng = random.Random(1)
    sprof = [" ".join(rng.sample(sat_chunks, K)) for _ in range(30)]
    Scm = _V["cm"].transform([sty.distort(x) for x in sprof]).astype(np.float32)
    Sfw = _V["fw"].transform(sprof).astype(np.float32)
    # ---- GPU
    import cupyx.scipy.sparse as csp
    A = csp.csr_matrix(sp.vstack(CM + [Scm]).tocsr())
    n_rows = A.shape[0]
    df = cp.asarray((A > 0).sum(0)).ravel().astype(cp.float32)
    idf = cp.log((1 + n_rows) / (1 + df)) + 1
    def norm(M):
        M = M.toarray()
        M = cp.where(M > 0, 1 + cp.log(cp.maximum(M, 1e-9)), 0) * idf
        return M / (cp.linalg.norm(M, axis=1, keepdims=True) + 1e-12)
    Q = norm(csp.csr_matrix(Scm))
    cos = {}
    B = 200 * R
    allrows = A[:-Scm.shape[0]]
    sims = []
    for i in range(0, allrows.shape[0], B):
        sims.append(((norm(allrows[i:i + B]) @ Q.T).mean(1)))
    sims = cp.concatenate(sims).reshape(len(keys), R).mean(1)
    cos = dict(zip(keys, cp.asnumpy(sims).tolist()))
    F = cp.asarray(sp.vstack(FW).toarray()) / (K * CHUNK)
    F = F.reshape(len(keys), R, -1).mean(1)
    Fs = cp.asarray(Sfw.toarray()).mean(0, keepdims=True) / (K * CHUNK)
    FA = cp.concatenate([F, Fs]); mu, sd = FA.mean(0), FA.std(0) + 1e-9
    top = cp.argsort(-mu)[:150]
    Z = ((FA - mu) / sd)[:, top]
    delta = dict(zip(keys, cp.asnumpy(cp.abs(Z[:-1] - Z[-1]).mean(1)).tolist()))
    t2 = time.time()
    # ---- LRs (same rules as 09_population_screen.py)
    rows = feats
    q_ds = np.mean([r["dbl"] > 0.5 for r in rows.values() if r["dbl"] is not None])
    q_br = np.mean([r["brit"] >= 0.3 for r in rows.values() if r["brit"] is not None and r["brit_n"] >= 8])
    q_uk = np.mean([r["london_share"] > 0.8 for r in rows.values() if r["london_share"] is not None])
    hs = np.zeros(24)
    for x in sat:
        if x.get("datetime_utc"):
            hs[int(x["datetime_utc"][11:13])] += 1
    hn = hs / hs.sum() * 30
    ll = {}
    for a, r in rows.items():
        h = np.array(r["hours"])
        if h.sum() >= 50:
            p = (h + 0.5) / (h + 0.5).sum(); ll[a] = float((hn * np.log(p)).sum())
    pop_ll = math.log(np.mean([math.exp(v - max(ll.values())) for v in ll.values()])) + max(ll.values()) if ll else 0
    def pct(scores, hb):
        o = sorted(scores, key=lambda k: -scores[k] if hb else scores[k]); return {k: (i + 1) / len(o) for i, k in enumerate(o)}
    pdl, pcs = pct(delta, False), pct(cos, True)
    sty_lr = lambda p: 8.0 if p <= 0.01 else 4.0 if p <= 0.05 else 1.0 if p <= 0.2 else 0.2
    out = []
    for a, r in rows.items():
        L = {}
        if r["dbl"] is not None:
            L["double_space"] = cap(((1 - r["dbl_h"]) * r["dbl"] + r["dbl_h"] * q_ds) / q_ds)
        if r["brit"] is not None and r["brit_n"] >= 8:
            b = 1.0 if r["brit"] >= 0.3 else 0.5 if r["brit"] >= 0.15 else 0.1
            L["british"] = cap(((1 - H) * b + H * q_br) / q_br)
        if r["london_share"] is not None:
            uk = 1.0 if r["london_share"] > 0.8 else 0.0
            L["london_clock"] = cap((0.7 * uk + 0.1 * (1 - uk)) / (0.7 * q_uk + 0.1 * (1 - q_uk)))
        if a in ll:
            L["diurnal"] = cap(0.15 + 0.85 * cap(math.exp(ll[a] - pop_ll)))
        if a in pdl:
            r["delta_pct"], r["cos_pct"] = round(pdl[a], 4), round(pcs[a], 4)
            L["stylometry"] = cap(0.25 + 0.75 * sty_lr((pdl[a] + pcs[a]) / 2))
        r["LR"] = L; r["LR_total"] = float(np.prod(list(L.values()))) if L else 1.0; r["n_lenses"] = len(L)
        r.pop("hours", None)
        out.append((a, r))
    out.sort(key=lambda x: -x[1]["LR_total"])
    n4 = [r for _, r in out if r["n_lenses"] >= 4]
    exp_fp = sum(1 for r in n4 if r["LR_total"] >= 20)
    res = {"n_authors": len(out), "population_rates": {"double_spacer": q_ds, "british": q_br, "london_clock": q_uk},
           "timing_s": {"workers": round(t1 - t0), "gpu": round(t2 - t1)}, "ranking": [{"author": a, **r} for a, r in out]}
    od = ROOT / "analysis/results/population"; od.mkdir(parents=True, exist_ok=True)
    json.dump(res, open(od / "screen.json", "w"), indent=1, default=float)
    print("population rates:", res["population_rates"], "| authors with >=4 lenses:", len(n4), "| of those LR>=20:", exp_fp, "| timing", res["timing_s"])
    for i, (a, r) in enumerate(out[:40]):
        print(f"{i+1:3d} {str(r['name'])[:24]:24s} <{a[:30]}> w={r['words']:6d} LR={r['LR_total']:8.2f} " +
              " ".join(f"{k[:5]}={v:.2f}" for k, v in r["LR"].items()) +
              f" | dbl={r['dbl'] if r['dbl'] is None else round(r['dbl'],2)} brit={r['brit']} lon={r['london_share'] if r['london_share'] is None else round(r['london_share'],2)} {r['first']}..{r['last']} {','.join(r['lists'])[:40]}")
    print("\nReference rows:")
    for i, (a, r) in enumerate(out):
        if a.startswith(("CAND:", "CTRL:")):
            print(f"  rank {i+1:4d} {a:30s} LR={r['LR_total']:.3f} " + " ".join(f"{k[:5]}={v:.2f}" for k, v in r["LR"].items()))


if __name__ == "__main__":
    main()
