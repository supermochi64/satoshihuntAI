"""Persona-independent screen: Satoshi's C++ idiolect in code people pasted into toolchain/crypto/p2p mailing lists (gmane2),
with NO minimum word count (script 39 dropped authors < 3000 words, i.e. exactly the 'asked one build question' poster).
Window: posts dated 2005-01-01 .. 2008-10-31 (before the whitepaper -> no Bitcoin-code contamination).
Per author: weighted code-idiolect score from Satoshi-specific identifiers/macros, plus 'stack' flag (the Bitcoin 0.1 build stack
discussed: wxWidgets + MinGW + Berkeley DB + Boost + OpenSSL BIGNUM), plus Date-header offsets.
Calibration: the same score on Satoshi's own 0.1 source (corpus/satoshi/supplementary or code.txt).
Output analysis/results/code_idiolect/screen62.json"""
import glob, json, re, sys
from collections import defaultdict
from email.utils import parsedate_tz
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# weight ~ how Satoshi-specific (common MS Hungarian gets low weight)
FP = {"vch": (r"\bvch[A-Z]\w*", 5), "CRITICAL_BLOCK": (r"\bCRITICAL_BLOCK\s*\(", 8), "loop_macro": (r"#define\s+loop\s+for", 8),
      "loop_use": (r"^\s*loop\s*$", 4), "BEGIN_END": (r"#define\s+(?:BEGIN|END|UBEGIN|UEND)\s*\(", 8), "strprintf": (r"\bstrprintf\s*\(", 6),
      "PAIRTYPE": (r"\bPAIRTYPE\s*\(", 8), "IMPLEMENT_SERIALIZE": (r"\bIMPLEMENT_SERIALIZE\b|\bREADWRITE\s*\(", 8), "foreach_macro": (r"#define\s+foreach\b", 5),
      "int64_n": (r"\bint64\s+n[A-Z]\w*", 4), "pindex": (r"\bpindex\w*", 4), "CDataStream": (r"\bCDataStream\b|\bCAutoFile\b", 8),
      "mapX": (r"\bmap<[^;]{1,80}>\s+map[A-Z]\w*", 3), "vX": (r"\bvector<[^;]{1,60}>\s+v[A-Z]\w*", 3), "fX_bool": (r"\bbool\s+f[A-Z]\w*", 1),
      "psz": (r"\bpsz[A-Z]\w*", 1), "nX_uint": (r"\bunsigned int\s+n[A-Z]\w*", 2), "ParseHex_HexStr": (r"\b(?:ParseHex|HexStr|ATOI64|i64tostr)\s*\(", 6),
      "OutputDebugStringF": (r"\bOutputDebugStringF\b|\bmyclosesocket\b", 8), "MAPTYPE": (r"\bMAPTYPE\s*\(", 8)}
RX = {k: re.compile(v[0], re.M) for k, v in FP.items()}
STACK = {"wx": r"\bwx(?:Widgets|Windows|MSW|FormBuilder)\b", "mingw": r"\bmingw|\bmsys\b", "bdb": r"\bberkeley ?db\b|\bdb_cxx\b|\blibdb\d", "boost": r"\bboost\b",
         "openssl_bn": r"\bBN_\w+\(|\bBIGNUM\b"}
SRX = {k: re.compile(v, re.I) for k, v in STACK.items()}


def score(text):
    h = {k: len(r.findall(text)) for k, r in RX.items()}
    return {k: v for k, v in h.items() if v}, sum(FP[k][1] * min(v, 3) for k, v in h.items()), sum(1 for k, v in h.items() if v and FP[k][1] >= 4)


if __name__ == "__main__":
    A = defaultdict(lambda: {"names": set(), "groups": set(), "posts": 0, "words": 0, "hits": defaultdict(int), "stack": set(), "tz": defaultdict(int), "dates": []})
    for f in glob.glob(str(ROOT / "corpus/population/gmane2/*.jsonl")):
        for l in open(f):
            x = json.loads(l); p = parsedate_tz(x.get("date") or "")
            if not p: continue
            ymd = f"{p[0]:04d}-{p[1]:02d}-{p[2]:02d}"
            if not ("2005-01-01" <= ymd <= "2008-10-31"): continue
            t = "\n".join(s for s in (x.get("text") or "").split("\n") if not s.lstrip().startswith(">"))
            a = A[(x.get("addr") or x.get("name") or "?").lower()]
            a["names"].add(x.get("name") or ""); a["groups"].add(x["group"].replace("gmane.", "")); a["posts"] += 1; a["words"] += len(t.split())
            a["tz"][p[9] // 3600 if p[9] is not None else None] += 1; a["dates"].append(ymd)
            for k, v in score(t)[0].items(): a["hits"][k] += v
            for k, r in SRX.items():
                if r.search(t): a["stack"].add(k)
    rows = []
    for k, a in A.items():
        h = dict(a["hits"]); s = sum(FP[q][1] * min(v, 3) for q, v in h.items()); strong = sum(1 for q in h if FP[q][1] >= 4)
        if s >= 6 or len(a["stack"]) >= 4:
            rows.append({"addr": k, "names": sorted(a["names"])[:3], "groups": sorted(a["groups"]), "posts": a["posts"], "words": a["words"],
                         "span": f"{min(a['dates'])}..{max(a['dates'])}", "score": s, "strong_feats": strong, "hits": h, "stack": sorted(a["stack"]),
                         "tz": dict(sorted(((str(z), n) for z, n in a["tz"].items()), key=lambda t: -t[1]))})
    rows.sort(key=lambda r: (-r["strong_feats"], -r["score"]))
    # calibration on Satoshi's code
    cal = {}
    for p in ["corpus/population/where-is-satoshi/data/_satoshi/code.txt"]:
        q = ROOT / p
        if q.exists():
            h, s, st = score(q.read_text(errors="replace")); cal[p] = {"score": s, "strong_feats": st, "hits": h}
    out = ROOT / "analysis/results/code_idiolect"; out.mkdir(parents=True, exist_ok=True)
    json.dump({"window": "2005-01-01..2008-10-31", "authors_total": len(A), "calibration_satoshi": cal, "rows": rows}, open(out / "screen62.json", "w"), indent=1)
    print("authors in window:", len(A), "| flagged:", len(rows)); print("SATOSHI calibration:", cal)
    for r in rows[:40]: print(r["strong_feats"], r["score"], r["addr"], r["names"][:1], r["posts"], r["span"], r["stack"], r["hits"], r["tz"])
