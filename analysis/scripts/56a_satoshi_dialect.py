"""Satoshi's dialect feature counts per source (forum, public email, private email from Satoshi, whitepaper, code comments)
+ KWIC contexts of every non-zero feature for manual verification.
Output analysis/results/dialect/satoshi_features.json, analysis/results/dialect/satoshi_kwic.txt"""
import json, re, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import dialect_features as DF

ROOT = Path(__file__).resolve().parents[2]
S = ROOT / "corpus/satoshi"
OUT = ROOT / "analysis/results/dialect"; OUT.mkdir(parents=True, exist_ok=True)


def docs():
    for l in open(S / "forum_posts.jsonl"):
        r = json.loads(l); yield "forum", r["date"], r["clean"]
    for l in open(S / "emails.jsonl"):
        r = json.loads(l); yield "public_email", r["date"], r["clean"]
    for l in open(S / "supplementary/private_emails.jsonl"):
        r = json.loads(l)
        if r["to_or_from"] == "from_satoshi" and not r.get("also_sent_to_public_list"): yield "private_email", r.get("date_utc") or "", r.get("clean") or ""
    yield "whitepaper", "2008-10-31", open(S / "supplementary/texts/whitepaper_2009-03-24_bitcoin.org.txt").read()
    yield "code_comments", "2009", open(S / "supplementary/code_comments.txt").read()


if __name__ == "__main__":
    per = {}; D = []; seen = set()
    for src, date, t in docs():
        if src == "forum" and re.search(r"Posted:\s*\w{3} \d\d of", t or ""): continue     # migrated SourceForge threads (other users' text)
        t = DF.prose(t, seen); D.append({"src": src, "date": date, "text": t})
        c = DF.extract(t); acc = per.setdefault(src, Counter()); acc.update(c); acc["docs"] += 1
    tot = Counter()
    for s, c in per.items():
        if s != "code_comments": tot.update(c)
    per["ALL_PROSE"] = tot
    json.dump({s: dict(c) for s, c in per.items()}, open(OUT / "satoshi_features.json", "w"), indent=1)
    json.dump(D, open(OUT / "satoshi_docs.json", "w"))
    big = "\n\n".join(d["text"] for d in D if d["src"] != "code_comments")
    code = "\n".join(d["text"] for d in D if d["src"] == "code_comments")
    with open(OUT / "satoshi_kwic.txt", "w") as f:
        for k in sorted(tot):
            if k in ("words", "docs") or k.startswith("fw_") or k.startswith("dblspace") or k.startswith("oxford"): continue
            f.write(f"\n### {k}  n={tot[k]}\n")
            for line in DF.contexts(big, k, maxn=12): f.write("   " + line + "\n")
    print({s: (c["docs"], c["words"]) for s, c in per.items()})
    keys = sorted({k.split(":")[0] for k in tot if ":" in k})
    print("\nALTERNATIONS (A=Commonwealth-type : B=North-American-type) ALL_PROSE | forum | public | private | whitepaper | code")
    for k in keys:
        row = [f"{per[s].get(k + ':A', 0)}:{per[s].get(k + ':B', 0)}" for s in ("ALL_PROSE", "forum", "public_email", "private_email", "whitepaper", "code_comments")]
        if any(x != "0:0" for x in row): print(f"  {k:12s}", " | ".join(row))
    print("\nRATE markers (ALL_PROSE):", {k: v for k, v in tot.items() if ":" not in k and k not in ("words", "docs") and not k.startswith("fw_")})
