"""Idiosyncratic-marker lens.  Interpretable habits that forensic linguists use as 'fingerprints':
spelling variety (British/American), spacing after sentence-final periods, characteristic words,
punctuation/emoticon habits.  Rates are per 10k words (or proportions), with doc counts so that a
single repeated phrase cannot dominate.  Candidates are compared to Satoshi; the BitcoinTalk
distractor authors give the base rate in the population."""
import re, json, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import *

BR_AM = [  # (british regex, american regex) – words where a programmer's choice is informative
    (r"colour", r"color"), (r"favour", r"favor"), (r"behaviour", r"behavior"), (r"honour", r"honor"),
    (r"neighbour", r"neighbor"), (r"labour", r"labor"), (r"centre", r"center"), (r"defence", r"defense"),
    (r"optimis", r"optimiz"), (r"realis", r"realiz"), (r"recognis", r"recogniz"), (r"organis", r"organiz"),
    (r"analys(?:e|ed|ing)\b", r"analyz"), (r"apologis", r"apologiz"), (r"prioritis", r"prioritiz"),
    (r"minimis", r"minimiz"), (r"maximis", r"maximiz"), (r"summaris", r"summariz"), (r"utilis", r"utiliz"),
    (r"emphasis(?:e|ed|ing)\b", r"emphasiz"), (r"criticis", r"criticiz"), (r"standardis", r"standardiz"),
    (r"serialis", r"serializ"), (r"initialis", r"initializ"), (r"synchronis", r"synchroniz"),
    (r"customis", r"customiz"), (r"modernis", r"moderniz"), (r"authoris", r"authoriz"),
    (r"travell", r"travel(?:ed|ing|er)\b"), (r"cancell", r"cancel(?:ed|ing)\b"), (r"modell", r"model(?:ed|ing)\b"),
    (r"labell", r"label(?:ed|ing)\b"), (r"signall", r"signal(?:ed|ing)\b"), (r"\bgrey", r"\bgray"),
    (r"sceptic", r"skeptic"), (r"catalogue", r"catalog\b"), (r"\bwhilst\b", r"\bwhile\b"),
    (r"\bamongst\b", r"\bamong\b"), (r"\blearnt\b", r"\blearned\b"), (r"\bspelt\b", r"\bspelled\b"),
    (r"\bfulfil\b", r"\bfulfill\b"), (r"\bcheque", r"\bcheck(?:ing)? account"),
]
# NB: 'while/among/learned' are not really 'American' – they are the unmarked forms; they are kept
# only to compute the proportion of the marked British variant.

WORDS = ["bloody", "flat", "mobile", "maths", "rubbish", "cheers", "fortnight", "reckon", "brilliant",
         "gotten", "anyway", "actually", "basically", "should", "would", "i think", "it's", "i'm",
         "e.g.", "i.e.", "etc", "btw", "ok", "okay", "lol", "imho", "of course", "in fact", "hmm",
         "sorry", "thanks", "nonetheless", "nevertheless", "whereas", "thus", "hence", "indeed",
         "pretty much", "a lot", "fairly", "probably", "obviously", "trivial", "trivially", "it's not",
         "cpu", "proof-of-work", "double-spend", "trusted third party", "e-cash", "digital cash",
         "possible", "we", "you", "I"]


def rate(n, w):
    return round(1e4 * n / max(w, 1), 2)


