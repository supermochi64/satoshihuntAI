"""Top-20 deep dive v86 (30 Nov 2026), group B: split-half replication of the v86 up channel (295 verifier: 141 S / L views + LUAR U view, production
combiner and normalisation) for the three new mail units L-834, L-847, L-522, against a SELECTION-MATCHED stranger null.

WHY  295 put these three units at prose ranks 3-7 of 1,247,682 on one stored verifier row each (usenet3 ingest, era <= 2).  All of their pre-2009 text is
     inside that row (cap 40,000 words is not reached), so there is no unseen text: the only replication test available is to split the row and score each
     half on its own.  V80 found that a top resemblance of a stranger persists across splits (era-1 -> era-2 rank correlation 0.72-0.74), so a lead's
     halves are read against strangers selected the same way, not against the pool.

PRE-REGISTRATION (written 30 Nov 2026 before any half was scored; not changed afterwards)
  texts     the unit's verifier rows in the USB store venue p95_usenet3 (295 R1 rows: cleaned, Bitcoin-topic and repeated paragraphs dropped), all rows
            with era <= 2 merged, documents in stored order.  Split A / B: cumulative words, first half / second half (stored order follows the ingest,
            i.e. mostly chronological).  Split O / E: odd / even documents (interleaved).  FULL: all documents again (pipeline control, must reproduce the
            stored 295 score of the unit within 0.05 on every query).
  vectors   unchanged production code: 292 write_venue -> 141 embed (production stats / vocab) -> 292 project with group 'usenet' -> LUAR-CRUD canon_ne
            (292 luar_embed) -> 293 u_inject; target = 295 merged_profiles of the half alone; score = 295 vscore + 293 SPEC combiner (fU).
  queries   Satoshi's three 295 queries against the MP pool (forum account, own e-mail corpus, list member).  Statistic per half and query: the share of
            the ORIGINAL MP pool vector (293 vec/satoshi.npz '|up', ~17.8k entries) with a higher score (pool exceedance), and the 295 LR (f1 / guarded
            f0) for description.
  null      SELECTED strangers: the 200 new 295 verifier targets with the highest forum-account score (rank <= 200 of 339,932, leads excluded), plus
            RANDOM strangers: 200 new verifier targets drawn with seed 296 among those with 5-40 chunks.  Same splits, same scoring.
  read-out  per lead and query: worse-half exceedance w = max(exc_A, exc_B) (and the same for O / E); q_sel = share of SELECTED strangers whose w is
            <= the lead's w (how ordinary the lead's persistence is among strangers that were picked the same way); q_rand the same among random
            strangers.  "Replicates beyond selection" only if q_sel <= 0.05 on the forum-account query for both splits.  Nothing here can lower
            anyone (prose is controllable; a miss is description), and a replication is a shortlist note only.
usage (box; PYTHONPATH=<usb libs>, VIEWS_DIR=satoshis_ssd/sat_views, NO_NEURAL=1, MODE=clean):  python 296b_split.py build | embed | score"""
import collections, glob, importlib.util, json, os, random, sys, time
from pathlib import Path
import numpy as np

os.environ.setdefault("MODE", "clean")
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; SSD = Path(os.path.expanduser("~/satoshis_ssd")); W = SSD / "dd296b"; WD = SSD / "e2e295"
USTORE = Path("/mnt/usb/satoshis_data/claude_ml/store"); VEN = "dd296b_split"; VD = W / "views"; OUT = ROOT / "analysis/results/deep_dive_v86/B"
LEADS = json.load(open(W / "split_leads.private.json"))      # {unit key: codename}; real keys only in the private file on the box; results carry codenames
NSEL, NRAND = 200, 200; Q3 = ("forum account", "own e-mail corpus", "list member")


def mod(name, file):
    if name in sys.modules: return sys.modules[name]
    sp = importlib.util.spec_from_file_location(name, HERE / file); m = importlib.util.module_from_spec(sp); sys.modules[name] = m; sp.loader.exec_module(m); return m


def log(*a): print(time.strftime("%H:%M:%S"), *a, flush=True)


def lib():
    _argv = sys.argv; sys.argv = [_argv[0]]
    try: return mod("p295", "295_prose_full.py"), mod("c292", "292_prose_hygiene.py")
    finally: sys.argv = _argv


def nw(t): return len(t.split())


def splits(docs):
    tot = sum(nw(d) for d in docs); a = []; s = 0
    for d in docs:
        if s < tot / 2: a.append(d)
        s += nw(d)
    b = docs[len(a):]; return {"FULL": docs, "A": a, "B": b, "O": docs[0::2], "E": docs[1::2]}


