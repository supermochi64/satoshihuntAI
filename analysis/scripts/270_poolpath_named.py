"""Named cross-genre check without the provenance artefact: hidden targets are POOL-PATH rows.  (27 Nov 2026, follow-up of 265-269)
Why: in 143's named check (B2) the hidden target is itself a named slot.  Named slots come from their own collection / cleaning pipeline (140 named_docs),
and a view that can see provenance finds the target trivially (LUAR with pool-family centring: 175 / 175, also after removing Bitcoin-topic documents).
Fix: the target is the same person's profile as it exists in the POOL (same ingest, cleaning, normalisation and centring as every competitor), exactly the
situation of a real Satoshi query.  Person -> pool identity links come only from the people's own corpora (From headers, >= 10 messages;
analysis/results/prose_upgrade/poolpath_links.json) and from the held-out Slashdot remainders (cand:un7_sd_<handle> -> that Slashdot account).
Queries = the person's named slots rebuilt as store venues
   named_pp       every document that also occurs in the person's own pool rows removed (first / last 300 normalised characters), 40,000-word cap as the
                  pool path (seeded random documents), at least 2,000 words left
   named_pp_skip  the same + the pools' Bitcoin-topic filter (140 SKIP)
embedded by the unchanged 141 (VIEWS_DIR=$PU_DIR/views_pp), normalised as 142 normalises named slots, projected with the production LDA/PLDA (265
base_proj); LUAR (266 sampler, canon_ne) + real-disguise NAP (268, k 10); centring rule from env-free argument (group | named_global | named_pool).
Test: query slot -> each linked identity of that person in the pre-Nov-2008 pool of its family (mail: Usenet + lists; comment: Slashdot / Reddit / HN), the
person's other linked identities removed from the competitors; cohorts as 143.  Satoshi pool-path controls: SATOSHI|email -> the BitcoinTalk account
'satoshi' among all forum members; SATOSHI|forum -> the cryptography-list member 'satoshi-list' among all list members.
usage (box): python 270_poolpath_named.py build | embed MODEL | eval MODEL VARIANT   -> analysis/results/prose_upgrade/poolpath_*.json"""
import glob, importlib.util, json, os, random, re, subprocess, sys, time, zlib
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
PU = Path(os.environ.get("PU_DIR", os.path.expanduser("~/satoshis_ssd/prose_upgrade"))); STORE = Path("/mnt/usb/satoshis_data/claude_ml/store"); VPP = PU / "views_pp"
RES = ROOT / "analysis/results/prose_upgrade"; LINKS = RES / "poolpath_links.json"
SKIP = re.compile(r"(?i)bitcoin|satoshi|nakamoto|block ?chain"); NORM = lambda s: re.sub(r"\W+", " ", s.lower()).strip(); CAP = 40_000; VENUES_PP = ("named_pp", "named_pp_skip")


def mod(name, file):
    if name in sys.modules: return sys.modules[name]
    sp = importlib.util.spec_from_file_location(name, HERE / file); m = importlib.util.module_from_spec(sp); sys.modules[name] = m; sp.loader.exec_module(m); return m


def linked_rows():
    """person -> list of backend row indices of his pool-path profiles (not named); person keys are the named-slot prefixes"""
    import torch
    Z = torch.load(Path(os.environ.get("VIEWS_DIR", os.path.expanduser("~/satoshis_ssd/sat_views"))) / "backend_minch5.pt", weights_only=False); V = np.asarray(Z["venue"]); A = list(Z["author"])
    ix = {}
    for i, (v, a) in enumerate(zip(V, A)):
        if v != "named": ix.setdefault(a.lower(), []).append(i)
    out = {}
    for c, ad in json.load(open(LINKS)).items():
        rows = [i for a in ad for i in ix.get(a, [])]
        if rows: out[f"cand:{c}"] = rows
    sd = {}
    for i in np.flatnonzero(V == "slashdot"): sd.setdefault(re.sub(r"[^a-z0-9]+", "_", A[i].split(":", 1)[1].lower()), []).append(i)
    for a in sorted({a.split("|")[0] for a, v in zip(A, V) if v == "named" and a.startswith("cand:un7_sd_")}):
        h = a[len("cand:un7_sd_"):]; r = sd.get(h) or sd.get(h.strip("_"))
        if r: out[a] = r
    return out, Z


def store_docs(venue, want):
    """{(author, era): docs} for the wanted (author, era) pairs of one store venue"""
    import pyarrow.parquet as pq
    out = {}
    for f in sorted(glob.glob(str(STORE / venue / "*.parquet"))):
        t = pq.read_table(f, columns=["author", "era"]).to_pydict(); rows = [i for i, (a, e) in enumerate(zip(t["author"], t["era"])) if (a, int(e)) in want]
        if rows:
            d = pq.read_table(f, columns=["author", "era", "docs"]).take(rows).to_pydict()
            for a, e, dd in zip(d["author"], d["era"], d["docs"]): out[(a, int(e))] = dd
    return out


