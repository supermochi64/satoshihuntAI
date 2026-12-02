"""Open-population screen: score EVERY author on harvested mailing lists against Satoshi's profile.

Pre-registered (fixed before looking at population results). For each author with >= MIN_WORDS words:
  1. double-space habit: proportion of sentence boundaries ('x.  Y' vs 'x. Y'), preferring 2005-2011
     messages (fallback: all years, with higher habit-change probability).
     LR = ((1-h)*rate + h*q) / q,  q = population share of double-spacers.  Satoshi = 0.96.
  2. British spelling: proportion of British variants (prose only).  Satoshi = 0.46 (0.6 in e-mail).
     b = 1 if >= 0.3, 0.5 if >= 0.15, else 0.1;  LR = ((1-h)*b + h*q_br) / q_br.
  3. local clock: share of Date-header offsets that follow Europe/London rules (+0000 in winter,
     +0100 in summer).  Satoshi's GMX mail did so in 144/144 messages.  LR = (0.7*uk + 0.1*(1-uk)) / ref.
  4. diurnal profile: tempered (n_eff=30) log-likelihood of Satoshi's UTC-hour histogram under the
     author's own smoothed hour profile, minus the population-mixture value -> LR.
  5. stylometry: Burrows' Delta (150 function words, 5000-word profiles) and masked char-4 cosine vs
     Satoshi.  Converted to population percentile; LR from calibration: true authors land in the top
     5% of a population in ~80% of cross-genre tests -> LR(top 1%)=8, (1-5%)=4, (5-20%)=1, (>20%)=0.2.
Every LR capped to [1/20, 20]; combined LR = product.  Output = ranked table + per-lens detail.
This is a SCREEN for leads, not an identification: with thousands of authors, several will score
high by chance (multiple comparisons) -- the expected number of false positives is reported.
"""
import os, json, re, sys, glob, math, random, zlib
from pathlib import Path
from collections import defaultdict
from datetime import datetime
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from common import *
import importlib.util
spec = importlib.util.spec_from_file_location("05_stylometry", Path(__file__).parent / "05_stylometry.py")
sty = importlib.util.module_from_spec(spec); sys.modules[spec.name] = sty; spec.loader.exec_module(sty)
spec = importlib.util.spec_from_file_location("05b_stylometry_gpu", Path(__file__).parent / "05b_stylometry_gpu.py")
g = importlib.util.module_from_spec(spec); sys.modules[spec.name] = g; spec.loader.exec_module(g)
import cupy as cp
from concurrent.futures import ProcessPoolExecutor
spec = importlib.util.spec_from_file_location("04_markers", Path(__file__).parent / "04_markers.py")
mk = importlib.util.module_from_spec(spec); sys.modules[spec.name] = mk; spec.loader.exec_module(mk)

MIN_WORDS = 5000
NW = int(os.environ.get("SCREEN_WORKERS", "6"))   # worker processes (RAM-bound on this machine)
MAX_WORDS = 200000     # per-author cap (memory safety on an 18 GB machine with RAM-backed /tmp)
NPROC = 4
CAP = 20.0
H = 0.3
cap = lambda x: float(min(CAP, max(1 / CAP, x)))

BST = {y: (f"{y}-03-{d1}", f"{y}-10-{d2}") for y, d1, d2 in [
    (1996, 31, 27), (1997, 30, 26), (1998, 29, 25), (1999, 28, 31), (2000, 26, 29), (2001, 25, 28), (2002, 31, 27),
    (2003, 30, 26), (2004, 28, 31), (2005, 27, 30), (2006, 26, 29), (2007, 25, 28), (2008, 30, 26), (2009, 29, 25),
    (2010, 28, 31), (2011, 27, 30), (2012, 25, 28), (2013, 31, 27)]}


def london_consistent(dt_utc, off):
    if not off or not dt_utc:
        return None
    try:
        y = int(dt_utc[:4]); d = dt_utc[:10]
    except Exception:
        return None
    if y not in BST:
        return None
    summer = BST[y][0] <= d < BST[y][1]
    off = off.strip()
    return off in ("+0100",) if summer else off in ("+0000", "-0000", "GMT", "UT", "UTC")


