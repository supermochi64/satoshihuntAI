"""Rare Satoshi 5-grams at population scale, NO word minimum (inverted-index screen; complements the >=3000-word stylometry screens).
Every author in a corpus is scored on how many distinct Satoshi word-5-grams he uses that almost nobody else in that corpus uses.
Positive control: Satoshi's text is split in alternating 40-line blocks; half B is scored as author __SATOSHI_HOLDOUT__ against
5-grams of half A only ('A' columns).  Only own text counts (quoted lines dropped); only text dated before CUTOFF (default 2008-11-01,
i.e. before any Satoshi text was public, so no quoting/accommodation).
usage: python 89_rare5_population.py reddit LABEL FILE.zst [...]     (pushshift RC_*.zst; decoded with `zstd -dc --long=31`)
       python 89_rare5_population.py hn LABEL DIR_WITH_PARQUET
       env CUTOFF=2008-11-01  ->  analysis/results/rare5/<LABEL>.json"""
import calendar, glob, json, math, os, re, subprocess, sys, time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "analysis/results/rare5"
TOK = re.compile(r"[a-z']+")
CUT = os.environ.get("CUTOFF", "2008-11-01")
CUT_TS = calendar.timegm(time.strptime(CUT, "%Y-%m-%d"))
N = 5


def sat_index():
    lines = open(ROOT / "corpus/satoshi/satoshi_all_clean.txt", errors="replace").read().split("\n")
    A = "\n".join(l for i, l in enumerate(lines) if (i // 40) % 2 == 0); B = "\n".join(l for i, l in enumerate(lines) if (i // 40) % 2 == 1)
    g = lambda t: {" ".join(w[i:i + N]) for w in [TOK.findall(t.lower())] for i in range(len(w) - N + 1)}
    ga, gb = g(A), g(B); allg = sorted(ga | gb)
    idx = {s: i for i, s in enumerate(allg)}
    return idx, {idx[s] for s in ga}, B


IDX, IN_A, HOLD = sat_index()
FIRST = {s.split(" ", 1)[0] for s in IDX}


def own(t):
    return "\n".join(l for l in t.split("\n") if not l.lstrip().startswith((">", "&gt;", "|")))


def hits_of(text):
    w = TOK.findall(text.lower()); h = set()
    for i in range(len(w) - N + 1):
        if w[i] in FIRST:
            j = IDX.get(" ".join(w[i:i + N]))
            if j is not None: h.add(j)
    return len(w), h


SKIP = re.compile(r"(?i)bitcoin|satoshi|nakamoto|proof.of.work|block ?chain") if os.environ.get("SKIPBTC") else None


def lines_chunk(lines):
    acc = {}
    for line in lines:
        try: d = json.loads(line)
        except Exception: continue
        a = d.get("author"); b = d.get("body") or ""
        if isinstance(a, list):                               # Slashdot record: author [name, uid], text, time 'Thursday September 22 2005 10:06AM'
            if len(a) < 2 or not a[1]: continue
            a = f"sd:{a[1]}:{a[0]}"; b = d.get("text") or ""
            try: ts = calendar.timegm(time.strptime(d.get("time") or "", "%A %B %d %Y %I:%M%p"))
            except Exception: continue
            if ts >= CUT_TS or (SKIP and SKIP.search(b)): continue
        elif not a or a == "[deleted]" or int(d.get("created_utc", 0)) >= CUT_TS or (SKIP and SKIP.search(b)): continue
        nw, h = hits_of(own(b))
        if nw: merge(acc, a, nw, h)
    return acc


def stdin_chunks(n=30000):
    buf = []
    for line in sys.stdin.buffer:
        buf.append(line)
        if len(buf) >= n: yield buf; buf = []
    if buf: yield buf


def merge(dst, a, nw, h, n=1):
    r = dst.get(a)
    if r is None: r = dst[a] = [0, 0, set()]
    r[0] += nw; r[1] += n; r[2] |= h


def reddit_file(f):
    acc = {}; p = subprocess.Popen(["zstd", "-dc", "--long=31", f], stdout=subprocess.PIPE)
    for line in p.stdout:
        try: d = json.loads(line)
        except Exception: continue
        a = d.get("author")
        if not a or a == "[deleted]" or int(d.get("created_utc", 0)) >= CUT_TS: continue
        nw, h = hits_of(own(d.get("body") or ""))
        if nw: merge(acc, a, nw, h)
    p.wait(); return acc


def hn_file(f):
    import pyarrow.parquet as pq, html
    acc = {}; t = pq.read_table(f, columns=["by", "time", "text", "title", "deleted", "dead"]).to_pylist()
    for d in t:
        if not d["by"] or d["time"].timestamp() >= CUT_TS: continue
        if SKIP and SKIP.search((d["title"] or "") + (d["text"] or "")): continue
        txt = html.unescape(re.sub(r"<[^>]+>", "\n", (d["title"] or "") + "\n" + (d["text"] or "")))
        nw, h = hits_of(own(txt))
        if nw: merge(acc, d["by"], nw, h)
    return acc


if __name__ == "__main__":
    kind, label, src = sys.argv[1], sys.argv[2], sys.argv[3:]
    files = sorted(src) if kind in ("reddit", "stdin") else sorted(glob.glob(os.path.join(src[0], "*.parquet")))
    AUTH = {}
    if kind == "stdin":                                      # JSON lines (pushshift schema) on stdin: `cat RC_*.zst | zstd -dc --long=31 | ...`
        import multiprocessing as mp
        with mp.Pool(12) as pool:
            for acc in pool.imap_unordered(lines_chunk, stdin_chunks(), chunksize=1):
                for a, (nw, n, h) in acc.items(): merge(AUTH, a, nw, h, n)
    else:
      with ProcessPoolExecutor(min(14, len(files))) as ex:
        for acc in ex.map(reddit_file if kind == "reddit" else hn_file, files):
            for a, (nw, n, h) in acc.items(): merge(AUTH, a, nw, h, n)
    hw, hh = hits_of(HOLD); AUTH["__SATOSHI_HOLDOUT__"] = [hw, 1, {j for j in hh if j in IN_A}]
    NA = len(AUTH); df = Counter()
    for a, (nw, n, h) in AUTH.items():
        if a != "__SATOSHI_HOLDOUT__": df.update(h)
    rare_max = max(2, int(NA * 2e-5))                        # a 5-gram is 'rare' if used by <= rare_max authors of the corpus
    names = sorted(IDX, key=IDX.get)
    tot_w = sum(v[0] for v in AUTH.values());
    def score(a, only_a):
        nw, n, h = AUTH[a]
        hs = [j for j in h if df[j] - (0 if a == "__SATOSHI_HOLDOUT__" else 1) < rare_max and (not only_a or j in IN_A)]
        return hs
    lam = {}
    for only_a in (False, True):
        lam[only_a] = sum(len(score(a, only_a)) for a in AUTH if a != "__SATOSHI_HOLDOUT__") / max(tot_w, 1)   # rare hits per word, population
    rows = []
    for a, (nw, n, h) in AUTH.items():
        hs, ha = score(a, False), score(a, True)
        if a != "__SATOSHI_HOLDOUT__" and len(hs) < 2: continue
        k = len(ha) if a == "__SATOSHI_HOLDOUT__" else len(hs); mu = max(lam[a == "__SATOSHI_HOLDOUT__"] * nw, 1e-9)
        # Poisson surprise of k rare hits given the author's word count
        logp = sum(math.log(mu) * i - mu - math.lgamma(i + 1) for i in [k]) if k else 0.0
        tail = -(k * math.log(k / mu) - (k - mu)) / math.log(10) if k > mu else 0.0     # ~log10 P(X>=k), Chernoff bound
        rows.append({"author": a, "words": nw, "posts": n, "rare": len(hs), "rare_A": len(ha), "per10k": round(k / nw * 1e4, 2),
                     "log10p": round(tail, 2), "grams": [names[j] for j in sorted(hs if a != "__SATOSHI_HOLDOUT__" else ha)][:60]})
    rows.sort(key=lambda r: r["log10p"])
    OUT.mkdir(parents=True, exist_ok=True)
    json.dump({"label": label, "cutoff": CUT, "authors": NA, "words": tot_w, "sat_5grams": len(IDX), "rare_max_df": rare_max,
               "lambda_per10k": {str(k): round(v * 1e4, 4) for k, v in lam.items()}, "rows": rows[:400]}, open(OUT / f"{label}.json", "w"), indent=1)
    print(f"{label}: authors={NA} words={tot_w / 1e6:.1f}M rare_max_df={rare_max} lambda/10k={lam[False] * 1e4:.3f}")
    for r in rows[:25]: print(f"  {r['log10p']:7.2f} rare={r['rare']:3d} A={r['rare_A']:3d} words={r['words']:8d} per10k={r['per10k']:7.2f} {r['author']}  {r['grams'][:4]}")
