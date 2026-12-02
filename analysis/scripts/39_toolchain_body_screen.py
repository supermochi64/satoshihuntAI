"""Screen toolchain-list authors (Pacific or London clock, bodies from Gmane) for Satoshi's dialect markers and
prepare stylometry leads.  Input corpus/population/toolchain/*.jsonl (31 bodies).  Lead = >=3000 own words."""
import json, re, sys, os, glob, importlib.util
from pathlib import Path
from email.utils import parsedate_to_datetime
sys.path.insert(0, str(Path(__file__).parent))
spec = importlib.util.spec_from_file_location("22_msgroups_profile", Path(__file__).parent / "22_msgroups_profile.py")
P = importlib.util.module_from_spec(spec); sys.modules[spec.name] = P; spec.loader.exec_module(P)
ROOT = Path(__file__).resolve().parents[2]
tgt = json.load(open(ROOT / "analysis/results/toolchain/body_targets.json"))
zone = {}
for g, L in tgt.items():
    for x in L: zone.setdefault(x["a"], x["zone"])
A = {}
for f in glob.glob(str(ROOT / "corpus/population/toolchain/*.jsonl")):
    for l in open(f):
        r = json.loads(l); a = (r["addr"] or r["name"] or "").lower(); t = r["text"] or ""
        t = re.sub(r"(?s)\n-- ?\n.*$", "", t)
        if len(t.split()) < 5: continue
        e = A.setdefault(a, {"name": r["name"], "docs": [], "w": 0, "a1": 0, "a2": 0, "b1": 0, "b2": 0, "got": 0, "maths": 0, "dd": 0, "ds": 0, "lists": set()})
        a1, a2, b1, b2 = P.sc.classes(t); e["a1"] += a1; e["a2"] += a2; e["b1"] += b1; e["b2"] += b2
        e["got"] += len(re.findall(r"\bgotten\b", t, re.I)); e["maths"] += len(re.findall(r"\bmaths\b", t, re.I))
        e["dd"] += len(re.findall(r"[a-z\)][.?!]  +[A-Z]", t)); e["ds"] += len(re.findall(r"[a-z\)][.?!] [A-Z]", t))
        e["w"] += len(t.split()); e["lists"].add(r["group"].replace("gmane.comp.", ""))
        try: dt = parsedate_to_datetime(r["date"]).astimezone(__import__("datetime").timezone.utc).isoformat()
        except Exception: dt = None
        e["docs"].append({"author": a, "date": (dt or "")[:10], "datetime_utc": dt, "date_offset": (r["date"] or "")[-5:], "genre": "email",
                          "groups": r["group"], "source_url": f"gmane:{r['group']}:{r['n']}", "text": t, "words": len(t.split())})
rows = []
for a, e in A.items():
    if e["w"] < 3000: continue
    Ai = e["a1"] / (e["a1"] + e["a2"]) if e["a1"] + e["a2"] >= 3 else None
    Bb = e["b1"] / (e["b1"] + e["b2"]) if e["b1"] + e["b2"] >= 3 else None
    dbl = e["dd"] / (e["dd"] + e["ds"]) if e["dd"] + e["ds"] >= 20 else None
    z = next((zone[k] for k in zone if a and a.split("@")[0] in k), "?")
    rows.append({"author": a, "name": e["name"], "zone": z, "words": e["w"], "A_ise": Ai, "B_brit": Bb, "dbl": dbl, "gotten": e["got"], "maths": e["maths"], "lists": sorted(e["lists"])})
    slug = "tc_" + re.sub(r"[^a-z0-9]+", "_", a)[:40]
    d = ROOT / "corpus/leads_usenet" / slug; d.mkdir(parents=True, exist_ok=True)
    with open(d / "docs.jsonl", "w") as f:
        for x in sorted(e["docs"], key=lambda x: x["datetime_utc"] or ""): f.write(json.dumps(x) + "\n")
    (d / "SOURCES.md").write_text(f"Gmane archive posts by {e['name']} on {', '.join(sorted(e['lists']))} (Satoshi-toolchain lists), selected for Pacific/London clock (31/39).\n")
    l = ROOT / "corpus/leads" / slug
    if not l.exists(): os.symlink(f"../leads_usenet/{slug}", l)
json.dump(rows, open(ROOT / "analysis/results/toolchain/body_screen.json", "w"), indent=1)
print("authors>=3000w:", len(rows))
for r in sorted(rows, key=lambda r: -((r["B_brit"] or 0) + (r["maths"] > 0) + (r["gotten"] > 0) + ((r["dbl"] or 0) > 0.6))): print(r)
