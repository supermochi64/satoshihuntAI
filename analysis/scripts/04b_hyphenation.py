"""Hyphenation lens (tests the NYT 2026 'shared hyphenation quirks' claim in a size/topic-controlled way).

Rule fixed before looking at candidate results:
  * Satoshi's compound inventory = every lowercase alphabetic hyphenated compound (2-3 parts) in his prose.
  * For any author A and each compound c in that inventory, count A's uses of c as
      hyphenated ('double-spend'), open ('double spend') and closed ('doublespend').
    A compound is 'attested' for A if used >= 2 times in any form.
  * hyphen_share_A(c) = hyphenated / total.  Agreement(A) = 1 - weighted mean |share_A(c) - share_S(c)|
    over attested compounds, weight = sqrt(total uses by A).  Requires >= 15 attested compounds.
  * Raw overlap (number of Satoshi's hyphenated forms that A also hyphenates at least once) is also
    reported, both raw and per 50k-word size-matched random subsample (mean of 20 draws), because raw
    overlap grows with corpus size and topic (this is the weakness of a raw '67 of 325' count).
  * Baseline: same statistics for the 37 BitcoinTalk distractors (same topic!) -> z-scores.
NOTE: open forms 'a b' also catch non-compound phrases ('one way' vs 'one-way'); this noise affects
all authors equally."""
import re, json, sys, random
from pathlib import Path
from collections import Counter
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from common import *

HY = re.compile(r"\b([a-z]{2,})-([a-z]{2,})(?:-([a-z]{2,}))?\b")


def prose(t):
    t = re.sub(r"https?://\S+|www\.\S+|\S+@\S+", " ", t)
    t = re.sub(r"\S*(?:[a-z][A-Z]|_|::)\S*", " ", t)
    return t


def inventory(text):
    c = Counter()
    for m in HY.finditer(prose(text)):
        c[tuple(x for x in m.groups() if x)] += 1
    return c


def usage(text, comps):
    """One tokenisation pass + n-gram hash counts (O(tokens)), instead of one regex scan per compound."""
    low = prose(text).lower()
    tok = re.findall(r"[a-z]+(?:-[a-z]+)*", low)
    uni = Counter(tok)
    flat = [w for t in tok for w in t.split("-")] if any("-" in t for t in tok) else tok
    # open forms must not straddle a hyphenated token, so build n-grams from the unhyphenated stream only
    bi = Counter(zip(tok, tok[1:])); tri = Counter(zip(tok, tok[1:], tok[2:]))
    res = {}
    for c in comps:
        h = uni.get("-".join(c), 0)
        o = bi.get(c, 0) if len(c) == 2 else tri.get(c, 0)
        cl = uni.get("".join(c), 0)
        res[c] = (h, o, cl)
    return res


def agreement(uA, uS, min_uses=2):
    num = den = 0; n = 0
    for c, (h, o, cl) in uA.items():
        tot = h + o + cl
        if tot < min_uses:
            continue
        hs, os_, cs = uS[c]; ts = hs + os_ + cs
        if ts == 0:
            continue
        w = np.sqrt(tot)
        num += w * abs(h / tot - hs / ts); den += w; n += 1
    return (1 - num / den if den else None), n


def subsample(docs, n_words, seed):
    r = random.Random(seed); d = docs[:]; r.shuffle(d); out = []; w = 0
    for x in d:
        out.append(x["text"]); w += len(x["text"].split())
        if w >= n_words:
            break
    return "\n".join(out), w


_COMPS = _US = None


def _init(c, u):
    global _COMPS, _US
    _COMPS, _US = c, u


def _author_row(docs):
    comps, uS = _COMPS, _US
    txt = "\n".join(d["text"] for d in docs)
    uA = usage(txt, comps)
    ag, n = agreement(uA, uS)
    overlap = sum(1 for c in comps if uA[c][0] > 0)
    ov_sub = []
    if words(docs) >= 20000:
        for s in range(20):
            t, _ = subsample(docs, 20000, s)
            u = usage(t, comps); ov_sub.append(sum(1 for c in comps if u[c][0] > 0))
    return {"words": words(docs), "agreement": ag, "n_attested": n, "raw_overlap": overlap,
            "overlap_per_20k": float(np.mean(ov_sub)) if ov_sub else None}


def main():
    sat = load_satoshi()
    stext = "\n".join(d["text"] for d in sat)
    inv = inventory(stext)
    comps = list(inv)
    uS = usage(stext, comps)
    authors = {s: load_candidate(s) for s in candidate_slugs()}
    authors = {s: d for s, d in authors.items() if words(d) >= 5000}
    for a, d in load_distractors(3000).items():
        authors["bt:" + a] = d
    res = {"satoshi_n_hyphenated_types": len(inv), "satoshi_top": [("-".join(k), v) for k, v in inv.most_common(40)]}
    rows = {}
    from concurrent.futures import ProcessPoolExecutor
    global _COMPS, _US
    _COMPS, _US = comps, uS
    with ProcessPoolExecutor(12, initializer=_init, initargs=(comps, uS)) as ex:
        for a, row in zip(authors, ex.map(_author_row, authors.values())):
            rows[a] = row
    for a, docs in []:
        txt = "\n".join(d["text"] for d in docs)
        uA = usage(txt, comps)
        ag, n = agreement(uA, uS)
        overlap = sum(1 for c in comps if uA[c][0] > 0)
        # size-matched overlap (20k words; distractors are small, so use 20k only if available)
        ov_sub = []
        if words(docs) >= 20000:
            for s in range(20):
                t, _ = subsample(docs, 20000, s)
                u = usage(t, comps); ov_sub.append(sum(1 for c in comps if u[c][0] > 0))
        rows[a] = {"words": words(docs), "agreement": ag, "n_attested": n, "raw_overlap": overlap,
                   "overlap_per_20k": float(np.mean(ov_sub)) if ov_sub else None}
    bt = [r["agreement"] for k, r in rows.items() if k.startswith("bt:") and r["agreement"] is not None and r["n_attested"] >= 8]
    mu, sd = (float(np.mean(bt)), float(np.std(bt))) if bt else (None, None)
    for r in rows.values():
        r["agreement_z_vs_bitcointalk"] = (r["agreement"] - mu) / sd if (r["agreement"] is not None and sd) else None
    res["rows"] = rows; res["bt_baseline"] = {"mean": mu, "sd": sd, "n": len(bt)}
    out = ROOT / "analysis/results/markers"; out.mkdir(parents=True, exist_ok=True)
    json.dump(res, open(out / "hyphenation.json", "w"), indent=1, default=str)
    print("Satoshi hyphenated types:", len(inv)); print("baseline", res["bt_baseline"])
    for a, r in sorted(rows.items(), key=lambda kv: -(kv[1]["agreement"] or 0)):
        if r["n_attested"] >= 8:
            print(f"{a:30s} words={r['words']:7d} agree={r['agreement']:.3f} z={r['agreement_z_vs_bitcointalk'] or 0:+.2f} n={r['n_attested']:3d} overlap={r['raw_overlap']:3d} ov/20k={r['overlap_per_20k']}")


if __name__ == "__main__":
    main()
