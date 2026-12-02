"""Collect a small text sample per author for neural style embeddings (no 3000-word minimum: >= MINDOCS comments of 40-300 words).
Reservoir of K comments per author, own text, dated before CUTOFF (default 2011-05-01), Bitcoin-topic comments dropped.
usage: ... | python 95_style_samples.py stdin LABEL OUTDIR    (pushshift / Slashdot JSON lines)
       python 95_style_samples.py hn LABEL OUTDIR DIR
-> OUTDIR/<LABEL>.jsonl  {"a": author, "n": qualifying comments seen, "t": [texts]}"""
import calendar, glob, html, json, os, random, re, sys, time
from pathlib import Path
K = 12; MINDOCS = int(os.environ.get("MINDOCS", "8"))
CUT_TS = calendar.timegm(time.strptime(os.environ.get("CUTOFF", "2011-05-01"), "%Y-%m-%d"))
SKIP = re.compile(r"(?i)bitcoin|satoshi|nakamoto|block ?chain")
own = lambda t: "\n".join(l for l in t.split("\n") if not l.lstrip().startswith((">", "&gt;", "|")))


def ok(b):
    if SKIP.search(b): return None
    b = own(html.unescape(b)).strip(); n = len(b.split())
    return b[:2000] if 40 <= n <= 300 else None


def add(acc, a, b, rng):
    r = acc.get(a)
    if r is None: r = acc[a] = [0, []]
    r[0] += 1
    if len(r[1]) < K: r[1].append(b)
    else:
        j = rng.randrange(r[0])
        if j < K: r[1][j] = b


def chunk(lines):
    acc = {}; rng = random.Random(len(lines) + len(lines[0]))
    for line in lines:
        try: d = json.loads(line)
        except Exception: continue
        a = d.get("author")
        if isinstance(a, list):
            if len(a) < 2 or not a[1]: continue
            a = f"sd:{a[1]}:{a[0]}"; b = d.get("text") or ""
            try: ts = calendar.timegm(time.strptime(d.get("time") or "", "%A %B %d %Y %I:%M%p"))
            except Exception: continue
        else:
            b = d.get("body") or ""; ts = int(d.get("created_utc", 0))
            if not a or a == "[deleted]": continue
        if ts >= CUT_TS: continue
        b = ok(b)
        if b: add(acc, a, b, rng)
    return acc


def hn_file(f):
    import pyarrow.parquet as pq
    acc = {}; rng = random.Random(f)
    for d in pq.read_table(f, columns=["by", "time", "text"]).to_pylist():
        if not d["by"] or d["time"].timestamp() >= CUT_TS: continue
        b = ok(re.sub(r"<[^>]+>", "\n", d["text"] or ""))
        if b: add(acc, d["by"], b, rng)
    return acc


def stdin_chunks(n=30000):
    buf = []
    for line in sys.stdin.buffer:
        buf.append(line)
        if len(buf) >= n: yield buf; buf = []
    if buf: yield buf


if __name__ == "__main__":
    import multiprocessing as mp
    kind, label, outdir = sys.argv[1:4]; A = {}; rng = random.Random(1)
    with mp.Pool(10) as pool:
        it = pool.imap_unordered(chunk, stdin_chunks()) if kind == "stdin" else pool.imap_unordered(hn_file, sorted(glob.glob(os.path.join(sys.argv[4], "*.parquet"))))
        for acc in it:
            for a, (n, ts) in acc.items():
                r = A.get(a)
                if r is None: A[a] = [n, ts]; continue
                tot = r[0] + n; pool_ = r[1] + ts
                if len(pool_) > K:                           # weighted merge of two reservoirs
                    w = [r[0] / max(len(r[1]), 1)] * len(r[1]) + [n / max(len(ts), 1)] * len(ts)
                    idx = set()
                    while len(idx) < K: idx.add(rng.choices(range(len(pool_)), w)[0])
                    pool_ = [pool_[i] for i in idx]
                r[0] = tot; r[1] = pool_
    Path(outdir).mkdir(parents=True, exist_ok=True); kept = 0
    with open(Path(outdir) / f"{label}.jsonl", "w") as f:
        for a, (n, ts) in A.items():
            if len(ts) >= MINDOCS: f.write(json.dumps({"a": a, "n": n, "t": ts}) + "\n"); kept += 1
    print(f"{label}: authors seen={len(A)} kept(>= {MINDOCS} docs)={kept}")
