"""Run the full U9-style battery on every account that the writer verifier puts as close to Satoshi as U9 (public posts only; nothing personal).

stages
  shortlist   union of the top TOPK accounts of each Satoshi ranking list (forum account / own forum corpus / own e-mail corpus x comment sites / mail pools,
              layout weight 0.3 and syntax only) -> analysis/results/shortlist/shortlist.json (+ probe list for 143 PROBE_FILE)
  texts       all text we hold for each account (every era of its venue in the text store) -> texts/<slug>.json ; pre-Nov-2008 text exported as
              corpus/leads/un8_<slug>/docs.jsonl for the General Impostors run (05b, LEADS_GLOB="un8_*")
  battery     either/or habit table, variant agreement against a population baseline, spacing, misspellings, topics, yearly activity (displacement caches),
              posted-code habits and formatter-proof code score -> battery.json
  report      merges battery.json, the verifier probe (143 PROBE_FILE) and the GI log into shortlist_report.md
usage: python 151_shortlist_battery.py shortlist|texts|battery|report"""
import glob, gzip, json, os, re, sys, zlib
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; RES = ROOT / "analysis/results/verifier_v4"; OUT = ROOT / "analysis/results/shortlist"; STORE = "/mnt/usb/satoshis_data/claude_ml/store"; TOPK = int(os.environ.get("TOPK", "6"))
COLLECTIVE = re.compile(r"(?i)anonymous coward|^no@|spam|invalid|example\.|nomail|nobody|^a@b|^x$|^\.$|owner-|remailer|@public\.gmane\.org$|^me@|^user@|asdf|^news@|^none|^me2@my\.net")
slug = lambda v, a: re.sub(r"[^a-z0-9]+", "_", (v + "_" + a).lower()).strip("_")[:60]

# ---- habit definitions (same as the U9 analysis)
MARK = [("e.g. : eg", r"\be\.g\.", r"\beg\b"), ("anyway : anyways", r"\banyway\b", r"\banyways\b"), ("backward : backwards", r"\bbackward\b", r"\bbackwards\b"), ("OK : Ok/ok", r"\bOK\b", r"\b(Ok|ok)\b"),
        ("KB : K", r"\d ?KB\b", r"\d ?K\b"), (" -- :  - ", r"\w -- \w", r"\w - \w"), ("no list comma : list comma", r"\w+, \w+ (and|or) \w+", r"\w+, \w+, (and|or) \w+"), ("a little : a bit", r"\ba little\b", r"\ba bit\b"),
        ("But- : However-initial", r"(?m)(^|[.!?]\s+)But\b", r"(?m)(^|[.!?]\s+)However\b"), ("maybe : might", r"\b[Mm]aybe\b", r"\bmight\b"), ("e-mail : email", r"\be-mail", r"\bemail"),
        ("-our : -or", r"\b(colour|favour|behaviour|honour|neighbour)", r"\b(color|favor|behavior|honor|neighbor)"), ("-ise : -ize", r"\b\w{4,}(ised|ising|isation)\b", r"\b\w{4,}(ized|izing|ization)\b"),
        ("would : could", r"\bwould\b", r"\bcould\b"), ("I think : I believe", r"\bI think\b", r"\bI believe\b"), ("toward : towards", r"\btoward\b", r"\btowards\b"), ("cannot : can not", r"\bcannot\b", r"\bcan not\b"),
        ("grey : gray", r"\bgrey", r"\bgray"), ("maths : math", r"\bmaths\b", r"\bmath\b"), ("licence : license", r"\blicence", r"\blicense"), ("until : till", r"\buntil\b", r"\btill\b"), ("alot : a lot", r"\balot\b", r"\ba lot\b")]
MRX = [(l, re.compile(a), re.compile(b)) for l, a, b in MARK]
MISS = re.compile(r"\b(teh|recieve\w*|seperat\w+|definately|occured|wierd|untill|sucessful\w*|limitted|openning|writting|begining|compatab\w+|existance|independant|priviledge\w*|occurance|refered|accomodat\w+|neccessar\w+|adress\w*|goverment|enviroment|arguement|truely|noticable|愚)\b", re.I)
TOPICS = {"crypto": r"(?i)\bcrypt\w+|public.key|digital signature|\bhash(es|ing)?\b|sha-?1|sha-?256|md5", "e-cash": r"(?i)e-?gold|e-?cash|digital cash|micropayment|digital currenc|electronic money|hashcash|proof.of.work|b-money|bit ?gold",
          "p2p": r"(?i)peer.to.peer|\bp2p\b|bittorrent|gnutella|freenet|distributed hash", "money": r"(?i)\binflation\b|central bank|federal reserve|gold standard|\bfiat\b|libertarian|\bcurrency\b", "bitcoin": r"(?i)bitcoin|satoshi",
          "c++/win": r"(?i)C\+\+|visual (c|studio)|msvc|mingw|win32|wxwidgets|wxwindows|\bboost\b|\bstl\b|openssl|berkeley ?db"}