def build():
    import pyarrow.parquet as pq
    z = np.load(WD / "up_new_raw.npz", allow_pickle=True); u = z["units"].astype(str); fs = z["forum account"]
    o = np.argsort(-fs); sel = [x for x in u[o] if x not in LEADS][:NSEL]
    want = set(LEADS) | set(sel); docs = collections.defaultdict(list); nch = {}
    files = sorted(glob.glob(str(USTORE / "p95_usenet3" / "*.parquet")))
    # random strangers: need chunk counts -> read every part's author / era / n_words once
    allrows = []
    for f in files:
        t = pq.read_table(f, columns=["author", "era", "n_words"]).to_pydict()
        for a, e, n in zip(t["author"], t["era"], t["n_words"]): allrows.append(("mail|" + a.lower(), int(e), int(n), f))
    tot = collections.Counter();
    for k, e, n, f in allrows:
        if e <= 2: tot[k] += n
    pool = sorted(k for k, n in tot.items() if 5000 <= n <= 40000 and k not in want); rnd = random.Random(296).sample(pool, NRAND); want |= set(rnd)
    byf = collections.defaultdict(set)
    for k, e, n, f in allrows:
        if k in want and e <= 2: byf[f].add(k)
    for f, ks in byf.items():
        t = pq.read_table(f).to_pydict()
        for a, e, d in zip(t["author"], t["era"], t["docs"]):
            k = "mail|" + a.lower()
            if k in ks and int(e) <= 2: docs[k] += list(d)
    recs = []; meta = {}
    for k in sorted(docs):
        grp = LEADS.get(k) or ("SEL" if k in sel else "RAND")
        for s, dd in splits(docs[k]).items():
            if dd: recs.append((f"{k}#{s}", 2, dd))
        meta[k] = {"group": grp, "docs": len(docs[k]), "words": sum(nw(d) for d in docs[k])}
    missing = [k for k in LEADS if k not in docs]
    _, C = lib(); C.write_venue(VEN, recs)
    json.dump({"units": meta, "missing_leads": missing, "n_records": len(recs)}, open(W / "split_build.private.json", "w"), indent=1)
    log("build", len(recs), "records;", collections.Counter(m["group"] for m in meta.values()), "missing", missing)


def embed():
    P, C = lib(); VD.mkdir(parents=True, exist_ok=True)
    if not (VD / VEN / "slots.json").exists(): C.embed141([VEN], VD)
    import pyarrow.parquet as pq
    t = pq.read_table(USTORE / VEN / "part-00.parquet", columns=["author", "era", "docs"]).to_pydict()
    if not (W / "split_luar.npy").exists():
        X = C.luar_embed([(f"{VEN}|{a}|{int(e)}", list(d)) for a, e, d in zip(t["author"], t["era"], t["docs"])]); np.save(W / "split_luar.npy", X)
    json.dump(t["author"], open(W / "split_luar_keys.private.json", "w")); log("embed done")


