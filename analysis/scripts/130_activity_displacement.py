"""Timeline test: whose public activity falls away while Satoshi is active and comes back after he leaves?
Monthly post counts per author, normalised by the source's total volume per month (so site growth/decline cancels):
  pre    2007-01 .. 2008-07     (before bitcoin.org / the whitepaper)
  during 2008-11 .. 2010-12     (Satoshi publicly active; last forum post 13 Dec 2010)
  post   2011-05 .. 2012-12     (after his last email, 26 Apr 2011)
  dip      = share(during) / share(pre)        rebound = share(post) / share(during)        V = log(pre/during) + log(post/during)
  r_sat    = Pearson r between the author's normalised monthly share and Satoshi's monthly message count, Nov 2008 - Apr 2011 (negative = quiet when he is busy)
  quiet_peak = author's posts in Satoshi's three busiest months (Jun-Aug 2010) as a share of his 'during' posts (expected 3/26 = 0.115)
  first/last = first and last month seen
Percentiles are among authors of the same source with >= MINPRE posts in 'pre'.
usage: ... | python 130_activity_displacement.py slashdot        (JSON lines on stdin -> analysis/cache/displace/slashdot_months.json.gz)
       python 130_activity_displacement.py usenet                 (merges analysis/cache/codeid/*.json.gz)
       python 130_activity_displacement.py report SOURCE [NAME_REGEX ...]"""
import calendar, glob, gzip, json, math, os, re, sys, time
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; CACHE = ROOT / "analysis/cache/displace"
MONTHS = [f"{y}-{m:02d}" for y in range(2005, 2013) for m in range(1, 13)]
IX = {m: i for i, m in enumerate(MONTHS)}
rng = lambda a, b: [IX[m] for m in MONTHS if a <= m <= b]
PRE, DUR, POST, SATW, PEAK = rng("2007-01", "2008-07"), rng("2008-11", "2010-12"), rng("2011-05", "2012-12"), rng("2008-11", "2011-04"), rng("2010-06", "2010-08")
MINPRE = int(os.environ.get("MINPRE", "40"))


def chunk(lines):
    acc = defaultdict(Counter)
    for line in lines:
        try: d = json.loads(line)
        except Exception: continue
        a = d.get("author") or []
        if len(a) < 2 or not a[1]: continue
        try: t = time.strptime(d.get("time") or "", "%A %B %d %Y %I:%M%p")
        except Exception: continue
        acc[f"{a[1]}:{a[0]}"][f"{t.tm_year}-{t.tm_mon:02d}"] += 1
    return {k: dict(v) for k, v in acc.items()}


def stdin_chunks(n=40000):
    buf = []
    for line in sys.stdin.buffer:
        buf.append(line)
        if len(buf) >= n: yield buf; buf = []
    if buf: yield buf


def metrics(A):
    tot = np.zeros(len(MONTHS))
    for m in A.values():
        for k, v in m.items():
            if k in IX: tot[IX[k]] += v
    tot = np.maximum(tot, 1)
    sat = json.load(open(ROOT / "analysis/results/satoshi_monthly.json")); sv = np.array([sat.get(MONTHS[i], 0) for i in SATW], float)
    rows = {}
    for a, m in A.items():
        x = np.zeros(len(MONTHS))
        for k, v in m.items():
            if k in IX: x[IX[k]] = v
        if x[PRE].sum() < MINPRE: continue
        s = x / tot; e = 0.5 / tot.mean()
        pre, dur, post = s[PRE].mean() + e, s[DUR].mean() + e, s[POST].mean() + e
        xs = s[SATW]; r = float(np.corrcoef(xs, sv)[0, 1]) if xs.std() > 0 else 0.0
        seen = sorted(k for k in m if re.match(r"\d{4}-\d\d$", k))
        rows[a] = {"n_pre": int(x[PRE].sum()), "n_during": int(x[DUR].sum()), "n_post": int(x[POST].sum()), "dip": round(dur / pre, 3), "rebound": round(post / dur, 3),
                   "V": round(math.log(pre / dur) + math.log(post / dur), 3), "r_sat": round(r, 3), "quiet_peak": round(float(x[PEAK].sum() / max(x[DUR].sum(), 1)), 3),
                   "first": seen[0], "last": seen[-1], "by_year": {y: int(sum(v for k, v in m.items() if k.startswith(y))) for y in ("2006", "2007", "2008", "2009", "2010", "2011", "2012")}}
    return rows


