"""Hal Finney's public correspondence circle (mailing-list archives only; no private/family data).
Edges: (a) X replied to a Hal message (in_reply_to = Hal msg_id), (b) Hal replied to X, (c) Hal quoted X ("X wrote:" in
Hal's text) or X quoted Hal ("Hal Finney wrote"), (d) co-participation in threads Hal posted in (weak).
Per correspondent: interaction counts, lists, words, share of Pacific Date offsets (-0800/-0700), Satoshi habits
(A_ise, B_brit, double spacing), SoCal place mentions.  Correspondents with >=3000 words and a Pacific clock are written
as leads (corpus/leads_usenet/hal_<slug>) for stylometry.  Output analysis/results/hal/hal_network.json"""
import json, os, re, sys, importlib.util
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "analysis/results/hal"; OUT.mkdir(parents=True, exist_ok=True)
spec = importlib.util.spec_from_file_location("sc20", Path(__file__).parent / "20_spelling_classes.py")
SC = importlib.util.module_from_spec(spec); spec.loader.exec_module(SC)
LISTS = ["cypherpunks", "cryptography", "extropy_chat", "p2p_hackers", "e_lang", "anonp2p", "hashcash", "e_gold_list",
         "gold_silver_crypto", "p2p_research", "bitcoin_list", "e_gold_tech", "dbs_philodox"]
HAL = re.compile(r"hal\s*finney|hal@finney|hfinney|finney@|hal@rain\.org|74076\.1041", re.I)
SOCAL = re.compile(r"\b(Los Angeles|Santa Barbara|Temple City|Pasadena|Arcadia|San Gabriel|Glendale|Burbank|Caltech|JPL|"
                   r"Santa Monica|Irvine|Orange County|San Fernando|Ventura|Goleta|UCSB|UCLA|USC|Long Beach|SoCal)\b")
WROTE = re.compile(r"^\s*(?:On .{0,60}?,\s*)?\"?([A-Z][\w.'\- ]{2,40}?)\"?\s*(?:<[^>]+>)?\s*(?:wrote|writes):\s*$", re.M)


def key(r):
    e = (r.get("author_email") or "")
    if e and e != "None": return e.lower()
    return "n:" + (r.get("author_name") or "?").lower()


def subj(s): return re.sub(r"^(\s*(re|fwd?|aw)\s*:\s*|\[[^\]]+\]\s*)+", "", (s or "").lower()).strip()


def is_hal(r): return bool(HAL.search(f"{r.get('author_name')} {r.get('author_email')}"))


