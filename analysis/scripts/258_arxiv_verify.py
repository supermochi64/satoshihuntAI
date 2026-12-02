#!/usr/bin/env python3
"""The white paper against the pre-Nov-2008 arXiv cs.CR papers (full texts from 257), in the paper genre, with a same-author calibration.

prep   : clean every PDF text the same way (white paper included): join hyphenated line breaks, cut the reference list, drop lines that are not prose
         (equations, tables, code: < 80 % letters and spaces, or < 4 words), re-flow each paragraph onto one line.  Each paper gives two slots: `<id>|full`
         (whole cleaned text) and `<id>|q35` (first N words, N = the white paper's cleaned length, about 2,950).  The white paper is `WHITEPAPER|full`.  Papers with < 1,500
         words after cleaning are left out.  Writes /mnt/usb/satoshis_data/claude_ml/store/arxcr/part-00.parquet for `141_views.py embed arxcr`.
score  : three methods, all spelling- and topic-word-free
         V  verifier: 141 views S (syntax) and L (layout) -> normalised with the arXiv population (its own venue) -> projected with the production matrices
            (252 backend, which stores P) -> 142's PLDA -> symmetric score normalisation against the arXiv pool (top 50).  Reported as S only (wL 0) and
            S+L with wL 0.3.  Layout is weak here: PDF extraction does not preserve the author's spacing.
         C  raw syntax view: cosine of arXiv-z-scored S vectors (no trained model).
         F  function words: relative frequencies of ~170 English function words, z-scored over the pool, cosine Delta (Evert et al. 2017).
         Calibration: every paper of an author with >= 2 papers is a query (its q35 slot) against the full slots of all other papers; positives = other papers
         sharing an author (a) any shared author, (b) single-author paper -> the same author's other single-author papers.  Null = best score among papers
         with no shared author.  The white paper is scored the same way; LR = f1/f0 as in 156 (f1 = true same-author scores of the method, f0 = the white
         paper's scores over the pool, exponential tail above the 95th percentile), posterior at prior 0.5 that the author is in the pool.
usage: python 258_arxiv_verify.py prep  |  VIEWS_DIR=... BACKEND=<252 .pt> python 258_arxiv_verify.py score   -> RESULT json (env OUTJ)
"""
import gzip, json, os, re, sys
from collections import defaultdict
from pathlib import Path
import numpy as np

BASE = Path(os.environ.get("ARX_BASE", "/mnt/usb/satoshis_data/gap_sources/arxiv_cs_cr")); TXT = BASE / "fulltext/txt"; VEN = os.environ.get("ARX_VENUE", "arxcr"); STORE = Path("/mnt/usb/satoshis_data/claude_ml/store") / VEN; MINW = 1500   # ARX_BASE / ARX_VENUE: test runs
REFS = re.compile(r"^\s*(?:[\dIVX]+\.?\s*)?(references|bibliography|literature cited|works cited)\s*:?\s*$", re.I)


def clean_paper(t):
    t = t.replace("\f", "\n").replace("\r", ""); t = re.sub(r"(\w)-\n(\w)", r"\1\2", t); L = t.split("\n")
    cut = [i for i, l in enumerate(L) if REFS.match(l) and i > 0.4 * len(L)]
    if cut: L = L[:cut[-1]]
    paras, cur = [], []
    for l in L:
        s = l.strip()
        if not s:
            if cur: paras.append(" ".join(cur)); cur = []
            continue
        good = sum(c.isalpha() or c == " " for c in s) / len(s) >= 0.8 and len(s.split()) >= 4
        if good: cur.append(s)
        elif cur: paras.append(" ".join(cur)); cur = []
    if cur: paras.append(" ".join(cur))
    paras = [re.sub(r"\s+", " ", p) for p in paras if len(p.split()) >= 8]
    return "\n\n".join(paras)


def first_words(t, k):
    out, n = [], 0
    for p in t.split("\n\n"):
        w = p.split()
        if n + len(w) > k: out.append(" ".join(w[:k - n])); break
        out.append(p); n += len(w)
    return "\n\n".join(out)