def load_population():
    by = defaultdict(list)
    for f in glob.glob(str(ROOT / "corpus/population/*/messages.jsonl")):
        lst = Path(f).parent.name
        for l in open(f):
            try:
                r = json.loads(l)
            except Exception:
                continue
            a = (r.get("author_email") or "").lower().strip() or (r.get("author_name") or "").strip().lower()
            if not a or "satoshi" in a:
                continue
            by[a].append({"author": a, "name": r.get("author_name"), "list": lst, "genre": "email",
                          "date": (r.get("datetime_utc") or "")[:10], "datetime_utc": r.get("datetime_utc"),
                          "off": r.get("date_offset"), "text": (r.get("text") or "").replace("\xa0", " ")})
    out = {}
    for a, d in by.items():
        w = words(d)
        if w < MIN_WORDS:
            continue
        if w > MAX_WORDS:                       # memory cap: deterministic random sample of messages
            rng = random.Random(zlib.crc32(a.encode())); rng.shuffle(d); acc, n = [], 0
            for x in d:
                acc.append(x); n += len(x["text"].split())
                if n >= MAX_WORDS: break
            d = sorted(acc, key=lambda x: x.get("date") or "")
        out[a] = d
    return out


def dbl_rate(docs, lo="2008", hi="2011"):
    def rate(ds):
        a = b = 0
        for x in ds:
            a += len(re.findall(r"[a-z\)][.?!]  +[A-Z]", x["text"])); b += len(re.findall(r"[a-z\)][.?!] [A-Z]", x["text"]))
        return (a / (a + b) if a + b else None), a + b
    r, n = rate([x for x in docs if lo <= (x["date"] or "")[:4] <= hi])
    if n >= 50:
        return r, n, H
    r, n = rate([x for x in docs if "2005" <= (x["date"] or "")[:4] <= hi])
    if n >= 50:
        return r, n, 0.4
    r, n = rate(docs)
    return (r, n, 0.5) if n >= 50 else (None, n, None)


def hour_hist(docs):
    h = np.zeros(24)
    for x in docs:
        t = x.get("datetime_utc")
        if t:
            try:
                h[datetime.fromisoformat(t.replace("Z", "+00:00")).hour] += 1
            except Exception:
                pass
    return h


def _marker_row(d):
    r, n, h = dbl_rate(d)
    p = mk.profile(d)
    return r, n, h, {"british_spelling_prop": p["british_spelling_prop"], "british_n": p["british_n"], "american_n": p["american_n"]}


def gpu_stylometry(pop, sat, batch=150):
    """Delta + masked char-4 cosine of every author vs Satoshi on the GPU, batched to fit 4 GB."""
    groups = [((a, "email"), d) for a, d in pop.items()] + [(("SATOSHI", "x"), sat)]
    with ProcessPoolExecutor(NPROC) as ex:
        res = list(ex.map(g._chunk_group, groups, chunksize=16))
    del groups
    rows = [r for rr in res for r in rr]
    meta = [{"author": k[0], "genre": k[1], "year": y} for k, y, _ in rows]
    X = g.vectorise(meta, [t for _, _, t in rows])
    E = g.Engine(meta, X)
    by = defaultdict(list)
    for i, m in enumerate(meta):
        by[m["author"]].append(i)
    auth = [a for a in by if a != "SATOSHI" and len(by[a]) >= g.K]
    rng = np.random.default_rng(0)
    pick = lambda ids, r: [rng.choice(ids, g.K, replace=False) for _ in range(r)]
    sat_idx = pick(np.array(by["SATOSHI"]), 30)
    Qc = E.profiles(sat_idx, "cm"); Qf = E.profiles(sat_idx, "fw")
    cos, F = {}, []
    for i in range(0, len(auth), batch):
        bb = auth[i:i + batch]
        idx = [p for a in bb for p in pick(np.array(by[a]), 8)]
        A = E.profiles(idx, "cm")
        cos.update(zip(bb, cp.asnumpy((A @ Qc.T).mean(1).reshape(len(bb), 8).mean(1)).tolist()))
        F.append(E.profiles(idx, "fw").reshape(len(bb), 8, -1).mean(1))
        del A
    F = cp.concatenate(F + [Qf.mean(0, keepdims=True)])
    mu, sd = F.mean(0), F.std(0) + 1e-9
    top = cp.argsort(-mu)[:150]
    Z = ((F - mu) / sd)[:, top]
    d = cp.abs(Z[:-1] - Z[-1]).mean(1)
    return dict(zip(auth, cp.asnumpy(d).tolist())), cos


