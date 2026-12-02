"""Spelling-neutralised variety panel: is the grammar and punctuation under Satoshi's British-type spelling British or American?  (24 Nov 2026, deobfuscation)
Why: a persona or a spell checker controls spelling and the well-known word pairs; it rarely touches grammar and punctuation habits.  If his British spelling
is a layer over an American writer, the layer below should read American.  Calibration on writers who are not disguising: pre-Nov-2008 author-eras of the text
store labelled British or American by their own spelling (-our / -re / -ll- / grey / defence ...), then the spelling-free markers are scored for every labelled
writer and for Satoshi, and his score is placed among the British and the American writers (empirical likelihood ratio, not a naive product).
  markers (British-type form vs American-type form; rates pooled over labelled writers)
    quote      punctuation outside a closing quote of 1-3 prose words ("logical") vs inside; code-like quotes dropped   [hackers use logical quoting too: measured]
    got        have / has / 've got vs gotten
    future     "in future" vs "in the future"
    collective plural vs singular verb after the + government / company / team / committee / council / board / staff / public / family / group / ...
    date       day-month ("4 Feb") vs month-day ("Feb 4")
    weekend    at the weekend vs on the weekend;  different to vs different than;  Monday to Friday vs Monday through Friday;  Mr vs Mr.
    lexical (reported apart: known word pairs a persona controls)  towards / toward, whilst / while, amongst / among, any more / anymore
  output  analysis/results/deobf/variety_panel.json
usage: python3 228_variety_panel.py   (box; STORE=~/satoshis_ssd/store; Satoshi's text from corpus/satoshi via 219's media())"""
import glob, importlib.util, json, math, os, re, sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
HERE = Path(__file__).parent; ROOT = HERE.parents[1]
STORE = Path(os.environ.get("STORE", os.path.expanduser("~/satoshis_ssd/store"))); MINW = int(os.environ.get("MINW", "1500"))
VENUES = ["slashdot", "reddit", "hn", "usenet", "lists", "usenet2", "lists2"]
I = re.I
UKS = re.compile(r"\b(?:colour|favour|honour|labour|neighbour|behaviour|flavour|humour|rumour|harbour)(?:s|ed|ing|ite|ites|able|hood)?\b|\b(?:centre|theatre|fibre|litre|metre)s?\b|"
                 r"\b(?:defence|offence|licence)s?\b|\bgrey(?:s|ed|ish)?\b|\bcheques?\b|\btyres?\b|\b(?:travell|cancell|labell|modell|signall|fuell|levell|counsell)(?:ed|ing|er|ers)\b|"
                 r"\baluminium\b|\bplough|\bpyjamas\b|\bsceptic|\bmould", I)
USS = re.compile(r"\b(?:color|favor|honor|labor|neighbor|behavior|flavor|humor|rumor|harbor)(?:s|ed|ing|ite|ites|able|hood)?\b|\b(?:center|theater|fiber|liter)s?\b|"
                 r"\b(?:defense|offense)s?\b|\bgray(?:s|ed|ish)?\b|\b(?:travel|cancel|label|model|signal|fuel|level|counsel)(?:ed|ing|er|ers)\b|"
                 r"\baluminum\b|\bplow|\bpajamas\b|\bskeptic|\bmold(?:s|ed|ing|y)?\b", I)
COLL = r"(?:government|company|team|committee|council|board|staff|public|family|group|band|club|jury|audience|management|press|media|crew|firm|party|union|majority|minority|opposition)"
MON = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*"
DAY = r"(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)"
QUOTE = re.compile(r'"([A-Za-z][^"\n]{0,60}?)(?:("[,.])(?!\w)|([,.])")')
M = {   # name: (British-type regex, American-type regex, flags, group)
    "got": (r"\b(?:have|has|'ve|'s|had|'d) got\b", r"\bgotten\b", I, "grammar"),
    "future": (r"(?<!far )(?<!near )(?<!distant )\bin future\b", r"\bin the future\b", I, "grammar"),
    "collective": (rf"\bthe {COLL} (?:are|were|have)\b", rf"\bthe {COLL} (?:is|was|has)\b", I, "grammar"),
    "date": (rf"(?<!\d\d:)(?<![A-Z][a-z][a-z] )(?<![A-Z][a-z][a-z], )\b\d{{1,2}}(?:st|nd|rd|th)? {MON}\b(?! \d\d:)(?! \d{{4}} \d\d:)", rf"(?<!(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun) )\b{MON}\.? \d{{1,2}}(?:st|nd|rd|th)?\b(?!:)(?! \d\d:)(?! \d{{4}} \d\d:)", 0, "grammar"),   # timestamps (logs, diff and mail headers) excluded
    "weekend": (r"\bat (?:the )?weekends?\b", r"\bon (?:the )?weekends?\b", I, "grammar"),
    "different": (r"\bdifferent to\b", r"\bdifferent than\b", I, "grammar"),
    "through": (rf"\b{DAY} to {DAY}\b", rf"\b{DAY} (?:through|thru) {DAY}\b", I, "grammar"),
    "mr": (r"\b(?:Mr|Mrs|Dr)\b(?!\.)", r"\b(?:Mr|Mrs|Dr)\.", 0, "grammar"),
    "towards": (r"\btowards\b", r"\btoward\b", I, "lexical"), "whilst": (r"\bwhilst\b", r"\bwhile\b", I, "lexical"),
    "amongst": (r"\bamongst\b", r"\bamong\b", I, "lexical"), "anymore": (r"\bany more\b(?![\s,]+(?:of|than|[a-z]+s\b))", r"\banymore\b", I, "lexical"),
}
RX = {k: (re.compile(a, f), re.compile(b, f)) for k, (a, b, f, g) in M.items()}; KEYS = list(M) + ["quote"]
CODEQ = re.compile(r"[-/\\_=<>(){}\[\]:;$%#@*]|\w\.\w")