def keys(t): return {NORM(t[:300]), NORM(t[-300:])}


def build():
    import pyarrow as pa, pyarrow.parquet as pq
    L, Z = linked_rows(); V = np.asarray(Z["venue"]); A = list(Z["author"]); E = np.asarray(Z["era"]); bank = {}
    for p, rows in L.items():
        for i in rows: bank.setdefault(str(V[i]), set()).add((A[i], int(E[i])))
    pk = {}
    for v, want in bank.items():
        docs = store_docs(v, want)
        for p, rows in L.items():
            for i in rows:
                if str(V[i]) == v: pk.setdefault(p, set()).update(k for t in docs.get((A[i], int(E[i])), []) for k in keys(t))
    print("pool-path document keys per person:", {p: len(s) for p, s in pk.items()}, flush=True)
    named = {}
    for f in sorted(glob.glob(str(STORE / "named" / "*.parquet"))):
        for r in pq.read_table(f).to_pylist(): named[(r["author"], int(r["era"]))] = r
    stats = []
    for venue in VENUES_PP:
        rows = {k: [] for k in ("author", "era", "n_words", "n_docs", "ym_min", "ym_max", "docs")}
        for (a, e), r in sorted(named.items()):
            p = a.split("|")[0]; ks = pk.get(p, set()); d0 = r["docs"]; d = [t for t in d0 if not (keys(t) & ks)]; nov = len(d0) - len(d)
            if venue.endswith("skip"): d = [t for t in d if not SKIP.search(t)]
            nw = [len(t.split()) for t in d]
            if sum(nw) > CAP:
                idx = list(range(len(d))); random.Random(zlib.crc32(a.encode("utf-8", "replace"))).shuffle(idx); keep = []; s = 0
                for j in idx:
                    if s >= CAP: break
                    keep.append(j); s += nw[j]
                d = [d[j] for j in sorted(keep)]
            tot = sum(len(t.split()) for t in d)
            if venue == "named_pp" and p in pk: stats.append({"slot": f"{a} era {e}", "docs": len(d0), "removed_as_shared_with_own_pool_rows": nov, "words_left": tot})
            if tot < 2000: continue
            for k, x in (("author", a), ("era", e), ("n_words", tot), ("n_docs", len(d)), ("ym_min", r["ym_min"]), ("ym_max", r["ym_max"]), ("docs", d)): rows[k].append(x)
        od = STORE / venue; od.mkdir(exist_ok=True); pq.write_table(pa.table(rows), od / "part-00.parquet"); print(f"{venue}: {len(rows['author'])} slots", flush=True)
    json.dump({"links": {p: [[str(V[i]), A[i], int(E[i])] for i in rows] for p, rows in L.items()}, "overlap": stats}, open(RES / "poolpath_build.json", "w"), indent=1)
    for s in stats: print("  ", s, flush=True)


def embed(model):
    import torch, pyarrow.parquet as pq
    VPP.mkdir(exist_ok=True); L6 = mod("l266", "266_luar_embed.py")
    for f in ("stats.npz", "vocab500.json"):
        if not (VPP / f).exists(): os.symlink(L6.VIEWS / f, VPP / f)
    for v in VENUES_PP:
        r = subprocess.run([sys.executable, str(HERE / "141_views.py"), "embed", v], env=dict(os.environ, VIEWS_DIR=str(VPP), NWORK="4")); assert r.returncode == 0
    sys.path.insert(0, str(HERE)); import gpu_pick
    dev = gpu_pick.pick(2500); m = L6.load_model(model, dev)
    for v in VENUES_PP:
        t = pq.read_table(STORE / v / "part-00.parquet", columns=["author", "era", "docs"]).to_pydict(); segs = [L6.windows(d, f"named|{a}|{int(e)}") for a, e, d in zip(t["author"], t["era"], t["docs"])]; out = {}
        with torch.inference_mode():
            for var in ("canon_ne",):
                E_ = []
                for s0 in range(0, len(segs), 16):
                    ids = torch.from_numpy(L6.encode(model, segs[s0:s0 + 16], [var])[var].astype(np.int64)).to(dev); msk = (ids != L6.PAD).long()
                    with torch.autocast("cuda", dtype=torch.float16, enabled=(dev == "cuda")): E_.append(m(ids, msk).float().cpu().numpy())
                np.save(VPP / f"{v}_{model}_{var}.npy", np.concatenate(E_))
        json.dump([[a, int(e)] for a, e in zip(t["author"], t["era"])], open(VPP / f"{v}_luar_keys.json", "w")); print(v, "LUAR embedded", len(segs), flush=True)


