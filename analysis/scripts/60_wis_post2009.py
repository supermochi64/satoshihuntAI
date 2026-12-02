"""Post-2009 where-is-satoshi corpora: r/Bitcoin comments (7.5M, 2009-2019, per-author files) + bitcoin-dev + cypherpunks-cpunks2 (2010s).
CAVEAT: written after Satoshi's texts were public -> style accommodation possible; a high score here is weaker evidence than pre-2009.
Satoshi-habit screen (A_ise<=0.4 or None, B_brit>=0.3, dbl>=0.5 when measurable) on own text (quote lines removed), >=4000 words.
Leads -> corpus/leads_usenet/{wr|wp}_<slug> (all dates).  Output analysis/results/wis/post2009_screen.json"""
import glob, json, os, re, sys, importlib.util
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("sc20", Path(__file__).parent / "20_spelling_classes.py")
SC = importlib.util.module_from_spec(spec); spec.loader.exec_module(SC)
BASE = ROOT / "corpus/population/where-is-satoshi/data"


def own(t): return "\n".join(l for l in t.split("\n") if not l.lstrip().startswith((">", "&gt;", "|")) and not re.match(r"^.{0,90}(wrote|writes):\s*$", l))


def one(args):
    src, f = args
    t = open(f, errors="replace").read()
    if len(t) < 20000: return None
    if src == "reddit":
        recs = re.split(r"^@_date: (.*)$", t, flags=re.M)[1:]; recs = [(recs[i].strip(), recs[i + 1]) for i in range(0, len(recs) - 1, 2)]
        name = (re.search(r"^@_author: (.*)$", t, re.M) or [None, Path(f).stem])[1]
    else:
        p = re.split(r"^@_date: (.*)\n@_author: (.*)\n@_subject: (.*)\n", t, flags=re.M)
        recs = [(p[i].strip(), p[i + 3]) for i in range(1, len(p) - 3, 4)]; name = p[2].strip() if len(p) > 2 else Path(f).stem
    e = {"w": 0, "a1": 0, "a2": 0, "b1": 0, "b2": 0, "got": 0, "dd": 0, "ds": 0, "docs": [], "y": set()}
    for date, body in recs:
        if not date[:4].isdigit() or date[:4] < "2009": continue
        x = own(body).strip(); w = len(x.split())
        if w < 5: continue
        e["w"] += w; e["y"].add(date[:4])
        a1, a2, b1, b2 = SC.classes(x); e["a1"] += a1; e["a2"] += a2; e["b1"] += b1; e["b2"] += b2
        e["got"] += len(re.findall(r"\bgotten\b", x, re.I))
        e["dd"] += len(re.findall(r"[a-z\)][.?!]  +[A-Z]", x)); e["ds"] += len(re.findall(r"[a-z\)][.?!] [A-Z]", x))
        if w >= 10: e["docs"].append({"author": Path(f).stem, "date": date[:10], "datetime_utc": date.replace(" ", "T"), "genre": "forum" if src == "reddit" else "email",
                                      "groups": src, "source_url": f"wis:{src}/{Path(f).name}", "text": x, "words": w})
    if e["w"] < 4000: return None
    Ai = e["a1"] / (e["a1"] + e["a2"]) if e["a1"] + e["a2"] >= 3 else None
    Bb = e["b1"] / (e["b1"] + e["b2"]) if e["b1"] + e["b2"] >= 3 else None
    dbl = e["dd"] / (e["dd"] + e["ds"]) if e["dd"] + e["ds"] >= 20 else None
    lead = (Ai is None or Ai <= 0.4) and (Bb or 0) >= 0.3 and (dbl is None or dbl >= 0.5)
    row = {"src": src, "author": Path(f).stem, "name": name, "words": e["w"], "years": f"{min(e['y'])}-{max(e['y'])}", "A_ise": Ai, "B_brit": Bb, "dbl": dbl,
           "gotten": e["got"], "lead": bool(lead)}
    if lead:
        slug = ("wr_" if src == "reddit" else "wp_") + re.sub(r"[^a-z0-9]+", "_", Path(f).stem.lower())[:40]
        d = ROOT / "corpus/leads_usenet" / slug; d.mkdir(parents=True, exist_ok=True)
        docs = sorted(e["docs"], key=lambda y: y["date"])
        if len(docs) > 3000: docs = docs[:: len(docs) // 3000 + 1]
        with open(d / "docs.jsonl", "w") as fo:
            for y in docs: fo.write(json.dumps(y) + "\n")
        (d / "SOURCES.md").write_text(f"where-is-satoshi {src} text by {name} (post-2009; accommodation caveat); screen 60.\n")
        l = ROOT / "corpus/leads" / slug
        if not l.exists(): os.symlink(f"../leads_usenet/{slug}", l)
    return row


if __name__ == "__main__":
    jobs = [("reddit", f) for f in glob.glob(str(BASE / "reddit/*.txt"))] + [(s, f) for s in ("bitcoin-dev", "cypherpunks-cpunks2") for f in glob.glob(str(BASE / s / "*.txt"))]
    with ProcessPoolExecutor(12) as ex: rows = [r for r in ex.map(one, jobs, chunksize=64) if r]
    (ROOT / "analysis/results/wis").mkdir(parents=True, exist_ok=True)
    json.dump(rows, open(ROOT / "analysis/results/wis/post2009_screen.json", "w"), indent=1)
    from collections import Counter
    print("authors>=4000w:", Counter(r["src"] for r in rows), " leads:", Counter(r["src"] for r in rows if r["lead"]))