if __name__ == "__main__":
    # pass 1: Hal's msg ids, threads, who Hal replied to/quoted
    hal_ids, hal_threads, hal_reply_to, hal_quotes = set(), set(), set(), Counter()
    for L in LISTS:
        f = ROOT / "corpus/population" / L / "messages.jsonl"
        if not f.exists(): continue
        for l in open(f):
            r = json.loads(l)
            if not is_hal(r): continue
            hal_ids.add((r.get("msg_id") or "").strip("<>")); hal_threads.add((L, subj(r.get("subject"))))
            if r.get("in_reply_to") and r["in_reply_to"] != "None": hal_reply_to.add(r["in_reply_to"].strip("<> "))
            for m in WROTE.finditer(r.get("text") or ""): hal_quotes[m.group(1).strip().lower()] += 1
    print("hal msgs:", len(hal_ids), "threads:", len(hal_threads), flush=True)
    # pass 2: correspondents
    P = defaultdict(lambda: {"names": Counter(), "lists": Counter(), "replied_to_hal": 0, "hal_replied": 0, "quoted_hal": 0, "co_thread": 0,
                             "msgs": 0, "w": 0, "pac": 0, "off_n": 0, "a1": 0, "a2": 0, "b1": 0, "b2": 0, "dd": 0, "ds": 0, "socal": Counter(),
                             "y0": "9999", "y1": "0000", "docs": []})
    for L in LISTS:
        f = ROOT / "corpus/population" / L / "messages.jsonl"
        if not f.exists(): continue
        for l in open(f):
            r = json.loads(l)
            if is_hal(r): continue
            k = key(r); t = r.get("text") or ""
            irt = (r.get("in_reply_to") or "").strip("<> ")
            a = (irt in hal_ids); b = (r.get("msg_id") or "").strip("<>") in hal_reply_to
            q = bool(re.search(r"(Hal Finney|hal@finney|hfinney)[^\n]{0,40}(wrote|writes)", t))
            c = (L, subj(r.get("subject"))) in hal_threads
            if not (a or b or q or c) and k not in P: continue
            e = P[k]; e["names"][r.get("author_name")] += 1; e["lists"][L] += 1
            e["replied_to_hal"] += a; e["hal_replied"] += b; e["quoted_hal"] += q; e["co_thread"] += c
            own = "\n".join(x for x in t.split("\n") if not x.lstrip().startswith(">"))
            d = (r.get("datetime_utc") or "")
            if d and d != "None": e["y0"] = min(e["y0"], d[:4]); e["y1"] = max(e["y1"], d[:4])
            off = r.get("date_offset")
            if off and off != "None": e["off_n"] += 1; e["pac"] += off in ("-0800", "-0700")
            e["msgs"] += 1; e["w"] += len(own.split())
            a1, a2, b1, b2 = SC.classes(own); e["a1"] += a1; e["a2"] += a2; e["b1"] += b1; e["b2"] += b2
            e["dd"] += len(re.findall(r"[a-z\)][.?!]  +[A-Z]", own)); e["ds"] += len(re.findall(r"[a-z\)][.?!] [A-Z]", own))
            for m in SOCAL.findall(own): e["socal"][m] += 1
            if len(e["docs"]) < 3000 and len(own.split()) >= 10:
                e["docs"].append({"author": k, "date": d[:10] if d != "None" else "", "datetime_utc": d if d != "None" else None, "genre": "email",
                                  "groups": L, "source_url": r.get("source_url"), "text": own, "words": len(own.split())})
    # names Hal quoted -> map to keys via display name
    name2key = defaultdict(Counter)
    for k, e in P.items():
        for n, c in e["names"].items():
            if n: name2key[n.lower()][k] += c
    rows = []
    for k, e in P.items():
        direct = e["replied_to_hal"] + e["hal_replied"] + e["quoted_hal"]
        hq = sum(c for n, c in hal_quotes.items() if any(n == x.lower() for x in e["names"] if x))
        if direct + hq == 0 and e["co_thread"] < 5: continue
        dbl = e["dd"] / (e["dd"] + e["ds"]) if e["dd"] + e["ds"] >= 20 else None
        rows.append({"key": k, "name": e["names"].most_common(1)[0][0], "lists": dict(e["lists"]), "years": f"{e['y0']}-{e['y1']}",
                     "replied_to_hal": e["replied_to_hal"], "hal_replied_to_them": e["hal_replied"], "quoted_hal": e["quoted_hal"],
                     "hal_quoted_them": hq, "co_thread_msgs": e["co_thread"], "msgs": e["msgs"], "words": e["w"],
                     "pacific_share": round(e["pac"] / e["off_n"], 2) if e["off_n"] >= 10 else None, "n_offsets": e["off_n"],
                     "A_ise": round(e["a1"] / (e["a1"] + e["a2"]), 2) if e["a1"] + e["a2"] >= 3 else None,
                     "B_brit": round(e["b1"] / (e["b1"] + e["b2"]), 2) if e["b1"] + e["b2"] >= 3 else None,
                     "dbl": round(dbl, 2) if dbl is not None else None, "socal": dict(e["socal"].most_common(5)),
                     "tie": direct + hq + 0.1 * e["co_thread"]})
        r = rows[-1]
        r["lead"] = bool(r["words"] >= 3000 and (r["pacific_share"] or 0) >= 0.5 and r["tie"] >= 3)
        if r["lead"]:
            slug = "hal_" + re.sub(r"[^a-z0-9]+", "_", k)[:40]
            d = ROOT / "corpus/leads_usenet" / slug; d.mkdir(parents=True, exist_ok=True)
            with open(d / "docs.jsonl", "w") as f:
                for x in sorted(e["docs"], key=lambda x: x["datetime_utc"] or ""): f.write(json.dumps(x) + "\n")
            (d / "SOURCES.md").write_text(f"Public list posts by {r['name']} (Hal Finney correspondent; {', '.join(r['lists'])}); script 47.\n")
            l = ROOT / "corpus/leads" / slug
            if not l.exists(): os.symlink(f"../leads_usenet/{slug}", l)
    rows.sort(key=lambda r: -r["tie"])
    json.dump({"hal_msgs": len(hal_ids), "hal_quoted_names": hal_quotes.most_common(80), "people": rows}, open(OUT / "hal_network.json", "w"), indent=1)
    print("correspondents:", len(rows), "leads (Pacific, >=3000w, tie>=3):", sum(r["lead"] for r in rows))
    for r in rows[:70]:
        print({k: v for k, v in r.items() if k not in ("key",)})
