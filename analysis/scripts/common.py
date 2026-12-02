"""Shared loaders for all corpora.  Every document becomes a dict:
   {author, genre, date, datetime_utc, text}
Text keeps original whitespace (non-breaking spaces converted to plain spaces) so that
spacing habits survive; tokenisation for stylometry normalises separately."""
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INFORMAL = {"email", "forum", "comment", "blog"}


def _norm_ws(t):
    return (t or "").replace("\xa0", " ").replace("\r", "")


def load_satoshi(include_private=True, include_paper=False):
    docs = []
    for f, g in [("emails.jsonl", "email"), ("forum_posts.jsonl", "forum")]:
        for l in open(ROOT / "corpus/satoshi" / f):
            r = json.loads(l)
            if r["date"] > "2011-06":
                continue
            docs.append({"author": "satoshi", "genre": g, "date": r["date"][:10], "datetime_utc": r["date"],
                         "text": _norm_ws(r["clean"]), "src": f})
    p = ROOT / "corpus/satoshi/supplementary/private_emails.jsonl"
    if include_private and p.exists():
        seen = {d["text"][:200] for d in docs}
        for l in open(p):
            r = json.loads(l)
            if not str(r.get("to_or_from", "")).lower().startswith("from"):
                continue
            t = _norm_ws(r.get("clean") or "")
            if len(t.split()) < 5 or t[:200] in seen:
                continue
            seen.add(t[:200])
            docs.append({"author": "satoshi", "genre": "email", "date": (r.get("date_utc") or "")[:10],
                         "datetime_utc": r.get("date_utc"), "text": t, "src": "private"})
    return docs


def load_candidate(slug, genres=None):
    p = ROOT / "corpus/candidates" / slug / "docs.jsonl"
    docs = []
    if not p.exists():
        return docs
    for l in open(p):
        try:
            r = json.loads(l)
        except Exception:
            continue
        t = r.get("text_raw_ws") or r.get("text") or ""
        if genres and r.get("genre") not in genres:
            continue
        docs.append({"author": slug, "genre": r.get("genre"), "date": r.get("date"),
                     "datetime_utc": r.get("datetime_utc"), "text": _norm_ws(t)})
    return docs


def candidate_slugs():
    return sorted(p.parent.name for p in (ROOT / "corpus/candidates").glob("*/docs.jsonl"))


BT_TO_CANDIDATE = {"Gavin Andresen": "gavin_andresen", "Hal": "hal_finney", "mike": "mike_hearn", "jed": "jed_mccaleb",
                   "retep": "peter_todd", "adam3us": "adam_back", "Mike Hearn": "mike_hearn"}


def load_distractors(min_words=2500, exclude_candidates=True):
    p = ROOT / "corpus/distractors/bitcointalk_2009_2011/docs.jsonl"
    by = {}
    for l in open(p):
        r = json.loads(l)
        by.setdefault(r["author"], []).append({"author": "bt:" + r["author"], "genre": "forum", "date": r["date"],
                                               "datetime_utc": r["datetime_utc"], "text": _norm_ws(r["text"])})
    out = {a: d for a, d in by.items() if sum(len(x["text"].split()) for x in d) >= min_words}
    if exclude_candidates:
        have = set(candidate_slugs())
        out = {a: d for a, d in out.items() if BT_TO_CANDIDATE.get(a) not in have}
    return out


def words(docs):
    return sum(len(d["text"].split()) for d in docs)


def load_dev_controls(min_words=20000):
    """Bitcoin developers 2011-16 (bitcoin-dev list) who are not Satoshi: genre-matched negative controls."""
    out = {}
    for f in sorted((ROOT / "corpus/controls").glob("*/docs.jsonl")):
        d = []
        for l in open(f):
            r = json.loads(l)
            d.append({"author": "dev:" + f.parent.name, "genre": "email", "date": r.get("date"),
                      "datetime_utc": r.get("datetime_utc"), "text": _norm_ws(r.get("text"))})
        if words(d) >= min_words:
            out["DEV_" + f.parent.name] = d
    return out


def lead_slugs():
    return sorted(p.parent.name for p in (ROOT / "corpus/leads").glob("*/docs.jsonl"))


def load_lead(slug):
    docs = []
    for l in open(ROOT / "corpus/leads" / slug / "docs.jsonl"):
        r = json.loads(l)
        docs.append({"author": slug, "genre": "email", "date": r.get("date"), "datetime_utc": r.get("datetime_utc"),
                     "text": _norm_ws(r.get("text"))})
    return docs
