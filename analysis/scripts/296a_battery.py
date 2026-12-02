"""Top-20 deep dive v86, group A (30 Nov 2026), step 3: description + knowledge + toolkit + timeline battery over every document we hold for each group-A
lead (296a_collect raw files and the existing corpus/leads docs of earlier deep dives).  Read-only, no scoring against Satoshi here (the prose numbers come
from 295 via 296a_prose_lookup; code goes to 150 via the code/ folders written here).
Under the obfuscation rule spelling, spacing, hours and word habits are DESCRIPTION only; this script reports double spacing purely as description.
Items per lead:
  volume    documents, words, by year, first / last month, months active, documents in Satoshi's window Oct 2008 - Apr 2011 (description only)
  knowledge pre-2009 own-text hits (quoted '>' lines dropped) for the V80 list: e-cash, double-spending, proof-of-work, timestamping, P2P, Hashcash,
            b-money, Haber & Stornetta, Merkle, Chaum / DigiCash, Bitgold; Windows C++ stack: wxWidgets/wxWindows, Berkeley DB, OpenSSL, MinGW, VC++ 6/2005/
            MSVC, Win32 API, Boost; with up to 3 snippets each (private output)
  toolkit   Satoshi's private toolkit identifiers (CRITICAL_BLOCK, IMPLEMENT_SERIALIZE, CDataStream, CAutoFile, strprintf, PAIRTYPE, loop / BEGIN / END
            macros as 'foreach' forms, vch / psz / pindex names) - exact token counts
  code      lines that look like C / C++ / asm code (heuristic); documents with >= 8 such lines are written to code/<lead>/doc_<n>.c for 150 extract
  urls      URLs and self-named projects (private output only)
Output (box): ~/satoshis_ssd/dd296a/battery.private.json, code/<lead>/
usage: python 296a_battery.py"""
import collections, json, os, re
from pathlib import Path

SSD = Path(os.path.expanduser("~/satoshis_ssd")); OUT = SSD / "dd296a"; RAW = OUT / "raw"; LEADS_DIR = Path(os.path.expanduser("~/satoshis/corpus/leads"))
KEYS = json.load(open(os.path.expanduser("~/satoshis_ssd/dd296a/keys.private.json")))   # real keys only in the .private file (copy: research_notes/Top20 deep dive v86/A_keys.private.json)
SRC = KEYS["battery"]
KNOW = {"e-cash": r"\be-?cash\b|electronic cash|digital cash|digital currency|electronic money|e-?gold\b", "double-spend": r"double[- ]spen",
        "proof-of-work": r"proof[- ]of[- ]work", "timestamping": r"time-?stamping|timestamp server|time-stamp server|trusted timestamp",
        "p2p": r"\bp2p\b|peer[- ]to[- ]peer", "hashcash": r"hashcash", "b-money": r"b-money|\bwei dai\b", "haber-stornetta": r"haber|stornetta",
        "merkle": r"\bmerkle", "chaum/digicash": r"\bchaum|digicash|blind signature", "bitgold": r"bit ?gold\b", "bitcoin": r"\bbitcoin",
        "wxwidgets": r"\bwx(?:widgets|windows)\b", "berkeley-db": r"berkeley ?db|\bbdb\b|sleepycat", "openssl": r"openssl", "mingw": r"\bmingw",
        "vc++": r"visual c\+\+|\bmsvc|\bvc\+\+|\bvc ?6\b|visual studio", "win32": r"\bwin32\b|\bwinapi\b", "boost": r"\bboost::|\bboost\b(?= (?:library|libraries|c\+\+))",
        "sha-256": r"sha-?256", "ecdsa/elliptic": r"\becdsa\b|elliptic curve", "public-key": r"public[- ]key"}
TOOL = ["CRITICAL_BLOCK", "IMPLEMENT_SERIALIZE", "CDataStream", "CAutoFile", "strprintf", "PAIRTYPE", "READWRITE", "foreach(", "vchSig", "pindex", "pszFile", "CBigNum", "uint256", "mapArgs"]
CODE = re.compile(r"^\s*(?:#include|#define|#if|typedef\b|struct\b|class\b|void\b|int\b|char\b|unsigned\b|static\b|return\b|if\s*\(|for\s*\(|while\s*\(|\}|\{|"
                  r"[A-Za-z_][\w:<>]*\s*\(.*\)\s*;|[A-Za-z_][\w\[\]\.\->]*\s*=[^=].*;|(?:mov|push|pop|jmp|call|cmp|lea|xor|int)\s+\w)", re.I)
