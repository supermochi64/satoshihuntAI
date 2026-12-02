"""Idea-precursor topic screen over the mailing-list corpora (messages.jsonl + gmane2/gmane3 JSONL), text before 2008-11-01.
'core' message = double spending AND no-trusted-party/peer-to-peer AND (proof-of-work OR timestamp/hash chain): the Bitcoin combination.
Also counted: messages with >= 4 of the 6 concept groups of script 92.  Per author: counts, first/last year, lists, best snippets.
-> analysis/results/precursors/lists.json"""
import glob, importlib.util, json, re, sys
from collections import defaultdict
from email.utils import parsedate_tz
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sp = importlib.util.spec_from_file_location("p92", Path(__file__).parent / "92_idea_precursors.py"); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
own = lambda t: "\n".join(l for l in t.split("\n") if not l.lstrip().startswith((">", "|", ":")))
A = defaultdict(lambda: {"names": defaultdict(int), "core": 0, "g4": 0, "g3": 0, "lists": defaultdict(int), "years": [], "items": []})
nmsg = 0
files = glob.glob(str(ROOT / "corpus/population/*/messages.jsonl")) + glob.glob(str(ROOT / "corpus/population/gmane[23]/*.jsonl")) + glob.glob(str(ROOT / "corpus/population/toolchain/*.jsonl"))
for f in files:
    for l in open(f, errors="replace"):
        if not P.PRE.search(l): continue
        try: d = json.loads(l)
        except Exception: continue
        date = d.get("datetime_utc") or ""
        if not date and d.get("date"):
            p = parsedate_tz(d["date"]); date = "%04d-%02d-%02d" % p[:3] if p else ""
        if not date or date[:7] >= "2008-11": continue
        t = own(d.get("text") or "")
        g = [k for k, r in P.RX.items() if r.search(t)]
        if len(g) < 3 or not ({"cash", "ds"} & set(g)): continue
        core = "ds" in g and "p2p" in g and ("pow" in g or "ts" in g)
        key = (d.get("author_email") or d.get("addr") or d.get("author_name") or d.get("name") or "?").lower(); a = A[key]; nmsg += 1
        a["names"][d.get("author_name") or d.get("name") or ""] += 1; a["g3"] += 1; a["g4"] += len(g) >= 4; a["core"] += core
        a["lists"][d.get("list") or d.get("group") or ""] += 1; a["years"].append(date[:4])
        a["items"].append((core, len(g), date[:10], d.get("list") or d.get("group"), d.get("subject") or "", g, re.sub(r"\s+", " ", t)[:900]))
rows = []
for k, a in A.items():
    it = sorted(a["items"], key=lambda x: (-x[0], -x[1], x[2]))[:6]
    rows.append({"author": k, "name": max(a["names"], key=a["names"].get), "core": a["core"], "g4": a["g4"], "g3": a["g3"], "years": f"{min(a['years'])}-{max(a['years'])}", "lists": dict(a["lists"]),
                 "items": [{"core": bool(c), "groups": g, "date": dt, "list": li, "subject": su[:100], "text": tx} for c, n, dt, li, su, g, tx in it]})
rows.sort(key=lambda r: (-r["core"], -r["g4"], -r["g3"]))
out = ROOT / "analysis/results/precursors"; out.mkdir(parents=True, exist_ok=True)
json.dump({"messages": nmsg, "authors": len(rows), "rows": rows}, open(out / "lists.json", "w"), indent=1)
print(f"files={len(files)} topic messages={nmsg} authors={len(rows)} with core>=1: {sum(r['core'] >= 1 for r in rows)}")
for r in rows[:70]: print(f"  core={r['core']:3d} g4={r['g4']:3d} g3={r['g3']:4d} {r['years']} {r['name'][:26]:26s} <{r['author'][:32]}> {list(r['lists'])[:3]}")
