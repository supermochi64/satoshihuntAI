"""Knowledge-trace lens: who, before Nov 2008, mentioned the obscure works Satoshi cited or used?
Searches every harvested message (all lists + candidates) in parallel for rare reference strings."""
import re, json, glob, sys
from pathlib import Path
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
ROOT = Path(__file__).resolve().parents[2]
PATTERNS = {
    "massias_quisquater": r"massias|minimal trust requirements",
    "haber_stornetta": r"haber.{0,40}stornetta|stornetta",
    "bayer_haber": r"bayer.{0,20}haber|improving the efficiency and reliability of digital time.?stamping",
    "feller_probability": r"feller.{0,60}probabilit|introduction to probability theory and its applications",
    "gamblers_ruin_doublespend": r"gambler'?s ruin",
    "b_money": r"\bb-money\b|\bbmoney\b",
    "hashcash_mint": r"hashcash.{0,80}(currency|money|mint|coin)",
    "bit_gold": r"\bbit ?gold\b",
    "rpow": r"\brpow\b|reusable proofs? of work",
    "timestamp_server_chain": r"time.?stamp(ing)? server|chain of (time.?stamps|hashes|digital signatures)",
    "byzantine_generals": r"byzantine generals",
    "longest_chain": r"longest chain",
}
CRE = {k: re.compile(v, re.I) for k, v in PATTERNS.items()}

def scan(path):
    hits = []
    with open(path) as fh:
        for l in fh:
            try: r = json.loads(l)
            except Exception: continue
            t = r.get("text") or ""
            d = (r.get("datetime_utc") or r.get("date") or "")[:10]
            if not d or d >= "2008-11-01": continue
            a = (r.get("author_email") or r.get("author") or r.get("author_name") or "?")
            for k, c in CRE.items():
                m = c.search(t)
                if m:
                    s = max(0, m.start() - 120)
                    hits.append({"pattern": k, "author": a, "name": r.get("author_name"), "date": d,
                                 "list": Path(path).parent.name, "context": t[s:m.end() + 160].replace("\n", " ")})
    return hits

if __name__ == "__main__":
    files = glob.glob(str(ROOT / "corpus/population/*/messages.jsonl")) + glob.glob(str(ROOT / "corpus/candidates/*/docs.jsonl"))
    with ProcessPoolExecutor(12) as ex:
        allh = [h for hs in ex.map(scan, files) for h in hs]
    by = defaultdict(lambda: defaultdict(list))
    for h in allh: by[h["pattern"]][h["author"]].append(h)
    out = ROOT / "analysis/results/citations"; out.mkdir(parents=True, exist_ok=True)
    json.dump(allh, open(out / "pre2009_hits.json", "w"), indent=1)
    for k in PATTERNS:
        authors = sorted(by[k].items(), key=lambda kv: -len(kv[1]))
        print(f"\n## {k}: {sum(len(v) for v in by[k].values())} msgs, {len(by[k])} authors")
        for a, hs in authors[:12]:
            print(f"   {len(hs):3d}  {a[:45]:45s} {hs[0]['date']}..{hs[-1]['date']} [{hs[0]['list']}]")
    # authors who hit MANY of the rarer patterns
    rare = ["massias_quisquater", "haber_stornetta", "bayer_haber", "feller_probability", "gamblers_ruin_doublespend",
            "b_money", "hashcash_mint", "bit_gold", "rpow", "timestamp_server_chain", "byzantine_generals"]
    multi = defaultdict(set)
    for k in rare:
        for a in by[k]: multi[a].add(k)
    print("\n## authors mentioning >=4 of Satoshi's knowledge sources before Nov 2008:")
    for a, ks in sorted(multi.items(), key=lambda kv: -len(kv[1])):
        if len(ks) >= 4: print(f"   {len(ks)} {a[:45]:45s} {sorted(ks)}")
