"""Dialect/spacing screen over the new harvests (13 Nov 2026):
  gmane2 (corpus/population/gmane2/*.jsonl), BritishExpats forum (corpus/bx_forum/posts.jsonl),
  Stack Overflow pre-2011 posts (corpus/stackoverflow/posts.jsonl), Wikipedia registered editors' talk text.
Per author: words, A_ise (-ise share), B_brit (British-form share), dbl (double space after full stop; only meaningful
where the source keeps raw whitespace: gmane, SO markdown-HTML, wiki), gotten, maths, UTC-hour histogram (gmane, SO).
Satoshi profile: -ize dominant, British forms present, double spacing ~always.  Authors >=3000 own words are written as
leads (corpus/leads_usenet/pop_<src>_<slug>, symlinked into corpus/leads) when B_brit>=0.4 or dbl>=0.5.
Output analysis/results/population/screen.json"""
import glob, html, json, os, re, sys, importlib.util
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
spec = importlib.util.spec_from_file_location("22_msgroups_profile", Path(__file__).parent / "22_msgroups_profile.py")
P = importlib.util.module_from_spec(spec); sys.modules[spec.name] = P; spec.loader.exec_module(P)
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "analysis/results/population"; OUT.mkdir(parents=True, exist_ok=True)


def own(t):
    t = re.sub(r"(?s)\n-- ?\n.*$", "", t or "")
    t = "\n".join(l for l in t.split("\n") if not l.lstrip().startswith(">") and not re.match(r"^On .{5,80}wrote:\s*$", l))
    return t.strip()


def so_text(h):
    h = re.sub(r"(?s)<pre.*?</pre>|<code>.*?</code>", " ", h or "")
    return html.unescape(re.sub(r"<[^>]+>", "", h))


def records():
    for f in glob.glob(str(ROOT / "corpus/population/gmane2/*.jsonl")):
        for l in open(f):
            r = json.loads(l)
            try: dt = parsedate_to_datetime(r["date"]).astimezone(timezone.utc)
            except Exception: dt = None
            yield "gm", (r.get("addr") or r.get("name") or "").lower(), r.get("name"), own(r.get("text")), dt, r["group"].replace("gmane.", "")
    for l in open(ROOT / "corpus/bx_forum/posts.jsonl"):
        r = json.loads(l)
        yield "bx", r["user"].lower(), r["user"], own(r.get("text")), None, f"bx{r.get('target_forum')}|{r.get('location') or ''}"
    if (ROOT / "corpus/stackoverflow/posts.jsonl").exists():
        for l in open(ROOT / "corpus/stackoverflow/posts.jsonl"):
            r = json.loads(l)
            yield "so", str(r["uid"]), r["name"], so_text(r.get("body")), datetime.fromtimestamp(r["created"], timezone.utc), "so"
    for f in glob.glob(str(ROOT / "corpus/population/wiki_registered/*.jsonl")):
        for l in open(f):
            r = json.loads(l)
            yield "wk", r["author"].lower(), r["author"], r["text"], None, "wiki"


if __name__ == "__main__":
    A = {}
    for src, key, name, t, dt, grp in records():
        if not key or len(t.split()) < 5: continue
        e = A.setdefault((src, key), {"name": name, "docs": [], "w": 0, "a1": 0, "a2": 0, "b1": 0, "b2": 0, "got": 0, "maths": 0,
                                      "dd": 0, "ds": 0, "grp": set(), "hrs": [0] * 24})
        a1, a2, b1, b2 = P.sc.classes(t); e["a1"] += a1; e["a2"] += a2; e["b1"] += b1; e["b2"] += b2
        e["got"] += len(re.findall(r"\bgotten\b", t, re.I)); e["maths"] += len(re.findall(r"\bmaths\b", t, re.I))
        e["dd"] += len(re.findall(r"[a-z\)][.?!]  +[A-Z]", t)); e["ds"] += len(re.findall(r"[a-z\)][.?!] [A-Z]", t))
        e["w"] += len(t.split()); e["grp"].add(grp)
        if dt: e["hrs"][dt.hour] += 1
        e["docs"].append({"author": key, "date": dt.date().isoformat() if dt else "", "datetime_utc": dt.isoformat() if dt else None,
                          "genre": "email" if src == "gm" else "forum", "groups": grp, "source_url": f"{src}:{grp}", "text": t, "words": len(t.split())})
    rows, nlead = [], 0
    for (src, a), e in A.items():
        if e["w"] < 3000: continue
        Ai = e["a1"] / (e["a1"] + e["a2"]) if e["a1"] + e["a2"] >= 3 else None
        Bb = e["b1"] / (e["b1"] + e["b2"]) if e["b1"] + e["b2"] >= 3 else None
        dbl = e["dd"] / (e["dd"] + e["ds"]) if e["dd"] + e["ds"] >= 20 else None
        r = {"src": src, "author": a, "name": e["name"], "words": e["w"], "A_ise": Ai, "B_brit": Bb, "dbl": dbl, "gotten": e["got"],
             "maths": e["maths"], "groups": sorted(e["grp"])[:8], "hrs": e["hrs"]}
        r["lead"] = bool((Ai is None or Ai <= 0.4) and (Bb or 0) >= 0.3 and (dbl is None and src == "bx" or (dbl or 0) >= 0.5))   # Satoshi: -ize + British forms + double space
        rows.append(r)
        if r["lead"]:
            nlead += 1
            slug = f"pop_{src}_" + re.sub(r"[^a-z0-9]+", "_", a)[:40]
            d = ROOT / "corpus/leads_usenet" / slug; d.mkdir(parents=True, exist_ok=True)
            with open(d / "docs.jsonl", "w") as f:
                for x in sorted(e["docs"], key=lambda x: x["datetime_utc"] or ""): f.write(json.dumps(x) + "\n")
            (d / "SOURCES.md").write_text(f"{src} posts by {e['name']} ({', '.join(sorted(e['grp'])[:5])}); screen 44.\n")
            l = ROOT / "corpus/leads" / slug
            if not l.exists(): os.symlink(f"../leads_usenet/{slug}", l)
    json.dump(rows, open(OUT / "screen.json", "w"), indent=1)
    from collections import Counter
    print("authors>=3000w:", len(rows), Counter(r["src"] for r in rows), "leads:", nlead)
    key = lambda r: -((r["B_brit"] or 0) + (r["dbl"] or 0) + (r["maths"] > 0) + (r["gotten"] == 0) * 0.2 - (r["A_ise"] or 0) * 0.5)
    for r in sorted(rows, key=key)[:40]:
        print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items() if k != "hrs"})