def profile(docs):
    text = "\n\n".join(d["text"] for d in docs)
    low = text.lower()
    w = len(text.split())
    out = {"words": w, "docs": len(docs)}
    # spacing after sentence-final period followed by capital (same line)
    dbl = len(re.findall(r"[a-z\)][.?!]  +[A-Z]", text))
    sgl = len(re.findall(r"[a-z\)][.?!] [A-Z]", text))
    out["double_space_after_period_prop"] = round(dbl / max(dbl + sgl, 1), 3) if dbl + sgl >= 20 else None
    out["double_space_n"] = dbl + sgl
    # spelling is measured on prose only: drop code-like tokens (CamelCase, underscores, ALLCAPS, '::')
    # and UI labels quoted verbatim from the software
    prose = re.sub(r"\S*(?:[a-z][A-Z]|_|::|\(\))\S*", " ", text)
    prose = re.sub(r"\b[A-Z][A-Za-z]*(?:ize|ise)\w*", " ", prose)   # capitalised function/UI names
    prose = re.sub(r"(?i)minimi[sz]e (?:to (?:the )?(?:system )?tray|on close)", " ", prose)
    low = prose.lower()
    br = am = 0; detail = {}
    for b, a in BR_AM:
        nb = len(re.findall(b, low)); na = len(re.findall(a, low))
        if b in (r"\bwhilst\b", r"\bamongst\b", r"\blearnt\b", r"\bspelt\b"):
            detail[b.strip("\\b")] = (nb, na); continue
        br += nb; am += na
        if nb or na:
            detail[b.replace("\\b", "")] = (nb, na)
    out["british_spelling_prop"] = round(br / (br + am), 3) if br + am >= 5 else None
    out["british_n"], out["american_n"] = br, am
    out["spelling_detail"] = detail
    for k in WORDS:
        pat = r"(?<![a-z])" + re.escape(k.lower()) + r"(?![a-z])"
        src = text if k == "I" else low
        if k == "I":
            pat = r"\bI\b"
        out["w:" + k] = rate(len(re.findall(pat, src)), w)
    # punctuation habits
    for name, pat in [("smiley", r"[:;]-?[\)\(pD]"), ("exclam", r"!"), ("question", r"\?"), ("semicolon", r";"),
                      ("ellipsis", r"\.\.\."), ("double_hyphen", r" -- |--"), ("parens", r"\("), ("colon", r":"),
                      ("allcaps_word", r"\b[A-Z]{4,}\b"), ("contraction", r"\b\w+'(?:s|t|re|ll|ve|d|m)\b")]:
        out["p:" + name] = rate(len(re.findall(pat, text)), w)
    sents = [s for s in re.split(r"(?<=[.!?])\s+", text) if len(s.split()) > 2]
    out["mean_sentence_len"] = round(sum(len(s.split()) for s in sents) / max(len(sents), 1), 2)
    return out


WS_COLLAPSING = ("lesswrong.com", "web.archive.org", "nakamotoinstitute.org", "szabo.best.vwh.net", "rpow.net",
                 "weidai.com", "github.com", "giac.org", "esat.kuleuven.be")


def era_double_space(slug, lo="2006", hi="2012"):
    """Double-space rate restricted to the Satoshi era and to venues that preserve whitespace."""
    import json as _j
    from urllib.parse import urlparse
    a = b = 0
    for l in open(ROOT / "corpus/candidates" / slug / "docs.jsonl"):
        r = _j.loads(l)
        d = (r.get("date") or "")[:4]
        if not (lo <= d <= hi):
            continue
        if any(x in (urlparse(r.get("source_url") or "").netloc) for x in WS_COLLAPSING):
            continue
        t = (r.get("text_raw_ws") or r.get("text") or "").replace("\xa0", " ")
        a += len(re.findall(r"[a-z\)][.?!]  +[A-Z]", t)); b += len(re.findall(r"[a-z\)][.?!] [A-Z]", t))
    return (round(a / (a + b), 3) if a + b else None), a + b


def main():
    res = {}
    sat = load_satoshi()
    res["satoshi_all"] = profile(sat)
    res["satoshi_forum"] = profile([d for d in sat if d["genre"] == "forum"])
    res["satoshi_email"] = profile([d for d in sat if d["genre"] == "email"])
    for s in candidate_slugs():
        docs = load_candidate(s)
        if words(docs) < 2000:
            continue
        res[s] = profile(docs)
        pr, n = era_double_space(s, "2008", "2011")
        if n < 50:
            pr, n = era_double_space(s, "2006", "2012")
        res[s]["era_double_space_prop"], res[s]["era_double_space_n"] = pr, n
        inf = [d for d in docs if d["genre"] in INFORMAL]
        if words(inf) >= 2000 and len(inf) < len(docs):
            res[s + "__informal"] = profile(inf)
    dis = load_distractors(2000)
    for a, d in dis.items():
        res["bt:" + a] = profile(d)
    out = ROOT / "analysis/results/markers"; out.mkdir(parents=True, exist_ok=True)
    json.dump(res, open(out / "markers.json", "w"), indent=1)
    keys = ["words", "double_space_after_period_prop", "british_spelling_prop", "british_n", "american_n",
            "w:bloody", "w:gotten", "p:smiley", "p:exclam", "w:actually", "mean_sentence_len"]
    print("author".ljust(34) + " ".join(k[:10].rjust(10) for k in keys))
    for a, p in res.items():
        print(a[:33].ljust(34) + " ".join(str(p.get(k))[:10].rjust(10) for k in keys))
    # population base rates among distractors
    bt = [p for a, p in res.items() if a.startswith("bt:")]
    ds = [p["double_space_after_period_prop"] for p in bt if p["double_space_after_period_prop"] is not None]
    bs = [p["british_spelling_prop"] for p in bt if p["british_spelling_prop"] is not None]
    print(f"\nDistractors: n={len(bt)}; double-space>0.5: {sum(x > .5 for x in ds)}/{len(ds)}; british>0.3: {sum(x > .3 for x in bs)}/{len(bs)}")
    print("Satoshi spelling detail:", res["satoshi_all"]["spelling_detail"])


if __name__ == "__main__":
    main()