def counts(text):
    t = text.replace("\xa0", " ").replace("“", '"').replace("”", '"')
    c = {"uk": len(UKS.findall(t)), "us": len(USS.findall(t)), "words": len(t.split())}
    for k, (a, b) in RX.items(): c[k] = (len(a.findall(t)), len(b.findall(t)))
    qa = qb = 0
    for m in QUOTE.finditer(t):
        inner = m.group(1)
        if CODEQ.search(inner) or len(re.findall(r"[A-Za-z']+", inner)) > 3 or inner.rstrip()[-1:] in "?!.": continue
        if m.group(2): qa += 1
        else: qb += 1
    c["quote"] = (qa, qb); return c


def part(f):
    v = Path(f).parent.name; t = pq.read_table(f, columns=["author", "era", "n_words", "docs"]).to_pydict(); out = []
    for a, e, n, docs in zip(t["author"], t["era"], t["n_words"], t["docs"]):
        if e > 2 or n < MINW: continue
        c = counts("\n".join(docs))
        if c["uk"] + c["us"] >= 6: out.append((v, a, int(e), c))
    return out


def main():
    import pickle
    cache = Path(os.path.expanduser("~/satoshis_ssd/variant/variety_rows.pkl"))
    if cache.exists(): rows = pickle.load(open(cache, "rb"))
    else:
        files = [f for v in VENUES for f in sorted(glob.glob(str(STORE / v / "part-*.parquet")))]
        with Pool(12) as p: rows = [r for part_ in p.imap_unordered(part, files) for r in part_]
        pickle.dump(rows, open(cache, "wb"))
    lab = []
    for v, a, e, c in rows:
        s = c["uk"] / (c["uk"] + c["us"])
        if s >= 0.8: lab.append((v, a, e, c, 1))
        elif s <= 0.2: lab.append((v, a, e, c, 0))
    print(f"spelling-labelled author-eras: {len(lab)} (British {sum(x[4] for x in lab)}, American {sum(1 - x[4] for x in lab)}) of {len(rows)} with >= 6 tokens", flush=True)
    sp = importlib.util.spec_from_file_location("l219", HERE / "219_layer_split.py"); L = importlib.util.module_from_spec(sp); sp.loader.exec_module(L)
    Md = L.media(); sat = {m: counts("\n".join(t for _, t, _ in Md[m])) for m in ("forum", "list_email", "private_email")}
    sat["all"] = counts("\n".join(t for m in ("forum", "list_email", "private_email") for _, t, _ in Md[m]))
    # pooled form rates per label (British-type share of each marker's tokens), and the share of writers using the marker at all
    rate = {}
    for k in KEYS:
        r = {}
        for y in (0, 1):
            A = sum(x[3][k][0] for x in lab if x[4] == y); B = sum(x[3][k][1] for x in lab if x[4] == y); r[y] = ((A + 1) / (A + B + 2), A, B)
        rate[k] = {"british_share_among_UK_writers": round(r[1][0], 3), "british_share_among_US_writers": round(r[0][0], 3), "tokens_UK": [r[1][1], r[1][2]], "tokens_US": [r[0][1], r[0][2]]}
    def score(c, keys):
        """log LR British vs American from the pooled rates, each marker capped at 10 tokens per writer (no single habit dominates)"""
        s = 0.0
        for k in keys:
            a, b = c[k]; n = a + b
            if not n: continue
            w = min(1.0, 10 / n); pu, pa = rate[k]["british_share_among_UK_writers"], rate[k]["british_share_among_US_writers"]
            s += w * (a * math.log(pu / pa) + b * math.log((1 - pu) / (1 - pa)))
        return s
    sets = {"grammar": [k for k in M if M[k][3] == "grammar"], "grammar+quote": [k for k in M if M[k][3] == "grammar"] + ["quote"],
            "lexical": [k for k in M if M[k][3] == "lexical"], "all": KEYS}
    res = {"labelled": len(lab), "british": sum(x[4] for x in lab), "rates": rate, "satoshi_counts": {m: {k: c[k] for k in KEYS} for m, c in sat.items()}, "sets": {}}
    rng = np.random.default_rng(0)
    for nm, keys in sets.items():
        sc = np.array([score(x[3], keys) for x in lab]); y = np.array([x[4] for x in lab]); used = np.array([sum(sum(x[3][k]) for k in keys) for x in lab]) >= 5
        uk, us = sc[(y == 1) & used], sc[(y == 0) & used]
        auc = float(np.mean(rng.choice(uk, 20000) > rng.choice(us, 20000))) if len(uk) and len(us) else None
        s0 = score(sat["all"], keys)
        h = lambda arr: float((np.abs(arr - s0) <= 0.5).mean() + 1e-4)                        # density of writers within +-0.5 of his score
        res["sets"][nm] = {"auc_on_writers_with_5_tokens": auc, "writers": [int(len(uk)), int(len(us))], "satoshi_score": round(s0, 2),
                           "satoshi_pct_among_UK": round(float((uk < s0).mean()), 3), "satoshi_pct_among_US": round(float((us < s0).mean()), 3),
                           "empirical_LR_british": round(h(uk) / h(us), 2), "UK_median": round(float(np.median(uk)), 2), "US_median": round(float(np.median(us)), 2),
                           "by_medium": {m: round(score(sat[m], keys), 2) for m in ("forum", "list_email", "private_email")}}
        print(f"{nm:14s} AUC {auc:.3f} | writers UK {len(uk)} US {len(us)} | medians UK {np.median(uk):.2f} US {np.median(us):.2f} | Satoshi {s0:.2f} "
              f"(pct among UK {res['sets'][nm]['satoshi_pct_among_UK']}, among US {res['sets'][nm]['satoshi_pct_among_US']}) | empirical LR British {res['sets'][nm]['empirical_LR_british']}", flush=True)
    # writers placed by the country domain of their address (mail venues): where does his profile sit among .ca / .uk / .au+.nz / US (.edu .gov .mil .us) writers?
    # all of them, whatever their spelling (the spelling share is reported per group)
    def tld(a):
        m = re.search(r"@[\w.-]+\.([a-z]{2,4})$", a.lower().strip(">")); return m.group(1) if m else None
    grp = {"ca": {"ca"}, "uk": {"uk"}, "au_nz": {"au", "nz"}, "us": {"edu", "gov", "mil", "us"}, "ie": {"ie"}, "de_nl_scand": {"de", "nl", "se", "dk", "no", "fi"}}
    res["by_country_domain"] = {}
    gk = sets["grammar+quote"]
    for gname, tl in grp.items():
        R = [x for x in rows if "@" in x[1] and tld(x[1]) in tl]
        if not R: continue
        sc = np.array([score(x[3], gk) for x in R]); used = np.array([sum(sum(x[3][k]) for k in gk) for x in R]) >= 5; sh = np.array([x[3]["uk"] / (x[3]["uk"] + x[3]["us"]) for x in R])
        s0 = score(sat["all"], gk); sg = sc[used]
        res["by_country_domain"][gname] = {"writers": int(len(R)), "with_5_grammar_tokens": int(used.sum()), "median_spelling_uk_share": round(float(np.median(sh)), 2),
            "share_spelling_mixed_0.2_0.8": round(float(((sh > 0.2) & (sh < 0.8)).mean()), 3), "median_grammar_score": round(float(np.median(sg)), 2) if len(sg) else None,
            "satoshi_pct": round(float((sg < s0).mean()), 3) if len(sg) else None, "density_near_satoshi": round(float((np.abs(sg - s0) <= 1.0).mean()), 4) if len(sg) else None}
        # joint: spelling mix like his AND grammar like his
        ss = sat["all"]["uk"] / max(1, sat["all"]["uk"] + sat["all"]["us"]); joint = (np.abs(sh - ss) <= 0.15) & used & (np.abs(sc - s0) <= 2.0)
        res["by_country_domain"][gname]["joint_spelling_and_grammar_like_his"] = round(float(joint.sum() / max(1, used.sum())), 4)
        print(f"  domain {gname:12s} writers {len(R):5d} (>=5 grammar tokens {int(used.sum()):5d}) | spelling UK share median {np.median(sh):.2f}, mixed {res['by_country_domain'][gname]['share_spelling_mixed_0.2_0.8']:.2f} | "
              f"grammar median {res['by_country_domain'][gname]['median_grammar_score']} | Satoshi pct {res['by_country_domain'][gname]['satoshi_pct']} | near him {res['by_country_domain'][gname]['density_near_satoshi']} | joint {res['by_country_domain'][gname]['joint_spelling_and_grammar_like_his']}", flush=True)
    print(f"  Satoshi spelling UK share {sat['all']['uk'] / max(1, sat['all']['uk'] + sat['all']['us']):.2f} ({sat['all']['uk']} / {sat['all']['us']})", flush=True)
    for k in KEYS: print(f"  {k:11s} British-type share: UK writers {rate[k]['british_share_among_UK_writers']:.3f}  US writers {rate[k]['british_share_among_US_writers']:.3f} | Satoshi {sat['all'][k]}", flush=True)
    o = ROOT / "analysis/results/deobf/variety_panel.json"; json.dump(res, open(o, "w"), indent=1)


if __name__ == "__main__":
    main()