def prep():
    import pyarrow as pa, pyarrow.parquet as pq
    rows = {"author": [], "era": [], "n_words": [], "n_docs": [], "ym_min": [], "ym_max": [], "docs": []}; stat = {}
    qw = len(clean_paper((TXT / "WHITEPAPER.txt").read_text(errors="replace")).split())                 # calibration queries get exactly the white paper's cleaned length
    for f in sorted(TXT.glob("*.txt")):
        c = clean_paper(f.read_text(errors="replace")); nw = len(c.split()); aid = f.stem; stat[aid] = nw
        if nw < MINW and aid != "WHITEPAPER": continue
        for lab, txt in (("full", c), ("q35", first_words(c, qw))):
            if aid == "WHITEPAPER" and lab == "q35": continue
            rows["author"].append(f"{aid}|{lab}"); rows["era"].append(2); rows["n_words"].append(len(txt.split())); rows["n_docs"].append(1); rows["ym_min"].append(200810); rows["ym_max"].append(200810); rows["docs"].append([txt])
    STORE.mkdir(parents=True, exist_ok=True); pq.write_table(pa.table(rows), str(STORE / "part-00.parquet"), compression="zstd")
    json.dump(stat, open(BASE / "fulltext/clean_words.json", "w"))
    print("papers with text", len(stat), "| kept (>= %d words)" % MINW, sum(1 for k, v in stat.items() if v >= MINW and k != "WHITEPAPER"), "| white paper words", stat.get("WHITEPAPER"), "| median words", int(np.median(list(stat.values()))), "| query length", qw, flush=True)


FW = """a about above after again against all also although am among an and another any are around as at be because been before being below between both but by can
cannot could did do does doing down during each either enough even every few for from further had has have having he her here hers him his how however i if in
indeed instead into is it its itself just least less many may me might more most much must my neither never no nor not now of off often on once one only onto or
other others otherwise our ours out over own perhaps quite rather same several shall she should since so some still such than that the their them themselves then
there therefore these they this those though through thus to too toward towards under unless until up upon us very was we well were what whatever when whenever where
whereas whether which while who whom whose why will with within without would yet you your""".split()
WRX = re.compile(r"[a-z]+(?:'[a-z]+)?")


def fw_vec(t):
    w = WRX.findall(t.lower()); idx = {x: i for i, x in enumerate(FW)}; v = np.zeros(len(FW))
    for x in w:
        j = idx.get(x)
        if j is not None: v[j] += 1
    return v / max(len(w), 1)


def kde(x, pts, bw):
    x = np.asarray(x, float)[:, None]; pts = np.asarray(pts, float)[None, :]
    return np.exp(-0.5 * ((x - pts) / bw) ** 2).sum(1) / (pts.shape[1] * bw * np.sqrt(2 * np.pi))


def f0_fn(pool):                                                   # 156's f0: KDE body, exponential tail above the 95th percentile
    u = np.quantile(pool, 0.95); exc = pool[pool > u] - u; lam = 1.0 / max(exc.mean(), 1e-3); sd = pool.std(); bw = max(0.25 * sd / 2, 1e-3)
    def f(s):
        s = np.asarray(s, float); out = kde(s, pool, bw); hi = s > u; out[hi] = 0.05 * lam * np.exp(-lam * (s[hi] - u)); return np.maximum(out, 1e-300)
    return f


