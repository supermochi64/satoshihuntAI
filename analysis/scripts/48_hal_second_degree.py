"""People who may have known Hal Finney WITHOUT direct correspondence (public list archives; no private/family data).
Categories (an author is excluded if he ever replied to / was replied to by / quoted Hal = first degree, script 47):
  M  mentions Hal by name ("Hal Finney", "Hal's", "Finney's", RPOW, "finney.org") in own text
  S  second degree: interacted (reply edges) with >=2 of Hal's top-50 first-degree correspondents
  T  topic neighbours: posted in threads on Hal's signature topics (RPOW, reusable proof of work, remailer, transparent server,
     IBM 4758, b-money/bit gold, hashcash) on any list
Edges come from in_reply_to -> msg_id maps across all lists (incl. gmane2 bodies when they carry msg ids).
Per person: lists, years, words, Pacific-offset share, UK-offset share, A_ise, B_brit, double spacing, SoCal mentions.
Leads (>=3000 own words, category M/S/T and (Pacific>=0.5 or B_brit>=0.3)) -> corpus/leads_usenet/h2_<slug> for stylometry.
Output analysis/results/hal/hal_second_degree.json"""
import glob, json, os, re, sys, importlib.util
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "analysis/results/hal"; OUT.mkdir(parents=True, exist_ok=True)
spec = importlib.util.spec_from_file_location("sc20", Path(__file__).parent / "20_spelling_classes.py")
SC = importlib.util.module_from_spec(spec); spec.loader.exec_module(SC)
HAL_AUTH = re.compile(r"hal\s*finney|hal@finney|hfinney|finney@|hal@rain\.org|74076\.1041", re.I)
MENTION = re.compile(r"\bHal Finney\b|\bFinney'?s\b|\bHal's (?:remailer|RPOW|rpow|server|idea|post|proposal|work)|finney\.org|\bRPOW\b|reusable proofs? of work", re.I)
TOPIC = re.compile(r"\brpow\b|reusable proof|transparent server|ibm 4758|\b4758\b|bit ?gold|b-money|hashcash|remailer", re.I)
SOCAL = re.compile(r"\b(Los Angeles|Santa Barbara|Temple City|Pasadena|Arcadia|San Gabriel|Glendale|Burbank|Caltech|JPL|Santa Monica|Irvine|"
                   r"Orange County|San Fernando|Ventura|Goleta|UCSB|UCLA|USC|Long Beach|SoCal)\b")


def key(r):
    e = r.get("author_email") or r.get("addr") or ""
    if e and e != "None": return e.lower()
    n = r.get("author_name") or r.get("name") or ""
    return "n:" + n.lower() if n and n != "None" else None


def rows():
    for f in sorted(glob.glob(str(ROOT / "corpus/population/*/messages.jsonl"))):
        L = f.split("/")[-2]
        for l in open(f):
            r = json.loads(l); yield L, r
    for f in sorted(glob.glob(str(ROOT / "corpus/population/gmane2/*.jsonl"))):
        for l in open(f):
            r = json.loads(l); yield "gm:" + r.get("group", "")[6:], r


def own(t): return "\n".join(x for x in (t or "").split("\n") if not x.lstrip().startswith(">"))


