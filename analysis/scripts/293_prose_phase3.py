"""Phase 3 of the prose e2e harness, part 2: the harness on CLEANED text (292), with two new channels and a pre-registered combined ordering.  (28 Nov 2026)

PRE-REGISTRATION (written 28 Nov 2026 ~16:25, before any phase-3 probe was scored; the cleaner and the recompute rule are in 292's docstring)
  Probe sets     round 1 (x, s; dev -> test), G = round 2 + round 4 (G verified 23 + 9 = 32, G unverified 35, G pooled 67; cross-fitted by the 5 round-2 hash
                 folds crc32("g291b|" + pid) % 5), G disguised = 268 btpt redone on the CLEANED G and G4 query text (G4 disguised for the first time).
                 Probes whose cleaned query text has < 5,000 words are dropped (counted); every other probe definition, exclusion and dedup is unchanged.
  Channels       (computed per probe on the probe's own universe, Satoshi's own units excluded, exactly as 291 does)
     ver         verifier unit LR as 215 builds it (max(1, max over keys f1/f0)), production scorer (1.7 S + 0.3 L)/2, production f1 samples (143 LRDUMP)
     comb        published prose family damp(ver) x damp(idiolect v1) (227) = round 3 channel (iii)
     idio        idiolect v1 alone (290 matrices on the cleaned 224 rows; 227 P1 table)
     hab         B: 188 'capped' habit statistic: Satoshi-style marker model WS (188 model(), population prior PI from all cleaned store rows, as 188 load())
                 built from the probe's cleaned query counts; every unit scored on the summed 163 counts of its cleaned rows (the true unit without its
                 excluded rows); unit value = -(tail share within the 188 size band of unit words), ties averaged
     up          C: upgraded verifier, (1.7 S + 0.3 L + 1.0 U)/3 with U = LUAR-CRUD canon_ne, realnap k10, group centring, cosine, symmetric AS-norm (269 build,
                 265 Ctx.score_one, same pools / cohorts / keys); unit LR = max(1, max over keys f1/f0) with the upgraded f1 samples of 271's fusion input
                 (analysis/results/prose_upgrade/fusion_input/verifier_v4: XV u X2 cross pairs, IM mail pairs, v10 list-member pairs)
  Inner transform  per channel the round-3 rank table (8 bins, Jeffreys, PAVA, ties averaged) fitted ONCE on the round-1 DEV probes (classes x and s
                 pooled), never on G and never on an eval probe; it turns a channel's ordering into a per-unit rank-LR used inside the combinations.
  Candidates (D) K_ver, K_comb, K_idio, K_hab, K_up (single channels), K_max = max over {up, idio, hab} of the inner rank-LR (production-style max over
                 the family), K_sum = sum over {up, idio, hab} of log inner rank-LR (product), K_sum2 = sum over {up, idio} of log inner rank-LR.
  Choice         by FIT-fold recall only: score = mean(recall@1, recall@10, recall@top 1 %) of the true unit; G: for each held-out fold the candidate with
                 the best score on the G pooled probes of the other four folds (plain); the reported "chosen" ordering for Satoshi = best on all G pooled;
                 x / s: best on their dev fold.  Ties broken in the order listed above.
  Calibration    the chosen ordering is rank-calibrated exactly as round 3 (LR(r) = N P1(bin r) / width; bins 1 | 2-3 | 4-10 | 11-30 | 31-100 | 101-1 % |
                 1-10 % | rest; Jeffreys 5 % lower bound for the first five bins with < 10 hits; rest = 1 - sum; PAVA; tie blocks averaged; size-band strata
                 with the class fallback below 10 fit probes); G cross-fitted (table from the other four folds of the same class), x / s dev -> test.
  Gates (eval, per class G verified, G pooled, x, s; plain and disguised; disguised G probes are scored with the PLAIN cross-fitted table)
     G1  true-absent E_H0 (true unit removed, every unit a stranger; 2,000 bootstrap over probes) 95 % CI contains 1 and lies inside [0.85, 1.15]
         (tolerance 1e-4 added 17:35 after the raw control run: for a rank-only LR the true-absent mean is 1 - O(1/N) by construction (0.999997)
         with a CI of width ~1e-6; the gate is therefore uninformative for this family - stated, not a pass earned)
     G2  calibration-slope CI contains 1 (logistic is_true ~ ln LR + offset ln 1/N, 300 bootstrap)
     G3  per-bin Poisson: observed true hits inside the 95 % interval of the predicted count in every bin with >= 5 predicted hits
     A method "passes" for a class when G1, G2 and G3 pass on that class's plain probes.  Satoshi's main read uses G verified (all bands) of the
     chosen ordering; sensitivities: G pooled, and min(P1 plain, P1 disguised) per bin.
  Satoshi (read-only)  top 25 under the chosen ordering: LR, posterior with 215's C = 0.5 over M = 7,637,313 units (units outside the harness LR 1);
                 shadow 215 fusion with the prose family = damp(rank LR) of the chosen ordering -> analysis/results/prose_e2e/phase3_shadow_fusion.json only.
  Before / after  the same channels ver / comb on UNCLEANED inputs (MODE=raw, every input of round 3) vs cleaned: recall curves, best-stranger tail per
                 probe, Satoshi's top 25 (rose / fell; for each mover the share of its text the cleaner removed, by category).
  Positive controls (before cleaning is used): MODE=raw must reproduce round 3 - the verifier vectors of 291 (prod channel), ranks3.jsonl rank by rank,
                 and phase2c.json's P1 tables / slopes from this script's evaluation code.  If they do not reproduce, stop and report.

RESULT SO FAR (28 Nov 2026 ~22:00): MODE=raw reproduces round 3 (phase3_controls.json); raw choice K_sum, no class passes all gates (G verified
  slope 1.12 [1.02, 1.23]); MODE=clean finished setup / disguise / embed / luarq, then the box went offline during verif - stages verif .. satoshi pending.
PRE-REGISTRATION, NAMED UNITS (written 29 Nov 2026 ~15:50, before any named candidate row was scored against Satoshi; MODE=clean only)
  Why      the harness universe (311,424 units) excludes the `named` venue, so the publicly named candidates got no prose value under the rank method.
  Rows     every row of the `named` venue of the CLEANED backend (views_p3, verifier) and of the cleaned 224 rows (variant_p3, idiolect) whose author is
           'cand:<slug>|<genre>' with era <= 2 (store eras: 2 = 2007-01 .. 2008-10, 3 starts 2008-11, so era <= 2 = before Nov 2008) and whose slug (alias
           mike_hearn_pre2009 -> mike_hearn) is a candidate of analysis/results/fusion/named_candidates.json or a person of satoshis_ssd/fusion/named.json.
           NOT added: Satoshi's own rows (SATOSHI|*), the BitcoinTalk control members 'bt:<handle>' and the correspondents 'corr:*' (all era 3 anyway),
           the screen-lead copies 'cand:un7_*' (copies of accounts that are already ordinary units, e.g. un7_sd_dtfinch = the Slashdot account of
           person|dtfinch; adding them would let a unit compete with its own copy), rows of era >= 3, and verifier rows not available in all views.
  Unit key 215's unit_key("named", author) = 'named|cand:<slug>|<genre>' (eras of one slug|genre merged into one unit, as an account's eras are), the
           key named.json already uses for person|bryce_cogswell and person|mark_russinovich.
  Channels exactly the scorers of satoshi_vectors(), nothing refitted:
     up    Satoshi's four production queries, the same score_one caches (names 'sat|<query>|<key>', same pools, cohorts, seeds); the named unit's rows are
           scored as a merged pool entry of ONE key (verif_set's tgt_score = score_one's normalisation of a pool entry): genre email / essay -> MP
           (usenet + lists pre), every other genre -> CP (comment sites pre) - 265 named_check's 'mailish' rule; LR = f1 (the same true-pair sample as
           that query / key in satoshi_vectors) / f0 (the density of that query / key's ORIGINAL pool vector, so no existing value moves); unit value
           max(1, max over the queries scored on that key).
     idio  Satoshi's two 291 idiolect queries (forum, e-mail; topical mask), the same 224 matrices; a named row's percentile = (1 + #higher + 0.5 #equal)
           / (n + 2) among the ordinary rows of its band in the families of its genre class (email / essay -> 'mail'; others -> slashdot u reddit u hn),
           Satoshi's rows excluded; joint = min over the two queries; unit T = min over its rows, band of the first best row; value = 227 v1 with the
           clean P1prod table; no row -> 1 (as every unit without an idiolect row).
  Ordering K_sum2 = log rank-LR(up) + log rank-LR(idio) over the ENLARGED universe (N = 311,424 + added units), inner tables of inner_tables.json, ties
           averaged; rank LR = lr_by_rank_vector with the same G-verified table (phase3_clean.json curves K_sum2 G_verified).  Nothing else changes.
  Positive controls (stop if any fails): (a) the stored channels through this code give the stored K_sum2 exactly; (b) zero named units added ->
           K_sum2 and the rank LRs identical to satoshi_orderings.npz; (c) recomputed Satoshi verifier vectors equal vec/satoshi.npz (max |d| < 1e-3) and
           tgt_score of single-row pool identities equals their pool score (< 1e-3); (d) recomputed idiolect T_joint equals idio/satoshi.npz.
  Outputs  WD/satoshi_orderings_named.npz, WD/names_named.json (the originals untouched), analysis/results/prose_e2e/phase3_named_clean{.private}.json.
PRE-REGISTRATION, EXTRA NAMED ROWS (written 29 Nov 2026 ~17:00, before any extra row was scored against Satoshi; MODE=clean only; defaults unchanged)
  Why      a person tested on his own attributed record (C-B, LEADS V74 / V75; codename only, never with any pseudonymous account) has no store row, so no
           prose value under the rank method.  NAMED_EXTRA=<USB store venue> holds such rows, built exactly as `named` rows (140 ingest named + finalize,
           then 292 clean_row; C-B: research_notes/Gallatin and Culver/scripts/cb_named_rows.py); NAMED_TAG=<suffix> tags every *_named output so the
           originals stay untouched.
  Rows     every row of that venue whose author is 'cand:<slug>|<genre>' with era <= 2 (named_take without the slug-list test; that list is the
           pre-registered addition).  Minimum-words rules of the named rows: >= 800 words per era row (140 MINW); verifier rows need >= 2 chunks
           (142's named rule) and a LUAR vector; idiolect rows >= 800 words before the 224 CAP (224's named rule).
  Vectors  stage named_extra_prep, the unchanged code paths of 292: 141 embed (production stats / vocab) + 292 project() with group_of('named', author)
           -> S, L; 292 luar_embed -> raw LUAR, turned into the U view by build_ctx's u_inject (realnap k10, centring mean of the row's group); 292
           _i224_job (224 CAP sampling, production forms) -> idiolect profile.  The extra rows are NOT added to the backend or to the 224 matrices (no
           pool, cohort, df / idf or LDA input changes); they are scored as external rows: verifier = the arithmetic of tgt_score_ctx on their own
           vectors (tgt_score_ext); idiolect = 291's score() arithmetic on the row's binary kept-form vector, percentile by the named-row group rule.
  Scoring  then exactly the named-unit rules above (key by genre, f1 / f0 of the original pool vectors, max over queries; idiolect T = min over rows;
           K_sum2 over the enlarged universe, the same G-verified table, ties averaged).
  Controls (stop if (c1)-(c3) fail) (c1) three existing named mail rows re-embedded through the prep path: cos S / L >= 0.9999 with views_p3, the same
           chunk count, LUAR cos >= 0.999 with pu_p3, 224 profile identical; (c2) tgt_score_ext on the ctx vectors of every existing named unit equals
           tgt_score_ctx (|d| < 1e-6), u_inject of the stored raw LUAR of those rows equals their U view (|d| < 1e-3), re-embedded control rows scored
           through tgt_score_ext within 0.05 of their stored score; (c3) the external idiolect score of the re-embedded control rows equals their
           in-matrix score (|d| < 1e-3) with the same percentile; (c4) a run with NAMED_TAG and no NAMED_EXTRA reproduces the stored *_named outputs.
STAGES (box; MODE=raw|clean selects inputs: raw = production views / LUAR / 224 rows and the 291 query venues, clean = 292's views_p3 / pu_p3 /
        variant_p3 and the cleaned query venues; work dir ~/satoshis_ssd/e2e293/<MODE>)
  setup  queries  disguise  embed  luarq  verif  idio  habits  ranks  control  phase3  satoshi  |  verif_named  idio_named  satoshi_named (clean)
  named_extra_prep (clean, NAMED_EXTRA set)
usage: MODE=clean python 293_prose_phase3.py STAGE"""
import collections, glob, importlib.util, json, math, os, random, re, shutil, sys, time, zlib
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; SSD = Path(os.path.expanduser("~/satoshis_ssd")); MODE = os.environ.get("MODE", "clean")
WD1 = SSD / "e2e291"; WD2 = SSD / "e2e292"; WD = SSD / "e2e293" / MODE; USB = Path("/mnt/usb/satoshis_data/claude_ml"); USTORE = USB / "store"
OUT = ROOT / "analysis/results/prose_e2e"; FI = ROOT / "analysis/results/prose_upgrade/fusion_input/verifier_v4"
QVN = {"raw": {"q": "e2e291q", "g": "e2e291g", "g4": "e2e291g4", "gd": "e2e291gd", "g4d": None},
       "clean": {"q": "e2e293q", "g": "e2e293g", "g4": "e2e293g4", "gd": "e2e293gd", "g4d": "e2e293g4d"}}[MODE]
