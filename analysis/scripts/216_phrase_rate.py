"""Base rate of a phrase in the text store, per venue and era (named-candidate pass, 23 Nov 2026).
Why: the 2011 patent theory (Neal King, Vladimir Oksman, Charles Bry; Fast Company, Penenberg) rests on the shared phrase "computationally impractical to reverse"
(Bitcoin whitepaper, Oct 2008; their application filed 15 Aug 2008, published Feb 2010).  How rare is the phrase among writers before Nov 2008?
  input   text store parquet (author, era, n_words, docs) under STORE; eras 1-2 = before Nov 2008 (Bitcoin-topic documents already dropped by 140)
  output  per venue: author-eras, words, and for every pattern the number of authors, author-eras and occurrences; examples of the rarest pattern
usage: python3 216_phrase_rate.py [VENUE ...]   (STORE=~/satoshis_ssd/store  ERAS=1,2)"""
import glob, json, os, re, sys
from multiprocessing import Pool
from pathlib import Path
import pyarrow.parquet as pq
ROOT = Path(__file__).resolve().parents[2]
STORE = Path(os.environ.get("STORE", os.path.expanduser("~/satoshis_ssd/store"))); ERAS = {int(e) for e in os.environ.get("ERAS", "1,2").split(",")}
PAT = {"computationally impractical": r"computationally\s+impractical",
       "computationally impractical to reverse": r"computationally\s+impractical\s+to\s+reverse",
       "impractical to reverse": r"impractical\s+to\s+reverse",
       "computationally infeasible": r"computationally\s+infeasible",
       "computationally infeasible to reverse": r"computationally\s+infeasible\s+to\s+reverse",
       "computationally impractical for an attacker": r"computationally\s+impractical\s+for\s+an\s+attacker"}
RX = {k: re.compile(v, re.I) for k, v in PAT.items()}


def part(f):
    t = pq.read_table(f, columns=["author", "era", "n_words", "docs"]).to_pydict(); out = {"ae": 0, "words": 0, "hits": {k: [] for k in PAT}}
    for a, e, n, docs in zip(t["author"], t["era"], t["n_words"], t["docs"]):
        if e not in ERAS: continue
        out["ae"] += 1; out["words"] += int(n); txt = "\n".join(docs)
        for k, r in RX.items():
            m = r.findall(txt)
            if m:
                s = r.search(txt); out["hits"][k].append((a, int(e), len(m), txt[max(0, s.start() - 160): s.end() + 160].replace("\n", " ")))
    return out


def main(venues):
    res = {}
    for v in venues:
        files = sorted(glob.glob(str(STORE / v / "part-*.parquet")))
        if not files: continue
        with Pool(min(12, len(files))) as p: parts = p.map(part, files)
        r = {"author_eras": sum(x["ae"] for x in parts), "words": sum(x["words"] for x in parts), "patterns": {}}
        for k in PAT:
            h = [y for x in parts for y in x["hits"][k]]
            r["patterns"][k] = {"authors": len({y[0] for y in h}), "author_eras": len(h), "occurrences": sum(y[2] for y in h), "examples": [list(y) for y in h[:12]]}
        res[v] = r; print(v, r["author_eras"], r["words"], {k: (x["authors"], x["occurrences"]) for k, x in r["patterns"].items()}, flush=True)
    tot = {"author_eras": sum(r["author_eras"] for r in res.values()), "words": sum(r["words"] for r in res.values()),
           "patterns": {k: {q: sum(r["patterns"][k][q] for r in res.values()) for q in ("authors", "author_eras", "occurrences")} for k in PAT}}
    res["_total"] = tot; print("TOTAL", json.dumps(tot), flush=True)
    o = ROOT / "analysis/results/hypothesis/phrase_rate.json"; o.parent.mkdir(parents=True, exist_ok=True); json.dump(res, open(o, "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1:] or ["lists", "lists2", "usenet", "usenet2", "slashdot", "hn", "hn2", "reddit", "reddit2", "named"])