if __name__ == "__main__":
    first = json.load(open(OUT / "hal_network.json"))["people"]
    first_direct = {p["key"] for p in first if p["replied_to_hal"] + p["hal_replied_to_them"] + p["quoted_hal"] + p["hal_quoted_them"] > 0}
    top50 = {p["key"] for p in sorted(first, key=lambda p: -p["tie"])[:50] if not p["key"].startswith("n:anon")}
    # pass 1: msg_id -> author ; subject topics
    mid2a, auth_of_hal = {}, set()
    for L, r in rows():
        k = key(r)
        if not k: continue
        if HAL_AUTH.search(f"{r.get('author_name')} {r.get('author_email')} {r.get('name')} {r.get('addr')}"): auth_of_hal.add(k); continue
        m = (r.get("msg_id") or "").strip("<> ")
        if m: mid2a[m] = k
    print("msg ids:", len(mid2a), flush=True)
    P = defaultdict(lambda: {"names": Counter(), "lists": Counter(), "M": 0, "mention_ex": [], "S": set(), "T": 0, "msgs": 0, "w": 0,
                             "pac": 0, "uk": 0, "off": 0, "a1": 0, "a2": 0, "b1": 0, "b2": 0, "dd": 0, "ds": 0, "socal": Counter(),
                             "y0": "9999", "y1": "0000", "docs": []})
    for L, r in rows():
        k = key(r)
        if not k or k in auth_of_hal or k in first_direct: continue
        t = own(r.get("text")); e = P[k]
        e["names"][r.get("author_name") or r.get("name")] += 1; e["lists"][L] += 1; e["msgs"] += 1; e["w"] += len(t.split())
        mm = MENTION.search(t)
        if mm:
            e["M"] += 1
            if len(e["mention_ex"]) < 3: e["mention_ex"].append(t[max(0, mm.start() - 100):mm.end() + 100].replace("\n", " "))
        if TOPIC.search(r.get("subject") or "") or TOPIC.search(t[:2000]): e["T"] += 1
        irt = (r.get("in_reply_to") or "").strip("<> ")
        if irt in mid2a and mid2a[irt] in top50: e["S"].add(mid2a[irt])
        off = r.get("date_offset") or ((r.get("date") or "")[-5:] if r.get("date") else None)
        if off and off != "None" and re.match(r"[+-]\d{4}$", off):
            e["off"] += 1; e["pac"] += off in ("-0800", "-0700"); e["uk"] += off in ("+0000", "+0100", "-0000")
        a1, a2, b1, b2 = SC.classes(t); e["a1"] += a1; e["a2"] += a2; e["b1"] += b1; e["b2"] += b2
        e["dd"] += len(re.findall(r"[a-z\)][.?!]  +[A-Z]", t)); e["ds"] += len(re.findall(r"[a-z\)][.?!] [A-Z]", t))
        for s in SOCAL.findall(t): e["socal"][s] += 1
        d = r.get("datetime_utc") or ""
        if d and d != "None": e["y0"] = min(e["y0"], d[:4]); e["y1"] = max(e["y1"], d[:4])
        if len(e["docs"]) < 2500 and len(t.split()) >= 10:
            e["docs"].append({"author": k, "date": d[:10] if d and d != "None" else "", "datetime_utc": d if d and d != "None" else None,
                              "genre": "email", "groups": L, "source_url": r.get("source_url") or f"{L}:{r.get('n')}", "text": t, "words": len(t.split())})
    # reverse edges: top50 replying to X
    for L, r in rows():
        k = key(r)
        if k in top50:
            irt = (r.get("in_reply_to") or "").strip("<> ")
            x = mid2a.get(irt)
            if x and x in P: P[x]["S"].add(k)
    out = []
    for k, e in P.items():
        cats = "".join(c for c, ok in (("M", e["M"] > 0), ("S", len(e["S"]) >= 2), ("T", e["T"] >= 3)) if ok)
        if not cats or e["w"] < 500 or k.startswith("n:anonymous") or "nobody" in k: continue
        pac = e["pac"] / e["off"] if e["off"] >= 10 else None; uk = e["uk"] / e["off"] if e["off"] >= 10 else None
        dbl = e["dd"] / (e["dd"] + e["ds"]) if e["dd"] + e["ds"] >= 20 else None
        A = e["a1"] / (e["a1"] + e["a2"]) if e["a1"] + e["a2"] >= 3 else None
        B = e["b1"] / (e["b1"] + e["b2"]) if e["b1"] + e["b2"] >= 3 else None
        r = {"key": k, "name": e["names"].most_common(1)[0][0], "cats": cats, "mentions_hal": e["M"], "n_top50_partners": len(e["S"]),
             "topic_msgs": e["T"], "lists": dict(e["lists"].most_common(6)), "years": f"{e['y0']}-{e['y1']}", "msgs": e["msgs"], "words": e["w"],
             "pacific": None if pac is None else round(pac, 2), "uk_clock": None if uk is None else round(uk, 2),
             "A_ise": None if A is None else round(A, 2), "B_brit": None if B is None else round(B, 2), "dbl": None if dbl is None else round(dbl, 2),
             "socal": dict(e["socal"].most_common(4)), "mention_ex": e["mention_ex"]}
        # Satoshi-likeness score (habits + geography); used only for ranking
        r["fit"] = round((r["B_brit"] or 0) + (r["dbl"] or 0) + (1 - (r["A_ise"] if r["A_ise"] is not None else 0.5)) * 0.5
                         + (r["pacific"] or 0) * 0.5 + (r["uk_clock"] or 0) * 0.3 + min(len(r["socal"]), 3) * 0.1, 3)
        r["lead"] = bool(r["words"] >= 3000 and ((r["pacific"] or 0) >= 0.5 or (r["B_brit"] or 0) >= 0.3 or (r["uk_clock"] or 0) >= 0.5))
        out.append(r)
        if r["lead"]:
            slug = "h2_" + re.sub(r"[^a-z0-9]+", "_", k)[:40]
            d = ROOT / "corpus/leads_usenet" / slug; d.mkdir(parents=True, exist_ok=True)
            with open(d / "docs.jsonl", "w") as f:
                for x in sorted(e["docs"], key=lambda x: x["datetime_utc"] or ""): f.write(json.dumps(x) + "\n")
            (d / "SOURCES.md").write_text(f"Public list posts by {r['name']} ({', '.join(r['lists'])}); Hal 2nd-degree cat {cats}; script 48.\n")
            l = ROOT / "corpus/leads" / slug
            if not l.exists(): os.symlink(f"../leads_usenet/{slug}", l)
    out.sort(key=lambda r: -r["fit"])
    json.dump({"n_first_degree_excluded": len(first_direct), "people": out}, open(OUT / "hal_second_degree.json", "w"), indent=1)
    c = Counter(ch for r in out for ch in r["cats"])
    print("people:", len(out), "by cat:", dict(c), "leads:", sum(r["lead"] for r in out))
    for r in out[:60]:
        print({k: v for k, v in r.items() if k not in ("key", "mention_ex")})