if __name__ == "__main__":
    CACHE.mkdir(parents=True, exist_ok=True); mode = sys.argv[1]
    if mode == "slashdot":
        import multiprocessing as mp
        A = defaultdict(Counter)
        with mp.Pool(12) as pool:
            for acc in pool.imap_unordered(chunk, stdin_chunks()):
                for k, v in acc.items(): A[k].update(v)
        A = {k: dict(v) for k, v in A.items() if sum(v.values()) >= 20}
        json.dump(A, gzip.open(CACHE / "slashdot_months.json.gz", "wt")); print("slashdot authors >=20 comments:", len(A))
    elif mode == "usenet":
        A = defaultdict(Counter); N = {}
        for f in glob.glob(str(ROOT / "analysis/cache/codeid/*.json.gz")):
            for k, a in json.load(gzip.open(f, "rt")).items():
                A[k].update(a["months"]); N.setdefault(k, max(a["names"], key=a["names"].get) if a["names"] else "")
        A = {k + " | " + N[k]: dict(v) for k, v in A.items() if sum(v.values()) >= 20}
        json.dump(A, gzip.open(CACHE / "usenet_months.json.gz", "wt")); print("usenet authors >=20 posts:", len(A))
    else:
        src = sys.argv[2]; A = json.load(gzip.open(CACHE / f"{src}_months.json.gz", "rt")); R = metrics(A)
        V = np.array([r["V"] for r in R.values()]); D = np.array([r["dip"] for r in R.values()]); RS = np.array([r["r_sat"] for r in R.values()])
        pc = lambda arr, x: round(float((arr < x).mean()) * 100, 1)
        for r in R.values(): r["V_pct"] = pc(V, r["V"]); r["dip_pct"] = pc(D, r["dip"]); r["r_pct"] = pc(RS, r["r_sat"])
        out = ROOT / "analysis/results/displacement"; out.mkdir(parents=True, exist_ok=True)
        top = sorted(R.items(), key=lambda kv: -kv[1]["V"])
        # strict V: clear presence before, near silence during, clear return
        strict = [(a, r) for a, r in top if r["n_pre"] >= MINPRE and r["dip"] <= 0.15 and r["n_post"] >= 0.3 * r["n_pre"] * 20 / 19]
        json.dump({"source": src, "authors_tested": len(R), "V_percentiles": {str(q): round(float(np.percentile(V, q)), 2) for q in (50, 90, 99, 99.9)},
                   "strict_V": [dict(r, author=a) for a, r in strict[:300]], "named": {}}, open(out / f"{src}.json", "w"), indent=1)
        print(f"{src}: authors with >= {MINPRE} pre-period posts: {len(R)} | V p50/p90/p99 = {np.percentile(V, 50):.2f}/{np.percentile(V, 90):.2f}/{np.percentile(V, 99):.2f} | strict V-shapes: {len(strict)}")
        fmt = lambda a, r: f"  {a[:44]:44s} pre={r['n_pre']:5d} dur={r['n_during']:5d} post={r['n_post']:5d} dip={r['dip']:.2f}({r['dip_pct']}%) reb={r['rebound']:.2f} V={r['V']:.2f}({r['V_pct']}%) r_sat={r['r_sat']:+.2f}({r['r_pct']}%) peak={r['quiet_peak']:.2f} {r['first']}..{r['last']} {list(r['by_year'].values())}"
        for pat in sys.argv[3:]:
            rx = re.compile(pat, re.I); hit = [(a, r) for a, r in R.items() if rx.search(a)]
            if not hit:
                raw = [(a, m) for a, m in A.items() if rx.search(a)]
                print(f"  [{pat}] not testable (fewer than {MINPRE} pre-period posts)" + (": " + "; ".join(f"{a[:40]} total={sum(m.values())} {min(m)}..{max(m)}" for a, m in raw[:3]) if raw else ": not found"))
            for a, r in sorted(hit, key=lambda kv: -kv[1]["n_pre"])[:3]: print(fmt(a, r))
        if len(sys.argv) <= 3:
            print("strongest strict V-shapes:"); [print(fmt(a, r)) for a, r in strict[:25]]