SPEC = {"tag": "V0p1Unap10_crud_canon_ne", "backend": "backend_minch5.pt", "weights": {"S": 1.7, "L": 0.3, "U": 1.0}, "u": {"model": "LUAR-CRUD", "variant": "canon_ne", "transform": "realnap", "k": 10}}
CHANNELS = ("ver", "comb", "idio", "hab", "up"); CANDS = ("K_ver", "K_comb", "K_idio", "K_hab", "K_up", "K_max", "K_sum", "K_sum2"); M_UNITS = 7637313; C_PRIOR = 0.5


def mod(name, file):
    if name in sys.modules: return sys.modules[name]
    sp = importlib.util.spec_from_file_location(name, HERE / file); m = importlib.util.module_from_spec(sp); sys.modules[name] = m; sp.loader.exec_module(m); return m


def log(*a): print(time.strftime("%H:%M:%S"), *a, flush=True)


def h291(set_="", sfx="", dz="", qv=None):
    """291 as a library, its globals pointed at this run's work dir and query venue"""
    H = mod("h291", "291_prose_e2e.py"); H.WD = WD; H.SET = set_; H.SFX = sfx; H.DZ = dz; H.QV = qv or QVN["q"]; return H


CONFIGS = [("", "", "", "q"), ("g", "_g", "", "g"), ("g4", "_g4", "", "g4"), ("gd", "_g", "_dz", "gd"), ("gd", "_g4", "_dz", "g4d")]   # (SET, SFX, DZ, query venue)


# ---------------------------------------------------------------- setup: work dir, probe files, cleaned query venues, minimum-words rule
def setup():
    WD.mkdir(parents=True, exist_ok=True); (WD / "vec").mkdir(exist_ok=True); (WD / "idio").mkdir(exist_ok=True)
    for f in ("probes.json", "probes_g.json", "probes_g4.json"):
        if not (WD / f).exists(): shutil.copy(WD1 / f, WD / f)
    if not (WD / "vec/cal_fit.json").exists(): shutil.copy(WD1 / "vec/cal_fit.json", WD / "vec/cal_fit.json")
    for f in ("dedup.json", "dedup_g.json", "dedup_g4.json"): shutil.copy(WD1 / f, WD / f)
    if MODE == "raw": log("raw setup: probe files copied"); return
    C = mod("c292", "292_prose_hygiene.py"); sc = C.scan_rows("u"); rep = {}
    for src, dst, pf, df in (("e2e291q", QVN["q"], "probes.json", "dedup.json"), ("e2e291g", QVN["g"], "probes_g.json", "dedup_g.json"), ("e2e291g4", QVN["g4"], "probes_g4.json", "dedup_g4.json")):
        import pyarrow.parquet as pq
        t = pq.read_table(USTORE / src / "part-00.parquet").to_pydict(); want = {src: {(a, int(e)) for a, e in zip(t["author"], t["era"]) if sc.get((src, a, int(e)), (False, 0))[0]}}
        cd = C.p3_docs("u", want); recs = []
        for a, e, d in zip(t["author"], t["era"], t["docs"]): recs.append((a, int(e), cd.get((src, a, int(e)), d) if sc.get((src, a, int(e)), (False, 0))[0] else d))
        C.write_venue(dst, recs); words = {a: sum(len(x.split()) for x in d) for a, e, d in recs}
        PR = json.load(open(WD / pf)); dd = json.load(open(WD / df)); drop = []
        for p in PR:
            r = dd["probes"].get(p["pid"], {})
            if r.get("status") != "ok": continue
            if src == "e2e291q" and not r.get("dropped"): w = sc.get((p["qv"], p["qa"], p["qe"]), (False, None))[1]       # query = the (cleaned) backend / store row
            else: w = words.get(f"{p['pid']}|full")
            r["words_after_cleaning"] = w
            if w is None or w < (3000 if src == "e2e291g4" else 5000): r["status"] = "too short after cleaning"; drop.append(p["pid"])
        json.dump(dd, open(WD / df, "w")); rep[dst] = {"slots": len(recs), "slots_changed": len(cd), "probes_dropped_too_short": drop}
        log(dst, rep[dst])
    json.dump(rep, open(WD / "setup.json", "w"), indent=1)


# ---------------------------------------------------------------- disguise (clean only): 268 btpt on the cleaned G and G4 query text, 291's seed rule
def disguise():
    import pyarrow as pa, pyarrow.parquet as pq
    S8 = mod("s268", "268_synth_disguise.py"); sys.path.insert(0, str(HERE)); import gpu_pick
    for src, dst in ((QVN["g"], QVN["gd"]), (QVN["g4"], QVN["g4d"])):
        t = pq.read_table(USTORE / src / "part-00.parquet").to_pydict(); wins = []; owner = []
        for j, (a, docs) in enumerate(zip(t["author"], t["docs"])):
            tot = 0
            for di, d in enumerate(docs):
                if tot >= 40000: break
                w = d.split()
                for s0 in range(0, len(w), 40): wins.append(" ".join(w[s0:s0 + 40])); owner.append((j, di))
                tot += len(w)
        dev = gpu_pick.pick(2500); t0 = time.time(); de = S8.translate(wins, S8.MODELS / "opus-mt-en-de", dev); bt = S8.translate(de, S8.MODELS / "opus-mt-de-en", dev); log(f"{src}: {len(wins)} windows back-translated ({time.time() - t0:.0f}s)")
        per = collections.defaultdict(lambda: collections.defaultdict(list))
        for (j, di), x in zip(owner, bt): per[j][di].append(x)
        rows = {k: [] for k in ("author", "era", "n_words", "n_docs", "ym_min", "ym_max", "docs")}
        for j, a in enumerate(t["author"]):
            prng = random.Random(zlib.crc32(("dz|" + a).encode())); P = S8.draw_style(prng); docs = [S8.perturb(" ".join(per[j][di]), P, prng) for di in sorted(per[j])]
            for k, x in (("author", a), ("era", t["era"][j]), ("n_words", sum(len(d.split()) for d in docs)), ("n_docs", len(docs)), ("ym_min", ""), ("ym_max", ""), ("docs", docs)): rows[k].append(x)
        od = USTORE / dst; od.mkdir(exist_ok=True); pq.write_table(pa.table(rows), od / "part-00.parquet"); log("disguised", dst, len(rows["author"]))


# ---------------------------------------------------------------- embed (291 embed path) and LUAR of every query slot
def embed():
    for set_, sfx, dz, q in CONFIGS:
        if QVN[q] is None or (WD / f"qY{sfx}{dz}.pt").exists(): continue
        H = h291(set_, sfx, dz, QVN[q]); H.embed(); log("embedded", QVN[q])


def luarq():
    import pyarrow.parquet as pq
    C = mod("c292", "292_prose_hygiene.py")
    for q, v in QVN.items():
        if v is None or (WD / f"luarq_{v}.npz").exists(): continue
        t = pq.read_table(USTORE / v / "part-00.parquet", columns=["author", "era", "docs"]).to_pydict()
        X = C.luar_embed([(f"{v}|{a}|{int(e)}", d) for a, e, d in zip(t["author"], t["era"], t["docs"])]); np.savez(WD / f"luarq_{v}.npz", slots=np.array(t["author"], dtype=object), X=X); log("LUAR query slots", v, len(X))


# ---------------------------------------------------------------- verifier: per-view AS-norm scores (S, L, U) for every probe key and Satoshi
def build_ctx():
    import torch
    R9 = mod("r269", "269_satoshi_rerun.py"); E7 = R9.E7; H = R9.H; ctx, views, f = R9.build(SPEC)
    if MODE == "clean" and (WD2 / "views_p3/unavail_p3.npy").exists():
        un = np.load(WD2 / "views_p3/unavail_p3.npy"); av = ctx.avail.copy(); av[un] = False; ctx.set_avail(av)
    # U-view transform of a raw LUAR vector exactly as build() treats backend rows: realnap, minus the row's group mean, cosine-normalised (add_view)
    X, d, _, _ = E7.load(SPEC["u"]["model"], SPEC["u"]["variant"]); z = np.load(H.PU / f"realnap_{SPEC['u']['model']}_{SPEC['u']['variant']}_k{SPEC['u']['k']}.npz")
    tr = lambda x: (x - ((x - z["mu"]) @ z["U"]) @ z["U"].T).astype(np.float32); Xt = tr(X); g = E7.groups(ctx); real = d & (ctx.venue != "named"); gm = {}
    for gg in np.unique(g):
        src = real & (g == gg); gm[gg] = Xt[src].mean(0) if src.sum() >= 50 else Xt[real].mean(0)
    ctx.u_inject = lambda x, q: torch.nn.functional.normalize(torch.from_numpy(tr(np.asarray(x, np.float32)[None]) - gm[g[q]][None]).float(), dim=1)[0]
    log(f"ctx: rows {len(ctx.venue)} | LUAR done {int(d.sum())} | available {int(ctx.avail.sum())}")
    return ctx, H


def verif():
    import torch
    ctx, H = build_ctx(); DEV = H.DEV; H1 = h291(); V, E, A, n, ident = ctx.venue.astype(str), ctx.era, ctx.author, ctx.n, ctx.ident
    P, C_, M, PRE = H1.masks(V, E, A); BT = V == "btalk"; CR = V == "crypto"; VW = ["S", "L", "U"]; POOLS = H1.POOLS
    fP = H.lin({"S": 1.7, "L": 0.3}); fU = H.lin(SPEC["weights"])
    def score(q, name, pool, coh):
        per, up = ctx.score_one(int(q), name, pool, coh, VW, ("as200",)); s = per["as200"]; return fP(s), fU(s), up
    up_of = {k: np.unique(ident[P[k] & ctx.avail]) for k in POOLS}; np.savez(WD / "vec/pools.npz", **up_of)
    # Satoshi (as 291 verif (a))
    Q = {"list member": [i for i in np.flatnonzero(CR) if A[i] == "satoshi-list"], "own e-mail corpus": [i for i in ctx.named if A[i] == "SATOSHI|email"],
         "own forum corpus": [i for i in ctx.named if A[i] == "SATOSHI|forum"], "forum account": [i for i in np.flatnonzero(BT) if A[i].lower() == "satoshi"]}
    COH = {"list member": CR, "own e-mail corpus": M & (E == 3), "own forum corpus": C_ & (E == 3), "forum account": BT}
    PN = {"CP": "comment sites pre", "MP": "usenet+lists pre", "CRP": "cryptography + cypherpunks lists before Nov 2008", "SOP": "Stack Overflow 2008-12"}
    SK = {"forum account": POOLS, "own e-mail corpus": POOLS, "own forum corpus": ("CRP", "SOP"), "list member": POOLS}
    if not (WD / "vec/satoshi.npz").exists():
        sat = {}
        for ql, pk in SK.items():
            for k in pk:
                sp, su, up = score(Q[ql][0], f"sat|{ql}|{k}", P[k], COH[ql]); sat[f"{ql} -> {PN[k]}"] = sp.cpu().numpy().astype(np.float32); sat[f"{ql} -> {PN[k]}|up"] = su.cpu().numpy().astype(np.float32)
        np.savez(WD / "vec/satoshi.npz", **sat); ctx._pc = {}; torch.cuda.empty_cache(); log("Satoshi vectors", len(sat))
    for set_, sfx, dz, qk in CONFIGS:
        if QVN[qk] is None: continue
        verif_set(ctx, H, H1, set_, sfx, dz, qk, score, P, C_, M, BT, V, E, n, ident, VW, DEV)