def score():
    import torch
    P, C = lib(); T3 = P.t293(); H1 = T3.h291(); S0, C2, F = P.lib()
    sl = json.load(open(VD / VEN / "slots.json")); meta, nch, Y = C.project(VD, VEN, ["usenet"] * len(sl)); keys = [a for a, _, _ in meta]
    lk = json.load(open(W / "split_luar_keys.private.json")); Xl = np.load(W / "split_luar.npy").astype(np.float32); li = {k: j for j, k in enumerate(lk)}
    ctx, H = T3.build_ctx(); V, E, A = ctx.venue.astype(str), ctx.era, ctx.author; Pm, C_, M, PRE = H1.masks(V, E, A); BT = V == "btalk"; CR = V == "crypto"
    q_us = int(np.flatnonzero(V == "usenet")[0]); Un = torch.stack([ctx.u_inject(Xl[li[k]], q_us).cpu() for k in keys])
    newY = {"S": Y["S"], "L": Y["L"], "U": Un}; newn = np.asarray(nch, np.float32); T = P.merged_profiles(ctx, [([], [j]) for j in range(len(keys))], newY, newn)
    Q = {"list member": [i for i in np.flatnonzero(CR) if A[i] == "satoshi-list"], "own e-mail corpus": [i for i in ctx.named if A[i] == "SATOSHI|email"],
         "forum account": [i for i in np.flatnonzero(BT) if A[i].lower() == "satoshi"]}
    COH = {"list member": CR, "own e-mail corpus": M & (E == 3), "forum account": BT}
    sv = np.load(P.W293 / "vec/satoshi.npz"); hup, v10 = T3.up_h1(); VW = ["S", "L", "U"]; fU = H.lin(T3.SPEC["weights"]); res = {}
    for ql in Q3:
        cname = f"sat|{ql}|MP"; lab = f"{ql} -> usenet+lists pre"; ctx.score_one(int(Q[ql][0]), cname, Pm["MP"], COH[ql], VW, ("as200",))
        x = fU(P.vscore(ctx, H, cname, Q[ql][0], T)); arr0 = sv[lab + "|up"].astype(np.float64); ok = np.sort(arr0[np.isfinite(arr0)])
        tp = hup["IM"] if ql == "own e-mail corpus" else (v10["null: " + lab]["true_scores"] if ql == "list member" and v10.get("null: " + lab, {}).get("true_scores") else hup["cross"])
        lr = P.lr_fixed_f0(np.asarray(x, float), arr0, tp, H1); exc = 1.0 - np.searchsorted(ok, x, side="right") / len(ok)
        res[ql] = {"score": np.asarray(x, float).tolist(), "exc": exc.tolist(), "lr": lr.tolist(), "pool_n": int(len(ok))}
        ctx._pc = {}; torch.cuda.empty_cache(); log(ql, "scored", len(keys))
    bm = json.load(open(W / "split_build.private.json"))["units"]; z = np.load(WD / "up_new_raw.npz", allow_pickle=True); zu = {str(k): i for i, k in enumerate(z["units"])}
    per = collections.defaultdict(dict)
    for j, k in enumerate(keys):
        unit, s = k.rsplit("#", 1); per[unit][s] = {ql: {"score": res[ql]["score"][j], "exc": res[ql]["exc"][j], "lr": res[ql]["lr"][j]} for ql in Q3}
    out = {"design": "296b split-half replication, pre-registered in the docstring", "pool_n": {ql: res[ql]["pool_n"] for ql in Q3}, "control_full_vs_stored": {}, "leads": {}, "null": {}}
    for unit, d in per.items():
        if "FULL" in d and unit in zu: out["control_full_vs_stored"][bm[unit]["group"]] = out["control_full_vs_stored"].get(bm[unit]["group"], []) + [max(abs(d["FULL"][ql]["score"] - float(z[ql][zu[unit]])) for ql in Q3)]
    for g in out["control_full_vs_stored"]:
        v = out["control_full_vs_stored"][g]; out["control_full_vs_stored"][g] = {"n": len(v), "max_abs_diff": max(v), "median_abs_diff": float(np.median(v))}
    W_ = {g: {ql: {sp: [] for sp in ("AB", "OE")} for ql in Q3} for g in ("SEL", "RAND")}
    for unit, d in per.items():
        g = bm[unit]["group"]
        if g in W_:
            for ql in Q3:
                for sp, (a, b) in (("AB", ("A", "B")), ("OE", ("O", "E"))):
                    if a in d and b in d: W_[g][ql][sp].append(max(d[a][ql]["exc"], d[b][ql]["exc"]))
    for g in W_:
        out["null"][g] = {ql: {sp: {"n": len(v), "median_worse_half_exc": float(np.median(v)) if v else None, "share_worse_half_top1pct": float(np.mean(np.array(v) <= 0.01)) if v else None}
                               for sp, v in W_[g][ql].items()} for ql in Q3}
    for unit, cn in LEADS.items():
        d = per.get(unit)
        if not d: out["leads"][cn] = {"missing": True}; continue
        r = {"words": bm[unit]["words"], "docs": bm[unit]["docs"], "halves": {s: {ql: {k2: round(v2, 5) for k2, v2 in d[s][ql].items()} for ql in Q3} for s in d}}
        for ql in Q3:
            for sp, (a, b) in (("AB", ("A", "B")), ("OE", ("O", "E"))):
                w = max(d[a][ql]["exc"], d[b][ql]["exc"]); r.setdefault("worse_half_exc", {}).setdefault(ql, {})[sp] = w
                for g in ("SEL", "RAND"):
                    v = np.array(W_[g][ql][sp]); r.setdefault(f"q_{g.lower()}", {}).setdefault(ql, {})[sp] = float(np.mean(v <= w)) if len(v) else None
        r["replicates_beyond_selection (pre-registered: forum q_sel <= 0.05 on AB and OE)"] = bool(r["q_sel"]["forum account"]["AB"] <= 0.05 and r["q_sel"]["forum account"]["OE"] <= 0.05)
        out["leads"][cn] = r
    OUT.mkdir(parents=True, exist_ok=True); json.dump(out, open(OUT / "split_replication.json", "w"), indent=1); log("written", json.dumps(out["leads"])[:2000])


if __name__ == "__main__":
    {"build": build, "embed": embed, "score": score}[sys.argv[1]]()
