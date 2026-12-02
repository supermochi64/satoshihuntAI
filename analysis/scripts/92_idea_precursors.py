"""Topic screen (not style): who was publicly thinking about the Bitcoin problem before the whitepaper?
A comment/post dated before CUTOFF (default 2008-11-01) is kept when it touches >= 3 of 6 concept groups and at least one of
{cash, double-spend}.  Per author: number of such comments, distinct groups, snippets.  No word minimum.
Concept groups: cash (e-cash/digital cash/b-money/bit gold/e-gold...), ds (double spending), pow (proof-of-work/hashcash),
ts (timestamp server/hash chain/timechain/Merkle), p2p (peer-to-peer/decentralised/no trusted third party/mint), byz (Byzantine/Sybil/majority).
usage: ... | python 92_idea_precursors.py stdin LABEL      (pushshift or Slashdot JSON lines)
       python 92_idea_precursors.py hn LABEL DIR
-> analysis/results/precursors/<LABEL>.json"""
import calendar, glob, html, json, os, re, sys, time
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
MING = int(os.environ.get("MING", "3"))
CUT = os.environ.get("CUTOFF", "2008-11-01"); CUT_TS = calendar.timegm(time.strptime(CUT, "%Y-%m-%d"))
G = {"cash": r"electronic cash|e-?cash\b|digital cash|digital currenc|electronic currenc|digital money|electronic money|crypto-?currenc|b-money|bit ?gold|e-?gold\b|digital coin|electronic coin|anonymous (?:cash|money|payment)",
     "ds": r"double[- ]spen",
     "pow": r"proof[- ]of[- ]work|hashcash|hash ?cash|cpu power|computational puzzle|partial hash collision",
     "ts": r"time-?stamp(?:ing)? (?:server|service)|time-?chain|hash chain|chain of (?:hashes|blocks|signatures|proofs)|merkle|block ?chain",
     "p2p": r"peer[- ]to[- ]peer|\bp2p\b|decentrali[sz]|trusted third part|no (?:central|trusted) (?:authority|party|server|mint|bank)|without (?:a|any) (?:central|trusted)|\bthe mint\b|distributed (?:ledger|database|consensus)",
     "byz": r"byzantine|sybil|majority of (?:the )?(?:nodes|cpu|peers|network)|51 ?%"}
RX = {k: re.compile(v, re.I) for k, v in G.items()}
PRE = re.compile(r"(?i)double[- ]spen|e-?cash\b|digital cash|electronic cash|b-money|bit ?gold|hashcash|digital currenc|electronic currenc|crypto-?currenc|digital money|electronic money|e-?gold\b|digital coin|electronic coin|anonymous (?:cash|money|payment)")


def test(t):
    if not PRE.search(t): return None
    g = [k for k, r in RX.items() if r.search(t)]
    return g if len(g) >= MING else None


def chunk(lines):
    out = []
    for line in lines:
        if not PRE.search(line.decode("utf-8", "replace")): continue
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
        g = test(b)
        if g: out.append((a, ts, g, b[:1500], str(d.get("id"))))
    return out


def hn_file(f):
    import pyarrow.parquet as pq
    out = []
    for d in pq.read_table(f, columns=["id", "by", "time", "text", "title"]).to_pylist():
        if not d["by"] or d["time"].timestamp() >= CUT_TS: continue
        b = html.unescape(re.sub(r"<[^>]+>", "\n", (d["title"] or "") + "\n" + (d["text"] or "")))
        g = test(b)
        if g: out.append((d["by"], int(d["time"].timestamp()), g, b[:1500], str(d["id"])))
    return out


def stdin_chunks(n=30000):
    buf = []
    for line in sys.stdin.buffer:
        buf.append(line)
        if len(buf) >= n: yield buf; buf = []
    if buf: yield buf


if __name__ == "__main__":
    import multiprocessing as mp
    kind, label = sys.argv[1], sys.argv[2]; hits = []
    with mp.Pool(12) as pool:
        it = pool.imap_unordered(chunk, stdin_chunks()) if kind == "stdin" else pool.imap_unordered(hn_file, sorted(glob.glob(os.path.join(sys.argv[3], "*.parquet"))))
        for o in it: hits += o
    A = defaultdict(lambda: {"n": 0, "groups": set(), "items": []})
    for a, ts, g, b, i in hits:
        r = A[a]; r["n"] += 1; r["groups"] |= set(g); r["items"].append({"date": time.strftime("%Y-%m-%d %H:%M", time.gmtime(ts)), "groups": g, "id": i, "text": b})
    rows = [{"author": a, "n": r["n"], "groups": sorted(r["groups"]), "items": sorted(r["items"], key=lambda x: (-len(x["groups"]), x["date"]))[:12]} for a, r in A.items()]
    rows.sort(key=lambda r: (-len(r["groups"]), -r["n"]))
    out = ROOT / "analysis/results/precursors"; out.mkdir(parents=True, exist_ok=True)
    json.dump({"label": label, "cutoff": CUT, "comments": len(hits), "authors": len(rows), "rows": rows}, open(out / f"{label}.json", "w"), indent=1)
    print(f"{label}: matching comments={len(hits)} authors={len(rows)}")
    for r in rows[:30]:
        x = r["items"][0]; print(f"  g={len(r['groups'])} n={r['n']:3d} {r['author'][:28]:28s} {x['date']} {x['groups']} | " + re.sub(r"\s+", " ", x["text"])[:170])