def verif_set(ctx, H, H1, set_, sfx, dz, qk, score, P, C_, M, BT, V, E, n, ident, VW, DEV):
    import torch
    gset = set_ in ("g", "gd", "g4"); PR = json.load(open(WD / f"probes{sfx}.json")); dd = json.load(open(WD / f"dedup{sfx}.json"))["probes"]; PR = [p for p in PR if dd[p["pid"]].get("status") == "ok"]
    qY = torch.load(WD / f"qY{sfx}{dz}.pt", weights_only=False); slot = {s: j for j, s in enumerate(qY["slots"])}; LQ = np.load(WD / f"luarq_{QVN[qk]}.npz", allow_pickle=True); lslot = {s: j for j, s in enumerate(LQ["slots"])}
    prow = np.zeros(len(V), bool)
    for p in PR + (json.load(open(WD / "probes.json")) if gset else []): prow[p["rows"]] = True
    def cohort(p):
        if p["typ"] == "M": return "mail3", M & (E == 3) & ~prow
        if p["qv"] in ("btalk", "named_pp"): return "btalk", BT & ~prow
        return p["qv"] + "3", (V == p["qv"]) & (E >= 3) & ~prow
    def tgt_score(cname, q, rows):
        """per-view score of q against the merged profile of `rows`, normalised as score_one normalises a pool entry (cos views: normalised mean)"""
        c = ctx._pc[cname]; out = {}; qi = torch.as_tensor([int(q)], device=DEV); ri = torch.as_tensor(rows, device=DEV); w = torch.from_numpy(n[rows]).to(DEV)
        for k in VW:
            Yk, nk = ctx.views[k]["Y"], ctx.views[k]["nv"]; Mt = ((Yk[ri] * w[:, None]).sum(0) / w.sum())[None]; nt = nk[ri].sum()[None]
            if ctx.views[k]["kind"] == "cos": Mt = torch.nn.functional.normalize(Mt, dim=1)
            Sq = ctx.raw(k, Yk[qi], nk[qi], c[1][k], c[2][k]); qst = H.cstats(Sq[:, c[3]]); x = ctx.raw(k, Yk[qi], nk[qi], Mt, nt); tst = H.cstats(ctx.raw(k, Mt, nt, Yk[c[4]], nk[c[4]]))
            out[k] = float(H.apply_norm(x, qst, tst, "as200")[0, 0])
        return (1.7 * out["S"] + 0.3 * out["L"]) / 2.0, (1.7 * out["S"] + 0.3 * out["L"] + 1.0 * out["U"]) / 3.0
    PR.sort(key=lambda p: cohort(p)[0]); cur = None; t0 = time.time(); done = 0
    for p in PR:
        cn, coh = cohort(p); fn = p["pid"] + dz
        if (WD / f"vec/{fn}.npz").exists(): continue
        if cn != cur: ctx._pc = {}; torch.cuda.empty_cache(); cur = cn
        sl = f"{p['pid']}|full"; q = p["q"]; use = dd[p["pid"]].get("dropped", 0) > 0 or gset
        if use and sl not in slot: continue
        keep = None
        if use:
            keep = {k: (ctx.views[k]["Y"][q].clone(), ctx.views[k]["nv"][q].clone()) for k in VW}; sj = slot[sl]
            for k in "SL": ctx.views[k]["Y"][q] = qY["Y"][k][sj].to(DEV); ctx.views[k]["nv"][q] = float(qY["n"][sj])
            ctx.views["U"]["Y"][q] = ctx.u_inject(LQ["X"][lslot[sl]], q).to(DEV); ctx.views["U"]["nv"][q] = float(qY["n"][sj])
        res = {}; excl = set(p["excl"])
        for k in H1.POOLS:
            sp, su, up = score(q, f"{k}|{cn}", P[k], coh); sp = sp.cpu().numpy().astype(np.float64); su = su.cpu().numpy().astype(np.float64)
            for idn in sorted({int(ident[i]) for i in p["rows"] if P[k][i]}):
                own = [i for i in p["rows"] if P[k][i] and int(ident[i]) == idn and ctx.avail[i]]; j = int(np.searchsorted(up, idn)); rest = [i for i in own if i not in excl]
                if j >= len(up) or up[j] != idn: continue
                if not rest: sp[j] = np.nan; su[j] = np.nan
                elif len(rest) < len(own): sp[j], su[j] = tgt_score(f"{k}|{cn}", q, rest)
            res[k] = sp.astype(np.float32); res[k + "_up"] = su.astype(np.float32)
        if keep:
            for k in VW: ctx.views[k]["Y"][q], ctx.views[k]["nv"][q] = keep[k]
        np.savez(WD / f"vec/{fn}.npz", **res); done += 1
        if done % 100 == 0: log(f"verifier {QVN[qk]} {done} ({time.time() - t0:.0f}s)")
    log(f"verifier {QVN[qk]} done {done} ({time.time() - t0:.0f}s)")


# ---------------------------------------------------------------- idiolect (291 idio, unchanged, on this mode's 224 rows and query venues)
def idio():
    for set_, sfx, dz, qk in CONFIGS:
        if QVN[qk] is None: continue
        H = h291(set_, sfx, dz, QVN[qk]); log("idio", QVN[qk]); H.idio()


# ---------------------------------------------------------------- habits (B)
def habit_inputs():
    """cleaned 163 counts per store row (292 scan), unit table of the universe, population prior PI (188 load() rule)"""
    C = mod("c292", "292_prose_hygiene.py"); R8 = mod("r188", "188_planted_rank.py"); S = R8.S; F = mod("f215", "215_fusion.py")
    keys = []; cnts = []
    for f in sorted(glob.glob(str(WD2 / "scan" / "u_*.npz"))):
        if f.endswith(".tmp.npz"): continue
        ven = Path(f).stem.split("_", 1)[1].rsplit("_part-", 1)[0]
        if ven not in C.U_VENUES: continue
        z = np.load(f, allow_pickle=True); keys += [(ven, str(a), int(e)) for a, e in zip(z["author"], z["era"])]; cnts.append(z["habit"])
    Cn = np.concatenate(cnts).astype(np.float64); NP = S.NP; G = len(S.GRID); hist = np.zeros((NP, G)); a = Cn[:, 1:1 + 2 * NP:2]; b = Cn[:, 2:2 + 2 * NP:2]; t = a + b; fr = a / np.maximum(t, 1)
    for j in range(NP): hist[j] += np.histogram(fr[t[:, j] >= 10, j], np.linspace(0, 1, G + 1))[0]
    PI = hist + 2.0; PI = PI / PI.sum(1, keepdims=True); return keys, Cn, PI, R8, S, F


def habits():
    import pyarrow.parquet as pq
    H1 = h291(); u = H1.Universe(); keys, Cn, PI, R8, S, F = habit_inputs(); rix = {k: i for i, k in enumerate(keys)}
    um = np.full(len(keys), -1, np.int64)
    for i, (v, a, e) in enumerate(keys):
        if v == "named": continue
        x = u.idx.get(F.unit_key(v, a))
        if x is not None and not u.sat[x]: um[i] = x
    ok = um >= 0; UC = np.zeros((u.N, Cn.shape[1])); np.add.at(UC, um[ok], Cn[ok]); has = np.zeros(u.N, bool); has[um[ok]] = True; log(f"habit rows {len(keys)} mapped {int(ok.sum())} | units with counts {int(has.sum())} of {u.N}")
    V, A, E = u.V, u.A, u.E; (WD / "habit").mkdir(exist_ok=True); qcache = {}
    def qcounts(venue, slot):
        if venue not in qcache:
            t = pq.read_table(USTORE / venue / "part-00.parquet", columns=["author", "docs"]).to_pydict(); qcache[venue] = {a: d for a, d in zip(t["author"], t["docs"])}
        d = qcache[venue].get(slot); return None if d is None else np.array(S.count("\n\n".join(d)), np.float64)
    def statistic(qc, UCx, hasx):
        WS, nm = R8.model(qc, PI); L, _ = S.loglr(UCx, WS, PI); cap = R8.variants(L)["capped"]; w = UCx[:, 0]; val = np.full(len(cap), -np.inf)
        for lo, hi in R8.BANDS:
            m = np.flatnonzero(hasx & (w >= lo) & (w < hi))
            if not len(m): continue
            s = np.sort(cap[m]); val[m] = -((len(m) - np.searchsorted(s, cap[m], side="right")) + 1) / len(m)
        return val.astype(np.float32), nm
    jobs = []
    for set_, sfx, dz, qk in CONFIGS:
        if QVN[qk] is None: continue
        PR = json.load(open(WD / f"probes{sfx}.json")); dd = json.load(open(WD / f"dedup{sfx}.json"))["probes"]
        for p in PR:
            if dd[p["pid"]].get("status") == "ok": jobs.append((p, dd[p["pid"]], set_, dz, qk))
    t0 = time.time()
    for j, (p, r, set_, dz, qk) in enumerate(jobs):
        fn = p["pid"] + dz
        if (WD / f"habit/{fn}.npz").exists(): continue
        if set_ == "" and not r.get("dropped"): qi = rix.get((p["qv"], p["qa"], p["qe"])); qc = Cn[qi] if qi is not None else None
        else: qc = qcounts(QVN[qk], f"{p['pid']}|full")
        if qc is None: continue
        t = u.idx[u.F.unit_key(V[p["true_row"]], A[p["true_row"]])]; ex = {(V[i], A[i], int(E[i])) for i in p["excl"]}
        if set_ != "":
            meta = json.load(open(Path(os.environ.get("VDIR", str(SSD / "variant"))) / "rows.json")) if not hasattr(habits, "_meta") else habits._meta; habits._meta = meta
            ex |= {(meta[k][0], meta[k][1], int(meta[k][2])) for k in r.get("excl224", [])}
        ex.add((p["qv"], p["qa"], int(p["qe"])))
        row_t = [rix[k] for k in ex if k in rix and um[rix[k]] == t]; old = UC[t].copy(); UC[t] = old - Cn[row_t].sum(0) if row_t else old
        hasx = has.copy(); hasx[t] = UC[t, 0] > 0; val, nm = statistic(qc, UC, hasx); UC[t] = old
        np.savez(WD / f"habit/{fn}.npz", val=val, markers=nm)
        if j % 100 == 0: log(f"habits {j}/{len(jobs)} ({time.time() - t0:.0f}s)")
    # Satoshi: his cleaned own e-mail + forum corpora (named store rows), summed
    sq = [rix[k] for k in rix if k[0] == "named" and k[1] in ("SATOSHI|email", "SATOSHI|forum")]; qc = Cn[sq].sum(0); val, nm = statistic(qc, UC, has)
    np.savez(WD / "habit/satoshi.npz", val=val, markers=nm, rows=len(sq)); log(f"habits done ({time.time() - t0:.0f}s) | Satoshi rows {len(sq)} words {qc[0]:.0f} markers {nm}")


# ---------------------------------------------------------------- ranks: channels -> order info; pass 2 combinations with the inner (round-1 dev) tables
def up_h1():
    cal = json.load(open(FI / "lr_cal_wl0.3.json")); v10 = json.load(open(FI / "satoshi_v10_wl0.3.json")); H1 = h291()
    cross = sorted(set(cal.get(H1.XV, {}).get("true_scores", []) + cal.get(H1.X2, {}).get("true_scores", []))); return {"cross": cross, "IM": cal[H1.IM]["true_scores"]}, v10


def channels(u, d, fn, H1, hup):
    """per-unit values of the five channels for one probe (higher = closer)"""
    ch = {}; U, _, _ = u.verifier(d, "prod", False); ch["ver"] = U; o, _ = u.idiolect(d, "P1prod"); ch["idio"] = o["v1"]; ch["comb"] = H1.damp(U) * H1.damp(o["v1"])
    vz = np.load(WD / f"vec/{fn}.npz"); Uu = np.ones(u.N)
    for k in H1.POOLS:
        s = vz[k + "_up"].astype(np.float64); tp = hup["IM" if (d["typ"] == "M" and k in ("MP", "CRP")) else "cross"]; lr = H1.lr_vec(s, tp); ok_ = np.isfinite(lr); np.fmax.at(Uu, d["vm"][k][ok_], lr[ok_])
    ch["up"] = Uu; hz = np.load(WD / f"habit/{fn}.npz") if (WD / f"habit/{fn}.npz").exists() else None; ch["hab"] = hz["val"].astype(np.float64) if hz is not None else np.full(u.N, -np.inf)
    return ch


def rank_lr(x, keep, tab, H1):
    """per-unit rank-LR (round-3 table, tie blocks averaged) over the units in `keep`; others 0"""
    idx = np.flatnonzero(keep); v = x[idx]; o = np.argsort(-v, kind="stable"); vals, cnt = np.unique(-v[o], return_counts=True); N = len(idx)
    bl = H1.lr_of_blocks(tab, H1.rle(cnt), N); L = np.zeros(len(x)); L[idx[o]] = np.repeat([b[0] for b in bl], cnt); return L


def combos(ch, keep, inner, H1):
    R = {c: rank_lr(ch[c], keep, inner[c], H1) for c in ("up", "idio", "hab")}; lg = {c: np.log(np.maximum(R[c], 1e-300)) for c in R}
    return {"K_ver": ch["ver"], "K_comb": ch["comb"], "K_idio": ch["idio"], "K_hab": ch["hab"], "K_up": ch["up"], "K_max": np.maximum(np.maximum(R["up"], R["idio"]), R["hab"]),
            "K_sum": lg["up"] + lg["idio"] + lg["hab"], "K_sum2": lg["up"] + lg["idio"]}


def jobs_all():
    J = []
    for set_, sfx, dz, qk in CONFIGS:
        if QVN[qk] is None: continue
        PR = json.load(open(WD / f"probes{sfx}.json")); dd = json.load(open(WD / f"dedup{sfx}.json"))["probes"]
        for p in PR:
            r = dd.get(p["pid"], {})
            if r.get("status") != "ok": continue
            if set_: p["k224s"] = r["k224s"]
            else: p["k224"] = r["k224"]
            J.append((p, p["pid"] + dz, "disguised" if dz else "plain"))
    return J


