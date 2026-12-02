"""US patent applications filed 2004-2008 (HUPD dataset, streamed year tarballs): who was patenting the Bitcoin problem space?
Per application filed before 2008-11-01:
  topic : concept groups of 92 (cash / double-spend / proof-of-work / timestamp chain / p2p-no-trusted-party / Byzantine) in title+abstract+claims+summary;
          kept when >= 3 groups incl. cash or double-spend (MING env)
  rare5 : distinct Satoshi 5-grams in the full description (89 index); kept when >= 6 (df filter applied at merge)
  style : British spellings in the description (colour/behaviour/-ise ...), informational
Inventor names + city/state/country are public record on the application.  Output per year: analysis/cache/patents/<year>.pkl
usage: python 94_patent_screen.py scan 2004 2005 ...   |   python 94_patent_screen.py merge"""
import ast, glob, importlib.util, json, pickle, re, subprocess, sys, tarfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
def _imp(n, f):
    sp = importlib.util.spec_from_file_location(n, Path(__file__).parent / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
R5 = _imp("r5", "89_rare5_population.py"); P92 = _imp("p92", "92_idea_precursors.py")
CACHE = ROOT / "analysis/cache/patents"
BRIT = re.compile(r"\b(?:colour|behaviour|favour|neighbour|centre|initialis|optimis|recognis|organis|realis|synchronis|authoris|cancelled|labelled|modelling)\w*", re.I)


def scan_year(y):
    out = CACHE / f"{y}.pkl"
    if out.exists(): return y, "cached"
    pr = subprocess.Popen(["curl", "-s", "-L", "--retry", "3", "-A", "satoshi-research/1.0", f"https://huggingface.co/datasets/HUPD/hupd/resolve/main/data/{y}.tar.gz"], stdout=subprocess.PIPE)
    rows = []; n = 0; words = 0
    try:
        for m in tarfile.open(fileobj=pr.stdout, mode="r|gz"):
            if not m.isfile(): continue
            try: d = json.load(tarfile.TarFile.extractfile(None, m) if False else _t.extractfile(m))
            except Exception: continue
    except NameError:
        pass
    return y, "unused"


def scan_year2(y):
    out = CACHE / f"{y}.pkl"
    if out.exists(): return y, "cached"
    pr = subprocess.Popen(["curl", "-s", "-L", "--retry", "3", "-A", "satoshi-research/1.0", f"https://huggingface.co/datasets/HUPD/hupd/resolve/main/data/{y}.tar.gz"], stdout=subprocess.PIPE)
    rows = []; n = 0; words = 0; t = tarfile.open(fileobj=pr.stdout, mode="r|gz")
    for m in t:
        if not m.isfile(): continue
        try: d = json.load(t.extractfile(m))
        except Exception: continue
        if (d.get("filing_date") or "9") >= "20081101": continue
        n += 1
        head = " ".join((d.get(k) or "") for k in ("title", "abstract", "claims", "summary", "background"))
        desc = d.get("full_description") or ""
        g = P92.test(head) or P92.test(desc[:20000])
        nw, h = R5.hits_of(desc); words += nw
        if not g and len(h) < 6: continue
        try: inv = [(i.get("inventor_name_first", "") + " " + i.get("inventor_name_last", ""), i.get("inventor_city", ""), i.get("inventor_state", ""), i.get("inventor_country", "")) for i in ast.literal_eval(d.get("inventor_list") or "[]")]
        except Exception: inv = []
        rows.append({"app": d.get("application_number"), "pub": d.get("publication_number"), "title": d.get("title"), "filed": d.get("filing_date"), "inventors": inv,
                     "groups": g or [], "r5": sorted(h), "words": nw, "brit": len(BRIT.findall(desc)), "abstract": (d.get("abstract") or "")[:700]})
    pr.wait(); pickle.dump({"year": y, "apps": n, "words": words, "rows": rows}, open(out, "wb"))
    return y, f"apps={n} kept={len(rows)}"


if __name__ == "__main__":
    CACHE.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "scan":
        with ProcessPoolExecutor(3) as ex:
            for y, msg in ex.map(scan_year2, sys.argv[2:]): print(y, msg, flush=True)
    else:
        R = []; apps = 0
        for f in glob.glob(str(CACHE / "*.pkl")):
            d = pickle.load(open(f, "rb")); R += d["rows"]; apps += d["apps"]
        df = Counter()
        for r in R: df.update(r["r5"])
        names = sorted(R5.IDX, key=R5.IDX.get)
        for r in R:
            rare = [j for j in r["r5"] if df[j] <= 3]; r["rare"] = len(rare); r["rare_per10k"] = round(len(rare) / max(r["words"], 1) * 1e4, 2); r["grams"] = [names[j] for j in rare][:40]; del r["r5"]
        topic = sorted([r for r in R if r["groups"]], key=lambda r: (-len(r["groups"]), r["filed"]))
        rare = sorted([r for r in R if r["rare"] >= 5], key=lambda r: -r["rare_per10k"])
        out = ROOT / "analysis/results/patents"; out.mkdir(parents=True, exist_ok=True)
        json.dump({"apps_scanned": apps, "topic": topic, "rare": rare[:300]}, open(out / "patent_screen.json", "w"), indent=1)
        print(f"applications filed <2008-11 scanned: {apps}; topic hits {len(topic)}; rare5>=5: {len(rare)}")
        socal = re.compile(r"(?i)los angeles|santa monica|pasadena|burbank|glendale|van nuys|irvine|san diego|long beach|torrance|culver|venice|sherman oaks|encino|woodland hills|thousand oaks|anaheim|carlsbad|oceanside|vista|la jolla|santa barbara|malibu|calabasas|northridge|redondo|manhattan beach|el segundo|westlake|simi valley|newport beach|costa mesa|huntington beach|riverside|san clemente|escondido|encinitas")
        def show(r): print(f"  g={len(r['groups'])} {r['groups']} rare={r['rare']} brit={r['brit']} {r['filed']} {r['pub']} | {str(r['title'])[:70]} | " + "; ".join(f"{n.strip()} ({c},{s or k})" for n, c, s, k in r["inventors"][:4]))
        print("== topic, >=4 groups"); [show(r) for r in topic if len(r["groups"]) >= 4][:60]
        print("== topic, Southern California inventor"); [show(r) for r in topic if any(i[2] == "CA" and socal.search(i[1] or "") for i in r["inventors"])][:40]
        print("== rare5 top"); [show(r) or print("        ", r["grams"][:5]) for r in rare[:15]]
