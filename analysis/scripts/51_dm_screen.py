"""Screen the Digital Mars newsgroups (corpus/digitalmars/*.jsonl from 49; C/C++/D programmers, many on Windows, 2001-2008).
Includes Walter Bright (Hal Finney's Caltech classmate / APh colleague).  NNTP Date headers are client-set, so the
offset shares (Pacific -0800/-0700, UK +0000/+0100) are meaningful here.
Leads -> corpus/leads_usenet/dm_<slug> for authors >=4000 own words and Satoshi habit profile
(A_ise<=0.4 or None, B_brit>=0.3, dbl>=0.5) or Walter Bright.  Output analysis/results/usenet/dm_screen.json"""
import glob, json, os, re, sys, importlib.util
from collections import defaultdict
from datetime import datetime
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
spec = importlib.util.spec_from_file_location("22_msgroups_profile", Path(__file__).parent / "22_msgroups_profile.py")
P = importlib.util.module_from_spec(spec); sys.modules[spec.name] = P; spec.loader.exec_module(P)
ROOT = Path(__file__).resolve().parents[2]
SAT = np.array(json.load(open(ROOT / "analysis/results/temporal/temporal_results.json"))["utc_hour_hist"], float)
NAMED = re.compile(r"walter bright|walter@digitalmars|bright@", re.I)


def own(t):
    t = re.sub(r"(?s)\n-- ?\n.*$", "", t or "")
    return "\n".join(l for l in t.split("\n") if not l.lstrip().startswith(">") and not re.match(r"^.{0,80}(wrote|writes):\s*$", l)).strip()


if __name__ == "__main__":
    A = defaultdict(lambda: {"name": "", "n": 0, "w": 0, "a1": 0, "a2": 0, "b1": 0, "b2": 0, "got": 0, "dd": 0, "ds": 0, "pac": 0, "uk": 0, "off": 0,
                             "h": np.zeros(24), "y0": "9999", "y1": "0000", "docs": [], "grp": set()})
    for f in glob.glob(str(ROOT / "corpus/digitalmars/*.jsonl")):
        for l in open(f):
            r = json.loads(l)
            k = r.get("author_email") or r.get("author_name")
            if not k: continue
            t = own(r["text"]); w = len(t.split())
            if w < 3: continue
            e = A[k]; e["name"] = r.get("author_name") or k; e["n"] += 1; e["w"] += w; e["grp"].add(r["group"])
            a1, a2, b1, b2 = P.sc.classes(t); e["a1"] += a1; e["a2"] += a2; e["b1"] += b1; e["b2"] += b2
            e["got"] += len(re.findall(r"\bgotten\b", t, re.I))
            e["dd"] += len(re.findall(r"[a-z\)][.?!]  +[A-Z]", t)); e["ds"] += len(re.findall(r"[a-z\)][.?!] [A-Z]", t))
            o = r.get("date_offset")
            if o: e["off"] += 1; e["pac"] += o in ("-0800", "-0700"); e["uk"] += o in ("+0000", "+0100", "-0000")
            dt = r["datetime_utc"]; e["h"][int(dt[11:13])] += 1; e["y0"] = min(e["y0"], dt[:4]); e["y1"] = max(e["y1"], dt[:4])
            if len(e["docs"]) < 2000 and w >= 10:
                e["docs"].append({"author": k, "date": dt[:10], "datetime_utc": dt, "date_offset": o, "genre": "forum", "groups": r["group"],
                                  "source_url": "nntp://news.digitalmars.com/" + r["msg_id"], "text": t, "words": w})
    S = SAT - SAT.mean(); rows = []; nlead = 0
    for k, e in A.items():
        if e["w"] < 3000: continue
        hc = e["h"] - e["h"].mean(); r = float(hc @ S / (np.linalg.norm(hc) * np.linalg.norm(S) + 1e-9))
        Ai = e["a1"] / (e["a1"] + e["a2"]) if e["a1"] + e["a2"] >= 3 else None
        Bb = e["b1"] / (e["b1"] + e["b2"]) if e["b1"] + e["b2"] >= 3 else None
        dbl = e["dd"] / (e["dd"] + e["ds"]) if e["dd"] + e["ds"] >= 20 else None
        named = bool(NAMED.search(f"{k} {e['name']}"))
        x = {"author": k, "name": e["name"], "named": named, "n": e["n"], "words": e["w"], "years": f"{e['y0']}-{e['y1']}", "r": round(r, 3),
             "A_ise": Ai, "B_brit": Bb, "dbl": dbl, "gotten": e["got"], "pacific": round(e["pac"] / e["off"], 2) if e["off"] else None,
             "uk": round(e["uk"] / e["off"], 2) if e["off"] else None, "groups": sorted(e["grp"])[:6]}
        x["lead"] = bool(named or (e["w"] >= 4000 and (Ai is None or Ai <= 0.4) and (Bb or 0) >= 0.3 and (dbl or 0) >= 0.5))
        rows.append(x)
        if x["lead"]:
            nlead += 1; slug = "dm_" + re.sub(r"[^a-z0-9]+", "_", k.lower())[:40]
            d = ROOT / "corpus/leads_usenet" / slug; d.mkdir(parents=True, exist_ok=True)
            with open(d / "docs.jsonl", "w") as f:
                for y in sorted(e["docs"], key=lambda y: y["datetime_utc"]): f.write(json.dumps(y) + "\n")
            (d / "SOURCES.md").write_text(f"Digital Mars newsgroup posts by {e['name']} <{k}> (news.digitalmars.com); screen 51.\n")
            l = ROOT / "corpus/leads" / slug
            if not l.exists(): os.symlink(f"../leads_usenet/{slug}", l)
    rows.sort(key=lambda x: -((x["B_brit"] or 0) + (x["dbl"] or 0) + x["r"] - (x["A_ise"] or 0) * 0.5))
    json.dump(rows, open(ROOT / "analysis/results/usenet/dm_screen.json", "w"), indent=1)
    print(f"authors>=3000w: {len(rows)} leads: {nlead}")
    for x in rows:
        if x["lead"]: print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in x.items() if k != "groups"})
