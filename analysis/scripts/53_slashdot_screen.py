"""Slashdot 35M comments (archive.org 35-million-slashdot-comments, downloaded + md5-verified by Codex 13 Nov 2026).
Streamed: xz -dc slashdot.json.xz | python 53_slashdot_screen.py   (runs on the box; no copy on disk)
Record: {"id","text","score":[n,label],"author":[name,uid],"time":"Thursday September 22 2005 10:06AM"} (site time, no zone).
Pass 1 (no KEEP): per registered user, comments before 2008-11-01: words, A_ise, B_brit, dbl (raw whitespace preserved),
  gotten, hour histogram (site clock) -> analysis/results/slashdot/screen.json
Pass 2 (KEEP=<file of uids>): write those users' pre-Nov-2008 texts to corpus/leads_usenet/sd_<uid>/docs.jsonl + symlink into corpus/leads."""
import json, os, re, sys, importlib.util
from collections import defaultdict
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("sc20", Path(__file__).parent / "20_spelling_classes.py")
SC = importlib.util.module_from_spec(spec); spec.loader.exec_module(SC)
KEEP = set(open(os.environ["KEEP"]).read().split()) if os.environ.get("KEEP") else None
DD = re.compile(r"[a-z\)][.?!]  +[A-Z]"); DS = re.compile(r"[a-z\)][.?!] [A-Z]"); GOT = re.compile(r"\bgotten\b", re.I)


def parse_t(s):
    try: return datetime.strptime(s, "%A %B %d %Y %I:%M%p")
    except Exception: return None


def work(lines):
    acc = {}; docs = defaultdict(list); first = None; last = None
    for l in lines:
        try: r = json.loads(l)
        except Exception: continue
        a = r.get("author") or [None, None]
        uid = str(a[1]) if len(a) > 1 and a[1] else None
        if not uid or (a[0] or "").lower().startswith("anonymous coward"): continue
        dt = parse_t(r.get("time") or "")
        if dt is None: continue
        first = min(first, dt) if first else dt; last = max(last, dt) if last else dt
        if dt >= datetime(2008, 11, 1): continue
        t = r.get("text") or ""; w = len(t.split())
        if w < 3: continue
        if KEEP is not None:
            if uid in KEEP and w >= 10:
                docs[uid].append({"author": uid, "date": dt.date().isoformat(), "datetime_utc": None, "site_time": dt.isoformat(), "genre": "comment",
                                  "groups": "slashdot", "source_url": f"slashdot:{r.get('id')}", "text": t, "words": w})
            continue
        e = acc.get(uid)
        if e is None: e = acc[uid] = [a[0], 0, 0, 0, 0, 0, 0, 0, 0, 0, [0] * 24, 9999, 0]
        a1, a2, b1, b2 = SC.classes(t)
        e[1] += 1; e[2] += w; e[3] += a1; e[4] += a2; e[5] += b1; e[6] += b2; e[7] += len(GOT.findall(t))
        e[8] += len(DD.findall(t)); e[9] += len(DS.findall(t)); e[10][dt.hour] += 1; e[11] = min(e[11], dt.year); e[12] = max(e[12], dt.year)
    return acc, dict(docs), first, last


def chunks(f, n=20000):
    buf = []
    for l in f:
        buf.append(l)
        if len(buf) >= n: yield buf; buf = []
    if buf: yield buf


if __name__ == "__main__":
    tot = {}; seen = 0; tmin = tmax = None
    out = ROOT / "analysis/results/slashdot"; out.mkdir(parents=True, exist_ok=True)
    fh = {}
    with Pool(12) as P:
        for i, (acc, docs, f0, f1) in enumerate(P.imap_unordered(work, chunks(sys.stdin.buffer), chunksize=1)):
            seen += 1
            if f0: tmin = min(tmin, f0) if tmin else f0; tmax = max(tmax, f1) if tmax else f1
            for u, e in acc.items():
                t = tot.get(u)
                if t is None: tot[u] = e; continue
                for k in range(1, 10): t[k] += e[k]
                t[10] = [x + y for x, y in zip(t[10], e[10])]; t[11] = min(t[11], e[11]); t[12] = max(t[12], e[12])
            for u, ds in docs.items(): fh.setdefault(u, []).extend(ds)      # held in memory (open-file limit)
            if i % 100 == 0: print("chunks", i, "users", len(tot), "kept", len(fh), "range", tmin, tmax, flush=True)
    for u, ds in fh.items():
        d = ROOT / "corpus/leads_usenet" / f"sd_{u}"; d.mkdir(parents=True, exist_ok=True)
        with open(d / "docs.jsonl", "w") as f:
            for x in sorted(ds, key=lambda x: x["site_time"]): f.write(json.dumps(x) + "\n")
        (d / "SOURCES.md").write_text(f"Slashdot comments by uid {u} (archive.org 35-million-slashdot-comments); screen 53.\n")
        l = ROOT / "corpus/leads" / f"sd_{u}"
        if not l.exists(): os.symlink(f"../leads_usenet/sd_{u}", l)
    print("DONE chunks", seen, "time range", tmin, tmax, flush=True)
    if KEEP is not None: sys.exit(0)
    rows = []
    for u, e in tot.items():
        if e[2] < 3000: continue
        A = e[3] / (e[3] + e[4]) if e[3] + e[4] >= 3 else None
        B = e[5] / (e[5] + e[6]) if e[5] + e[6] >= 3 else None
        dbl = e[8] / (e[8] + e[9]) if e[8] + e[9] >= 20 else None
        rows.append({"uid": u, "name": e[0], "n": e[1], "words": e[2], "A_ise": A, "B_brit": B, "dbl": dbl, "gotten": e[7], "hrs": e[10],
                     "years": f"{e[11]}-{e[12]}"})
    json.dump(rows, open(out / "screen.json", "w"))
    print("users >=3000 words pre-Nov-2008:", len(rows))