URL = re.compile(r"(?:https?://|www\.)[\w.\-/~%?=&#+]+", re.I)


def load(kind, name):
    p = RAW / f"{name}.jsonl" if kind == "raw" else LEADS_DIR / name / "docs.jsonl"
    out = []
    if not p.exists(): return out
    for l in open(p):
        try: d = json.loads(l)
        except Exception: continue
        if kind == "raw":
            ym = str(d.get("ym") or "")[:6]; src = d.get("src")
            if src and src.startswith("store:"): continue          # sampled duplicates of the ingest documents
        else:
            ym = (d.get("date") or "")[:7].replace("-", ""); src = name
        out.append({"ym": ym, "src": f"{kind}:{name}", "group": d.get("group"), "text": d.get("text") or ""})
    return out


def own(t): return "\n".join(l for l in t.split("\n") if not l.lstrip().startswith((">", "|")) and "wrote in message" not in l and not re.search(r"wrote:\s*$", l))


def main():
    res = {}
    for cn, srcs in SRC.items():
        docs = []; seen = set()
        for k, n in srcs:
            for d in load(k, n):
                h = (d["ym"], re.sub(r"\W+", "", d["text"][:300].lower()))
                if h in seen: continue
                seen.add(h); docs.append(d)
        yr = collections.Counter(); wy = collections.Counter(); months = set(); win = 0; ds = [0, 0]
        kn = {k: {"pre2009": 0, "all": 0, "snip": []} for k in KNOW}; tool = collections.Counter(); urls = collections.Counter(); codedocs = 0; codelines = 0
        cdir = OUT / "code" / cn; cdir.mkdir(parents=True, exist_ok=True)
        for i, d in enumerate(docs):
            t = own(d["text"]); ym = d["ym"]; y = ym[:4]; w = len(t.split())
            yr[y] += 1; wy[y] += w
            if ym: months.add(ym)
            if "200810" <= ym <= "201104": win += 1
            for m in re.finditer(r"[a-z][.?!]( +)[A-Z]", t): ds[len(m.group(1)) >= 2] += 1
            low = t.lower()
            for k, rx in KNOW.items():
                for m in re.finditer(rx, low):
                    kn[k]["all"] += 1
                    if ym and ym < "200901":
                        kn[k]["pre2009"] += 1
                        if len(kn[k]["snip"]) < 3: kn[k]["snip"].append({"ym": ym, "group": d["group"], "src": d["src"], "text": t[max(0, m.start() - 160): m.end() + 160].replace("\n", " ")})
            for s in TOOL: tool[s] += t.count(s)
            for u in URL.findall(t): urls[u.rstrip(".,)")] += 1
            cl = [l for l in t.split("\n") if CODE.match(l)]
            codelines += len(cl)
            if len(cl) >= 8:
                codedocs += 1; (cdir / f"doc_{i:05d}_{ym}.c").write_text(t)
        res[cn] = {"docs": len(docs), "words": sum(wy.values()), "by_year_docs": dict(sorted(yr.items())), "by_year_words": dict(sorted(wy.items())),
                   "first": min(months) if months else None, "last": max(months) if months else None, "months_active": len(months), "docs_in_window_200810_201104": win,
                   "double_space_share_description_only": round(ds[1] / max(1, sum(ds)), 3), "sentence_gaps": sum(ds),
                   "knowledge": kn, "toolkit": {k: v for k, v in tool.items() if v}, "code_docs_ge8": codedocs, "code_like_lines": codelines,
                   "urls_top": urls.most_common(40), "groups": collections.Counter(d["group"] for d in docs if d["group"]).most_common(20)}
        print(cn, res[cn]["docs"], res[cn]["words"], res[cn]["first"], res[cn]["last"], "win", win, "code", codedocs, codelines, "tool", res[cn]["toolkit"],
              {k: (v["pre2009"], v["all"]) for k, v in kn.items() if v["all"]}, flush=True)
    json.dump(res, open(OUT / "battery.private.json", "w"), indent=1)


if __name__ == "__main__":
    main()
