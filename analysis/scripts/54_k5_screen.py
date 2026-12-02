"""Kuro5hin (K5) diaries + comments, 'sw' format (archive.org kr5ddit_kuro5hin_partial_diary_snapshot_2015, Codex download 13 Nov 2026).
Streamed on the box: funzip < full-k5--all-k5-diaries-in-sw-format.zip | python 54_k5_screen.py
Lines: '<key> |<type>: <id>> => |<kind>: <value>>' ; keys author/date-time/body/intro/title; values have literal '\\n'.
Per author (pre-Nov-2008): words, A_ise, B_brit, dbl, gotten, UTC-hour hist (site time 'EST' -> +5h), r vs Satoshi.
Leads (corpus/leads_usenet/k5_<slug>) for >=4000 words and Satoshi habit profile. Output analysis/results/k5/screen.json"""
import html, json, os, re, sys, importlib.util
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("sc20", Path(__file__).parent / "20_spelling_classes.py")
SC = importlib.util.module_from_spec(spec); spec.loader.exec_module(SC)
SAT = np.array(json.load(open(ROOT / "analysis/results/temporal/temporal_results.json"))["utc_hour_hist"], float)
LINE = re.compile(r"^([a-z-]+) \|(diary|comment): ([^>]+)> => \|[a-z-]+: ?(.*)>\s*$")


def records(f):
    cur, cid = {}, None
    for raw in f:
        l = raw.decode("utf-8", "replace")
        m = LINE.match(l)
        if not m: continue
        key, typ, rid, val = m.groups()
        if (typ, rid) != cid:
            if cur: yield cid[0], cur
            cur, cid = {}, (typ, rid)
        cur[key] = val
    if cur: yield cid[0], cur


def clean(t):
    t = html.unescape(t.replace("\\n", "\n")).replace("&colon;", ":")
    return re.sub(r"<[^>]+>", "", t)


if __name__ == "__main__":
    A = defaultdict(lambda: {"n": 0, "w": 0, "a1": 0, "a2": 0, "b1": 0, "b2": 0, "got": 0, "dd": 0, "ds": 0, "h": np.zeros(24), "y0": 9999, "y1": 0, "docs": []})
    n = 0; tmin = tmax = None
    for typ, r in records(sys.stdin.buffer):
        n += 1
        a = (r.get("author") or "").strip()
        try: dt = datetime.strptime(re.sub(r"\s+E[SD]T$", "", r.get("date-time", "")).strip(), "%a %b %d, %Y at %I:%M:%S %p") + timedelta(hours=5)
        except Exception: continue
        tmin = min(tmin, dt) if tmin else dt; tmax = max(tmax, dt) if tmax else dt
        if not a or dt >= datetime(2008, 11, 1): continue
        t = clean(" \n".join(x for x in (r.get("intro"), r.get("body")) if x))
        w = len(t.split())
        if w < 3: continue
        e = A[a]; e["n"] += 1; e["w"] += w
        a1, a2, b1, b2 = SC.classes(t); e["a1"] += a1; e["a2"] += a2; e["b1"] += b1; e["b2"] += b2
        e["got"] += len(re.findall(r"\bgotten\b", t, re.I))
        e["dd"] += len(re.findall(r"[a-z\)][.?!]  +[A-Z]", t)); e["ds"] += len(re.findall(r"[a-z\)][.?!] [A-Z]", t))
        e["h"][dt.hour] += 1; e["y0"] = min(e["y0"], dt.year); e["y1"] = max(e["y1"], dt.year)
        if len(e["docs"]) < 2000 and w >= 10:
            e["docs"].append({"author": a, "date": dt.date().isoformat(), "datetime_utc": dt.isoformat() + "+00:00", "genre": typ == "diary" and "blog" or "comment",
                              "groups": "kuro5hin", "source_url": r.get("url", ""), "text": t, "words": w})
        if n % 200000 == 0: print("records", n, "authors", len(A), flush=True)
    S = SAT - SAT.mean(); rows = []; nlead = 0
    for a, e in A.items():
        if e["w"] < 3000: continue
        hc = e["h"] - e["h"].mean(); r = float(hc @ S / (np.linalg.norm(hc) * np.linalg.norm(S) + 1e-9))
        Ai = e["a1"] / (e["a1"] + e["a2"]) if e["a1"] + e["a2"] >= 3 else None
        Bb = e["b1"] / (e["b1"] + e["b2"]) if e["b1"] + e["b2"] >= 3 else None
        dbl = e["dd"] / (e["dd"] + e["ds"]) if e["dd"] + e["ds"] >= 20 else None
        x = {"author": a, "n": e["n"], "words": e["w"], "years": f"{e['y0']}-{e['y1']}", "r": round(r, 3), "A_ise": Ai, "B_brit": Bb, "dbl": dbl, "gotten": e["got"]}
        x["lead"] = bool(e["w"] >= 4000 and (Ai is None or Ai <= 0.4) and (Bb or 0) >= 0.3 and (dbl or 0) >= 0.5)
        rows.append(x)
        if x["lead"]:
            nlead += 1; slug = "k5_" + re.sub(r"[^a-z0-9]+", "_", a.lower())[:40]
            d = ROOT / "corpus/leads_usenet" / slug; d.mkdir(parents=True, exist_ok=True)
            with open(d / "docs.jsonl", "w") as f:
                for y in sorted(e["docs"], key=lambda y: y["datetime_utc"]): f.write(json.dumps(y) + "\n")
            (d / "SOURCES.md").write_text(f"Kuro5hin diaries/comments by {a}; screen 54.\n")
            l = ROOT / "corpus/leads" / slug
            if not l.exists(): os.symlink(f"../leads_usenet/{slug}", l)
    (ROOT / "analysis/results/k5").mkdir(parents=True, exist_ok=True)
    rows.sort(key=lambda x: -((x["B_brit"] or 0) + (x["dbl"] or 0) + x["r"] - (x["A_ise"] or 0) * 0.5))
    json.dump(rows, open(ROOT / "analysis/results/k5/screen.json", "w"), indent=1)
    print(f"records {n} range {tmin} - {tmax}; authors>=3000w pre-Nov-2008: {len(rows)} leads: {nlead}")
    for x in rows[:30]: print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in x.items()})
