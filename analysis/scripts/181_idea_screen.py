"""Idea screen: who said the same THINGS as Satoshi before Bitcoin, in whatever words?   (meaning, not style)
Every other text screen compares form (habits, spelling, n-grams, layout).  If the Satoshi persona was written in a disguised or simply different register, form
fails, but a person's arguments, explanations and pet comparisons come back for years.  Here each sentence of Satoshi's e-mails and forum posts is an "idea unit".
Population: sentences from posts written before Oct 2008 that touch his subject area (>= 3 hits of a broad money / crypto / p2p / spam keyword list), quoted lines
removed.  All sentences are embedded with a general sentence-meaning model (all-mpnet-base-v2) on the GPU and compared with all Satoshi sentences.
A population sentence "matches" Satoshi sentence j if cosine >= TAU (default 0.66).  Per author:
   score = sum over DISTINCT matched Satoshi sentences of log(N_authors / authors matching that sentence)      (ideas everybody voices weigh little)
and the tail share of that score among authors with a similar number of screened sentences.  Known cypherpunks in the data are the sanity check: they should rank high.
usage: PYTHONPATH=<libs> python 181_idea_screen.py VENUE [...]   -> analysis/results/ideas/idea_screen_<tag>.json, pairs for reading   (CPU pool reads, GPU embeds)
env: LIM (default 200809), TAU, MAXS (max sentences per venue, default 8e6), NPROC, TAG, SATKEY=1 (use only his sentences that contain a subject keyword)
First run (20 Nov 2026, TAU 0.66, all his sentences): matches were shallow (release talk, IRC, nodes) and the score followed volume; known cypherpunks did not stand out."""
import glob, gzip, importlib.util, json, math, multiprocessing as mp, os, re, sys
from pathlib import Path
import numpy as np, torch
sp = importlib.util.spec_from_file_location("s163", Path(__file__).parent / "163_small_screen.py"); S = importlib.util.module_from_spec(sp); sp.loader.exec_module(S)
ROOT = S.ROOT; OUT = ROOT / "analysis/results/ideas"; OUT.mkdir(parents=True, exist_ok=True); LIM = int(os.environ.get("LIM", "200809")); TAU = float(os.environ.get("TAU", "0.66")); MAXS = int(float(os.environ.get("MAXS", "8e6")))
KEY = re.compile(r"e-?cash|digital (?:cash|currency|money)|electronic (?:cash|money|currency)|micropayment|double.spen|proof.of.work|hashcash|time-?stamp|digital signature|public key|private key|trusted third|central bank|\bfiat\b|inflation|gold standard|money supply|monetary|\bmint|currenc|e-gold|paypal|peer.to.peer|\bp2p\b|byzantine|sybil|cryptograph|hash function|sha-?1\b|sha-?256|merkle|anonym|pseudonym|decentrali[sz]|distributed (?:network|system|hash)|\bspam|botnet|moore's law|bandwidth|napster|gnutella|bittorrent|freenet|libertarian|escrow|chargeback|credit card|\bbanks?\b", re.I)
SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'(])"); QUOTE = re.compile(r"(?m)^\s*(?:>|\|).*$|^.*\bwrote:\s*$|^On .{5,80}:$")


def sents(t, cap=60):
    t = QUOTE.sub(" ", t); out = []
    for p in re.split(r"\n\s*\n", t):
        for s in SPLIT.split(" ".join(p.split())):
            n = s.count(" ") + 1
            if 8 <= n <= 60 and "http" not in s: out.append(s)
            if len(out) >= cap: return out
    return out


def shard(args):
    v, f = args; A, T = [], []
    try:
        with gzip.open(f, "rt", encoding="utf-8", errors="replace") as fh:
            for l in fh:
                try: a, ym, t = json.loads(l)[:3]
                except Exception: continue
                if ym > LIM or len(t) < 300 or len(KEY.findall(t[:40000])) < 3: continue
                for s in sents(t[:40000]): A.append(a); T.append(s)
    except EOFError: pass
    return v, A, T