def ranks():
    H1 = h291(); u = H1.Universe(); hup, v10 = up_h1(); V2, meta, keys = H1.i224_rows(); rowsof = collections.defaultdict(list)
    for j, (v, a, e, w) in enumerate(meta):
        if v != "named": rowsof[u.F.unit_key(v, a)].append(j)
    ddg = {}
    for sfx in ("_g", "_g4"): ddg.update(json.load(open(WD / f"dedup{sfx}.json"))["probes"])
    def words(p, tname):
        if p["cls"] == "g": ex = set(ddg[p["pid"]]["excl224"])
        else: ex = {j for j in rowsof.get(tname, []) if H1.base(meta[j][0]) == H1.base(p["qv"]) and (p["cls"] == "x" or meta[j][2] >= 3)}
        return int(sum(meta[j][3] for j in rowsof.get(tname, []) if j not in ex))
    J = [j for j in jobs_all() if (WD / f"vec/{j[1]}.npz").exists() and (WD / f"idio/{j[1]}.npz").exists()]; t0 = time.time()
    def rec_of(p, fn, var, d):
        cls = ("G_verified" if p.get("link") != "addr" else "G_unverified") if p["cls"] == "g" else p["cls"]
        r = {"pid": p["pid"], "variant": var, "cls": cls, "fold": p["fold"], "fold5": p.get("fold5"), "typ": p["typ"], "link": p.get("link"), "true_words": words(p, u.names[d["t"]])}
        r["band"] = H1.size_band(r["true_words"]); return r
    # pass 1: single channels
    if not (WD / "ranks_p1.jsonl").exists():
        fo = open(WD / "ranks_p1.jsonl", "w")
        for j, (p, fn, var) in enumerate(J):
            d = u.probe(p, fn); ch = channels(u, d, fn, H1, hup); r = rec_of(p, fn, var, d)
            for c in CHANNELS:
                o = H1.order_info(ch[c], d["t"], d["strg"]); x = ch[c][d["strg"]]; top = np.sort(x)[-3:][::-1]; o["top_str"] = [float(v) for v in top]; r[c] = o
            fo.write(json.dumps(r) + "\n")
            if j % 200 == 0: log(f"ranks pass 1 {j}/{len(J)} ({time.time() - t0:.0f}s)")
        fo.close()
    R1 = [json.loads(l) for l in open(WD / "ranks_p1.jsonl")]
    dev = [r for r in R1 if r["variant"] == "plain" and r["cls"] in ("x", "s") and r["fold"] == "dev"]; inner = {c: H1.fit_table(dev, c) for c in CHANNELS}
    json.dump({"note": "inner per-channel rank tables, round-1 dev probes (x + s)", "n": len(dev), "tables": inner}, open(WD / "inner_tables.json", "w"), indent=1)
    # pass 2: combinations
    fo = open(WD / "ranks.jsonl", "w"); byp = {(r["pid"], r["variant"]): r for r in R1}; t0 = time.time()
    for j, (p, fn, var) in enumerate(J):
        d = u.probe(p, fn); ch = channels(u, d, fn, H1, hup); keep = d["strg"].copy(); keep[d["t"]] = True; K = combos(ch, keep, inner, H1); r = dict(byp[(p["pid"], var)])
        for c in CANDS:
            o = H1.order_info(K[c], d["t"], d["strg"]); x = K[c][d["strg"]]; o["top_str"] = [float(v) for v in np.sort(x)[-3:][::-1]]; r[c] = o
        fo.write(json.dumps(r) + "\n")
        if j % 200 == 0: log(f"ranks pass 2 {j}/{len(J)} ({time.time() - t0:.0f}s)")
    fo.close(); satoshi_vectors(u, H1, hup, v10, inner)


def satoshi_vectors(u, H1, hup, v10, inner):
    """Satoshi's per-unit channel values (production keys, max over queries as ranks3) and the candidate orderings"""
    sv = np.load(WD / "vec/satoshi.npz"); si = np.load(WD / "idio/satoshi.npz"); V10 = json.load(open(H1.PROD / "satoshi_v10_wl0.3.json"))
    pool_of = {"comment sites pre": "CP", "usenet+lists pre": "MP", "cryptography + cypherpunks lists before Nov 2008": "CRP", "Stack Overflow 2008-12": "SOP"}; Uv = np.ones(u.N); Uu = np.ones(u.N)
    for k in sv.files:
        if k.endswith("|up"): continue
        pk = pool_of[k.split(" -> ")[1]]
        for tgt, arr, prod in ((Uv, sv[k], True), (Uu, sv[k + "|up"], False)):
            if k.startswith("own e-mail corpus") and pk in ("MP", "CRP"): tp = u.h1["prod"]["IM"] if prod else hup["IM"]
            elif k.startswith("list member") and (V10 if prod else v10).get("null: " + k, {}).get("true_scores"): tp = (V10 if prod else v10)["null: " + k]["true_scores"]
            else: tp = u.h1["prod"]["cross"] if prod else hup["cross"]
            lr = H1.lr_vec(arr.astype(np.float64), tp); ok = np.isfinite(lr); np.fmax.at(tgt, u.vmap[pk][ok], lr[ok])
    v1, _ = H1.idio_rules(si["T_joint"].astype(np.float64), si["bb_joint"].astype(int), u.k0, u.bm0, u.tab["P1prod"]); Ui = np.ones(u.N); ok = np.isfinite(v1); Ui[u.imap[ok]] = v1[ok]
    hz = np.load(WD / "habit/satoshi.npz") if (WD / "habit/satoshi.npz").exists() else None; Uh = hz["val"].astype(np.float64) if hz is not None else np.full(u.N, -np.inf)
    ch = {"ver": Uv, "idio": Ui, "comb": H1.damp(Uv) * H1.damp(Ui), "hab": Uh, "up": Uu}; K = combos(ch, ~u.sat, inner, H1)
    np.savez(WD / "satoshi_orderings.npz", sat=u.sat, **{f"ch_{c}": v for c, v in ch.items()}, **K); json.dump(u.names, open(WD / "names.json", "w")); log("Satoshi orderings saved")


# ---------------------------------------------------------------- positive controls (MODE=raw): 291 vectors, ranks3, phase2c
def control():
    H1 = h291(); out = {}
    # (a) verifier vectors (prod channel) vs 291's
    dif = []; nfile = 0
    for f in sorted(glob.glob(str(WD / "vec/*.npz"))):
        fn = Path(f).stem
        if fn in ("pools", "satoshi") or not (WD1 / f"vec/{fn}.npz").exists(): continue
        a = np.load(f); b = np.load(WD1 / f"vec/{fn}.npz"); nfile += 1
        for k in H1.POOLS:
            x, y = a[k].astype(float), b[k].astype(float); m = np.isfinite(x) & np.isfinite(y); dif.append(float(np.abs(x[m] - y[m]).max()) if m.any() else 0.0)
            if (np.isfinite(x) != np.isfinite(y)).any(): dif.append(float("inf"))
    sa = np.load(WD / "vec/satoshi.npz"); sb = np.load(WD1 / "vec/satoshi.npz"); sd = [float(np.abs(sa[k].astype(float) - sb[k].astype(float)).max()) for k in sb.files]
    out["verifier_vectors"] = {"probe_files": nfile, "max_abs_diff": max(dif) if dif else None, "q99_abs_diff": float(np.quantile(dif, .99)) if dif else None, "satoshi_max_abs_diff": max(sd)}
    # (b) ranks vs ranks3.jsonl / ranks4.jsonl (true rank and N, channels ver <-> ver_prod_nofloor, comb <-> comb_published)
    R = {(r["pid"], r["variant"]): r for r in map(json.loads, open(WD / "ranks.jsonl"))}; mism = collections.Counter(); n = 0
    for f in ("ranks3.jsonl", "ranks4.jsonl"):
        for r0 in map(json.loads, open(WD1 / f)):
            r = R.get((r0["pid"], r0["variant"]))
            if r is None: mism["missing"] += 1; continue
            n += 1
            for a, b in (("ver", "ver_prod_nofloor"), ("comb", "comb_published")):
                if abs(r[a]["rank"] - r0[b]["rank"]) > 1e-9 or r[a]["N"] != r0[b]["N"]: mism[a] += 1
    out["ranks_vs_round3_4"] = {"compared": n, "mismatches": dict(mism)}
    # (c) phase2c tables / slopes recomputed from ranks3.jsonl by this script's evaluation code
    R3 = [json.loads(l) for l in open(WD1 / "ranks3.jsonl")]; ref = json.load(open(OUT / "phase2c.json")); rng = np.random.default_rng(0); cmp = {}
    plain = [r for r in R3 if r["variant"] == "plain"]
    for ch, ch0 in (("ver_prod_nofloor", "ver_prod_nofloor"), ("comb_published", "comb_published")):
        for cls in ("G_verified", "G_unverified", "x", "s"):
            src = [r for r in plain if r["cls"] == cls]; mine = H1.fit_table(src, ch)["P1"]; theirs = ref["channels"][ch0]["curves"][cls]["all"]["P1"]
            ev = evaluate(R3, ch, cls, rng, round3=True); e0 = ref["channels"][ch0]["eval"][cls]
            cmp[f"{ch}|{cls}"] = {"P1_max_abs_diff": float(np.max(np.abs(np.array(mine) - np.array(theirs)))), "slope_mine": ev["slope"], "slope_round3": e0["slope"], "E_H0_mine": ev["E_H0_true_present"], "E_H0_round3": e0["E_H0"]}
    out["phase2c"] = cmp; ok = (out["verifier_vectors"]["max_abs_diff"] or 0) < 1e-3 and not mism and all(v["P1_max_abs_diff"] < 1e-12 and abs(v["slope_mine"][0] - v["slope_round3"][0]) < 1e-6 for v in cmp.values())
    out["reproduced"] = bool(ok); json.dump(out, open(OUT / "phase3_controls.json", "w"), indent=1); log("CONTROL", json.dumps(out)[:3000])


# ---------------------------------------------------------------- evaluation (round-3 method + true-absent E_H0)
def eval_rows(recs_tabs, ch, H1):
    E0 = []; Et = []; rows = []; pred = np.zeros(8); obs = np.zeros(8); lts = []
    for r, tab in recs_tabs:
        o = r[ch]; N = o["N"]; lt, vals, cnt, e0 = H1.eval_probe(tab, r, ch); Et.append(e0); lts.append(lt)
        c = np.repeat([b[0] for b in o["blocks"]], [b[1] for b in o["blocks"]]).astype(int); c[o["block"]] -= 1; c = c[c > 0]; bl0 = H1.lr_of_blocks(tab, H1.rle(c), N - 1)
        E0.append(sum(L_ * c_ for L_, c_ in bl0) / (N - 1))
        uv, inv = np.unique(np.round(np.log10(np.maximum(vals, 1e-300)), 6), return_inverse=True); cc = np.bincount(inv, weights=cnt)
        rows.append((np.r_[uv * math.log(10), math.log(max(lt, 1e-300))], np.r_[cc, 1.0], np.r_[np.zeros(len(uv)), 1.0], np.full(len(uv) + 1, -math.log(N))))
        pred += np.array(tab["P1"]); obs[H1.bin_of(o["rank"], N)] += 1
    return E0, Et, rows, pred, obs, lts


def evaluate(R, ch, cls, rng, round3=False, variant="plain", fitcls=None):
    """class `cls` evaluated as round 3 (G cross-fitted by fold5, x / s dev -> test; size-band strata with class fallback); disguised probes use the plain tables"""
    from scipy.stats import chi2
    H1 = h291(); plain = [r for r in R if r["variant"] == "plain"]; target = [r for r in R if r["variant"] == variant]; fitcls = fitcls or cls
    def incls(r, c): return (r["cls"] == c) if c != "G_pooled" else r["cls"].startswith("G")
    def stratum(recs, band):
        s = [r for r in recs if r["band"] == band]; return s if len(s) >= 10 else recs
    ev = []
    if cls.startswith("G"):
        for r in [r for r in target if incls(r, cls)]: ev.append((r, H1.fit_table(stratum([q for q in plain if incls(q, fitcls) and q["fold5"] != r["fold5"]], r["band"]), ch)))
    else:
        fit = [q for q in plain if q["cls"] == cls and q["fold"] == "dev"]
        for r in [r for r in target if r["cls"] == cls and r["fold"] == "test"]: ev.append((r, H1.fit_table(stratum(fit, r["band"]), ch)))
    if not ev: return None
    E0, Et, rows, pred, obs, lts = eval_rows(ev, ch, H1); th = H1.logit_fit(rows); bs = np.array([H1.logit_fit(rows, np.bincount(rng.integers(0, len(rows), len(rows)), minlength=len(rows)), th) for _ in range(H1.NBOOT_LOGIT)])
    e = H1.boot_ci(E0, rng); et = H1.boot_ci(Et, rng); sl = [float(th[1]), float(np.quantile(bs[:, 1], .025)), float(np.quantile(bs[:, 1], .975))]
    pois = [{"bin": H1.BINS[i], "pred": float(pred[i]), "obs": int(obs[i]), "in_95": bool(chi2.ppf(0.025, 2 * obs[i]) / 2 <= pred[i] <= chi2.ppf(0.975, 2 * obs[i] + 2) / 2) if obs[i] > 0 else bool(pred[i] <= 3.69)} for i in range(8)]
    rk = [r[ch]["rank"] for r, _ in ev]; Ns = [r[ch]["N"] for r, _ in ev]
    return {"probes": len(ev), "E_H0_true_absent": e, "E_H0_true_present": et, "slope": sl, "intercept": float(th[0]), "bins": pois,
            "recall": {"top1": float(np.mean([x <= 1 for x in rk])), "top10": float(np.mean([x <= 10 for x in rk])), "top1pct": float(np.mean([x <= 0.01 * N for x, N in zip(rk, Ns)]))},
            "true_log10LR_q10_q50_q90": [float(x) for x in np.quantile(np.log10(np.maximum(lts, 1e-300)), [.1, .5, .9])],
            "gates": {"G1_true_absent": bool(e[1] - 1e-4 <= 1 <= e[2] + 1e-4 and 0.85 <= e[1] and e[2] <= 1.15), "G2_slope": bool(sl[1] <= 1 <= sl[2]), "G3_bins": all(b["in_95"] for b in pois if b["pred"] >= 5)}}


