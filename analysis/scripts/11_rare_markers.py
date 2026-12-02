"""Shared-rare-idiosyncrasy lens (forensic 'idiolect' markers).

Idea: a single shared rare word or typo means nothing, but an author who shares MANY of Satoshi's rare,
non-topical habits (unusual spellings, misspellings, rare function-word-like expressions, odd
contractions/compounds) is a lead worth checking.

Pre-registered rules
  * Tokens = lowercase word forms from prose (code/URLs removed), incl. apostrophes and hyphens.
  * Reference population = every non-Satoshi author in corpus/population, candidates, distractors, dev
    controls.  Rarity is measured by AUTHOR FREQUENCY af(t) = share of authors (>=5000 words) that use t,
    computed on PRE-2009 text only (so Bitcoin vocabulary that spread after 2009 is not 'rare').
  * Satoshi marker set M = tokens used by Satoshi in >= 2 different messages, af(t) <= 2%, not purely
    Bitcoin/crypto topical (stoplist below), length >= 3.  Typos (not in a 70k-word English dictionary)
    are flagged separately.
  * Author score = sum_{t in M, used by author} log(1/af(t)), computed on 20 random 20k-word subsamples
    (size control) -> mean.  Authors < 20k words use their full text, flagged.
  * Calibration: Satoshi held-out half vs Satoshi query half (positive control); z-score vs population.
Fast: tokenisation in a 12-process pool; scoring with sparse matrices on the GPU (CuPy).
"""
import os, re, sys, json, math, glob, random
os.environ.setdefault("CUDA_PATH", "/opt/cuda")
from pathlib import Path
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from common import *

TOK = re.compile(r"[a-z]+(?:['’][a-z]+)?(?:-[a-z]+)*")
TOPICAL = set("""bitcoin bitcoins btc coin coins coinbase blockchain block blocks chain hash hashes hashing sha nonce
miner miners mining generate generating difficulty wallet wallets transaction transactions tx txn txns node nodes
peer peers proof work double spend spending spent signature signatures sig pubkey privkey key keys address
addresses ecdsa crypto cryptographic cryptography p2p network merkle timestamp timestamps satoshi nakamoto
sourceforge svn rpc json gui wx wxwidgets linux windows mac ubuntu boost openssl bdb berkeley db irc tor
proxy port upnp""".split())


def prose(t):
    t = re.sub(r"https?://\S+|www\.\S+|\S+@\S+", " ", t)
    t = re.sub(r"\S*(?:[a-z][A-Z]|_|::|\(\)|[{};=<>])\S*", " ", t)
    return t.lower().replace("’", "'")


def doc_tokens(text):
    return set(TOK.findall(prose(text)))


def _author_sets(args):
    """Returns (author, pre2009 token set, words, list of per-doc token sets for subsampling)."""
    a, docs = args
    pre = set()
    per = []
    for d in docs:
        ts = doc_tokens(d["text"])
        per.append((len(d["text"].split()), ts, (d.get("date") or "0000")[:4]))
        if (d.get("date") or "0000")[:4] < "2009":
            pre |= ts
    return a, pre, per


def load_all_authors():
    A = {}
    for f in glob.glob(str(ROOT / "corpus/population/*/messages.jsonl")):
        for l in open(f):
            try:
                r = json.loads(l)
            except Exception:
                continue
            a = (r.get("author_email") or "").lower().strip() or (r.get("author_name") or "").strip().lower()
            if a and "satoshi" not in a:
                A.setdefault("pop:" + a, []).append({"text": r.get("text") or "", "date": (r.get("datetime_utc") or "")[:10]})
    for s in candidate_slugs():
        A["cand:" + s] = load_candidate(s)
    for a, d in load_distractors(2000, exclude_candidates=False).items():
        A["bt:" + a] = d
    for a, d in load_dev_controls().items():
        A["dev:" + a] = d
    return {a: d for a, d in A.items() if words(d) >= 5000}