def score():
    import importlib.util, torch
    here = Path(__file__).resolve().parent; sp = importlib.util.spec_from_file_location("b142", here / "142_backend.py"); B = importlib.util.module_from_spec(sp); sys.modules["b142"] = B
    argv = sys.argv; sys.argv = [argv[0], "apply"]; sp.loader.exec_module(B); sys.argv = argv; DEV = B.DEV
    VD = B.VIEWS / VEN; meta = json.load(open(VD / "slots.json")); ncs = np.load(VD / "n_chunks.npy").astype(np.float32); keys = [m[0] for m in meta]; pos = {k: i for i, k in enumerate(keys)}
    recs = {json.loads(l)["id"].replace("/", "_"): json.loads(l) for l in gzip.open(Path("/mnt/usb/satoshis_data/gap_sources/arxiv_cs_cr/records_pre2008_11.jsonl.gz"), "rt")}
    import pyarrow.parquet as pq
    T = pq.read_table(STORE / "part-00.parquet").to_pydict(); text = {a: d[0] for a, d in zip(T["author"], T["docs"])}
    pool = sorted(k[:-5] for k in keys if k.endswith("|full") and k != "WHITEPAPER|full" and k[:-5] in recs); P_ = len(pool)
    auth = {p: {(a["keyname"].lower(), (a["forenames"] or "")[:1].lower()) for a in recs[p]["authors"]} for p in pool}
    fr = [pos[p + "|full"] for p in pool]; qr = [pos[p + "|q35"] for p in pool]; wr = pos["WHITEPAPER|full"]
    Zb = torch.load(os.environ["BACKEND"], weights_only=False); Pm = {k: v.to(DEV) for k, v in Zb["P"].items()}; models = {k: tuple(t.to(DEV) for t in m) for k, m in Zb["models"].items()}
    # ---- method V: verifier
    def proj(k):
        X = torch.from_numpy(np.load(VD / f"{k}_slot.npy").astype(np.float32)).to(DEV); ref = X[torch.as_tensor(fr, device=DEV)]; mu, sd = ref.mean(0), ref.std(0) + 1e-5; Zx = (X - mu) / sd
        return Zx, Zx @ Pm[k]
    nt = torch.from_numpy(ncs).to(DEV); FR = torch.as_tensor(fr, device=DEV); per = {}; Zs = {}
    for k in ("S", "L"):
        Zx, Yk = proj(k); Zs[k] = Zx; psi, s_, e = models[k]; Q = torch.as_tensor(qr + [wr], device=DEV)
        S = B.plda_scores(Yk[Q], nt[Q], Yk[FR], nt[FR], psi, s_, e)                    # (queries + white paper) x pool
        Sp = B.plda_scores(Yk[FR], nt[FR], Yk[torch.as_tensor(qr, device=DEV)], nt[torch.as_tensor(qr, device=DEV)], psi, s_, e)   # pool x q35 cohort (target-side statistics)
        nq = len(qr); own = torch.full((nq + 1, P_), False, device=DEV); own[torch.arange(nq), torch.arange(nq)] = True            # the query's own paper never serves as its cohort
        K = min(50, P_ - 1); Sq = S.masked_fill(own, -1e9); tq = torch.topk(Sq, K, dim=1).values; Spm = Sp.clone(); Spm.fill_diagonal_(-1e9); tp = torch.topk(Spm, K, dim=1).values
        per[k] = (0.5 * ((S - tq.mean(1, keepdim=True)) / (tq.std(1, keepdim=True) + 1e-6) + (S - tp.mean(1)[None]) / (tp.std(1)[None] + 1e-6))).cpu().numpy()
    M = {"V_syntax_only": per["S"], "V_S+L_wL0.3": (1.7 * per["S"] + 0.3 * per["L"]) / 2.0}
    zs = Zs["S"].cpu().numpy(); zs /= np.linalg.norm(zs, axis=1, keepdims=True); M["C_syntax_cosine"] = zs[qr + [wr]] @ zs[fr].T
    F = np.array([fw_vec(text[k]) for k in keys]); mu, sd = F[fr].mean(0), F[fr].std(0) + 1e-9; Fz = (F - mu) / sd; Fz /= np.linalg.norm(Fz, axis=1, keepdims=True); M["F_function_word_cosine_delta"] = Fz[qr + [wr]] @ Fz[fr].T
    out = {"pool_papers": P_, "query_words": int(np.median([len(text[k].split()) for k in keys if k.endswith("|q35")])), "white_paper_chunks": int(ncs[wr]), "white_paper_words": len(text["WHITEPAPER|full"].split()), "methods": {}}
    multi = [i for i, p in enumerate(pool) if any(sum(a in auth[q] for q in pool) >= 2 for a in auth[p])]
    single = {i for i, p in enumerate(pool) if len(auth[p]) == 1}
    for name, S in M.items():
        S = np.array(S, float); sq = S[:-1]; sw = S[-1]; rk = {"any": [], "single": []}; tsc = {"any": [], "single": []}; best_str = []
        for i in multi:
            row = sq[i].copy(); row[i] = -np.inf; posi = [j for j in range(P_) if j != i and auth[pool[i]] & auth[pool[j]]]
            if not posi: continue
            neg = np.ones(P_, bool); neg[posi] = False; neg[i] = False; bs = row[neg].max(); best_str.append(bs); b = max(row[j] for j in posi); rk["any"].append(int((row[neg] > b).sum()) + 1); tsc["any"] += [row[j] for j in posi]
            if i in single:
                ps = [j for j in posi if j in single and auth[pool[j]] == auth[pool[i]]]
                if ps: b2 = max(row[j] for j in ps); rk["single"].append(int((row[neg] > b2).sum()) + 1); tsc["single"] += [row[j] for j in ps]
        cal = {}
        for c in ("any", "single"):
            r = np.array(rk[c])
            if len(r): cal[c] = {"queries": len(r), "top1": round(float(np.mean(r <= 1)), 3), "top5": round(float(np.mean(r <= 5)), 3), "top1pct": round(float(np.mean(r <= max(P_ // 100, 1))), 3), "top5pct": round(float(np.mean(r <= P_ // 20)), 3),
                                 "median_rank": int(np.median(r)), "true_q10_50_90": [round(float(x), 3) for x in np.quantile(tsc[c], [.1, .5, .9])]}
        bsn = np.array(best_str); o = np.argsort(-sw)[:15]; f0 = f0_fn(sw); tp_ = np.array(tsc["any"]); f1 = lambda s: kde(s, tp_, max(1.06 * tp_.std() * len(tp_) ** -0.2, 1e-3)); LR = f1(sw) / f0(sw)
        post = lambda lr: (0.5 / P_) * lr / ((0.5 / P_) * LR.sum() + 0.5); need = ((0.5 / P_) * LR.sum() + 0.5) / (0.5 / P_)
        top = []
        for r_, j in enumerate(o):
            p = pool[j]; top.append({"rank": r_ + 1, "arxiv_id": recs[p]["id"], "title": recs[p]["title"][:90], "authors": [f"{a['forenames']} {a['keyname']}".strip() for a in recs[p]["authors"]], "created": recs[p]["created"],
                                     "score": round(float(sw[j]), 3), "gap_to_next": round(float(sw[j] - sw[o[r_ + 1]]), 3) if r_ + 1 < len(o) else None, "null_pct": round(float((bsn < sw[j]).mean()) * 100, 1), "LR": round(float(LR[j]), 3), "posterior_prior0.5": round(float(post(LR[j])), 5)})
        lr_true = f1(tp_) / f0(tp_)
        out["methods"][name] = {"calibration": cal, "null_best_stranger_q50_90_95_99": [round(float(x), 3) for x in np.quantile(bsn, [.5, .9, .95, .99])], "white_paper_best": round(float(sw.max()), 3),
                                "white_paper_best_null_pct": round(float((bsn < sw.max()).mean()) * 100, 1), "LR_needed_for_50pct": round(float(need), 1), "share_true_pairs_reaching_it": round(float((lr_true >= need).mean()), 3),
                                "p_none_of_pool_prior_half": round(float(0.5 / ((0.5 / P_) * LR.sum() + 0.5)), 3), "top15": top}
        print(f"\n== {name}: calibration {cal} | null best-stranger q50/q90/q95/q99 {out['methods'][name]['null_best_stranger_q50_90_95_99']} | white paper best {sw.max():.3f} (null pct {out['methods'][name]['white_paper_best_null_pct']}) | LR needed {need:,.0f}", flush=True)
        for t in top[:15]: print("   ", t["rank"], t["arxiv_id"], t["score"], "gap", t["gap_to_next"], "null%", t["null_pct"], "LR", t["LR"], "|", "; ".join(t["authors"])[:60], "|", t["title"][:60], flush=True)
    # ---- per-author view: best paper per author (authors as shortlist entries), on the primary method
    for name in ("V_syntax_only", "F_function_word_cosine_delta"):
        sw = np.array(M[name], float)[-1]; best = defaultdict(lambda: (-1e9, None))
        for j, p in enumerate(pool):
            for a in recs[p]["authors"]:
                k = f"{a['forenames']} {a['keyname']}".strip()
                if sw[j] > best[k][0]: best[k] = (float(sw[j]), recs[p]["id"])
        out["methods"][name]["top15_authors"] = [{"author": k, "best_score": round(v[0], 3), "paper": v[1]} for k, v in sorted(best.items(), key=lambda x: -x[1][0])[:15]]
    json.dump(out, open(os.environ.get("OUTJ", "arxiv_verify.json"), "w"), indent=1); print("written", flush=True)


if __name__ == "__main__":
    {"prep": prep, "score": score}[sys.argv[1]]()