def context(model, variant, venue, nap_k=10):
    """265 Ctx with the named rows replaced by the rebuilt slots of `venue` (S/L projected like 142 named slots, LUAR raw); returns ctx, X (raw LUAR all rows), avail"""
    import torch
    E7 = mod("e267", "267_luar_eval.py"); H = E7.H; DEV = H.DEV; ctx = H.Ctx(); meta = json.load(open(VPP / venue / "slots.json")); nch = np.load(VPP / venue / "n_chunks.npy").astype(np.float32)
    bp = torch.load(PU / "base_proj.pt", weights_only=False); pos = {(ctx.author[i], int(ctx.era[i])): i for i in ctx.named}; keep = [(j, pos[(a, int(e))]) for j, (a, e, _) in enumerate(meta) if (a, int(e)) in pos and nch[j] >= 2]
    def grp(a):
        if a.startswith("cand:un7_sd_"): return "slashdot"
        if a.startswith("cand:un7_rd_"): return "reddit"
        return "btalk" if a.split("|")[-1] in ("forum", "comment") else "lists"
    for k in "SL":
        X = np.load(VPP / venue / f"{k}_slot.npy").astype(np.float32); P = bp["P"][k].to(DEV)
        for j, i in keep:
            mu, sd = bp["stats"][k][grp(meta[j][0])]; ctx.views[k]["Y"][i] = ((torch.from_numpy(X[j]).to(DEV) - mu.to(DEV)) / sd.to(DEV)) @ P; ctx.views[k]["nv"][i] = float(nch[j])
    for j, i in keep: ctx.n[i] = nch[j]
    ctx.named = np.array(sorted(i for _, i in keep)); X, d, _, _ = E7.load(model, variant); lk = {tuple(x): r for r, x in enumerate(json.load(open(VPP / f"{venue}_luar_keys.json")))}; U = np.load(VPP / f"{venue}_{model}_{variant}.npy")
    for j, i in keep: X[i] = U[lk[(meta[j][0], int(meta[j][1]))]]
    return ctx, X, d


def poolpath_check(ctx, L, views, combos):
    """query = rebuilt named slot of a linked person; target = each of his linked pool identities in the pre-2008 pool of its family; his other linked
    identities are removed from the competitors.  Records per pair: rank, pool size, cross-genre flag."""
    import torch
    H = sys.modules["h265"]; DEV = H.DEV; V, E, A = ctx.venue, ctx.era, ctx.author; out = {c: [] for c in combos}; mailish = lambda g: g in ("email", "essay", "x")
    for q in ctx.named:
        p = A[q].split("|")[0]
        if p not in L: continue
        gq = A[q].split("|")[-1]; own = set(int(ctx.ident[i]) for i in L[p])
        for fam, FM in (("mail", ctx.MAIL), ("comment", ctx.COMMENT)):
            tids = sorted({int(ctx.ident[i]) for i in L[p] if FM[i] and ctx.PRE[i]})
            if not tids: continue
            pool = FM & ctx.PRE; coh = (ctx.MAIL if mailish(gq) else ctx.COMMENT) & (E == 3); per, up = ctx.score_one(int(q), f"pp_{fam}_{mailish(gq)}", pool, coh, views, ("as200",))
            upt = torch.from_numpy(up).to(DEV); comp = ~torch.from_numpy(np.isin(up, list(own))).to(DEV)
            for c, f in combos.items():
                s = f(per["as200"])
                for t in tids:
                    j = np.flatnonzero(up == t)
                    if not len(j): continue
                    st = s[int(j[0])]; out[c].append({"person": p, "query": f"{gq}:{int(E[q])}", "target_family": fam, "target_identity": t, "cross_genre": mailish(gq) != (fam == "mail"),
                                                      "same_venue": p.startswith("cand:un7_sd_"), "pool": int(comp.sum()) + 1, "rank": int((s[comp] > st).sum()) + 1, "score": round(float(st), 3)})
    return out