if __name__ == "__main__":
    from sentence_transformers import SentenceTransformer
    M = SentenceTransformer("sentence-transformers/all-mpnet-base-v2", device="cuda").half(); enc = lambda x: M.encode(x, batch_size=256, convert_to_tensor=True, normalize_embeddings=True, show_progress_bar=False)
    sat = list(dict.fromkeys(s for d in S.satoshi_text() for s in sents(d, cap=10 ** 6)))
    if os.environ.get("SATKEY"): sat = [x for x in sat if KEY.search(x) and x.count(" ") >= 11]                # v2: only his statements about money / crypto / networks, not support chatter
    E = enc(sat); print(f"Satoshi idea units {len(sat)}", flush=True)
    # his own redundancy: units that paraphrase each other should not count twice -> greedy groups at 0.8
    grp = np.arange(len(sat)); G = (E @ E.T).float().cpu().numpy()
    for i in range(len(sat)):
        if grp[i] == i: grp[(G[i] >= 0.8) & (grp == np.arange(len(sat))) & (np.arange(len(sat)) > i)] = i
    ids = {}; nsent = []; best = {}; ven = {}; tag = os.environ.get("TAG", "_".join(sys.argv[1:]))
    with mp.Pool(int(os.environ.get("NPROC", "3"))) as pool:
        for v in sys.argv[1:]:
            fs = sorted(glob.glob(f"{S.SH[v]}/{v}/shard-*.jsonl.gz")); tot = 0
            for _, A, T in pool.imap_unordered(shard, [(v, f) for f in fs]):
                if tot >= MAXS: continue
                tot += len(T)
                for s in range(0, len(T), 20000):
                    X = enc(T[s:s + 20000]); sim, j = (X @ E.T).max(1); sim = sim.float().cpu().numpy(); j = j.cpu().numpy(); hit = np.flatnonzero(sim >= TAU)
                    for a in A[s:s + 20000]:
                        k = (v, a); i = ids.get(k)
                        if i is None: i = ids[k] = len(nsent); nsent.append(0)
                        nsent[i] += 1
                    for h in hit:
                        i = ids[(v, A[s + h])]; g = int(grp[j[h]]); d = best.setdefault(i, {})
                        if g not in d or sim[h] > d[g][0]: d[g] = (float(sim[h]), int(j[h]), T[s + h][:300])
            print(f"{v}: shards {len(fs)} | screened sentences {tot} | authors so far {len(nsent)} | authors with a match {len(best)}", flush=True)
    N = len(nsent); nsent = np.array(nsent); df = {}
    for d in best.values():
        for g in d: df[g] = df.get(g, 0) + 1
    score = np.zeros(N); nm = np.zeros(N, int)
    for i, d in best.items(): score[i] = sum(math.log(N / df[g]) for g in d); nm[i] = len(d)
    keys = list(ids); p = np.ones(N)
    for lo, hi in ((5, 30), (30, 100), (100, 300), (300, 1000), (1000, 10 ** 9)):
        m = np.flatnonzero((nsent >= lo) & (nsent < hi))
        if len(m): o = np.sort(score[m]); p[m] = (len(m) - np.searchsorted(o, score[m], "left")) / len(m)
    print(f"\nauthors {N} | Satoshi ideas matched by anyone {len(df)} of {len(set(grp))} | most common: " + "; ".join(f"[{df[g]}] {sat[g][:70]}" for g in sorted(df, key=df.get, reverse=True)[:6]), flush=True)
    rows = []
    for title, order in (("by score", np.argsort(-score)[:int(os.environ.get("TOP", "40"))]), ("by rarity within size band (>= 30 sentences)", [i for i in np.lexsort((-score, p)) if nsent[i] >= 30][:int(os.environ.get("TOP", "40"))])):
        print(f"\n{title}:", flush=True)
        for i in order:
            d = best.get(int(i), {}); ex = sorted(d.items(), key=lambda kv: -math.log(N / df[kv[0]]) * kv[1][0])[:3]
            print(f"   score {score[i]:7.1f} ideas {nm[i]:3d} sentences {nsent[i]:6d} p {p[i]:.1e} | {keys[i][0]:8s} {str(keys[i][1])[:44]}", flush=True)
            for g, (sm, j, txt) in ex: print(f"        {sm:.2f} [{df[g]}]  S: {sat[j][:110]}\n                    A: {txt[:150]}", flush=True)
            rows.append({"list": title, "venue": keys[i][0], "author": str(keys[i][1]), "score": round(float(score[i]), 2), "ideas": int(nm[i]), "sentences": int(nsent[i]), "p_band": float(p[i]), "pairs": [{"sim": round(sm, 3), "authors_with_idea": df[g], "satoshi": sat[j], "author_sentence": txt} for g, (sm, j, txt) in sorted(d.items(), key=lambda kv: -kv[1][0])[:25]]})
    json.dump(rows, open(OUT / f"idea_screen_{tag}.json", "w"), indent=1)