def recall_score(recs, c):
    if not recs: return -1.0
    return float(np.mean([np.mean([r[c]["rank"] <= 1 for r in recs]), np.mean([r[c]["rank"] <= 10 for r in recs]), np.mean([r[c]["rank"] <= 0.01 * r[c]["N"] for r in recs])]))


def choose(recs):
    sc = {c: recall_score(recs, c) for c in CANDS}; best = max(CANDS, key=lambda c: (round(sc[c], 12), -CANDS.index(c))); return best, sc


def phase3():
    H1 = h291(); R = [json.loads(l) for l in open(WD / "ranks.jsonl")]; rng = np.random.default_rng(0); plain = [r for r in R if r["variant"] == "plain"]
    G = [r for r in plain if r["cls"].startswith("G")]; out = {"mode": MODE, "design": "293 docstring (pre-registration 28 Nov 2026 ~16:25)", "counts": dict(collections.Counter(f"{r['cls']}/{r['variant']}" for r in R))}
    # choice: G cross-fitted (other four folds, G pooled), overall on all G pooled; x / s on dev
    out["choice"] = {"G_all": choose(G), "G_per_fold": {f: choose([r for r in G if r["fold5"] != f]) for f in range(5)},
                     "x_dev": choose([r for r in plain if r["cls"] == "x" and r["fold"] == "dev"]), "s_dev": choose([r for r in plain if r["cls"] == "s" and r["fold"] == "dev"])}
    chosen = out["choice"]["G_all"][0]; out["chosen"] = chosen; log("CHOICE", json.dumps(out["choice"])[:1500])
    # cross-fitted chosen ordering for G: each probe evaluated under the candidate chosen without its fold -> a virtual channel 'K_cf'
    for r in R:
        if r["cls"].startswith("G"): r["K_cf"] = r[out["choice"]["G_per_fold"][r["fold5"]][0]]
        else: r["K_cf"] = r[out["choice"]["x_dev" if r["cls"] == "x" else "s_dev"][0]]
    out["eval"] = {}
    for c in ("K_cf",) + CANDS:
        for cls in ("G_verified", "G_pooled", "G_unverified", "x", "s"):
            for var in (("plain", "disguised") if cls.startswith("G") else ("plain",)):
                e = evaluate(R, c, cls, rng, variant=var)
                if e: out["eval"][f"{c}|{cls}|{var}"] = e; log(f"EVAL {c:7s} {cls:12s} {var:9s} n {e['probes']:4d} recall {e['recall']} E0 {np.round(e['E_H0_true_absent'], 3).tolist()} slope {np.round(e['slope'], 2).tolist()} gates {e['gates']}")
    out["curves"] = {}
    for c in (chosen, "K_ver", "K_comb", "K_up"):
        ver = [r for r in plain if r["cls"] == "G_verified"]; dz = [r for r in R if r["variant"] == "disguised" and r["cls"] == "G_verified"]; dzp = [r for r in R if r["variant"] == "disguised" and r["cls"].startswith("G")]
        out["curves"][c] = {"G_verified": H1.fit_table(ver, c), "G_pooled": H1.fit_table(G, c), "G_verified_disguised": H1.fit_table(dz, c), "G_pooled_disguised": H1.fit_table(dzp, c)}
    out["passes"] = {cls: all(out["eval"].get(f"K_cf|{cls}|plain", {}).get("gates", {"x": False}).values()) for cls in ("G_verified", "G_pooled", "x", "s")}
    json.dump(out, open(OUT / f"phase3_{MODE}.json", "w"), indent=1, default=float); log("PASSES", out["passes"])


# ---------------------------------------------------------------- Satoshi (read-only) and the shadow fusion
def satoshi():
    H1 = h291(); ph = json.load(open(OUT / f"phase3_{MODE}.json")); Z = np.load(WD / "satoshi_orderings.npz"); names = json.load(open(WD / "names.json")); sat = Z["sat"]
    rk = json.load(open(ROOT / "research/ranking/ranking_private.json"))["candidates"]; lid = {c.get("private_unit"): (c.get("codename"), c.get("rank")) for c in rk if c.get("private_unit")}
    res = {"mode": MODE, "prior_C": C_PRIOR, "M": M_UNITS, "chosen": ph["chosen"], "variants": {}}
    def pmin(a, b): return {"density": list(np.minimum(np.array(a["density"]), np.array(b["density"]))), "P1": None}
    for c in dict.fromkeys([ph["chosen"], "K_ver", "K_comb", "K_up"]):
        cv = ph["curves"][c]
        for vn, tab in (("G_verified", cv["G_verified"]), ("G_pooled", cv["G_pooled"]), ("min_with_disguise", pmin(cv["G_verified"], cv["G_verified_disguised"]))):
            L, N = H1.lr_by_rank_vector(Z[c], tab, sat); o = np.argsort(-L)[:25]; tot = L[~sat].sum() + (M_UNITS - N); post = (C_PRIOR / M_UNITS) * L / ((C_PRIOR / M_UNITS) * tot + 1 - C_PRIOR)
            res["variants"][f"{c}|{vn}"] = {"N": int(N), "LR_rank1": float(L[o[0]]), "posterior_rank1": float(post[o[0]]),
                                            "top25": [{"rank": i + 1, "unit": names[j], "codename": (lid.get(names[j]) or (None,))[0], "published_rank": (lid.get(names[j]) or (None, None))[1], "LR": float(L[j]), "posterior": float(post[j])} for i, j in enumerate(o)]}
            log(f"SATOSHI {c} {vn}: LR(1) {L[o[0]]:.1f} post {post[o[0]]:.2e} | top 5 {[(x['codename'] or '-', round(x['LR'], 1)) for x in res['variants'][f'{c}|{vn}']['top25'][:5]]}")
    json.dump(res, open(OUT / f"phase3_satoshi_top25_{MODE}.private.json", "w"), indent=1); pub = json.loads(json.dumps(res))
    for v in pub["variants"].values():
        for x in v["top25"]: x["unit"] = x["codename"] or f"unlisted-{x['unit'].split('|')[0]}-{x['rank']}"
    json.dump(pub, open(OUT / f"phase3_satoshi_top25_{MODE}.json", "w"), indent=1)
    # shadow 215 fusion: prose family = damp(rank LR of the chosen ordering, G verified)
    F = mod("f215", "215_fusion.py"); z = np.load(F.FU / "units.npz", allow_pickle=True); un = list(z["names"]); Rf = {f: z[f].copy() for f in F.FAMS}
    L, N = H1.lr_by_rank_vector(Z[ph["chosen"]], ph["curves"][ph["chosen"]]["G_verified"], sat); lm = {n_: float(L[i]) for i, n_ in enumerate(names) if not sat[i]}
    persons = json.load(open(F.FU / "named.json")).get("persons", {}) if (F.FU / "named.json").exists() else {}
    newp = np.array([max([lm.get(m, 1.0) for m in persons.get(str(n_)[7:], [])] + [1.0]) if str(n_).startswith("person|") else lm.get(str(n_), 1.0) for n_ in un])
    Rf["prose"] = newp; Lf = F.effective(Rf, F.P); lg = sum(np.log(Lf[f]) for f in F.FAMS); post, pnone = F.posterior(lg, F.P["C"]); oo = np.argsort(-lg)[:25]
    top = [{"rank": i + 1, "unit": (lid.get(str(un[j])) or (None,))[0] or f"unlisted-{str(un[j]).split('|')[0]}-{i + 1}", "published_rank": (lid.get(str(un[j])) or (None, None))[1], "log10_LR": float(lg[j] / math.log(10)), "posterior": float(post[j])} for i, j in enumerate(oo)]
    json.dump({"note": f"READ-ONLY shadow (phase 3, {MODE}): 215 families, prose family = damp(rank LR of {ph['chosen']}, G verified); no 227 / 240; not published", "p_none": float(pnone), "top25": top},
              open(OUT / f"phase3_shadow_fusion_{MODE}.json", "w"), indent=1)
    log(f"SHADOW: p_none {pnone:.4f} top {[(t['unit'], round(t['log10_LR'], 2)) for t in top[:8]]}")


# ---------------------------------------------------------------- named candidates as extra units (pre-registration 29 Nov 2026 ~15:50, docstring)
NAMED_ALIAS = {"mike_hearn_pre2009": "mike_hearn"}; NAMED_MAIL = ("email", "essay", "x"); _SLUGS = {}


def named_slugs():
    if not _SLUGS:
        _SLUGS["nc"] = set(json.load(open(ROOT / "analysis/results/fusion/named_candidates.json"))["candidates"])
        _SLUGS["pe"] = set(json.load(open(SSD / "fusion/named.json")).get("persons", {}))
    return _SLUGS["nc"], _SLUGS["pe"]


def named_take(author, era):
    """a named-venue row added as (part of) a named unit: 'cand:<slug>|<genre>', era <= 2, slug a named candidate / person, not a un7_* lead copy"""
    a = str(author)
    if not a.startswith("cand:") or int(era) > 2 or "|" not in a: return False
    slug = a[5:].split("|")[0]
    if slug.startswith("un7_"): return False
    nc, pe = named_slugs(); s = NAMED_ALIAS.get(slug, slug); return s in nc or s in pe


def named_slug_of(unit): s = unit.split("|")[1][5:]; return NAMED_ALIAS.get(s, s)


# ---------------------------------------------------------------- extra named rows (pre-registration 29 Nov 2026 ~17:00, docstring)
NX_VENUE = os.environ.get("NAMED_EXTRA", ""); NTAG = os.environ.get("NAMED_TAG", ""); NXD = WD / "named_extra"


def named_take_extra(author, era):
    a = str(author)
    return a.startswith("cand:") and "|" in a and int(era) <= 2 and not a[5:].startswith("un7_")


def tgt_score_ext(ctx, H, cname, q, Yr, nr, w):
    """tgt_score_ctx's arithmetic for rows given as vectors: Yr[k] (m, d) tensors on DEV in the view's dtype, nr[k] (m,) per-view counts, w (m,) weights"""
    import torch
    c = ctx._pc[cname]; out = {}; qi = torch.as_tensor([int(q)], device=H.DEV)
    for k in ("S", "L", "U"):
        Yk, nk = ctx.views[k]["Y"], ctx.views[k]["nv"]; Mt = ((Yr[k] * w[:, None]).sum(0) / w.sum())[None]; nt = nr[k].sum()[None]
        if ctx.views[k]["kind"] == "cos": Mt = torch.nn.functional.normalize(Mt, dim=1)
        Sq = ctx.raw(k, Yk[qi], nk[qi], c[1][k], c[2][k]); qst = H.cstats(Sq[:, c[3]]); x = ctx.raw(k, Yk[qi], nk[qi], Mt, nt); tst = H.cstats(ctx.raw(k, Mt, nt, Yk[c[4]], nk[c[4]]))
        out[k] = float(H.apply_norm(x, qst, tst, "as200")[0, 0])
    return (1.7 * out["S"] + 0.3 * out["L"]) / 2.0, (1.7 * out["S"] + 0.3 * out["L"] + 1.0 * out["U"]) / 3.0


