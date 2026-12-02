"""Neural style-embedding screen (AnnaWegmann/Style-Embedding, content-controlled authorship representation) on per-author samples from 95.
Author vector = mean of L2-normalised embeddings of up to 12 comments (first 128 tokens).  Score = cosine to the Satoshi centroid.
Calibration inside the same run:
  SAT_HOLD_i   : disjoint groups of 12 Satoshi forum posts/emails (40-300 words, no code) scored against the centroid of the OTHER groups
  BT_<author>  : BitcoinTalk 2009-11 distractor authors (same topic/genre, different people) -> topic inflation
usage: PYTHONPATH=<libs> HF_HOME=<dir> python 96_style_embed.py SAMPLES_DIR LABEL [LABEL...]  -> analysis/results/style_embed/<LABEL>.json"""
import json, random, re, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
MODEL = "AnnaWegmann/Style-Embedding"
own = lambda t: "\n".join(l for l in t.split("\n") if not l.lstrip().startswith((">", "|")))
codey = lambda t: len(re.findall(r"[;{}]\s*$|^\s{4,}\S", t, re.M)) > 3


def docs_ok(texts):
    out = []
    for t in texts:
        t = own(t).strip()
        if 40 <= len(t.split()) <= 300 and not codey(t): out.append(t[:2000])
    return out


def satoshi_docs():
    T = []
    for l in open(ROOT / "corpus/satoshi/forum_posts.jsonl"):
        d = json.loads(l); T.append(d.get("clean") or d.get("text") or "")
    for l in open(ROOT / "corpus/satoshi/emails.jsonl"):
        d = json.loads(l); T.append(d.get("clean") or d.get("text") or d.get("raw") or "")
    return docs_ok(T)


def bt_docs():
    A = defaultdict(list)
    for l in open(ROOT / "corpus/distractors/bitcointalk_2009_2011/docs.jsonl"):
        d = json.loads(l); A[d["author"]].append(d["text"])
    return {a: docs_ok(t) for a, t in A.items()}


if __name__ == "__main__":
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer(MODEL, device="cuda"); m.max_seq_length = 128; m.half()
    NORM = bool(__import__("os").environ.get("NORM")); SUF = "_norm" if NORM else ""
    ws = (lambda T: [re.sub(r"\s+", " ", t) for t in T]) if NORM else (lambda T: T)      # NORM=1: collapse whitespace so double spacing cannot drive the score
    emb = lambda T: m.encode(ws(T), batch_size=256, normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False)
    rng = random.Random(7); S = satoshi_docs(); rng.shuffle(S); ES = emb(S)
    groups = [list(range(i, i + 12)) for i in range(0, len(S) - 11, 12)]
    cent_all = ES.mean(0); cent_all /= np.linalg.norm(cent_all)
    hold = []
    for g in groups:
        rest = np.delete(ES, g, axis=0).mean(0); rest /= np.linalg.norm(rest); v = ES[g].mean(0); v /= np.linalg.norm(v); hold.append(float(v @ rest))
    bt = {}
    for a, T in bt_docs().items():
        if len(T) >= 8:
            v = emb(rng.sample(T, min(12, len(T)))).mean(0); bt[a] = float(v / np.linalg.norm(v) @ cent_all)
    print(f"NORM={NORM} Satoshi docs={len(S)} holdout groups={len(hold)} median={np.median(hold):.3f} p10={np.percentile(hold, 10):.3f} min={min(hold):.3f}")
    print(f"BitcoinTalk distractors n={len(bt)} median={np.median(list(bt.values())):.3f} p90={np.percentile(list(bt.values()), 90):.3f} max={max(bt.values()):.3f}")
    out = ROOT / "analysis/results/style_embed"; out.mkdir(parents=True, exist_ok=True)
    for label in sys.argv[2:]:
        names, ns, texts, idx = [], [], [], []
        for l in open(Path(sys.argv[1]) / f"{label}.jsonl"):
            d = json.loads(l); names.append(d["a"]); ns.append(d["n"]); idx.append((len(texts), len(texts) + len(d["t"]))); texts += d["t"]
        sc = np.zeros(len(names), np.float32); B = 200_000
        E = np.zeros((len(texts), ES.shape[1]), np.float16)
        for i in range(0, len(texts), B): E[i:i + B] = emb(texts[i:i + B])
        for k, (a, b) in enumerate(idx):
            v = E[a:b].astype(np.float32).mean(0); sc[k] = v @ cent_all / (np.linalg.norm(v) + 1e-9)
        o = np.argsort(-sc); med_h = float(np.median(hold))
        rank_of = lambda x: int((sc > x).sum())
        res = {"label": label, "authors": len(names), "model": MODEL, "satoshi_holdout": {"n": len(hold), "median": med_h, "p10": float(np.percentile(hold, 10)), "values": [round(x, 3) for x in hold]},
               "authors_above_holdout_median": rank_of(med_h), "authors_above_holdout_p10": rank_of(float(np.percentile(hold, 10))),
               "bt_distractors": {a: round(v, 3) for a, v in sorted(bt.items(), key=lambda kv: -kv[1])[:40]},
               "pop_percentiles": {str(q): round(float(np.percentile(sc, q)), 3) for q in (50, 90, 99, 99.9, 99.99)},
               "top": [{"author": names[i], "score": round(float(sc[i]), 3), "n_docs_seen": ns[i], "sample": texts[idx[i][0]][:300]} for i in o[:2000]]}
        json.dump(res, open(out / f"{label}{SUF}.json", "w"), indent=1)
        print(f"{label}: authors={len(names)} pop p50/p99/p99.9={res['pop_percentiles']['50']}/{res['pop_percentiles']['99']}/{res['pop_percentiles']['99.9']} | above holdout median: {res['authors_above_holdout_median']} | above holdout p10: {res['authors_above_holdout_p10']}")
        for i in o[:15]: print(f"   {sc[i]:.3f} {names[i][:30]:30s} n={ns[i]:5d} | " + re.sub(r"\s+", " ", texts[idx[i][0]])[:130])