def summ(rows):
    def s(rr):
        if not rr: return None
        r = np.array([x["rank"] for x in rr]); pl = np.array([x["pool"] for x in rr]); return {"pairs": len(r), "top1": int((r <= 1).sum()), "top10": int((r <= 10).sum()), "top1pct": int((r <= pl // 100).sum()), "median_rank": float(np.median(r))}
    best = {}
    for x in rows:
        k = (x["person"], x["query"], x["target_family"]); best[k] = min(best.get(k, (10**9, x))[0], x["rank"]), x
    bq = [dict(v[1], rank=v[0]) for v in best.values()]
    return {"cross_genre_pairs": s([x for x in rows if x["cross_genre"] and not x["same_venue"]]), "same_genre_pairs": s([x for x in rows if not x["cross_genre"] and not x["same_venue"]]),
            "same_venue_slashdot_pairs": s([x for x in rows if x["same_venue"]]), "cross_genre_best_identity": s([x for x in bq if x["cross_genre"] and not x["same_venue"]])}


def sat_controls(ctx, views, combos):
    H = sys.modules["h265"]; V, A, E = ctx.venue, ctx.author, ctx.era; out = {}
    em = [i for i in ctx.named if A[i] == "SATOSHI|email"]; fo = [i for i in ctx.named if A[i] == "SATOSHI|forum"]; bt = V == "btalk"; cr = V == "crypto"
    for lab, q, pool, coh, tgt_pred in (("SATOSHI|email -> BitcoinTalk account among all forum members", em, bt, ctx.MAIL & (E == 3), lambda a: a.lower() == "satoshi"),
                                         ("SATOSHI|forum -> cryptography-list member satoshi-list among all list members", fo, cr, ctx.COMMENT & (E == 3), lambda a: a == "satoshi-list")):
        if not q: continue
        per, up = ctx.score_one(int(q[0]), "ppsat_" + lab[:20], pool, coh, views, ("as200",)); tid = [int(ctx.ident[i]) for i in np.flatnonzero(pool) if tgt_pred(A[i])][0]; j = int(np.flatnonzero(up == tid)[0])
        out[lab] = {}
        for c, f in combos.items():
            s = f(per["as200"]); s2 = s.clone(); s2[j] = -1e9; out[lab][c] = {"rank": int((s > s[j]).sum()) + 1, "of": int(len(up)), "score": round(float(s[j]), 3), "best_other": round(float(s2.max()), 3)}
    return out


def evaluate(model, variant):
    import torch
    E7 = mod("e267", "267_luar_eval.py"); H = E7.H; L, _ = linked_rows(); res = {}
    for venue in VENUES_PP:
        ctx, X, d = context(model, variant, venue); ctx.set_avail(d); z = np.load(PU / f"realnap_{model}_{variant}_k10.npz"); Xn = X.astype(np.float64); Xn = (Xn - ((Xn - z["mu"]) @ z["U"]) @ z["U"].T).astype(np.float32)
        print(f"{venue}: named rows {len(ctx.named)}, linked persons with queries {len({ctx.author[i].split('|')[0] for i in ctx.named} & set(L))}", flush=True)
        for rule in ("group", "named_global", "named_pool"):
            ctx.add_view("U", E7.centre(ctx, Xn, d, rule)); ctx.add_view("Up", E7.centre(ctx, X, d, rule))
            cmb = {"V0": H.lin(H.V0), "U_NAP alone": H.lin({"U": 1}), "V0+0.5U_NAP": H.lin({"S": 1.7, "L": 0.3, "U": 0.5}), "V0+1U_NAP (chosen)": H.lin({"S": 1.7, "L": 0.3, "U": 1.0}),
                   "V0+2U_NAP": H.lin({"S": 1.7, "L": 0.3, "U": 2.0}), "U plain alone": H.lin({"Up": 1}), "V0+1U plain": H.lin({"S": 1.7, "L": 0.3, "Up": 1.0})}
            pp = poolpath_check(ctx, L, ["S", "L", "U", "Up"], cmb); key = f"{venue}|{rule}"; res[key] = {"summary": {c: summ(r) for c, r in pp.items()}}
            if venue == "named_pp": res[key]["satoshi_controls"] = sat_controls(ctx, ["S", "L", "U", "Up"], cmb)
            json.dump(pp, open(RES / f"poolpath_pairs_{venue}_{rule}.json", "w"))
            for c, sm in res[key]["summary"].items(): print("POOLPATH", venue, rule, c, json.dumps(sm["cross_genre_pairs"]), "| same genre", json.dumps(sm["same_genre_pairs"]), "| slashdot same venue", json.dumps(sm["same_venue_slashdot_pairs"]), flush=True)
            for lab, v in res[key].get("satoshi_controls", {}).items(): print("   CONTROL", rule, lab, {c: (x["rank"], x["of"], x["score"], x["best_other"]) for c, x in v.items()}, flush=True)
    json.dump(res, open(RES / f"poolpath_{model}_{variant}.json", "w"), indent=1)


if __name__ == "__main__":
    md = sys.argv[1]
    if md == "build": build()
    elif md == "embed": embed(sys.argv[2])
    elif md == "eval": evaluate(sys.argv[2], sys.argv[3])