def named_extra_prep():
    """vectors of the extra rows (and of three existing named mail rows as control (c1)) through the unchanged 292 code paths"""
    assert MODE == "clean" and NX_VENUE
    import pyarrow.parquet as pq, torch
    C = mod("c292", "292_prose_hygiene.py"); V2 = mod("v224", "224_variant_profile.py"); NXD.mkdir(parents=True, exist_ok=True)
    rows = []
    for f in sorted(glob.glob(str(USTORE / NX_VENUE / "*.parquet"))):
        t = pq.read_table(f, columns=["author", "era", "docs"]).to_pydict(); rows += [(a, int(e), list(d)) for a, e, d in zip(t["author"], t["era"], t["docs"]) if named_take_extra(a, e)]
    Z = torch.load(C.VP3 / "backend_minch5.pt", weights_only=False); BV = np.asarray(Z["venue"]).astype(str); BA = [str(x) for x in Z["author"]]; BE = np.asarray(Z["era"]).astype(int)
    brow = {(BV[i], BA[i], int(BE[i])): i for i in range(len(BV))}
    ctl = sorted(k for k in brow if k[0] == "named" and named_take(k[1], k[2]) and k[1].split("|")[-1] in NAMED_MAIL)[:3]
    scu, scs = C.scan_rows("u"), C.scan_rows("s"); dcu, dcs = {}, {}
    for (v, a, e) in ctl:
        w = {v: {(a, e)}}
        dcu.update(C.p3_docs("u", w) if scu.get((v, a, e), (False, 0))[0] else C.orig_docs(USTORE, w)); dcs.update(C.p3_docs("s", w) if scs.get((v, a, e), (False, 0))[0] else C.orig_docs(C.SSTORE, w))
    log(f"extra rows {[(a, e, sum(len(x.split()) for x in d)) for a, e, d in rows]} | control rows {ctl}")
    allr = [("x", a, e, d) for a, e, d in rows] + [("c", a, e, dcu[("named", a, e)]) for _, a, e in ctl]
    X = C.luar_embed([(f"named|{a}|{e}", d) for _, a, e, d in allr]).astype(np.float16); log("LUAR done", X.shape)
    xv, cv = NX_VENUE, NX_VENUE + "_ctl"; C.write_venue(cv, [(a, e, d) for s, a, e, d in allr if s == "c"])          # control rows: own copy of their cleaned docs
    vd = NXD / "views"; C.embed141([xv, cv], vd); emb = {}
    for ven in (xv, cv):
        meta = json.load(open(vd / ven / "slots.json")); meta, nch, Y = C.project(vd, ven, [C.group_of("named", a) for a, _, _ in meta])
        for j, (a, e, _) in enumerate(meta): emb[(ven, a, int(e))] = ({k: Y[k][j].to(Z["Y"][k].dtype).float().numpy() for k in "SL"}, float(nch[j]))
    i224 = {}
    for s, a, e, d in allr:
        n0 = sum(len(x.split()) for x in (dcs[("named", a, e)] if s == "c" else d))
        if n0 < 800: continue                                                           # 224's named-row minimum (before CAP)
        _, n, ii, cc = C._i224_job([(0, "named", a, e, dcs[("named", a, e)] if s == "c" else d)])[0]; i224[(s, a, e)] = (n, ii, cc)
    def pack(sel, ven):
        rr = [(j, a, e) for j, (s, a, e, d) in enumerate(allr) if s == sel]; out = {"author": np.array([a for _, a, _ in rr], dtype=object), "era": np.array([e for _, _, e in rr])}
        out["luar"] = X[[j for j, _, _ in rr]]
        for k in "SL": out[k] = np.stack([emb[(ven, a, e)][0][k] if (ven, a, e) in emb else np.full(Z["Y"][k].shape[1], np.nan, np.float32) for _, a, e in rr])
        out["n_chunks"] = np.array([emb[(ven, a, e)][1] if (ven, a, e) in emb else 0.0 for _, a, e in rr], np.float32)
        out["n224"] = np.array([i224[(sel, a, e)][0] if (sel, a, e) in i224 else -1 for _, a, e in rr]); ptr = [0]; ix = []; ct = []
        for _, a, e in rr:
            n, ii, cc = i224.get((sel, a, e), (0, np.zeros(0, np.uint32), np.zeros(0, np.uint16))); ix.append(ii); ct.append(cc); ptr.append(ptr[-1] + len(ii))
        out["i224_ptr"] = np.array(ptr, np.int64); out["i224_idx"] = np.concatenate(ix).astype(np.uint32); out["i224_cnt"] = np.concatenate(ct).astype(np.uint16)
        out["words"] = np.array([sum(len(x.split()) for x in d) for s, a, e, d in allr if s == sel]); return out
    PX = pack("x", xv); PC = pack("c", cv); np.savez(NXD / f"{NX_VENUE}.npz", **PX); np.savez(NXD / f"{NX_VENUE}_ctl.npz", **PC)
    # control (c1)
    LU = np.load(C.PUP3 / "luar" / f"{C.MODEL}_{C.VARIANT}.full.npy", mmap_mode="r"); m224 = json.load(open(C.VDP3 / "rows.json")); r224 = {(m[0], m[1], int(m[2])): j for j, m in enumerate(m224)}
    Zp = np.load(C.VDP3 / "profiles.npz"); Zp = {k: Zp[k] for k in ("indptr", "indices", "data")}; res = []
    for j, (a, e) in enumerate(zip(PC["author"], PC["era"])):
        i = brow[("named", a, int(e))]; r = {"row": f"{a}|{int(e)}"}
        for k in "SL": y = PC[k][j]; z = Z["Y"][k][i].float().numpy(); r[f"cos_{k}"] = float(y @ z / (np.linalg.norm(y) * np.linalg.norm(z) + 1e-12))
        r["n_chunks"] = [float(PC["n_chunks"][j]), float(Z["n"][i])]; lu = LU[i].astype(np.float32); x = PC["luar"][j].astype(np.float32); r["cos_luar"] = float(x @ lu / (np.linalg.norm(x) * np.linalg.norm(lu) + 1e-12))
        q = r224.get(("named", a, int(e)))
        if q is not None:
            s0, s1 = Zp["indptr"][q], Zp["indptr"][q + 1]; o0 = np.argsort(Zp["indices"][s0:s1]); o1 = np.argsort(PC["i224_idx"][PC["i224_ptr"][j]:PC["i224_ptr"][j + 1]])
            r["i224_identical"] = bool(np.array_equal(Zp["indices"][s0:s1][o0], PC["i224_idx"][PC["i224_ptr"][j]:PC["i224_ptr"][j + 1]][o1]) and np.array_equal(Zp["data"][s0:s1][o0], PC["i224_cnt"][PC["i224_ptr"][j]:PC["i224_ptr"][j + 1]][o1]) and int(m224[q][3]) == int(PC["n224"][j]))
        res.append(r)
    ok = all(r["cos_S"] >= 0.9999 and r["cos_L"] >= 0.9999 and r["n_chunks"][0] == r["n_chunks"][1] and r["cos_luar"] >= 0.999 and r.get("i224_identical", False) for r in res)
    ex = [{"row": f"{a}|{int(e)}", "words": int(w), "n_chunks": float(n), "n224": int(m), "luar_nonzero": bool(np.abs(l.astype(np.float32)).sum() > 0)} for a, e, w, n, m, l in zip(PX["author"], PX["era"], PX["words"], PX["n_chunks"], PX["n224"], PX["luar"])]
    js = {"venue": NX_VENUE, "extra_rows": ex, "control_c1": res, "passed_c1": bool(ok)}; json.dump(js, open(NXD / f"prep_{NX_VENUE}.json", "w"), indent=1); log("CONTROL named_extra_prep", json.dumps(js))
    if not ok: sys.exit("named_extra_prep control (c1) failed -> stop")


def load_extra(which=""):
    """the prep arrays of the extra rows ('' ) or of the control rows ('_ctl'); None without NAMED_EXTRA"""
    if not NX_VENUE: return None
    return dict(np.load(NXD / f"{NX_VENUE}{which}.npz", allow_pickle=True))


def tgt_score_ctx(ctx, H, cname, q, rows):
    """verif_set's tgt_score: q against the merged profile of `rows`, normalised as score_one normalises a pool entry of cache `cname`"""
    import torch
    DEV = H.DEV; c = ctx._pc[cname]; out = {}; qi = torch.as_tensor([int(q)], device=DEV); ri = torch.as_tensor(rows, device=DEV); w = torch.from_numpy(np.asarray(ctx.n)[rows]).to(DEV)
    for k in ("S", "L", "U"):
        Yk, nk = ctx.views[k]["Y"], ctx.views[k]["nv"]; Mt = ((Yk[ri] * w[:, None]).sum(0) / w.sum())[None]; nt = nk[ri].sum()[None]
        if ctx.views[k]["kind"] == "cos": Mt = torch.nn.functional.normalize(Mt, dim=1)
        Sq = ctx.raw(k, Yk[qi], nk[qi], c[1][k], c[2][k]); qst = H.cstats(Sq[:, c[3]]); x = ctx.raw(k, Yk[qi], nk[qi], Mt, nt); tst = H.cstats(ctx.raw(k, Mt, nt, Yk[c[4]], nk[c[4]]))
        out[k] = float(H.apply_norm(x, qst, tst, "as200")[0, 0])
    return (1.7 * out["S"] + 0.3 * out["L"]) / 2.0, (1.7 * out["S"] + 0.3 * out["L"] + 1.0 * out["U"]) / 3.0


def verif_named():
    assert MODE == "clean"
    import torch
    ctx, H = build_ctx(); H1 = h291(); V, E, A, n, ident = ctx.venue.astype(str), ctx.era, ctx.author, ctx.n, ctx.ident
    P, C_, M, PRE = H1.masks(V, E, A); BT = V == "btalk"; CR = V == "crypto"; VW = ["S", "L", "U"]; fP = H.lin({"S": 1.7, "L": 0.3}); fU = H.lin(SPEC["weights"])
    rows = collections.defaultdict(list); skipped = []
    for i in np.flatnonzero(V == "named"):
        if not named_take(A[i], E[i]): continue
        if ctx.avail[i]: rows["named|" + str(A[i])].append(int(i))
        else: skipped.append(f"{A[i]}|{int(E[i])}")
    # extra rows (pre-registration ~17:00): external vectors; >= 2 chunks (142 named rule) and a LUAR vector
    PX = load_extra(); PCt = load_extra("_ctl"); xrows = collections.defaultdict(list); xskip = []; g = mod("r269", "269_satoshi_rerun.py").E7.groups(ctx); C2 = mod("c292", "292_prose_hygiene.py")
    if PX is not None:
        for j, (a, e) in enumerate(zip(PX["author"], PX["era"])):
            if named_take_extra(a, e) and PX["n_chunks"][j] >= 2 and np.isfinite(PX["S"][j]).all() and np.abs(PX["luar"][j].astype(np.float32)).sum() > 0: xrows["named|" + str(a)].append(j)
            else: xskip.append(f"{a}|{int(e)}")
        assert not (set(xrows) & set(rows)), "extra unit already a named unit"
    def qref_of(a):                                                                     # a named row of the same centring group (u_inject uses the group of q)
        gg = C2.group_of("named", str(a)); return int(next(i for i in ctx.named if g[i] == gg))
    def ext_tensors(P_, idx):
        Yr = {k: torch.from_numpy(P_[k][idx].astype(np.float32)).to(H.DEV).to(ctx.views[k]["Y"].dtype) for k in "SL"}
        Yr["U"] = torch.stack([ctx.u_inject(P_["luar"][j].astype(np.float32), qref_of(P_["author"][j])) for j in idx]).to(H.DEV).to(ctx.views["U"]["Y"].dtype)
        nr = {k: torch.as_tensor(P_["n_chunks"][idx].astype(np.float64)).to(H.DEV).to(ctx.views[k]["nv"].dtype) for k in ("S", "L", "U")}
        w = torch.from_numpy(P_["n_chunks"][idx].astype(np.asarray(n).dtype)).to(H.DEV); return Yr, nr, w
    XT = {u_: ext_tensors(PX, jj) for u_, jj in xrows.items()}
    units = sorted(set(rows) | set(xrows)); key_of = {u_: ("MP" if u_.split("|")[-1] in NAMED_MAIL else "CP") for u_ in units}
    log(f"named units (verifier rows): {len(units)} | rows {sum(map(len, rows.values()))} | unavailable rows skipped {skipped} | extra units {sorted(xrows)} skipped {xskip}")
    ctl2 = {"ext_equals_ctx_max_abs": 0.0, "u_inject_max_abs": None, "reembedded_ctl_max_abs": {}}
    if PCt is not None:                                                                 # (c2) u_inject of the stored raw LUAR of the control rows = their U view
        Xraw, _, _, _ = mod("r269", "269_satoshi_rerun.py").E7.load(SPEC["u"]["model"], SPEC["u"]["variant"]); key = {(str(A[i]), int(E[i])): int(i) for i in ctx.named}
        cidx = [key[(str(a), int(e))] for a, e in zip(PCt["author"], PCt["era"])]
        ctl2["u_inject_max_abs"] = float(max(float((ctx.u_inject(Xraw[i], i).to(H.DEV).float() - ctx.views["U"]["Y"][i].float()).abs().max()) for i in cidx)); del Xraw
        CT = {j: ext_tensors(PCt, [j]) for j in range(len(cidx))}
    Q = {"list member": [i for i in np.flatnonzero(CR) if A[i] == "satoshi-list"], "own e-mail corpus": [i for i in ctx.named if A[i] == "SATOSHI|email"],
         "own forum corpus": [i for i in ctx.named if A[i] == "SATOSHI|forum"], "forum account": [i for i in np.flatnonzero(BT) if A[i].lower() == "satoshi"]}
    COH = {"list member": CR, "own e-mail corpus": M & (E == 3), "own forum corpus": C_ & (E == 3), "forum account": BT}
    PN = {"CP": "comment sites pre", "MP": "usenet+lists pre", "CRP": "cryptography + cypherpunks lists before Nov 2008", "SOP": "Stack Overflow 2008-12"}
    SK = {"forum account": H1.POOLS, "own e-mail corpus": H1.POOLS, "own forum corpus": ("CRP", "SOP"), "list member": H1.POOLS}
    sv = np.load(WD / "vec/satoshi.npz"); out = {}; ctl = {"vectors": {}, "tgt_single_row": {}}; rng = np.random.default_rng(0)
    for ql, pk in SK.items():
        for k in pk:
            cname = f"sat|{ql}|{k}"; per, up = ctx.score_one(int(Q[ql][0]), cname, P[k], COH[ql], VW, ("as200",)); s = per["as200"]
            sp = fP(s).cpu().numpy().astype(np.float32); su = fU(s).cpu().numpy().astype(np.float32); lab = f"{ql} -> {PN[k]}"
            ctl["vectors"][lab] = [float(np.nanmax(np.abs(sp.astype(float) - sv[lab].astype(float)))), float(np.nanmax(np.abs(su.astype(float) - sv[lab + "|up"].astype(float))))]
            # scorer control: single-row identities of this pool scored through tgt_score must give their pool score
            pm = P[k] & ctx.avail; cnt = collections.Counter(ident[pm].tolist()); single = [x for x in up if cnt.get(int(x)) == 1]; dd_ = []
            for x in rng.choice(single, min(5, len(single)), replace=False):
                r_ = int(np.flatnonzero(pm & (ident == x))[0]); j = int(np.searchsorted(up, x)); a_, b_ = tgt_score_ctx(ctx, H, cname, Q[ql][0], [r_]); dd_ += [abs(a_ - float(sp[j])), abs(b_ - float(su[j]))]
            ctl["tgt_single_row"][lab] = float(max(dd_)) if dd_ else None
            vp = np.full(len(units), np.nan); vu = np.full(len(units), np.nan)
            for j, u_ in enumerate(units):
                if key_of[u_] != k: continue
                if u_ in rows:
                    vp[j], vu[j] = tgt_score_ctx(ctx, H, cname, Q[ql][0], rows[u_])
                    if PX is not None:                                                  # (c2) the external scorer on the ctx vectors of this unit = tgt_score_ctx
                        ri = torch.as_tensor(rows[u_], device=H.DEV); ee = tgt_score_ext(ctx, H, cname, Q[ql][0], {v_: ctx.views[v_]["Y"][ri] for v_ in VW}, {v_: ctx.views[v_]["nv"][ri] for v_ in VW}, torch.from_numpy(n[rows[u_]]).to(H.DEV))
                        ctl2["ext_equals_ctx_max_abs"] = max(ctl2["ext_equals_ctx_max_abs"], abs(ee[0] - vp[j]), abs(ee[1] - vu[j]))
                else: vp[j], vu[j] = tgt_score_ext(ctx, H, cname, Q[ql][0], *XT[u_])
            if PCt is not None and k == "MP":                                           # (c2) re-embedded control rows vs their stored rows
                for jj, i in enumerate(cidx):
                    a0, b0 = tgt_score_ctx(ctx, H, cname, Q[ql][0], [i]); a1, b1 = tgt_score_ext(ctx, H, cname, Q[ql][0], *CT[jj]); ctl2["reembedded_ctl_max_abs"][f"{lab}|{A[i]}|{int(E[i])}"] = max(abs(a1 - a0), abs(b1 - b0))
            out[lab] = vp; out[lab + "|up"] = vu; log(f"named {lab}: control vec {ctl['vectors'][lab]} tgt {ctl['tgt_single_row'][lab]} | named scored {int(np.isfinite(vu).sum())}")
            ctx._pc = {}; torch.cuda.empty_cache()
    ok = all(max(v) < 1e-3 for v in ctl["vectors"].values()) and all(v is None or v < 1e-3 for v in ctl["tgt_single_row"].values())
    if PX is not None:
        ctl["extra_c2"] = ctl2; ok = ok and ctl2["ext_equals_ctx_max_abs"] < 1e-6 and (ctl2["u_inject_max_abs"] is None or ctl2["u_inject_max_abs"] < 1e-3) and all(v < 0.05 for v in ctl2["reembedded_ctl_max_abs"].values())
    ctl["passed"] = bool(ok)
    rws = {u_: [f"{A[i]}|{int(E[i])}" for i in rows[u_]] for u_ in rows}; rws.update({u_: [f"{PX['author'][j]}|{int(PX['era'][j])}" for j in jj] for u_, jj in xrows.items()})
    np.savez(WD / f"vec/satoshi_named{NTAG}.npz", **out); json.dump({"units": units, "key": key_of, "rows": rws, "extra_units": sorted(xrows), "extra_skipped": xskip, "skipped_unavailable": skipped, "control": ctl},
                                                             open(WD / f"vec/satoshi_named{NTAG}.json", "w"), indent=1)
    log("CONTROL verif_named", json.dumps(ctl)[:2000])
    if not ok: sys.exit("verif_named positive control failed -> stop")


