"""Unconscious-usage dialect tests (calibrated on authors of known variety).
 Q1 punctuation inside closing quote ("word.") vs outside ("word".)  -> US/CA inside, UK outside
 Q2 double vs single quotation marks for scare quotes/quoted words      -> UK prefers single
 D  toward/towards, afterward/afterwards, backward(s), forward(s) as adverbs, upward(s)
 F  different from / than / to
 T  date order: 'January 9' vs '9 January' (month names in prose)
 G  geographic / institutional mentions (US, UK, Canada, Europe, Japan, Fed, IRS, Bank of England, ...)
 C  Canadianisms
Code-like lines, URLs and quoted text are excluded (common.load_* already strips quotes)."""
import re, sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import *

MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec"


def prose(t):
    t = re.sub(r"https?://\S+|\S+@\S+", " ", t)
    lines = [l for l in t.splitlines() if not re.search(r"[{};]\s*$|^\s*(#|//)|\w+\(.*\)", l)]
    return "\n".join(lines)


def feats(text):
    p = prose(text)
    f = {}
    f["q_inside"] = len(re.findall(r'[A-Za-z]{2}[.,]"(?=\s|$)', p))
    f["q_outside"] = len(re.findall(r'[A-Za-z]{2}"[.,](?=\s|$)', p))
    f["dq_words"] = len(re.findall(r'(?<![\w"])"[A-Za-z][^"\n]{1,30}[A-Za-z]"(?![\w"])', p))
    f["sq_words"] = len(re.findall(r"(?<![\w'])'[A-Za-z][^'\n]{1,30}[A-Za-z]'(?![\w'])", p))
    for w in ["toward", "afterward", "backward", "upward", "downward"]:
        f[w] = len(re.findall(rf"\b{w}\b", p, re.I)); f[w + "s"] = len(re.findall(rf"\b{w}s\b", p, re.I))
    for k in ["from", "than", "to"]:
        f["different_" + k] = len(re.findall(rf"\bdifferent {k}\b", p, re.I))
    f["date_md"] = len(re.findall(rf"\b(?:{MONTHS})\.? \d{{1,2}}(?:st|nd|rd|th)?\b(?!:)", p))
    f["date_dm"] = len(re.findall(rf"\b\d{{1,2}}(?:st|nd|rd|th)? (?:of )?(?:{MONTHS})\b", p))
    geo = {}
    for g, pat in {"US": r"\b(?:U\.?S\.?A?\.?|United States|America(?:n|ns)?)\b", "UK": r"\b(?:U\.?K\.?|Britain|British|England|English law|London)\b",
                   "Canada": r"\bCanad(?:a|ian|ians)\b", "Europe": r"\bEurop(?:e|ean|eans|EU)\b", "Japan": r"\bJapan(?:ese)?\b",
                   "China": r"\bChin(?:a|ese)\b", "California": r"\bCaliforni(?:a|an)\b", "LA": r"\bLos Angeles\b|\bL\.A\.\b",
                   "Fed": r"\bFederal Reserve|\bthe Fed\b", "IRS": r"\bIRS\b", "BoE": r"\bBank of England\b", "dollar": r"\bdollars?\b|\$\d",
                   "pound": r"\bpounds? sterling\b|£\d", "euro": r"\beuros?\b|€\d", "cent": r"\bcents?\b", "penny": r"\bpenn(?:y|ies)\b|\bpence\b"}.items():
        geo[g] = len(re.findall(pat, p))
    f["geo"] = geo
    f["canadianisms"] = {w: len(re.findall(rf"\b{w}\b", p, re.I)) for w in ["eh", "toque", "washroom", "hydro", "loonie", "toonie", "keener", "parkade", "chesterfield", "zed", "serviette", "bank machine", "pogey", "deke"] if re.search(rf"\b{w}\b", p, re.I)}
    f["words"] = len(p.split())
    return f


def show(name, f):
    qi, qo = f["q_inside"], f["q_outside"]
    dirs = " ".join(f"{w}:{f[w]}/{f[w+'s']}" for w in ["toward", "afterward", "backward", "upward"] if f[w] + f[w + "s"])
    print(f"{name:22s} w={f['words']:7d} | quote-punct in/out={qi}/{qo} | dq/sq words={f['dq_words']}/{f['sq_words']} | {dirs} | "
          f"diff from/than/to={f['different_from']}/{f['different_than']}/{f['different_to']} | date MD/DM={f['date_md']}/{f['date_dm']}")


if __name__ == "__main__":
    out = {}
    sat = load_satoshi()
    T = "\n".join(d["text"] for d in sat)
    cc = open(ROOT / "corpus/satoshi/supplementary/code_comments.txt", errors="replace").read()
    out["SATOSHI"] = feats(T); show("SATOSHI", out["SATOSHI"])
    out["SATOSHI_codecomments"] = feats(cc); show("SATOSHI code comments", out["SATOSHI_codecomments"])
    print("   Satoshi geo mentions:", {k: v for k, v in out["SATOSHI"]["geo"].items() if v}, " canadianisms:", out["SATOSHI"]["canadianisms"])
    for s, var in [("hal_finney", "US"), ("nick_szabo", "US"), ("gavin_andresen", "US"), ("wei_dai", "US"), ("tim_may", "US"),
                   ("peter_todd", "CANADA"), ("adam_back", "UK"), ("mike_hearn", "UK"), ("ian_grigg", "AU/UK"), ("craig_wright", "AU")]:
        d = load_candidate(s)
        if d:
            out[s] = feats("\n".join(x["text"] for x in d)); show(f"{s} ({var})", out[s])
    json.dump(out, open(ROOT / "analysis/results/markers/unconscious_usage.json", "w"), indent=1)