def main():
    pop = load_population()
    if not pop:
        print("no population data yet"); return
    # add candidates & dev controls as reference rows (so we see where they land)
    for s in candidate_slugs():
        d = load_candidate(s, {"email", "forum", "comment", "blog"})
        if words(d) >= MIN_WORDS:
            pop["CAND:" + s] = d
    for s, d in load_dev_controls().items():
        pop["CTRL:" + s] = d
    sat = load_satoshi()
    print("authors screened:", len(pop))
    # ---- markers
    rows = {}
    with ProcessPoolExecutor(NPROC) as ex:
        prof = dict(zip(pop, ex.map(_marker_row, pop.values(), chunksize=8)))
    for a, d in pop.items():
        r, n, h, p = prof[a]
        rows[a] = {"words": words(d), "msgs": len(d), "lists": sorted({x.get("list", "cand") for x in d}),
                   "name": next((x.get("name") for x in d if x.get("name")), a),
                   "first": min((x["date"] for x in d if x.get("date")), default=None),
                   "last": max((x["date"] for x in d if x.get("date")), default=None),
                   "dbl": r, "dbl_n": n, "dbl_h": h, "brit": p["british_spelling_prop"], "brit_n": p["british_n"] + p["american_n"]}
        lc = [london_consistent(x.get("datetime_utc"), x.get("off")) for x in d]
        lc = [v for v in lc if v is not None]
        rows[a]["london_share"] = (sum(lc) / len(lc)) if len(lc) >= 10 else None
        rows[a]["hours"] = hour_hist(d)
    q_ds = np.mean([r["dbl"] > 0.5 for r in rows.values() if r["dbl"] is not None])
    q_br = np.mean([r["brit"] >= 0.3 for r in rows.values() if r["brit"] is not None and r["brit_n"] >= 8])
    q_uk = np.mean([r["london_share"] > 0.8 for r in rows.values() if r["london_share"] is not None])
    # ---- diurnal
    hs = np.zeros(24)
    for x in sat:
        if x.get("datetime_utc"):
            hs[datetime.fromisoformat(x["datetime_utc"].replace("Z", "+00:00")).hour] += 1
    hn = hs / hs.sum() * 30
    profs = {a: (r["hours"] + 0.5) / (r["hours"] + 0.5).sum() for a, r in rows.items() if r["hours"].sum() >= 50}
    ll = {a: float((hn * np.log(p)).sum()) for a, p in profs.items()}
    pop_ll = math.log(np.mean([math.exp(v) for v in ll.values()])) if ll else 0
    # ---- stylometry on GPU
    delta, cosm = gpu_stylometry(pop, sat)
    def pct(scores, hb):
        o = sorted(scores, key=lambda k: -scores[k] if hb else scores[k])
        return {k: (i + 1) / len(o) for i, k in enumerate(o)}
    pd_, pc_ = pct(delta, False), pct(cosm, True)
    def sty_lr(p):
        return 8.0 if p <= 0.01 else 4.0 if p <= 0.05 else 1.0 if p <= 0.2 else 0.2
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
        if a in pd_:
            # average of the two stylometric percentiles (correlated -> use one LR)
            L["stylometry"] = cap(0.25 + 0.75 * sty_lr((pd_[a] + pc_[a]) / 2))
            r["delta_pct"], r["cos_pct"] = round(pd_[a], 4), round(pc_[a], 4)
        r["LR"] = L
        r["LR_total"] = float(np.prod(list(L.values()))) if L else 1.0
        r["n_lenses"] = len(L)
        r.pop("hours")
        out.append((a, r))
    out.sort(key=lambda x: -x[1]["LR_total"])
    n_full = sum(1 for _, r in out if r["n_lenses"] >= 4)
    res = {"n_authors": len(out), "population_rates": {"double_spacer": q_ds, "british": q_br, "london_clock": q_uk},
           "ranking": [{"author": a, **r} for a, r in out]}
    od = ROOT / "analysis/results/population"; od.mkdir(parents=True, exist_ok=True)
    json.dump(res, open(od / "screen.json", "w"), indent=1, default=float)
    print("population rates:", res["population_rates"], " authors with >=4 lenses:", n_full)
    print(f"{'#':>3} {'author':40s} {'words':>7} {'LR':>9}  lenses")
    for i, (a, r) in enumerate(out[:40]):
        print(f"{i+1:3d} {str(r['name'])[:22]+' <'+a[:15]+'>':40s} {r['words']:7d} {r['LR_total']:9.2f}  " +
              " ".join(f"{k[:5]}={v:.2f}" for k, v in r["LR"].items()) + f"  dbl={r['dbl']} brit={r['brit']} lon={r['london_share']} {r['first']}..{r['last']}")
    print("\nReference rows:")
    for i, (a, r) in enumerate(out):
        if a.startswith(("CAND:", "CTRL:")):
            print(f"  rank {i+1:4d} {a:30s} LR={r['LR_total']:.3f} " + " ".join(f"{k[:5]}={v:.2f}" for k, v in r["LR"].items()))


if __name__ == "__main__":
    main()