def idio_named():
    """291 idio()'s matrices and Satoshi queries (copied verbatim up to his percentiles), then the named rows' percentiles by the pre-registered group rule"""
    assert MODE == "clean"
    import scipy.sparse as sp, pickle
    from scipy.stats import rankdata
    H1 = h291(); t0 = time.time(); V2 = mod("v224", "224_variant_profile.py"); F = mod("f215", "215_fusion.py"); binof = H1.binof
    C = pickle.load(open(V2.VDIR / "cands.pkl", "rb")); Z = np.load(V2.VDIR / "profiles.npz"); meta = json.load(open(V2.VDIR / "rows.json"))
    R, F0 = len(meta), int(Z["nfeat"]); ip, ix = Z["indptr"], Z["indices"]
    ven = np.array([m[0] for m in meta]); aut = [m[1] for m in meta]; era = np.array([m[2] for m in meta]); nw = np.array([m[3] for m in meta]); bd = np.array([V2.band(x) for x in nw])
    ebd = np.repeat(bd, np.diff(ip)); df0 = np.bincount(ix, minlength=F0); dfb0 = np.stack([np.bincount(ix[ebd == b], minlength=F0) for b in range(len(V2.BANDS))]); del ebd
    var = np.zeros(F0, bool); dom = np.zeros(F0, bool)
    for g in C["groups"]:
        g = np.array(g); d = df0[g]
        if (d > 0).sum() < 2: continue
        m = d.argmax(); dom[g[m]] = True; var[np.delete(g, m)] = True
    var &= ~dom; nk = np.array([C["near"].get(i, "") for i in range(F0)]); isnear0 = nk != ""; code = np.zeros(F0, bool); code[list(C.get("code", ()))] = True
    keep = (df0 >= 2) & (df0 <= 0.2 * R) & (var | isnear0) & ~code
    pre = np.repeat(np.array([m[2] <= 2 for m in meta]), np.diff(ip)); keep &= np.bincount(ix[pre], minlength=F0) >= 10; del pre
    old = np.flatnonzero(keep); new = -np.ones(F0, np.int64); new[old] = np.arange(len(old)); Fn = len(old)
    em = keep[ix]; cs = np.r_[0, np.cumsum(em)]
    X = sp.csr_matrix((Z["data"][em].astype(np.float32), new[ix[em]], cs[ip]), shape=(R, Fn)); X.sort_indices(); del Z, ix, em
    dfb = dfb0[:, old]; nb = np.bincount(bd, minlength=len(V2.BANDS)); W = -np.log10((dfb + 0.5) / (nb[:, None] + 1.0)); Xb = X.copy(); Xb.data[:] = 1
    keys = [V2.ikey(v, a) for v, a, _, _ in meta]; kid = {}; ident = np.array([kid.setdefault(k, len(kid)) for k in keys])
    fam_of = {"usenet": "mail", "usenet2": "mail", "lists": "mail", "lists2": "mail", "reddit2": "reddit", "hn2": "hn"}
    fam = np.array([fam_of.get(v, v) for v in ven]); gkey = np.array([f"{f_}/{b}" for f_, b in zip(fam, bd)]); gu, gid = np.unique(gkey, return_inverse=True); gm = [np.flatnonzero(gid == g) for g in range(len(gu))]
    satrows = {aut[i].split("|")[1]: i for i, (v, a) in enumerate(zip(ven, aut)) if v == "named" and a.startswith("SATOSHI|")}
    satid = {ident[r] for r in satrows.values()}; idm = np.isin(ident, list(satid))
    bt = (ven == "btalk") | ((ven == "named") & (era >= 3) & np.array([a.startswith(("cand:", "bt:")) for a in aut])); bt[list(satrows.values())] = False
    rest = (ven != "btalk") & (ven != "named"); dbt = np.asarray(Xb[bt].sum(0)).ravel(); sh_rest = (np.asarray(Xb[rest].sum(0)).ravel() + 0.5) / (rest.sum() + 1)
    topical = (dbt - 2 * np.sqrt(dbt)) / max(bt.sum(), 1) > 3 * sh_rest; tmask = (~topical).astype(np.float32)
    RB = [np.flatnonzero(bd == b) for b in range(len(V2.BANDS))]; XT = [Xb[rb].T.tocsr() for rb in RB]
    log(f"idiolect matrices: rows {R} forms {Fn} ({time.time() - t0:.0f}s)")
    def score(Q):
        S = np.zeros((Q.shape[0], R), np.float32)
        for b, rb in enumerate(RB):
            if len(rb): S[:, rb] = (sp.csr_matrix(Q.multiply(W[b][None, :])) @ XT[b]).toarray()
        return S
    def binq(Q, mask):
        Q = sp.csr_matrix(Q, dtype=np.float32); Q.data = (Q.data >= 1).astype(np.float32); Q = sp.csr_matrix(Q.multiply(mask[None, :])); Q.eliminate_zeros(); return Q
    U = collections.defaultdict(list)
    for i in range(R):
        if ven[i] == "named" or idm[i]: continue
        U[F.unit_key(ven[i], aut[i])].append(i)
    units = list(U); urows = np.concatenate([np.array(U[u_]) for u_ in units]); ucnt = np.array([len(U[u_]) for u_ in units]); uptr = np.r_[0, np.cumsum(ucnt)]; useg = np.repeat(np.arange(len(units)), ucnt)
    def unit_T(pc):
        x = pc[urows]; T = np.minimum.reduceat(x, uptr[:-1]); first = np.full(len(units), -1); hit = np.flatnonzero(x == T[useg]); u_, fi = np.unique(useg[hit], return_index=True); first[u_] = urows[hit[fi]]
        bb = np.where(first >= 0, bd[np.maximum(first, 0)], 0).astype(np.int8); T = np.where(T > 1.5, np.nan, T); return T.astype(np.float32), bb
    def pcvec(s, exm):
        pc = np.full(R, 2.0)
        for g in range(len(gu)):
            m = gm[g][~exm[gm[g]]]
            if len(m): pc[m] = rankdata(-s[m], method="average") / (len(m) + 1)
        return pc
    S_ = {qn: score(binq(X[[satrows[qn]]], tmask))[0] for qn in ("forum", "email")}; PC = {qn: pcvec(S_[qn], idm) for qn in S_}
    # control (d): Satoshi's T_joint of the ordinary units as stored by the idio stage
    Tj, bbj = unit_T(np.minimum(PC["forum"], PC["email"])); ref = np.load(WD / "idio/satoshi.npz"); assert json.load(open(WD / "idio/units.json")) == units
    dT = float(np.nanmax(np.abs(Tj.astype(float) - ref["T_joint"].astype(float)))); same_nan = bool((np.isnan(Tj) == np.isnan(ref["T_joint"])).all()); same_bb = bool((bbj == ref["bb_joint"]).all())
    ctl = {"T_joint_max_abs_diff": dT, "nan_pattern_equal": same_nan, "bb_equal": same_bb, "passed": bool(dT < 1e-6 and same_nan and same_bb)}; log("CONTROL idio_named", ctl)
    if not ctl["passed"]: json.dump({"control": ctl}, open(WD / f"idio/satoshi_named{NTAG}.json", "w"), indent=1); sys.exit("idio_named positive control failed -> stop")
    # named rows: percentile among the ordinary rows of the same band in the families of the genre class, Satoshi excluded
    ordinary = (ven != "named") & ~idm; nu = collections.defaultdict(list)
    for i in range(R):
        if ven[i] == "named" and named_take(aut[i], era[i]): nu["named|" + aut[i]].append(i)
    res = {}
    for u_, rr in sorted(nu.items()):
        fams = ("mail",) if u_.split("|")[-1] in NAMED_MAIL else ("slashdot", "reddit", "hn"); per = []
        for i in sorted(rr):
            m = np.flatnonzero(ordinary & np.isin(fam, fams) & (bd == bd[i])); pcs = {}
            for qn in S_: s = S_[qn]; pcs[qn] = (1 + int((s[m] > s[i]).sum()) + 0.5 * int((s[m] == s[i]).sum())) / (len(m) + 2)
            per.append((min(pcs.values()), int(bd[i]), f"{aut[i]}|{int(era[i])}", len(m), pcs))
        best = min(per, key=lambda x: x[0])                                      # first best row (rows in index order, min keeps the first)
        res[u_] = {"T": best[0], "bb": best[1], "rows": [{"row": p[2], "pc_joint": p[0], "band": p[1], "group_n": p[3], "pc": p[4]} for p in per]}
        log(f"named idio {u_}: T {best[0]:.4g} band {best[1]} rows {len(per)}")
    # extra rows (pre-registration ~17:00): external rows scored with score()'s arithmetic on their binary kept-form vector; >= 800 words (224 named rule)
    PX = load_extra(); PCt = load_extra("_ctl")
    if PX is not None:
        QW = {qn: [sp.csr_matrix(binq(X[[satrows[qn]]], tmask).multiply(W[b][None, :])) for b in range(len(V2.BANDS))] for qn in S_}
        def ext_scores(P_, j):
            ii = P_["i224_idx"][P_["i224_ptr"][j]:P_["i224_ptr"][j + 1]].astype(np.int64); ii = ii[keep[ii]]; cols = np.unique(new[ii]); b = int(V2.band(int(P_["n224"][j])))
            Xr = sp.csr_matrix((np.ones(len(cols), np.float32), cols, [0, len(cols)]), shape=(1, Fn)); return b, {qn: float(np.float32((QW[qn][b] @ Xr.T).toarray()[0, 0])) for qn in S_}      # float32 as score() stores it
        def ext_pc(b, s_r, fams):
            m = np.flatnonzero(ordinary & np.isin(fam, fams) & (bd == b)); return {qn: (1 + int((S_[qn][m] > s_r[qn]).sum()) + 0.5 * int((S_[qn][m] == s_r[qn]).sum())) / (len(m) + 2) for qn in S_}, len(m)
        c3 = []                                                                      # (c3) re-embedded control rows: external score = in-matrix score, same percentile
        rowof = {(aut[i], int(era[i])): i for i in range(R) if ven[i] == "named"}
        for j, (a, e) in enumerate(zip(PCt["author"], PCt["era"])):
            i = rowof.get((str(a), int(e)))
            if i is None or PCt["n224"][j] < 0: continue
            b, s_r = ext_scores(PCt, j); fams = ("mail",) if str(a).split("|")[-1] in NAMED_MAIL else ("slashdot", "reddit", "hn"); pce, _ = ext_pc(b, s_r, fams); pcm, _ = ext_pc(int(bd[i]), {qn: S_[qn][i] for qn in S_}, fams)
            c3.append({"row": f"{a}|{int(e)}", "band_equal": b == int(bd[i]), "max_abs_score": max(abs(s_r[qn] - float(S_[qn][i])) for qn in S_), "pc_equal": pce == pcm})
        c3ok = bool(c3) and all(c["band_equal"] and c["max_abs_score"] < 1e-3 and c["pc_equal"] for c in c3); ctl["extra_c3"] = c3; ctl["extra_c3_passed"] = c3ok; log("CONTROL idio_named extra (c3)", c3)
        if not c3ok: json.dump({"control": ctl}, open(WD / f"idio/satoshi_named{NTAG}.json", "w"), indent=1); sys.exit("idio_named extra control (c3) failed -> stop")
        xu = collections.defaultdict(list)
        for j, (a, e) in enumerate(zip(PX["author"], PX["era"])):
            if named_take_extra(a, e) and PX["n224"][j] >= 0: xu["named|" + str(a)].append(j)
        for u_, jj in sorted(xu.items()):
            assert u_ not in res; fams = ("mail",) if u_.split("|")[-1] in NAMED_MAIL else ("slashdot", "reddit", "hn"); per = []
            for j in sorted(jj, key=lambda j: int(PX["era"][j])):
                b, s_r = ext_scores(PX, j); pcs, gn = ext_pc(b, s_r, fams); per.append((min(pcs.values()), b, f"{PX['author'][j]}|{int(PX['era'][j])}", gn, pcs))
            best = min(per, key=lambda x: x[0]); res[u_] = {"T": best[0], "bb": best[1], "rows": [{"row": p[2], "pc_joint": p[0], "band": p[1], "group_n": p[3], "pc": p[4]} for p in per], "extra": True}
            log(f"named idio (extra) {u_}: T {best[0]:.4g} band {best[1]} rows {len(per)}")
    json.dump({"units": res, "control": ctl, "rule": "pre-registration 29 Nov 2026 ~15:50" + (" + extra rows ~17:00" if PX is not None else "")}, open(WD / f"idio/satoshi_named{NTAG}.json", "w"), indent=1)