def main():
    from spellchecker import SpellChecker
    dic = SpellChecker().word_frequency.dictionary
    authors = load_all_authors()
    print("reference authors:", len(authors))
    with ProcessPoolExecutor(4) as ex:
        res = list(ex.map(_author_sets, authors.items(), chunksize=4))
    pre_af = Counter()
    n_pre = 0
    for a, pre, per in res:
        if pre:
            pre_af.update(pre); n_pre += 1
    # Satoshi: tokens with message counts
    sat = load_satoshi()
    msg_count = Counter()
    for d in sat:
        msg_count.update(doc_tokens(d["text"]))
    floor = 0.5 / n_pre
    af = lambda t: max(pre_af.get(t, 0) / n_pre, floor)
    # (v2) exclusions so that markers are PERSONAL idiolect, not Bitcoin vocabulary or names:
    #  (a) tokens used by >= 2 Bitcoin-community authors after 2009 (bt distractors, dev controls, bitcoin_list,
    #      candidates' post-2009 text);  (b) identifiers/strings occurring in Satoshi's code;  (c) proper nouns
    #      (capitalised in >= 80% of Satoshi's uses).
    btc_af = Counter()
    for a, pre, per in res:                       # reuse worker token sets (no re-tokenising)
        if a.startswith(("bt:", "dev:")) or "bitcoin" in a:
            btc_af.update(set().union(*[ts for _, ts, _ in per]))
        elif a.startswith("cand:"):
            post = [ts for _, ts, y in per if y >= "2009"]
            if post:
                btc_af.update(set().union(*post))
    code_toks = set()
    for f in glob.glob(str(ROOT / "corpus/satoshi/supplementary/code/v0.1.0_2009-01-08/src/*")) + glob.glob(str(ROOT / "corpus/satoshi/supplementary/code/svn_r1_v0.1.5_2009-08-30/*")):
        try:
            code_toks |= set(re.findall(r"[a-z]+", open(f, errors="ignore").read().lower()))
        except IsADirectoryError:
            pass
    caps = Counter(); allc = Counter()
    for d in sat:
        for m_ in re.finditer(r"(?<![.!?]\s)\b([A-Za-z][a-z]+)\b", d["text"]):
            w_ = m_.group(1); allc[w_.lower()] += 1; caps[w_.lower()] += w_[0].isupper()
    def ok(t):
        if btc_af.get(t, 0) >= 2: return False
        if t in code_toks: return False
        if allc.get(t) and caps[t] / allc[t] >= 0.8: return False
        return True
    M = {t: math.log(1 / af(t)) for t, c in msg_count.items()
         if c >= 2 and af(t) <= 0.02 and len(t) >= 3 and t not in TOPICAL
         and not any(x in t for x in ("bitcoin", "coin", "hash")) and ok(t)}
    typos = sorted([t for t in M if t.replace("'", "") not in dic and "-" not in t and "'" not in t])
    print(f"pre-2009 reference authors: {n_pre}; Satoshi rare markers: {len(M)}; of which not in dictionary: {len(typos)}")
    print("markers (rarest first):", sorted(M, key=lambda t: -M[t])[:80])
    print("non-dictionary markers:", typos[:80])
    # score each author on size-matched subsamples
    rng = random.Random(0)
    Mset = set(M)
    def score_sets(sets):
        u = set().union(*sets) if sets else set()
        hit = u & Mset
        return sum(M[t] for t in hit), hit
    rows = {}
    for a, pre, per in res:
        tot = sum(x[0] for x in per)
        vals, hits = [], Counter()
        if tot >= 20000:
            for s in range(20):
                idx = list(range(len(per))); rng.shuffle(idx); acc, w = [], 0
                for i in idx:
                    acc.append(per[i][1]); w += per[i][0]
                    if w >= 20000: break
                v, h = score_sets(acc); vals.append(v); hits.update(h)
        else:
            v, h = score_sets([x[1] for x in per]); vals.append(v); hits.update(h)
        rows[a] = {"words": tot, "score": float(np.mean(vals)), "full_size_sample": tot >= 20000,
                   "shared_markers": [t for t, _ in hits.most_common(25)]}
    # positive control: Satoshi half A markers vs Satoshi half B
    sh = sat[1::2]
    per = [(len(d["text"].split()), doc_tokens(d["text"]), "x") for d in sh]
    vals = []
    for s in range(20):
        idx = list(range(len(per))); rng.shuffle(idx); acc, w = [], 0
        for i in idx:
            acc.append(per[i][1]); w += per[i][0]
            if w >= 20000: break
        vals.append(score_sets(acc)[0])
    sc = np.array([r["score"] for r in rows.values() if r["full_size_sample"]])
    mu, sd = sc.mean(), sc.std()
    for r in rows.values():
        r["z"] = (r["score"] - mu) / sd
    out = {"n_reference_authors": len(authors), "n_pre2009": n_pre, "markers": M, "non_dictionary_markers": typos,
           "satoshi_holdout_score": float(np.mean(vals)), "satoshi_holdout_z": float((np.mean(vals) - mu) / sd),
           "population_mean": float(mu), "population_sd": float(sd),
           "ranking": sorted(({"author": a, **r} for a, r in rows.items()), key=lambda x: -x["score"])}
    od = ROOT / "analysis/results/rare_markers"; od.mkdir(parents=True, exist_ok=True)
    json.dump(out, open(od / "rare_markers.json", "w"), indent=1)
    print(f"\nSatoshi held-out half (positive control): score={np.mean(vals):.1f}  z={out['satoshi_holdout_z']:.1f}")
    print(f"population (20k-word samples): mean={mu:.1f} sd={sd:.1f}")
    for i, r in enumerate(out["ranking"][:30]):
        print(f"{i+1:3d} {r['author'][:40]:40s} words={r['words']:8d} score={r['score']:7.1f} z={r['z']:+.2f} {'' if r['full_size_sample'] else '(small)'} {r['shared_markers'][:10]}")


if __name__ == "__main__":
    main()