def habits(t):
    w = max(len(t.split()), 1); h = {l: [len(a.findall(t)), len(b.findall(t))] for l, a, b in MRX}
    ds = len(re.findall(r"[.!?]  [A-Z]", t)); ss = len(re.findall(r"[.!?] [A-Z]", t))
    return {"words": w, "marks": h, "double_space": round(ds / max(ds + ss, 1), 3), "misspell_per_10k": round(1e4 * len(MISS.findall(t)) / w, 2), "actually_per_10k": round(1e4 * len(re.findall(r"\b[Aa]ctually\b", t)) / w, 1),
            "topics_per_10k": {k: round(1e4 * len(re.findall(p, t)) / w, 1) for k, p in TOPICS.items()}}


def compare(hs, hx, minn=3):
    """markers where both writers have >= minn instances: agree / differ on the preferred form, plus the list of differing markers with counts"""
    ag = 0; df = []
    for l, _, _ in MRX:
        a, b = hs["marks"][l], hx["marks"][l]
        if sum(a) >= minn and sum(b) >= minn:
            if (a[0] >= a[1]) == (b[0] >= b[1]): ag += 1
            else: df.append(f"{l} ({b[0]}:{b[1]} vs Satoshi {a[0]}:{a[1]})")
    return ag, df


def store_slots(venue, author):
    import pyarrow.parquet as pq
    f = f"{STORE}/{venue}/part-{zlib.crc32(author.encode('utf-8', 'replace')) % 64:02d}.parquet"; out = []
    if not os.path.exists(f): return out
    t = pq.read_table(f, filters=[("author", "=", author)]).to_pylist()
    for r in t:
        d = r["docs"]; d = json.loads(gzip.decompress(d)) if isinstance(d, bytes) else d
        out.append({"venue": venue, "era": int(r["era"]), "n_words": int(r["n_words"]), "ym_min": int(r["ym_min"]), "ym_max": int(r["ym_max"]), "docs": d if isinstance(d, list) else [str(d)]})
    return out


def satoshi_text():
    S = []
    for f in ("corpus/satoshi/forum_posts.jsonl", "corpus/satoshi/emails.jsonl"):
        for l in open(ROOT / f): S.append(json.loads(l).get("clean") or "")
    return "\n\n".join(S)