def satoshi_named():
    """enlarged K_sum2 ordering: harness units + the named units, ranks recomputed over the enlarged universe, the same G-verified table"""
    assert MODE == "clean"
    H1 = h291(); Z = np.load(WD / "satoshi_orderings.npz"); names = json.load(open(WD / "names.json")); sat = Z["sat"]; inner = json.load(open(WD / "inner_tables.json"))["tables"]
    ph = json.load(open(OUT / "phase3_clean.json")); assert ph["chosen"] == "K_sum2"; tab = ph["curves"]["K_sum2"]["G_verified"]; hup, v10 = up_h1(); P1prod = json.load(open(WD / "idio/tables.json"))["P1prod"]
    def ksum2(up, idi, s_):
        keep = ~s_; return np.log(np.maximum(rank_lr(up, keep, inner["up"], H1), 1e-300)) + np.log(np.maximum(rank_lr(idi, keep, inner["idio"], H1), 1e-300))
    ctl = {}
    K0 = ksum2(Z["ch_up"], Z["ch_idio"], sat); ctl["a_stored_channels_reproduce_K_sum2"] = bool(np.array_equal(K0, Z["K_sum2"]))
    L0, N0 = H1.lr_by_rank_vector(Z["K_sum2"], tab, sat)
    # (b) zero named units: the same concatenation code with an empty extension
    def enlarge(up_x, idi_x):
        s_ = np.r_[sat, np.zeros(len(up_x), bool)]; up = np.r_[Z["ch_up"], up_x]; idi = np.r_[Z["ch_idio"], idi_x]; K = ksum2(up, idi, s_); L, N = H1.lr_by_rank_vector(K, tab, s_); return s_, up, idi, K, L, N
    _, _, _, Kz, Lz, Nz = enlarge(np.zeros(0), np.zeros(0)); ctl["b_zero_added_K_sum2_identical"] = bool(np.array_equal(Kz, Z["K_sum2"])); ctl["b_zero_added_LR_identical"] = bool(np.array_equal(Lz, L0) and Nz == N0)
    log("CONTROL satoshi_named", ctl)
    if not all(ctl.values()): json.dump({"control": ctl}, open(OUT / f"phase3_named_clean{NTAG}.json", "w"), indent=1); sys.exit("satoshi_named positive control failed -> stop")
    # channel values of the named units
    vn = json.load(open(WD / f"vec/satoshi_named{NTAG}.json")); vz = np.load(WD / f"vec/satoshi_named{NTAG}.npz"); sv = np.load(WD / "vec/satoshi.npz"); inn = json.load(open(WD / f"idio/satoshi_named{NTAG}.json"))["units"]
    units = sorted(set(vn["units"]) | set(inn)); pool_of = {"comment sites pre": "CP", "usenet+lists pre": "MP", "cryptography + cypherpunks lists before Nov 2008": "CRP", "Stack Overflow 2008-12": "SOP"}
    upx = np.ones(len(units)); upd = collections.defaultdict(dict)
    for lab in vz.files:
        if not lab.endswith("|up"): continue
        k0 = lab[:-3]; pk = pool_of[k0.split(" -> ")[1]]; arr = sv[lab].astype(np.float64); x = vz[lab].astype(np.float64)
        if k0.startswith("own e-mail corpus") and pk in ("MP", "CRP"): tp = hup["IM"]
        elif k0.startswith("list member") and v10.get("null: " + k0, {}).get("true_scores"): tp = v10["null: " + k0]["true_scores"]
        else: tp = hup["cross"]
        ok = np.isfinite(arr); f0 = H1.f0_fn(arr[ok]); tp = np.asarray(tp, float); bw = max(0.5, 1.06 * tp.std() * len(tp) ** -0.2)
        for j, u_ in enumerate(vn["units"]):
            if np.isfinite(x[j]):
                lr = float(H1.kde(np.array([x[j]]), tp, bw)[0] / f0(np.array([x[j]]))[0]); jj = units.index(u_); upx[jj] = max(upx[jj], lr); upd[u_][k0] = {"score": float(x[j]), "LR": lr}
    idx = np.ones(len(units)); T = np.array([inn[u_]["T"] if u_ in inn else np.nan for u_ in units], float); bb = np.array([inn[u_]["bb"] if u_ in inn else 0 for u_ in units], int)
    v1, _ = H1.idio_rules(T, bb, np.ones(len(units), int), np.zeros(len(units), int), P1prod); okv = np.isfinite(v1); idx[okv] = v1[okv]
    s_, up, idi, K, L, N = enlarge(upx, idx); nn = names + units; nn_set = set(units)
    o = np.argsort(-L, kind="stable"); pos = {nn[j]: r + 1 for r, j in enumerate(o) if not s_[j]}
    # tie-block average rank of each unit under the rank LR
    Lv = L[~s_]; srt = np.sort(-Lv)
    def avg_rank(j): lo = int(np.searchsorted(srt, -L[j], side="left")); hi = int(np.searchsorted(srt, -L[j], side="right")); return (lo + 1 + hi) / 2.0
    o0 = np.argsort(-L0, kind="stable"); top0 = [names[j] for j in o0[:25]]; top1 = [nn[j] for j in o[:25]]; top1o = [x for x in (nn[j] for j in o) if x not in nn_set][:25]
    rk = json.load(open(ROOT / "research/ranking/ranking_private.json"))["candidates"]; lid = {c.get("private_unit"): c.get("codename") for c in rk if c.get("private_unit")}
    i0 = {n_: i for i, n_ in enumerate(names)}
    nres = [{"unit": u_, "slug": named_slug_of(u_), "rank_K_sum2": pos[u_], "rank_tie_avg": avg_rank(len(names) + j), "LR": float(L[len(names) + j]), "K_sum2": float(K[len(names) + j]),
             "up_value": float(upx[j]), "idio_value": float(idx[j]), "idio_T": None if not np.isfinite(T[j]) else float(T[j]), "verifier_key": vn["key"].get(u_), "up_by_query": upd.get(u_, {}),
             "verifier_rows": vn["rows"].get(u_, []), "idio_rows": [r["row"] for r in inn.get(u_, {}).get("rows", [])]} for j, u_ in enumerate(units)]
    nres.sort(key=lambda r: r["rank_K_sum2"])
    tops = [{"rank": i + 1, "unit": x, "codename": lid.get(x), "named_unit": x in nn_set, "LR": float(L[o[i]]), "old_rank": (top0.index(x) + 1) if x in top0 else None,
             "old_LR": float(L0[i0[x]]) if x in i0 else None} for i, x in enumerate(top1)]
    res = {"mode": MODE, "design": "293 docstring, pre-registration named units 29 Nov 2026 ~15:50" + (" + extra named rows ~17:00" if vn.get("extra_units") else ""), "extra_units": vn.get("extra_units", []), "tag": NTAG, "control": ctl, "control_verif": vn["control"], "N_old": int(N0), "N_new": int(N), "added_units": len(units),
           "named_units": nres, "top25_new": tops, "top25_old": [{"rank": i + 1, "unit": x, "codename": lid.get(x), "LR": float(L0[i0[x]])} for i, x in enumerate(top0)],
           "top25_ordinary_order_unchanged": top1o == top0, "old_top25_moves": {x: [top0.index(x) + 1, pos[x]] for x in top0 if pos[x] != top0.index(x) + 1}}
    json.dump(res, open(OUT / f"phase3_named_clean{NTAG}.private.json", "w"), indent=1, default=float); pub = json.loads(json.dumps(res, default=float))
    for t in pub["top25_new"] + pub["top25_old"]:
        if not t["unit"].startswith("named|"): t["unit"] = t["codename"] or f"unlisted-{t['unit'].split('|')[0]}-{t['rank']}"
    pub["old_top25_moves"] = {(lid.get(x) or f"unlisted-{x.split('|')[0]}-{top0.index(x) + 1}"): v for x, v in res["old_top25_moves"].items()}
    json.dump(pub, open(OUT / f"phase3_named_clean{NTAG}.json", "w"), indent=1)
    np.savez(WD / f"satoshi_orderings_named{NTAG}.npz", sat=s_, ch_up=up, ch_idio=idi, K_sum2=K); json.dump(nn, open(WD / f"names_named{NTAG}.json", "w"))
    log(f"named: N {N0} -> {N} | added {len(units)} | ordinary top-25 order unchanged {res['top25_ordinary_order_unchanged']} | moves {pub['old_top25_moves']}")
    for r in nres: log(f"  {r['unit']:45s} rank {r['rank_K_sum2']:>8,} (tie avg {r['rank_tie_avg']:,.1f}) LR {r['LR']:.4g} up {r['up_value']:.3g} idio {r['idio_value']:.3g}")


if __name__ == "__main__":
    if NX_VENUE and not NTAG and sys.argv[1] in ("verif_named", "idio_named", "satoshi_named"): sys.exit("NAMED_EXTRA needs NAMED_TAG (the stored *_named outputs stay untouched)")
    {"verif_named": verif_named, "idio_named": idio_named, "satoshi_named": satoshi_named, "named_extra_prep": named_extra_prep,
     "setup": setup, "disguise": disguise, "embed": embed, "luarq": luarq, "verif": verif, "idio": idio, "habits": habits, "ranks": ranks, "control": control, "phase3": phase3, "satoshi": satoshi}[sys.argv[1]]()
