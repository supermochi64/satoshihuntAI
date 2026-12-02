"""Combined profile screen (traits fixed from Satoshi's own data before running):
  T1 '-ize' spelling (A -ise share < 0.5)          T2 British B-class (-our/-ll-/grey/cheque) share >= 0.5
  T3 uses 'gotten' (North American)                 T4 double spacing >= 0.7 (2005-11 preferred, else all)
  T5 US-Pacific Date offsets >= 50% OR diurnal LR >= 1 (from screen.json)
  T6 stylometry percentile (mean of Delta & masked cosine) <= 0.20 (from screen.json)
Satoshi's hidden e-mails (CTRL:SATOSHI_EMAILS) are the positive control.  Base rates per trait are reported, and
the expected number of chance matches for >= k traits is computed under independence."""
import sys, re, json, sqlite3, zlib
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import importlib.util
spec = importlib.util.spec_from_file_location("20_spelling_classes", Path(__file__).parent / "20_spelling_classes.py")
sc = importlib.util.module_from_spec(spec); sys.modules[spec.name] = sc; spec.loader.exec_module(sc)
ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "analysis/cache/population.sqlite"
US = {y: (a, b) for y, a, b in [(1993,'04-04','10-31'),(1994,'04-03','10-30'),(1995,'04-02','10-29'),(1996,'04-07','10-27'),(1997,'04-06','10-26'),(1998,'04-05','10-25'),(1999,'04-04','10-31'),(2000,'04-02','10-29'),(2001,'04-01','10-28'),(2002,'04-07','10-27'),(2003,'04-06','10-26'),(2004,'04-04','10-31'),(2005,'04-03','10-30'),(2006,'04-02','10-29'),(2007,'03-11','11-04'),(2008,'03-09','11-02'),(2009,'03-08','11-01'),(2010,'03-14','11-07'),(2011,'03-13','11-06'),(2012,'03-11','11-04'),(2013,'03-10','11-03'),(2014,'03-09','11-02'),(2015,'03-08','11-01'),(2016,'03-13','11-06')]}


def feats(author):
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    rows = con.execute("SELECT date, dt, off, text FROM m WHERE author=?", (author,)).fetchall()
    con.close()
    txt = "\n".join(r[3] for r in rows)
    a1, a2, b1, b2 = sc.classes(txt)
    words = len(txt.split())
    gotten = len(re.findall(r"\bgotten\b", txt, re.I))
    def dbl(rs):
        d = s = 0
        for r in rs:
            d += len(re.findall(r"[a-z\)][.?!]  +[A-Z]", r[3])); s += len(re.findall(r"[a-z\)][.?!] [A-Z]", r[3]))
        return (d / (d + s), d + s) if d + s else (None, 0)
    ds, n = dbl([r for r in rows if "2005" <= (r[0] or "")[:4] <= "2011"])
    if n < 50:
        ds, n = dbl(rows)
    pac = tot = 0
    for d, dt, off, _ in rows:
        if off and dt and dt[:4].isdigit() and int(dt[:4]) in US:
            a, b = US[int(dt[:4])]; dst = a <= dt[5:10] < b
            tot += 1; pac += off == ("-0700" if dst else "-0800")
    return author, {"words": words, "A": a1 / (a1 + a2) if a1 + a2 >= 5 else None, "B": b1 / (b1 + b2) if b1 + b2 >= 5 else None,
                    "gotten": gotten, "dbl": ds if n >= 30 else None, "pacific": pac / tot if tot >= 10 else None}


if __name__ == "__main__":
    con = sqlite3.connect(DB)
    authors = [a for (a,) in con.execute("SELECT author FROM m GROUP BY author HAVING SUM(words) >= 5000")]
    con.close()
    with ProcessPoolExecutor(4) as ex:
        F = dict(ex.map(feats, authors, chunksize=8))
    S = {r["author"]: r for r in json.load(open(ROOT / "analysis/results/population/screen.json"))["ranking"]}
    rows = []
    for a, f in F.items():
        s = S.get(a, {})
        styl = None
        if s.get("delta_pct") is not None:
            styl = (s["delta_pct"] + s["cos_pct"]) / 2
        diur = s.get("LR", {}).get("diurnal")
        t = {"T1_ize": f["A"] is not None and f["A"] < 0.5,
             "T2_britB": f["B"] is not None and f["B"] >= 0.5,
             "T3_gotten": f["gotten"] > 0,
             "T4_dbl": f["dbl"] is not None and f["dbl"] >= 0.7,
             "T5_pacific": (f["pacific"] is not None and f["pacific"] >= 0.5) or (diur is not None and diur >= 1),
             "T6_stylo": styl is not None and styl <= 0.2}
        rows.append((a, sum(t.values()), t, f, styl, s.get("name")))
    base = {k: np.mean([r[2][k] for r in rows]) for k in rows[0][2]}
    print("base rates:", {k: round(v, 3) for k, v in base.items()}, " n authors:", len(rows))
    p = list(base.values())
    for k in (4, 5, 6):
        # P(at least k of 6 independent Bernoullis) by enumeration
        tot = 0.0
        for m in range(k, 7):
            for idx in combinations(range(6), m):
                pr = 1.0
                for i in range(6):
                    pr *= p[i] if i in idx else (1 - p[i])
                tot += pr
        print(f"expected authors with >= {k} traits by chance: {tot * len(rows):.1f}; observed: {sum(r[1] >= k for r in rows)}")
    print("\nAuthors with >= 4 of 6 traits:")
    for a, k, t, f, styl, name in sorted(rows, key=lambda r: -r[1]):
        if k < 4: break
        print(f"  {k}/6 {a[:36]:36s} {str(name)[:22]:22s} w={f['words']:7d} A={f['A'] if f['A'] is None else round(f['A'],2)} B={f['B'] if f['B'] is None else round(f['B'],2)} "
              f"gotten={f['gotten']:3d} dbl={f['dbl'] if f['dbl'] is None else round(f['dbl'],2)} pac={f['pacific'] if f['pacific'] is None else round(f['pacific'],2)} "
              f"stylo_pct={styl if styl is None else round(styl,3)} missing={[x for x,v in t.items() if not v]}")
    json.dump({a: {"k": k, "traits": t, "feats": f, "stylo": styl} for a, k, t, f, styl, _ in rows},
              open(ROOT / "analysis/results/population/profile_match.json", "w"), indent=1, default=float)