if __name__ == "__main__":
    mode = sys.argv[1]; OUT.mkdir(parents=True, exist_ok=True)
    if mode == "shortlist":
        L = defaultdict(list)
        for wl in ("0.3", "0.0"):
            for fn, pre in ((f"satoshi_top_wl{wl}.json", ""), (f"satoshi_btalk_top_wl{wl}.json", "forum_account_vs_")):
                if not (RES / fn).exists(): print("missing", fn); continue
                for key, rows in json.load(open(RES / fn)).items():
                    k = 0
                    for rank, r in enumerate(rows, 1):
                        if COLLECTIVE.search(r["author"]) or r["venue"] in ("named", "btalk"): continue
                        L[(r["venue"], r["author"])].append({"list": pre + key, "wl": wl, "rank": rank, "score": r["score"]}); k += 1
                        if k >= TOPK: break
        sl = [{"venue": v, "author": a, "slug": slug(v, a), "hits": h} for (v, a), h in sorted(L.items(), key=lambda x: -max(y["score"] for y in x[1]))]
        json.dump(sl, open(OUT / "shortlist.json", "w"), indent=1); json.dump([[x["venue"], x["author"]] for x in sl], open(OUT / "probe_list.json", "w"))
        print("shortlisted accounts:", len(sl))
        for x in sl: print("  %-9s %-48s lists %d  best %.2f (%s, rank %d)" % (x["venue"], x["author"][:48], len(x["hits"]), max(h["score"] for h in x["hits"]), max(x["hits"], key=lambda h: h["score"])["list"][:34], min(h["rank"] for h in x["hits"])))
    elif mode == "texts":
        (OUT / "texts").mkdir(exist_ok=True); sl = json.load(open(OUT / "shortlist.json")); fam = {"usenet": ["usenet", "usenet2", "lists", "lists2"], "usenet2": ["usenet", "usenet2", "lists", "lists2"], "lists": ["lists", "lists2", "usenet", "usenet2"], "lists2": ["lists", "lists2", "usenet", "usenet2"]}
        for x in sl:
            slots = []
            for v in fam.get(x["venue"], [x["venue"]]): slots += store_slots(v, x["author"])
            if x["venue"] in ("slashdot", "reddit", "hn"):                      # the same distinctive handle on the other comment sites and the forum
                h = x["author"].split(":", 1)[1] if x["venue"] == "slashdot" else x["author"]
                if len(h) >= 6 and (len(h) >= 9 or re.search(r"[\d_\-]", h)):
                    for v in ("reddit", "hn", "reddit2", "hn2", "btalk"):
                        if v != x["venue"]: slots += store_slots(v, h)
            json.dump(slots, open(OUT / "texts" / (x["slug"] + ".json"), "w")); d = ROOT / "corpus/leads" / ("un8_" + x["slug"]); d.mkdir(parents=True, exist_ok=True); n = 0
            with open(d / "docs.jsonl", "w") as f:
                for s in slots:
                    if s["era"] <= 2:
                        for t in s["docs"]: f.write(json.dumps({"author": "un8_" + x["slug"], "date": "%04d-%02d-01" % (s["ym_min"] // 100, s["ym_min"] % 100), "genre": "email" if s["venue"] in ("usenet", "usenet2", "lists", "lists2") else "comment", "source_url": "text store " + s["venue"], "text": t}) + "\n"); n += len(t.split())
            print("%-58s slots %d words %d (pre-2008 %d)" % (x["slug"], len(slots), sum(s["n_words"] for s in slots), n), flush=True)
    elif mode == "battery":
        sl = json.load(open(OUT / "shortlist.json")); hs = habits(satoshi_text()); res = {"satoshi": hs}
        tl = {}
        for f in ("slashdot", "usenet"):
            p = ROOT / f"analysis/cache/displace/{f}_months.json.gz"
            if p.exists(): tl[f] = json.load(gzip.open(p, "rt"))
        code_keys = None; cz = ROOT / "analysis/cache/codeviews/mailcode.npz"
        if cz.exists(): code_keys = [json.loads(k) for k in np.load(cz)["keys"]]
        sys.path.insert(0, str(Path(__file__).parent)); import code_idiolect as ci
        for x in sl:
            slots = json.load(open(OUT / "texts" / (x["slug"] + ".json"))); T = "\n\n".join(t for s in slots for t in s["docs"]); h = habits(T); ag, df = compare(hs, h)
            per = {}
            for s in slots: per.setdefault(f"{s['venue']}:{s['era']}", habits("\n\n".join(s["docs"])))
            r = {"venue": x["venue"], "author": x["author"], "habits": h, "agree": ag, "differ": df, "per_slot": {k: {"words": v["words"], "double_space": v["double_space"], "misspell_per_10k": v["misspell_per_10k"]} for k, v in per.items()},
                 "eras": sorted({(s["venue"], s["era"], s["ym_min"], s["ym_max"], s["n_words"]) for s in slots})}
            # yearly activity from the displacement caches
            src = "slashdot" if x["venue"] == "slashdot" else "usenet" if x["venue"] in ("usenet", "usenet2") else None
            if src in tl:
                c = Counter()
                for k, m in tl[src].items():
                    if (k == x["author"]) if src == "slashdot" else k.lower().startswith(x["author"].lower() + " |"):
                        for ym, v in m.items(): c[ym[:4]] += v
                r["posts_per_year"] = {y: c[y] for y in sorted(c) if "2004" <= y <= "2012"}
            # posted code
            lines = []
            for s in slots:
                for t in s["docs"]:
                    cl = ci.code_text(t)
                    if len(cl) >= 3: lines += cl
            ct = "\n".join(lines)
            r["code"] = {"lines": len(lines), "braced:unbraced_if": [len(re.findall(r"\b(?:if|for|while)\s*\([^;{}]*\)\s*\{", ct)), len(re.findall(r"\b(?:if|for|while)\s*\([^;{}]*\)\s*[^\s{;][^;{}]*;", ct))],
                         "explicit_null:not": [len(re.findall(r"[=!]=\s*(NULL|0)\b", ct)), len(re.findall(r"\(\s*!\s*\w", ct))], "for_decl:for_assign": [len(re.findall(r"\bfor\s*\(\s*(?:unsigned |const )?(?:int|size_t|long|auto|\w+::\w+|\w+_t)\s+\w+\s*=", ct)), len(re.findall(r"\bfor\s*\(\s*\w+\s*=", ct))],
                         "const_before:after": [len(re.findall(r"\bconst\s+(?:char|int|long|void|\w+_t|[A-Z]\w+)\b", ct)), len(re.findall(r"\b(?:char|int|long|void|\w+_t)\s+const\b", ct))], "slash_comments:block": [len(re.findall(r"//", ct)), len(re.findall(r"/\*", ct))],
                         "hungarian n/f/str/psz": len(re.findall(r"\b(?:n|f|str|psz|pch|vch)[A-Z]\w+", ct)), "m_": len(re.findall(r"\bm_\w+", ct))}
            if code_keys: r["code"]["in_mailcode"] = [k for k in code_keys if k[0].split("|", 1)[1] == x["author"]]
            res[x["slug"]] = r; print("%-58s words %7d agree %2d differ %2d dbl %.2f missp %.1f code %d" % (x["slug"], h["words"], ag, len(df), h["double_space"], h["misspell_per_10k"], len(lines)), flush=True)
        json.dump(res, open(OUT / "battery.json", "w"), indent=1)
    elif mode == "report":
        sl = json.load(open(OUT / "shortlist.json")); B = json.load(open(OUT / "battery.json")); P = defaultdict(list)
        for wl in ("0.3", "0.0"):
            f = RES / f"shortlist_probe_wl{wl}.jsonl"
            if f.exists():
                for l in open(f): d = json.loads(l); d["wl"] = wl; P[(d["venue"], d["author"])].append(d)
        gi = {}; g = ROOT / "gi_un8.log"
        if g.exists():
            t = open(g).read()
            for x in sl:
                m = re.findall(r"'un8_" + re.escape(x["slug"]) + r"': ([0-9.]+)", t)
                if len(m) >= 7: gi[x["slug"]] = {"words": m[0], "ranks": m[1:6], "share": m[5 + 1 - 1 + 0] if False else m[6 - 1 + 0], "unmask": m[-1]}
        hs = B["satoshi"]; out = ["# Shortlist battery: accounts as close to Satoshi as U9 (public posts only)\n", f"Satoshi reference: double space {hs['double_space']} (e-mail), misspellings {hs['misspell_per_10k']} per 10k words, 'actually' {hs['actually_per_10k']} per 10k.\n",
                                  "| account | words | best verifier rank (query, pool) | reverse rank | profiles in top 1 % | GI share / masked ranks | double space | misspell /10k | habits agree : differ | topics crypto / e-cash / p2p / c++ per 10k | posts 2006 07 08 09 10 11 12 | posted code lines |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        detail = []
        for x in sl:
            b = B.get(x["slug"]);
            if not b: continue
            pr = [p for p in P.get((x["venue"], x["author"]), []) if p["wl"] == "0.3"]; best = None; top1 = 0; rev = None
            for p in pr:
                for q in ("fwd_forum_account", "fwd_own_forum", "fwd_own_email"):
                    if q in p:
                        if best is None or p[q][1] / p[q][2] < best[1] / best[2]: best = (q[4:], p[q][1], p[q][2], p["era"])
                if any(q in p and p[q][1] <= p[q][2] // 100 for q in ("fwd_forum_account", "fwd_own_forum")): top1 += 1
                if rev is None or p["rev"][1] < rev[1]: rev = p["rev"]
            g = gi.get(x["slug"]); h = b["habits"]; tp = h["topics_per_10k"]; py = b.get("posts_per_year", {})
            out.append("| %s `%s` | %d | %s | %s | %d of %d | %s | %.2f | %.1f | %d : %d | %.1f / %.1f / %.1f / %.1f | %s | %d |" % (x["venue"], x["author"][:44], h["words"], ("%d of %d (%s, era %d)" % (best[1], best[2], best[0], best[3])) if best else "-", ("%d of %d" % (rev[1], rev[2])) if rev else "-", top1, len(pr),
                       ("%s / %s,%s" % (g["share"], g["ranks"][0], g["ranks"][1])) if g else "-", h["double_space"], h["misspell_per_10k"], b["agree"], len(b["differ"]), tp["crypto"], tp["e-cash"], tp["p2p"], tp["c++/win"], " ".join(str(py.get(str(y), 0)) for y in range(2006, 2013)) if py else "-", b["code"]["lines"]))
            detail.append("\n### %s `%s`\n- verifier hits: %s\n- habits differing from Satoshi: %s\n- eras held: %s\n- code habits: %s\n" % (x["venue"], x["author"], "; ".join("%s wl%s rank %d (%.2f)" % (hh["list"], hh["wl"], hh["rank"], hh["score"]) for hh in x["hits"][:6]), "; ".join(b["differ"]) or "none with enough instances",
                          "; ".join("%s era %d %d-%d %d words" % tuple(e) for e in b["eras"]), json.dumps({k: v for k, v in b["code"].items() if k != "in_mailcode"})))
        open(OUT / "shortlist_report.md", "w").write("\n".join(out) + "\n" + "\n".join(detail)); print("\n".join(out))
