"""Full-universe pass of the rank-calibrated prose channel (293 K_sum2, cleaned text): every fusion unit that has text is ranked with the same method.
(29 Nov 2026, user: "we want all accounts that we have ranked properly. absolutely everyone!!!! ... It is a hard rule to always treat all the accounts
equal and rank them with the same method if they have data")

WHY  live v84 (294) gives a prose rank value only to the 311,454 units of the 293 harness universe (verifier text store rows with >= 5 chunks + the 224
     idiolect rows + 30 named units).  The fusion holds 7,637,313 units; the mail| units of the Giganews 'usenet3' collection (address keys) and every
     nntp| unit (Hugging Face nntp-text-387m, display-name keys) were never finalized into the text store, and the 224 idiolect rows never covered the
     store venues 'so' and 'crypto'.  This script builds those rows with the production rules, scores them with the production scorers (vectorised: one
     Satoshi query against N units per channel) and re-ranks the enlarged universe.  293 / 294 are only imported or copied, never edited.

PRE-REGISTRATION (written 29 Nov 2026 ~17:00 CET, before any new row was scored against Satoshi or against any probe; nothing below was changed after scoring)
  U0 universe   the fusion universe (satoshis_ssd/fusion/units.npz) is fixed.  A unit enters the prose ordering iff it has a verifier pool entry or an idiolect
                row under R1-R2 (the production membership rule, now applied to every unit).  Every unit in the ordering is scored by the same scorers, the same
                two channels, the same K_sum2 and the same G-verified rank table (all size bands: every G stratum has < 10 probes, so 293 already uses the
                class curve for everyone).  A unit with neither row gets prose LR 1 (no prose information), counted per venue.  Justification from the
                calibration: no G-verified true unit is smaller than 4,640 words, so no rank LR is calibrated below the membership minimum; units of
                1,500-4,640 words are inside the production rule but below the calibrated range (sensitivity S1 below).
  R1 rows       author-era rows by 140 finalize's rules (Out.add: documents >= 60 characters, Bitcoin-topic documents dropped; cross-post dedup on the
                normalised first 400 characters; repeated-paragraph rule; eras by 140 era_of; rows >= 800 words; CAP 40,000 words by document sampling with
                a per-row seed crc32('venue|author|era') - 140 seeds per shard, which makes a row depend on its shard neighbours; same distribution), then
                292 clean_row.  Store rows are reused unchanged (cleaned text, vectors, idiolect rows).  New rows: ingest shards of the venues never finalized,
                usenet3 (mail| units) and nntp (nntp| units), every author whose unit is a fusion unit; idiolect rows for the store rows of 'so' and 'crypto'.
                A unit takes all its rows from every source (a mail| unit covered through usenet / lists rows also gets its usenet3 rows: "changed unit").
  R2 membership production thresholds, decided on the UNCLEANED row as production did: verifier row = era <= 2 (the CP / MP pools; no new row can enter
                SOP / CRP) and >= 5 141-chunks (alphabetic word tokens // 1000, 141's chunk rule); idiolect row = >= 1,500 raw words (224 MINW), any era.
                Vectors come from the cleaned text; a row that falls below a minimum after cleaning keeps its place (292 rule A); a row left without text is
                dropped.
  R3 vectors    unchanged production code, nothing refitted: 141 (production stats / vocab) + 265 base_proj projection with the 'usenet' group statistics for
                usenet3 and nntp rows (Usenet text; base_proj has no group of its own for them); LUAR-CRUD canon_ne (266 windows) -> realnap k10 -> minus
                the 'usenet' group mean (293 build_ctx) -> cosine; 224 features with cands.pkl and the cleaned production matrices' feature set, df / idf
                weights W and topical mask.
  R4 channels   exactly 293's named-unit rules, now for every new or changed unit.
                up:   Satoshi's four production queries with the same score_one caches (names, pools, cohorts, seeds); a unit's verifier rows (old pool
                      rows + new rows) merged chunk-weighted (142 merge) and normalised as score_one normalises a pool entry (verif_set's tgt_score,
                      vectorised over units); pool key MP for usenet3 / nntp rows; LR = f1 (that query / key's true-pair sample, as satoshi_vectors) /
                      f0 (density of that query / key's ORIGINAL pool vector, so the scorer calibration is fixed); a changed unit's old pool entry is
                      replaced by its re-merged profile; unit value max(1, max over queries and keys).
                idio: Satoshi's two 291 idiolect queries (topical mask), the same matrices; a new row's percentile = (1 + #higher + 0.5 #equal) / (n + 2)
                      among the ordinary production rows of its band in its family (production's own percentile of a production row equals this with
                      the row itself in its group); families: usenet3 / nntp / crypto -> mail, so -> slashdot u reddit u hn (293's rule for non-mail
                      genres; 224 has no SO rows); Satoshi's rows excluded; unit T = min over its rows (old and new), band of the first best row;
                      value 227 v1 with the clean P1prod table; no row -> 1.
  R5 ordering   K_sum2 = log inner rank-LR(up) + log inner rank-LR(idio) (inner_tables.json), then the outer G-verified table (phase3_clean.json); ties
                averaged; Satoshi's own units excluded.  K is rounded to 9 decimals before tie detection, for every unit (the 2.2e-16 summation-order ties
                found with the named units; proposal of 29 Nov).
  R6 transfer   the rank tables were fitted at N_ref (~311,423).  Rule for N != N_ref (inner and outer tables alike): QUANTILE transfer.  A table's P1 is a
                mass on the reference rank scale (bins at N_ref); a tie block spanning ranks (lo-1, hi] at size N gets LR = N * (P1 mass over the
                reference interval ((lo-1) N_ref / N, hi N_ref / N]) / block size.  The sum over all units is N exactly, so the mean stranger LR is 1
                (E_H0 = 1); at N = N_ref it is production's formula exactly.  It assumes the true unit's rank grows in proportion to N (the added units are
                exchangeable with the old strangers).  Rejected: absolute bins (production's lr_of_blocks at N != N_ref): rank 1 keeps the rank-1 P1 although
                more strangers compete, and the 101..1 % / 1..10 % bins widen with the density fixed, so the sum over units is not N (E_H0 != 1).
  R7 check      before the ordering is used: the G probes (plain; G verified 32, G pooled 66) are re-ranked inside the enlarged universe, the new units
                scored for each probe query with the same rules (probe f0 = the probe's own original pool vector); the transferred cross-fitted table
                (other four folds, G pooled class as 293 evaluate) is compared with where the true units land: per-bin Poisson (G3, transferred bins) and
                the calibration slope (G2).  Decision rule: the transfer is used when, for G verified and G pooled, (a) every transferred bin with >= 5
                predicted hits passes the Poisson check and (b) the slope's 95 % CI is not entirely below 1 (below 1 = the LR over-claims).  Otherwise the
                ordering is reported but no fusion units file is built from it, and the honest alternative is proposed instead (refit the table at the
                enlarged N from the re-ranked probes).
  R8 output     WD/satoshi_orderings_full.npz + names_full.json; fusion units file as 294 NAMED=1 (base = satoshis_ssd/fusion_pre_v84, the input 294 read;
                prose = max(production habit items, rank LR); vpool = in the ordering; person| = max over members incl. named units; sim draw table) in
                satoshis_ssd/fusion_v86.
  S1 sensitivity Satoshi's top 25 with the ordering restricted to units of >= 4,640 words (smallest calibrated true unit), reported only.
  ADDENDUM 29 Nov ~17:10 (coordinator instruction, before any new row was scored): the base ordering is 293's tagged satoshi_named run '_cb' (the 30
                named units + C-B's named unit), so v86 supersedes v85; the build applies 294's PERSONS_EXTRA rule with satoshis_ssd/fusion_v85_in/
                persons_extra.private.json (person|<slug> = max over its members, members merged out of the universe; member keys only in .private.json
                files).  A privately named person is never compared with another account (excluded from the overlap audit).  R5 rounding applies to
                every unit, the named ones included.
  ADDENDUM 29 Nov 2026 ~22:50 CET (F0 GUARD; written after the first full pass, before the guard was applied to any unit; nothing else changed)
                finding: 106 units (99 new, 7 changed; usenet3 / nntp sources only) got up-channel LRs 7e15 .. 1.3e137 (untouched production units: max
                2,088).  Their texts are not English prose (quoted-printable koi8-r / windows-1251 bodies, Cyrillic / Chinese / Vietnamese / mojibake, base64-
                like tokens, spam).  The 141 / LUAR vectors fall far outside the pool's range and Satoshi's verifier scores are EXTREMELY LOW, not high
                (fused up score -154 .. -70; pool 0.1 % quantile ~ -60, the true-pair sample mean 1.6 .. 5.1); the AS-norm cohort stds of these targets are
                large, not small (S view 17 .. 420 vs pool 1.1 .. 4.7), so AS-norm is not the cause.  Mechanism: 291 f0_fn's histogram part
                (0.05-wide bins smoothed with a 0.25 Gaussian) is 0 in the empty bins of the sparse left tail and below pool.min - 2, and is then floored
                at 1e-300, while f1 (Gaussian KDE of the true-pair scores) is tiny but > 1e-300 (e.g. 1e-111 .. 1e-284); f1 / f0 = ratio of two
                underflowing numbers = 1e33 .. 1e137.  A production pool entry can never hit this: f0 is that entry's own pool density, which contains its
                own point mass (>= ~1e-4), so production LRs at those scores are ~ 0.
  F0 guard (applies to every f1 / f0 evaluation in this script whose f0 is a fixed ORIGINAL pool vector: the up channel of score and of probes,
                every unit and probe alike): below the pool's 95th percentile u (the histogram part of f0; the exponential tail above u is unchanged),
                f0(s) = max(f0_fn(s), f0_min) with f0_min = min over the pool's own scores of f0_fn(pool score) = the smallest density the calibration
                sample itself assigns to any observed score.  Because every pool score has f0 >= f0_min by definition, the guard is an exact no-op on every
                production pool entry (control a3: lr_fixed_f0 of the pool vector against itself == 291 lr_vec, bit for bit, for each query); production
                units are not recomputed by 295 at all and keep their values.  Env F0_GUARD=1 (default); F0_GUARD=0 reproduces the first pass.
                Re-run after the guard: score, probes (cached probe files of the first pass moved to probes_noguard/), transfer_check (R7, part of
                probes), rank, sensitivity, then build.  Reported: per query the number of new targets whose f0 was raised by the guard and the number
                above the pool maximum (not guarded: exponential tail).
  ADDENDUM 30 Nov 2026 (R7 REFIT; written ~00:15 CET, after the guarded R7 failed for G pooled and before any refit was computed; coordinator
                instruction: take R7's pre-registered alternative, not FORCE_BUILD)
                what      the OUTER rank-LR table of K_sum2 is refitted at the enlarged universe from the re-ranked G probes (probes_full.json, K_full:
                          the true unit's rank among N ~ 1,247,650 units after the F0 guard).  The inner tables (up, idio; inner_tables.json, fitted on the
                          round-1 DEV probes, which 295 does not re-rank) stay as they are, transferred by R6; the outer refit calibrates the whole
                          K_sum2 pipeline as it is actually computed at the enlarged N.  The ordering (K_sum2 values) is not changed; only its LR table.
                bins      the same 8 bins as 291 BINS / bin_edges, evaluated in rank space at each probe's own N (1 | 2-3 | 4-10 | 11-30 | 31-100 |
                          101..1 % | 1 %..10 % | rest), i.e. 291 fit_table unchanged on the K_full records.  Why: these are exactly the production bins,
                          defined on the absolute rank and on the share of N; refitting at the new N with the same definition is what 293 would have done
                          had the universe been this large.  N_ref of the table = median probe N (fit_table's rule).
                estimator 291 fit_table unchanged: Jeffreys one-sided 95 % lower bound Beta(k + .5, n - k + .5) for the first five bins with < 10 hits,
                          rest = 1 - sum, PAVA on the per-rank density; tie blocks averaged when applied.  Application to Satoshi's ordering: R6's
                          quantile rule with the refit table (N_full = 1,247,682 vs N_ref ~ 1,247,650; at N = N_ref it is lr_of_blocks exactly and
                          the sum of LR over the universe is N exactly).
                fit set   G verified (32 probes, the production table class), full data -> the table used for every unit (one table for everyone).
                          G pooled (66) is fitted and evaluated the same way and reported as a check (not gating).
                cross-fit as 293 evaluate: each probe of the class is scored with a table fitted on the same class's probes of the OTHER four fold5
                          folds, size-band stratum (>= 10 probes in the band, else all); 293 eval_rows / logit_fit (NBOOT_LOGIT bootstrap, rng seed 0) /
                          Poisson bins.  The ordering channel is K_sum2 for every fold (295 re-ranks only K_sum2; 293's per-fold candidate choice picked
                          K_sum for fold 3, which is not repeated here - stated, not changed).
                pass rule (G verified cross-fitted): (G2) slope 95 % CI not entirely below 1; (G3) every bin with >= 5 predicted hits inside its
                          Poisson 95 % interval; (E_H0) sum of the refit LR over Satoshi's universe = N (|sum/N - 1| < 1e-9); per-probe true-absent
                          E_H0 reported.  All three -> the refit table replaces the transferred LRs (satoshi_orderings_refit.npz, top25 'refit' and
                          'S1_refit'), the build uses it (incl. the sim draw table verifier_true_lr_by_key regenerated from the refit table's P1 /
                          density * N_ref, as 294).  Any failure -> refit.json and the report are written, NO fusion units file is built.
                stage     `refit` (after probes / rank); build uses the refit when refit.json says passed, else the R7 rule as before.
  Positive controls (stop if any fails): (a) the vectorised scorer gives every existing pool entry's stored score (|d| < 1e-3) and Satoshi's vectors as
                vec/satoshi.npz; (b) the idiolect recompute gives idio/satoshi.npz T_joint exactly; (c) the stored channels through this code with zero new
                units and production's lr_of_blocks give satoshi_orderings_named.npz's K_sum2 and LRs exactly; with R5 rounding and R6 at N = 311,454 the
                LRs are identical except documented float ties; (d) the row builder reproduces store rows of the existing venue 'usenet' (uncapped rows:
                documents identical) and their cleaned text, 224 features, 141 vectors (cos >= 0.9999) and LUAR vectors (cos >= 0.9999).
STAGES (box; MODE=clean; work dir ~/satoshis_ssd/e2e295; new store venues p95_<venue> on the USB drive; wrapper logs/run_295.sh STAGE...)
  rows | control_rows | audit | embed | luar | score | probes | rank | sensitivity | refit | build        (each resumable)
usage: python 295_prose_full.py STAGE"""
import collections, glob, gzip, hashlib, importlib.util, json, math, os, pickle, random, re, sys, time, zlib
from pathlib import Path
import numpy as np

os.environ.setdefault("MODE", "clean")
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; SSD = Path(os.path.expanduser("~/satoshis_ssd")); WD = SSD / "e2e295"
USB = Path("/mnt/usb/satoshis_data/claude_ml"); USTORE = USB / "store"; SHARDS = {"usenet3": SSD / "store_tmp/usenet3", "nntp": SSD / "store_tmp/nntp", "usenet": SSD / "store_tmp/usenet"}
FUSION = SSD / "fusion"; BASE = SSD / "fusion_pre_v84"; DST = SSD / os.environ.get("DST", "fusion_v86"); OUT = ROOT / "analysis/results/prose_e2e"
W293 = SSD / "e2e293/clean"; W292 = SSD / "e2e292"
NTAG = os.environ.get("NAMED_TAG", "_cb")                                    # base ordering = 293 satoshi_named with the extra named unit of C-B (NAMED_EXTRA run, tag _cb)
PX = Path(os.environ.get("PERSONS_EXTRA", str(SSD / "fusion_v85_in/persons_extra.private.json")))      # C-B's person (named unit + own accounts), private keys
NEWV = ("usenet3", "nntp"); STORE224 = ("so", "crypto"); MINW_ROW, CAP, MIN224, MINCH, NSUB_U3 = 800, 40000, 1500, 5, 8
ALPHA = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")
FAMILY224 = {"usenet3": "mail", "nntp": "mail", "crypto": "mail", "so": "comment"}
GROUP141 = {"usenet3": "usenet", "nntp": "usenet"}


def mod(name, file):
    if name in sys.modules: return sys.modules[name]
    sp = importlib.util.spec_from_file_location(name, HERE / file); m = importlib.util.module_from_spec(sp); sys.modules[name] = m; sp.loader.exec_module(m); return m


def log(*a): print(time.strftime("%H:%M:%S"), *a, flush=True)


def lib():
    """140 (finalize helpers), 292 (cleaner, 224 job, 141 / LUAR wrappers), 215 (unit_key)"""
    _argv = sys.argv; sys.argv = [_argv[0]]
    try: S0 = mod("s140", "140_text_store.py"); C = mod("c292", "292_prose_hygiene.py"); F = mod("f215", "215_fusion.py")
    finally: sys.argv = _argv
    return S0, C, F


# ---------------------------------------------------------------- rows: 140 finalize -> 292 clean -> counts, 224 features, verifier rows, doc hashes
_FUS = {}
def fusion_keys():
    """64-bit hashes of the unit names of the fusion universe (sorted numpy arrays: a Python set of 6.5 M strings costs > 1 GB per forked worker)"""
    if not _FUS:
        f = WD / "fusion_keys.npz"
        if not f.exists():
            z = np.load(FUSION / "units.npz", allow_pickle=True); n = z["names"]
            WD.mkdir(parents=True, exist_ok=True); np.savez(f, **{fam: np.unique(np.array([h64(x) for x in n if x.startswith(fam + "|")], np.uint64)) for fam in ("mail", "nntp", "so")})
        z = np.load(f); _FUS.update({k: z[k] for k in z.files})
    return _FUS


def in_fusion(fk, fam, unit):
    a = fk[fam]; h = np.uint64(h64(unit)); j = int(np.searchsorted(a, h)); return j < len(a) and a[j] == h


def h64(s): return int.from_bytes(hashlib.blake2b(s.encode("utf-8", "replace"), digest_size=8).digest(), "little")


def finalize_author(S0, ven, a, docs):
    """140 finalize_shard for one author (docs = [(ym, text)] after the Out.add filters), per-row seeded CAP sampling -> {era: [(ym, text)]}"""
    if sum(len(t) for _, t in docs) < S0.MINW * 4: return {}
    seen = set(); uniq = []
    for ym, t in docs:
        h = S0.norm(t[:400])
        if h not in seen: seen.add(h); uniq.append((ym, t))
    pc = collections.Counter()
    for _, t in uniq:
        for p in {S0.norm(p) for p in S0.PARA.split(t) if len(p.split()) >= 6}: pc[p] += 1
    rep = {p for p, c in pc.items() if c >= 3 and c >= 0.04 * len(uniq)}
    by = collections.defaultdict(list)
    for ym, t in uniq:
        if rep: t = "\n\n".join(p for p in S0.PARA.split(t) if S0.norm(p) not in rep)
        e = S0.era_of(ym)
        if e and len(t) >= 60: by[e].append((ym, t))
    out = {}
    for e, dd in by.items():
        nw = [len(t.split()) for _, t in dd]; tot = sum(nw)
        if tot < S0.MINW: continue
        if tot > S0.CAP:
            idx = list(range(len(dd))); random.Random(zlib.crc32(f"{ven}|{a}|{e}".encode())).shuffle(idx); keep = []; s = 0
            for j in idx:
                if s >= S0.CAP: break
                keep.append(j); s += nw[j]
            dd = [dd[j] for j in sorted(keep)]
        out[e] = dd
    return out


def read_shard(path):
    with gzip.open(path, "rt", encoding="utf-8", errors="replace") as fh:
        for l in fh:
            try: x = json.loads(l)
            except Exception: continue
            if len(x) >= 3: yield x[0], x[1], x[2]


def rows_job(args):
    """one shard file (or a sub-shard of it): rows of every fusion-unit author + doc hashes; returns a summary; outputs in WD/rows, USB p95_<venue>"""
    ven, path, sub, nsub, mode = args; stem = Path(path).name.split(".")[0] + (f"_s{sub}" if nsub > 1 else ""); od = WD / "rows" / ven; od.mkdir(parents=True, exist_ok=True)
    of = od / f"{stem}.npz"
    if of.exists(): return ven, stem, None
    S0, C, F = lib(); fk = fusion_keys(); fam = "nntp" if ven == "nntp" else "mail"; t0 = time.time()
    A = collections.defaultdict(list); hh = []; ha = []; aid = {}; nl = nskip = 0
    for a, ym, t in read_shard(path):
        nl += 1
        if nsub > 1 and (zlib.crc32(a.encode("utf-8", "replace")) >> 6) % nsub != sub: continue
        if not in_fusion(fk, fam, F.unit_key(ven, a)): nskip += 1; continue
        if len(t) < 60 or S0.SKIP.search(t): continue                                        # 140 Out.add
        hh.append(h64(S0.norm(t[:400]))); ha.append(aid.setdefault(a, len(aid)))
        if mode == "rows": A[a].append((int(ym), t))
    authors = list(aid); np.savez(WD / "rows" / ven / f"{stem}_hash.tmp.npz", h=np.array(hh, np.uint64), a=np.array(ha, np.int32), authors=np.array(authors, dtype=object)); os.replace(WD / "rows" / ven / f"{stem}_hash.tmp.npz", WD / "rows" / ven / f"{stem}_hash.npz")
    if mode != "rows":
        np.savez(of, done=1); return ven, stem, {"lines": nl, "skip_not_fusion": nskip, "docs": len(hh), "sec": time.time() - t0}
    meta = []; emb = {k: [] for k in ("author", "era", "n_words", "n_docs", "ym_min", "ym_max", "docs")}; i224 = []; rem = collections.Counter()
    for a in list(A):
        docs = A.pop(a); unit = F.unit_key(ven, a)
        for e, dd in sorted(finalize_author(S0, ven, a, docs).items()):
            raw = [t for _, t in dd]; w0 = sum(len(t.split()) for t in raw); alpha = sum(len(ALPHA.findall(t)) for t in raw); nch = min(max(alpha // 1000, 1), 32)
            cd, rm, ch = C.clean_row(raw); rem.update(rm); w1 = sum(len(t.split()) for t in cd)
            isv = bool(e <= 2 and nch >= MINCH and cd); isi = bool(w0 >= MIN224 and cd); j = len(meta)
            meta.append((a, e, unit, w0, alpha, nch, w1, len(cd), isv, isi))
            if isi: i224.append((j, ven, a, e, cd))
            if isv:
                for k, x in (("author", a), ("era", e), ("n_words", w1), ("n_docs", len(cd)), ("ym_min", min(y for y, _ in dd)), ("ym_max", max(y for y, _ in dd)), ("docs", cd)): emb[k].append(x)
    res = C._i224_job(i224) if i224 else []
    if emb["author"]:
        import pyarrow as pa, pyarrow.parquet as pq
        pd_ = USTORE / f"p95_{ven}"; pd_.mkdir(parents=True, exist_ok=True); tmp = pd_ / f"{stem}.parquet.tmp"; pq.write_table(pa.table(emb), tmp, compression="zstd"); os.replace(tmp, pd_ / f"{stem}.parquet")
    ptr = [0]; ind = []; dat = []; rid = []
    for j, n, ii, cc in sorted(res, key=lambda x: x[0]): rid.append(j); ind.append(ii); dat.append(cc); ptr.append(ptr[-1] + len(ii))
    M = list(zip(*meta)) if meta else [[]] * 10
    kw = dict(author=np.array(M[0], dtype=object), era=np.array(M[1], np.int8), unit=np.array(M[2], dtype=object), w_raw=np.array(M[3], np.int64), alpha=np.array(M[4], np.int64),
              nch=np.array(M[5], np.int16), w_clean=np.array(M[6], np.int64), ndocs=np.array(M[7], np.int32), is_ver=np.array(M[8], bool), is_224=np.array(M[9], bool),
              i224_row=np.array(rid, np.int64), i224_n=np.array([x[1] for x in sorted(res, key=lambda x: x[0])], np.int64), i224_ptr=np.array(ptr, np.int64),
              i224_ind=np.concatenate(ind).astype(np.uint32) if ind else np.zeros(0, np.uint32), i224_dat=np.concatenate(dat).astype(np.uint16) if dat else np.zeros(0, np.uint16),
              rem=np.array([rem[c] for c in C.CATS], np.int64))
    tmp = str(of) + ".tmp.npz"; np.savez(tmp, **kw); os.replace(tmp, of)
    return ven, stem, {"lines": nl, "skip_not_fusion": nskip, "docs": len(hh), "authors": len(authors), "rows": len(meta), "ver_rows": len(emb["author"]), "i224_rows": len(rid), "sec": time.time() - t0}


def store224_job(args):
    """224 rows for one store part of 'so' / 'crypto' (cleaned text = 292's p3 part where the row changed, else the store text)"""
    ven, f = args; stem = Path(f).stem; od = WD / "rows" / f"s224_{ven}"; od.mkdir(parents=True, exist_ok=True); of = od / f"{stem}.npz"
    if of.exists(): return ven, stem, None
    import pyarrow.parquet as pq
    S0, C, F = lib(); t0 = time.time(); t = pq.read_table(f, columns=["author", "era", "n_words", "docs"]).to_pydict(); cl = {}
    p3 = C.P3U / ven / f"{stem}.parquet"
    if p3.exists():
        u = pq.read_table(p3, columns=["author", "era", "docs"]).to_pydict(); cl = {(a, int(e)): d for a, e, d in zip(u["author"], u["era"], u["docs"])}
    items = []; meta = []
    for a, e, n, docs in zip(t["author"], t["era"], t["n_words"], t["docs"]):
        if n < MIN224: continue
        cd = cl.get((a, int(e)), docs)
        if not cd: continue
        meta.append((a, int(e), F.unit_key(ven, a), int(n))); items.append((len(meta) - 1, ven, a, int(e), list(cd)))
    res = sorted(C._i224_job(items), key=lambda x: x[0]) if items else []
    ptr = [0]; ind = []; dat = []
    for j, n, ii, cc in res: ind.append(ii); dat.append(cc); ptr.append(ptr[-1] + len(ii))
    M = list(zip(*meta)) if meta else [[]] * 4
    tmp = str(of) + ".tmp.npz"; np.savez(tmp, author=np.array(M[0], dtype=object), era=np.array(M[1], np.int8), unit=np.array(M[2], dtype=object), w_raw=np.array(M[3], np.int64),
             i224_n=np.array([x[1] for x in res], np.int64), i224_ptr=np.array(ptr, np.int64), i224_ind=np.concatenate(ind).astype(np.uint32) if ind else np.zeros(0, np.uint32),
             i224_dat=np.concatenate(dat).astype(np.uint16) if dat else np.zeros(0, np.uint16)); os.replace(tmp, of)
    return ven, stem, {"rows": len(meta), "sec": time.time() - t0}


def jobs_rows():
    J = []
    for f in sorted(glob.glob(str(SHARDS["nntp"] / "shard-*.jsonl.gz"))): J.append(("nntp", f, 0, 1, "rows"))
    for f in sorted(glob.glob(str(SHARDS["usenet3"] / "shard-*.jsonl.gz"))): J += [("usenet3", f, s, NSUB_U3, "rows") for s in range(NSUB_U3)]
    for f in sorted(glob.glob(str(SHARDS["usenet"] / "shard-*.jsonl.gz"))): J.append(("usenet", f, 0, 1, "hash"))
    return J


def rows():
    from multiprocessing import get_context
    WD.mkdir(parents=True, exist_ok=True); fusion_keys(); S0, C, F = lib(); t0 = time.time()
    C._i224_job.G = pickle.load(open(C.VDIR0 / "cands.pkl", "rb"))                      # loaded once in the parent, shared by the forked workers
    J = jobs_rows(); lim = int(os.environ.get("LIMIT", "0"))
    if os.environ.get("ONLY"): J = [j for j in J if j[0] in os.environ["ONLY"].split(",")]
    if lim: J = J[:lim]
    J2 = [(v, f) for v in STORE224 for f in sorted(glob.glob(str(USTORE / v / "*.parquet")))]
    log(f"jobs: {len(J)} shard jobs + {len(J2)} store-224 parts | workers {os.environ.get('NPROC', '12')}")
    summ = collections.defaultdict(lambda: collections.Counter()); n = 0
    with get_context("fork").Pool(int(os.environ.get("NPROC", "12")), maxtasksperchild=8) as p:
        if not lim:
            for ven, stem, r in p.imap_unordered(store224_job, J2):
                if r: summ["s224_" + ven].update(r)
            log("store-224 done", {k: dict(v) for k, v in summ.items()})
        for ven, stem, r in p.imap_unordered(rows_job, J):
            n += 1
            if r: summ[ven].update(r)
            if n % 20 == 0 or n == len(J): log(f"rows {n}/{len(J)} ({time.time() - t0:.0f}s) | " + " | ".join(f"{k} {dict(v)}" for k, v in summ.items()))
    json.dump({k: dict(v) for k, v in summ.items()}, open(WD / f"rows_summary{'_lim' if lim else ''}.json", "w"), indent=1)


def control_rows():
    """positive control (d), text part: the row builder on the existing venue 'usenet' (its ingest shards) against the store rows built by 140 finalize:
    uncapped rows must have identical documents; their 292 cleaning must equal the p3 text; 224 features must equal the cleaned production 224 rows"""
    import pyarrow.parquet as pq
    S0, C, F = lib(); res = {}; shard = int(os.environ.get("CTL_SHARD", "5"))
    t = pq.read_table(USTORE / "usenet" / f"part-{shard:02d}.parquet", columns=["author", "era", "n_words", "docs"]).to_pydict()
    store = {(a, int(e)): (n, d) for a, e, n, d in zip(t["author"], t["era"], t["n_words"], t["docs"])}
    A = collections.defaultdict(list)
    for a, ym, x in read_shard(SHARDS["usenet"] / f"shard-{shard:02d}.jsonl.gz"):
        if len(x) < 60 or S0.SKIP.search(x): continue
        A[a].append((int(ym), x))
    mine = {}
    for a, docs in A.items():
        for e, dd in finalize_author(S0, "usenet", a, docs).items(): mine[(a, e)] = [x for _, x in dd]
    unc = [k for k, (n, d) in store.items() if n <= CAP]; same = sum(1 for k in unc if sorted(mine.get(k, [])) == sorted(store[k][1])); same_order = sum(1 for k in unc if mine.get(k) == list(store[k][1]))
    res["finalize"] = {"store_rows": len(store), "uncapped_store_rows": len(unc), "identical_documents_as_multiset": same, "identical_order": same_order,
                       "note": "document order inside a row follows the ingest line order of the shard file; the store was finalized from an earlier ingest pass", "rows_only_mine": len(set(mine) - set(store)), "rows_only_store": len(set(store) - set(mine)),
                       "capped_rows_same_words_band": sum(1 for k, (n, d) in store.items() if n > CAP and k in mine)}
    sc = C.scan_rows("u"); want = {"usenet": {k for k in unc[:400] if sc.get(("usenet",) + k, (False, 0))[0]}}; p3 = C.p3_docs("u", want); ok = 0; nc = 0
    rng = random.Random(295); samp = rng.sample(unc, min(400, len(unc)))
    for k in samp:
        cd, _, ch = C.clean_row(list(store[k][1])); ref = p3.get(("usenet",) + k) if sc.get(("usenet",) + k, (False, 0))[0] else list(store[k][1])
        if ref is None: continue
        nc += 1; ok += cd == ref
    res["clean"] = {"compared": nc, "identical": ok}
    meta = json.load(open(W292 / "variant_p3/rows.json")); Zp = np.load(W292 / "variant_p3/profiles.npz"); ip, ix, dt = Zp["indptr"], Zp["indices"], Zp["data"]
    pos = {(m[1], int(m[2])): j for j, m in enumerate(meta) if m[0] == "usenet"}; items = []
    for k in samp:
        if k in pos:
            cd, _, _ = C.clean_row(list(store[k][1])); items.append((pos[k], "usenet", k[0], k[1], cd))
    r = C._i224_job(items[:200]); eq = 0
    for j, n, ii, cc in r:
        a = dict(zip(ix[ip[j]:ip[j + 1]].tolist(), dt[ip[j]:ip[j + 1]].tolist())); b = dict(zip(ii.tolist(), cc.tolist())); eq += a == b and n == meta[j][3]
    res["i224"] = {"compared": len(r), "identical": eq}
    # documents are compared as multisets: the store was finalized from an earlier ingest pass of the same shard, so the line order differs, and where two
    # documents share their normalised first 400 characters the cross-post rule keeps whichever comes first (the remaining < 1 % of rows)
    res["passed"] = bool(same >= 0.99 * len(unc) and ok == nc and eq == len(r) and not res["finalize"]["rows_only_mine"] and not res["finalize"]["rows_only_store"]); json.dump(res, open(WD / "control_rows.json", "w"), indent=1); log("CONTROL rows", res)


# ---------------------------------------------------------------- embed: 141 + production projection of the new verifier rows (+ 40 control rows)
CTL_N = 40


def ctl_rows():
    """40 unchanged-by-hand control rows: existing backend 'usenet' rows (era <= 2), their cleaned text as the harness uses it"""
    import torch
    S0, C, F = lib(); Z = torch.load(W292 / "views_p3/backend_minch5.pt", weights_only=False); V = np.asarray(Z["venue"]).astype(str); A = list(Z["author"]); E = np.asarray(Z["era"]).astype(int)
    un = set(np.load(W292 / "views_p3/unavail_p3.npy").tolist()); cand = [i for i in range(len(V)) if V[i] == "usenet" and E[i] <= 2 and i not in un]
    pick = sorted(random.Random(2951).sample(cand, CTL_N)); want = {"usenet": {(A[i], int(E[i])) for i in pick}}; sc = C.scan_rows("u")
    ch = {"usenet": {k for k in want["usenet"] if sc.get(("usenet",) + k, (False, 0))[0]}}; p3 = C.p3_docs("u", ch); od = C.orig_docs(USTORE, want)
    return pick, [(A[i], int(E[i]), p3.get(("usenet", A[i], int(E[i]))) or od[("usenet", A[i], int(E[i]))]) for i in pick]


def embed():
    import torch
    S0, C, F = lib(); vd = WD / "views"; vens = [f"p95_{v}" for v in NEWV if glob.glob(str(USTORE / f"p95_{v}" / "*.parquet"))]
    pick, crec = ctl_rows()
    if not (USTORE / "p95_ctl").exists(): C.write_venue("p95_ctl", crec)
    only = os.environ.get("ONLY"); todo = [v for v in vens + ["p95_ctl"] if not (vd / v / "slots.json").exists() and (not only or v[4:] in only.split(","))]; t0 = time.time()
    if todo: C.embed141(todo, vd); log(f"141 embed of {todo} ({time.time() - t0:.0f}s)")
    if only: return                                                                    # early start on one finished venue; assembly in the full run
    out = {"venue": [], "author": [], "era": [], "n": [], "Y": {"S": [], "L": []}}
    for ven in vens:
        sl = json.load(open(vd / ven / "slots.json")); meta, nch, Y = C.project(vd, ven, [GROUP141[ven[4:]]] * len(sl))
        out["venue"] += [ven[4:]] * len(meta); out["author"] += [a for a, _, _ in meta]; out["era"] += [int(e) for _, e, _ in meta]; out["n"].append(nch)
        for k in "SL": out["Y"][k].append(Y[k].half())
        log(f"projected {ven}: {len(meta)} rows, chunks median {float(np.median(nch)):.0f}")
    out["n"] = np.concatenate(out["n"]).astype(np.float32); out["Y"] = {k: torch.cat(v) for k, v in out["Y"].items()}; torch.save(out, WD / "backend_new.pt")
    Z = torch.load(W292 / "views_p3/backend_minch5.pt", weights_only=False); meta, nch, Y = C.project(vd, "p95_ctl", ["usenet"] * CTL_N); pos = {(a, int(e)): j for j, (a, e, _) in enumerate(meta)}
    cs = {k: [float(torch.nn.functional.cosine_similarity(Y[k][pos[(Z["author"][i], int(Z["era"][i]))]], Z["Y"][k][i].float(), dim=0)) for i in pick] for k in "SL"}
    dn = [float(nch[pos[(Z["author"][i], int(Z["era"][i]))]] - float(Z["n"][i])) for i in pick]
    res = {"rows": len(out["venue"]), "by_venue": dict(collections.Counter(out["venue"])), "control_cos_S_min": min(cs["S"]), "control_cos_L_min": min(cs["L"]), "control_n_chunks_max_abs_diff": max(map(abs, dn)),
           "passed": bool(min(cs["S"]) >= 0.9999 and min(cs["L"]) >= 0.9999)}
    json.dump(res, open(WD / "embed.json", "w"), indent=1); log("embed", res)


# ---------------------------------------------------------------- luar: LUAR-CRUD canon_ne of the new verifier rows (292 luar_embed = 266 windows / model)
def luar():
    import pyarrow.parquet as pq, torch
    S0, C, F = lib(); od = WD / "luar"; od.mkdir(exist_ok=True); t0 = time.time(); only = os.environ.get("ONLY")
    parts = [(v, f) for v in NEWV for f in sorted(glob.glob(str(USTORE / f"p95_{v}" / "*.parquet"))) if not only or v in only.split(",")]
    for j, (v, f) in enumerate(parts):
        of = od / f"{v}_{Path(f).stem}.npz"
        if not of.exists():
            t = pq.read_table(f, columns=["author", "era", "docs"]).to_pydict(); x = C.luar_embed([(f"{v}|{a}|{int(e)}", list(d)) for a, e, d in zip(t["author"], t["era"], t["docs"])])
            np.savez(str(of) + ".tmp.npz", author=np.array(t["author"], dtype=object), era=np.array(t["era"], np.int8), X=x); os.replace(str(of) + ".tmp.npz", of)
        if j % 50 == 0: log(f"LUAR parts {j + 1}/{len(parts)} ({time.time() - t0:.0f}s)")
    if only: return
    B = torch.load(WD / "backend_new.pt", weights_only=False); pos = {(v, a, e): j for j, (v, a, e) in enumerate(zip(B["venue"], B["author"], B["era"]))}
    X = np.zeros((len(pos), 512), np.float16); have = np.zeros(len(pos), bool)
    for v, f in parts:
        z = np.load(od / f"{v}_{Path(f).stem}.npz", allow_pickle=True)
        for a, e, x in zip(z["author"], z["era"], z["X"]):
            k = (v, str(a), int(e))
            if k in pos: X[pos[k]] = x; have[pos[k]] = True
    np.save(WD / "luar_new.npy", X); np.save(WD / "luar_new_have.npy", have)
    pick, crec = ctl_rows(); xc = C.luar_embed([(f"usenet|{a}|{e}", d) for a, e, d in crec]).astype(np.float32); ref = np.load(W292 / "pu_p3/luar/LUAR-CRUD_canon_ne.full.npy", mmap_mode="r")[pick].astype(np.float32)
    cos = (xc * ref).sum(1) / (np.linalg.norm(xc, axis=1) * np.linalg.norm(ref, axis=1) + 1e-9)
    res = {"rows": len(X), "embedded": int(have.sum()), "control_cos_min": float(cos.min()), "control_cos_median": float(np.median(cos)), "passed": bool(cos.min() >= 0.9999 and have.all()), "sec": time.time() - t0}
    json.dump(res, open(WD / "luar.json", "w"), indent=1); log("luar", res)


# ---------------------------------------------------------------- score: Satoshi's channels for every new / changed unit (vectorised scorers)
def t293():
    T3 = mod("t293", "293_prose_phase3.py"); assert T3.MODE == "clean"; return T3


def vscore(ctx, H, cname, q, T, views=("S", "L", "U"), B=4096, tstc=None):
    """293 verif_set tgt_score for MANY targets: q (backend row) against merged target profiles T[k] = (Mt (N, d) cpu tensor, nt (N,)), normalised exactly as
    score_one normalises a pool entry of cache `cname` (query-side stats over the pool sample, target-side stats over the cohort sample); returns per-view arrays"""
    import torch
    DEV = H.DEV; c = ctx._pc[cname]; qi = torch.as_tensor([int(q)], device=DEV); out = {}
    for k in views:
        Yk, nk = ctx.views[k]["Y"], ctx.views[k]["nv"]; Sq = ctx.raw(k, Yk[qi], nk[qi], c[1][k], c[2][k]); qst = H.cstats(Sq[:, c[3]]); Mt, nt = T[k]; N = len(nt); xs = []; ms = []; ss = []
        have = tstc is not None and (cname, k) in tstc
        for i in range(0, N, B):
            Mb = Mt[i:i + B].to(DEV).float(); nb = nt[i:i + B].to(DEV).float(); xs.append(ctx.raw(k, Yk[qi], nk[qi], Mb, nb)[0])
            if not have: st = H.cstats(ctx.raw(k, Mb, nb, Yk[c[4]], nk[c[4]]))["as200"]; ms.append(st[0]); ss.append(st[1])
        tst = tstc[(cname, k)] if have else {"as200": (torch.cat(ms), torch.cat(ss))}
        if tstc is not None: tstc[(cname, k)] = tst                                     # target-side stats depend on the cache (cohort sample) only, not on the query
        x = torch.cat(xs)[None]; out[k] = H.apply_norm(x, qst, tst, "as200")[0].double().cpu().numpy()
    return out


def merged_profiles(ctx, groups, newY, newn):
    """targets = groups of rows: [(old backend rows, new rows)]; chunk-weighted mean per view (142 merge / tgt_score), cos views re-normalised; nt = sum of nv"""
    import torch
    T = {}
    for k in ("S", "L", "U"):
        Yo = ctx.views[k]["Y"]; no = torch.from_numpy(np.asarray(ctx.n, np.float32)); nvo = ctx.views[k]["nv"].cpu(); Yn = newY[k]; d = Yo.shape[1]
        M = torch.zeros(len(groups), d); w = torch.zeros(len(groups)); nt = torch.zeros(len(groups))
        oi = np.array([i for g in groups for i in g[0]], np.int64); og = np.array([j for j, g in enumerate(groups) for _ in g[0]], np.int64)
        ni = np.array([i for g in groups for i in g[1]], np.int64); ng = np.array([j for j, g in enumerate(groups) for _ in g[1]], np.int64)
        for s in range(0, len(oi), 65536):
            ii = torch.from_numpy(oi[s:s + 65536]); gg = torch.from_numpy(og[s:s + 65536]); ww = no[ii]
            M.index_add_(0, gg, Yo[ii.to(Yo.device)].float().cpu() * ww[:, None]); w.index_add_(0, gg, ww); nt.index_add_(0, gg, nvo[ii])
        for s in range(0, len(ni), 65536):
            ii = torch.from_numpy(ni[s:s + 65536]); gg = torch.from_numpy(ng[s:s + 65536]); ww = torch.from_numpy(newn[ni[s:s + 65536]])
            M.index_add_(0, gg, Yn[ii].float() * ww[:, None]); w.index_add_(0, gg, ww); nt.index_add_(0, gg, ww)
        M = M / w[:, None]
        if ctx.views[k]["kind"] == "cos": M = torch.nn.functional.normalize(M, dim=1)
        T[k] = (M, nt)
    return T


F0_GUARD = os.environ.get("F0_GUARD", "1") == "1"                            # addendum 29 Nov ~22:50: f0 floor below the pool's 95th percentile


def f0_guarded(H1, pool):
    """291 f0_fn of the pool, with the F0 guard (addendum 29 Nov ~22:50): below the 95th percentile u (histogram part) f0 >= f0_min, f0_min = min of f0 over
    the pool's own scores (so the guard is a no-op at every pool score); exponential tail above u unchanged.  Returns (f0, info)"""
    f = H1.f0_fn(pool)
    if not F0_GUARD: return f, {"guard": False}
    u = float(np.quantile(pool, 0.95)); fmin = float(f(pool).min())
    def g(s):
        s = np.asarray(s, float); o = f(s); lo = s <= u; o[lo] = np.maximum(o[lo], fmin); return o
    g.raw = f; return g, {"guard": True, "u95": u, "f0_min": fmin, "pool_min": float(pool.min()), "pool_max": float(pool.max())}


def lr_fixed_f0(x, arr, tp, H1, B=20000, info=None):
    """f1 / f0 with f0 = density of the ORIGINAL pool vector `arr` (293 satoshi_named rule) + the F0 guard, KDE in batches; `info` (dict) gets guard counts"""
    ok = np.isfinite(arr); f0, gi = f0_guarded(H1, arr[ok]); tp = np.asarray(tp, float); bw = max(0.5, 1.06 * tp.std() * len(tp) ** -0.2); out = np.full(len(x), np.nan); m = np.isfinite(x)
    xi = x[m]; r = np.empty(len(xi)); nfl = 0
    for s in range(0, len(xi), B):
        r[s:s + B] = H1.kde(xi[s:s + B], tp, bw) / f0(xi[s:s + B])
        if gi["guard"]: nfl += int((f0.raw(xi[s:s + B]) < f0(xi[s:s + B])).sum())
    out[m] = r
    if info is not None:
        info.update(gi); info.update({"n_targets": int(m.sum()), "n_f0_raised_by_guard": nfl, "n_above_pool_max": int((xi > float(arr[ok].max())).sum()), "n_below_pool_min": int((xi < float(arr[ok].min())).sum()),
                     "n_LR_gt_1": int((r > 1).sum()), "max_LR": float(np.nanmax(r)) if len(r) else None})
    return out


def idio_mats():
    """293 idio_named's matrices (copied verbatim up to the percentile vectors) -> dict of everything the new-row scorer needs"""
    import scipy.sparse as sp, pickle
    from scipy.stats import rankdata
    T3 = t293(); H1 = T3.h291(); t0 = time.time(); V2 = mod("v224", "224_variant_profile.py"); F = mod("f215", "215_fusion.py")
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
    return dict(X=X, W=W, new=new, Fn=Fn, F0=F0, tmask=tmask, bd=bd, fam=fam, ven=ven, aut=aut, era=era, idm=idm, satrows=satrows, score=score, binq=binq, units=units, unit_T=unit_T,
                pcvec=pcvec, V2=V2, R=R, C=C, ident=ident, keys=keys)


def to_kept(I, ind, ptr):
    """224 feature rows in the production feature space F0 (flat indices + row pointers) -> binary CSR over the kept forms (production `new` map)"""
    import scipy.sparse as sp
    nn = I["new"][ind.astype(np.int64)]; okf = nn >= 0; seg = np.repeat(np.arange(len(ptr) - 1), np.diff(ptr))[okf]; cols = nn[okf]
    Xn = sp.csr_matrix((np.ones(len(cols), np.float32), (seg, cols)), shape=(len(ptr) - 1, I["Fn"])); Xn.sum_duplicates(); Xn.data[:] = 1; return Xn


def new_row_pcs(I, Xn, bn, famn, Qs, exm=None):
    """percentile of every new row among the ordinary production rows of its band in its family (R4), for each query score vector; joint = min over queries"""
    import scipy.sparse as sp
    ordinary = (I["ven"] != "named") & ~I["idm"]
    if exm is not None: ordinary &= ~exm
    out = []
    for Q, S_old in Qs:
        pc = np.full(Xn.shape[0], np.nan); s_new = np.zeros(Xn.shape[0])
        for b in np.unique(bn):
            m = np.flatnonzero(bn == b); s_new[m] = np.asarray(Xn[m] @ sp.csr_matrix(Q.multiply(I["W"][b][None, :])).T.toarray()).ravel()
        for (fm, b) in {(f, int(b)) for f, b in zip(famn, bn)}:
            fams = ("mail",) if fm == "mail" else ("slashdot", "reddit", "hn"); ref = np.sort(S_old[ordinary & np.isin(I["fam"], fams) & (I["bd"] == b)])
            m = np.flatnonzero((famn == fm) & (bn == b)); s = s_new[m]; lo = np.searchsorted(ref, s, "left"); hi = np.searchsorted(ref, s, "right")
            pc[m] = (1 + (len(ref) - hi) + 0.5 * (hi - lo)) / (len(ref) + 2)
        out.append(pc)
    return np.minimum.reduce(out) if len(out) > 1 else out[0]


def load_new_rows(I):
    """every new row from the rows stage: verifier rows (unit per backend_new row) and 224 rows (binary CSR over the kept forms, band, family, unit)"""
    import torch, scipy.sparse as sp
    S0, C, F = lib(); fk = fusion_keys(); V2 = mod("v224", "224_variant_profile.py"); Xs, n224, unit224, fam224 = [], [], [], []; vunit = {}
    for ven in NEWV:
        for f in sorted(glob.glob(str(WD / "rows" / ven / "*.npz"))):
            if f.endswith("_hash.npz"): continue
            z = np.load(f, allow_pickle=True)
            for a, e, u, iv in zip(z["author"], z["era"], z["unit"], z["is_ver"]):
                if iv: vunit[(ven, str(a), int(e))] = str(u)
            if len(z["i224_row"]):
                Xs.append(to_kept(I, z["i224_ind"], z["i224_ptr"])); n224 += z["i224_n"].tolist(); unit224 += [str(z["unit"][r]) for r in z["i224_row"]]; fam224 += [FAMILY224[ven]] * len(z["i224_row"])
    for ven in STORE224:
        for f in sorted(glob.glob(str(WD / "rows" / f"s224_{ven}" / "*.npz"))):
            z = np.load(f, allow_pickle=True); ok = np.array([in_fusion(fk, str(u).split("|")[0], str(u)) for u in z["unit"]], bool)
            if not ok.any(): continue
            X = to_kept(I, z["i224_ind"], z["i224_ptr"]); Xs.append(X[np.flatnonzero(ok)]); n224 += z["i224_n"][ok].tolist(); unit224 += [str(u) for u in z["unit"][ok]]; fam224 += [FAMILY224[ven]] * int(ok.sum())
    B = torch.load(WD / "backend_new.pt", weights_only=False) if (WD / "backend_new.pt").exists() else None
    return dict(X=sp.vstack(Xs).tocsr() if Xs else sp.csr_matrix((0, I["Fn"]), dtype=np.float32), n224=np.array(n224), unit224=np.array(unit224, dtype=object), fam224=np.array(fam224),
                band224=np.array([V2.band(x) for x in n224], np.int64), B=B, vunit=vunit)


def verifier_targets(ctx, P, F, vu, newY, newn):
    """MP-pool targets: one merged profile per unit = its existing MP pool rows (changed units) + its new verifier rows"""
    V, A = ctx.venue.astype(str), ctx.author; mp = P["MP"] & ctx.avail
    vunits = sorted(set(vu)); vix = {u_: j for j, u_ in enumerate(vunits)}; old_rows = collections.defaultdict(list)
    for i in np.flatnonzero(mp):
        k = F.unit_key(V[i], A[i])
        if k in vix: old_rows[k].append(int(i))
    groups = [(old_rows.get(u_, []), []) for u_ in vunits]
    for j, u_ in enumerate(vu): groups[vix[u_]][1].append(j)
    return vunits, merged_profiles(ctx, groups, newY, newn), [u_ for u_ in vunits if old_rows.get(u_)]


def new_verifier_inputs(ctx, NR):
    import torch
    V = ctx.venue.astype(str); Bn = NR["B"]; vkeys = list(zip(Bn["venue"], Bn["author"], Bn["era"])); vu = [NR["vunit"].get((v, a, int(e))) for v, a, e in vkeys]; assert all(x is not None for x in vu)
    have = np.load(WD / "luar_new_have.npy"); Xl = np.load(WD / "luar_new.npy").astype(np.float32); assert have.all()
    q_us = int(np.flatnonzero(V == "usenet")[0]); Un = torch.stack([ctx.u_inject(Xl[j], q_us).cpu() for j in range(len(Xl))])         # realnap + 'usenet' group mean + cosine (R3)
    return vu, {"S": Bn["Y"]["S"], "L": Bn["Y"]["L"], "U": Un}, Bn["n"].astype(np.float32)


def score():
    import torch
    T3 = t293(); H1 = T3.h291(); S0, C, F = lib(); t0 = time.time(); ctl = {}
    I = idio_mats(); NR = load_new_rows(I); names_old = json.load(open(W293 / f"names_named{NTAG}.json")); Zo = np.load(W293 / f"satoshi_orderings_named{NTAG}.npz"); iold = {n_: i for i, n_ in enumerate(names_old)}
    log(f"new rows: verifier {len(NR['vunit'])}, 224 {len(NR['n224'])}, kept-form nnz {NR['X'].nnz:,} ({time.time() - t0:.0f}s)")
    # ---- up channel
    ctx, H = T3.build_ctx(); V, E, A = ctx.venue.astype(str), ctx.era, ctx.author; P, C_, M, PRE = H1.masks(V, E, A); BT = V == "btalk"; CR = V == "crypto"
    vu, newY, newn = new_verifier_inputs(ctx, NR)
    vunits, T, changed_v = verifier_targets(ctx, P, F, vu, newY, newn)
    log(f"verifier targets: {len(vunits)} units ({len(changed_v)} changed: old MP rows + new rows) ({time.time() - t0:.0f}s)")
    Q = {"list member": [i for i in np.flatnonzero(CR) if A[i] == "satoshi-list"], "own e-mail corpus": [i for i in ctx.named if A[i] == "SATOSHI|email"],
         "own forum corpus": [i for i in ctx.named if A[i] == "SATOSHI|forum"], "forum account": [i for i in np.flatnonzero(BT) if A[i].lower() == "satoshi"]}
    COH = {"list member": CR, "own e-mail corpus": M & (E == 3), "own forum corpus": C_ & (E == 3), "forum account": BT}; PN = {"MP": "usenet+lists pre"}
    sv = np.load(W293 / "vec/satoshi.npz"); hup, v10 = T3.up_h1(); VW = ["S", "L", "U"]; fP = H.lin({"S": 1.7, "L": 0.3}); fU = H.lin(T3.SPEC["weights"])
    lrs = []; ctl["vectors"] = {}; ctl["pool_entries_as_targets"] = {}; tim = {}
    for ql in ("forum account", "own e-mail corpus", "list member"):
        k = "MP"; cname = f"sat|{ql}|{k}"; lab = f"{ql} -> {PN[k]}"; t1 = time.time()
        per, up = ctx.score_one(int(Q[ql][0]), cname, P[k], COH[ql], VW, ("as200",)); s = per["as200"]; sp_ = fP(s).cpu().numpy(); su_ = fU(s).cpu().numpy(); tim[f"cache {lab}"] = time.time() - t1
        ctl["vectors"][lab] = [float(np.nanmax(np.abs(sp_.astype(float) - sv[lab].astype(float)))), float(np.nanmax(np.abs(su_.astype(float) - sv[lab + "|up"].astype(float))))]
        c = ctx._pc[cname]; Tp = {kk: (c[1][kk].cpu(), c[2][kk].cpu()) for kk in VW}; t1 = time.time(); o = vscore(ctx, H, cname, Q[ql][0], Tp); tim[f"pool as targets {lab} ({len(up)})"] = time.time() - t1
        ctl["pool_entries_as_targets"][lab] = [float(np.max(np.abs(fP(o) - sp_.astype(float)))), float(np.max(np.abs(fU(o) - su_.astype(float))))]
        t1 = time.time(); o = vscore(ctx, H, cname, Q[ql][0], T); tim[f"new targets {lab} ({len(vunits)})"] = time.time() - t1; x = fU(o)
        tp = hup["IM"] if ql == "own e-mail corpus" else (v10["null: " + lab]["true_scores"] if ql == "list member" and v10.get("null: " + lab, {}).get("true_scores") else hup["cross"])
        arr0 = sv[lab + "|up"].astype(np.float64); gi = {}; lrs.append(lr_fixed_f0(x, arr0, tp, H1, info=gi)); ctl.setdefault("f0_guard", {})[lab] = gi
        ref = H1.lr_vec(arr0, tp); own = lr_fixed_f0(arr0, arr0, tp, H1)                               # control a3: the guard is a no-op on every pool entry
        ctl.setdefault("a3_guard_noop_on_pool", {})[lab] = bool(np.array_equal(np.isnan(ref), np.isnan(own)) and np.array_equal(ref[np.isfinite(ref)], own[np.isfinite(own)]))
        ctl.setdefault("x_raw", {})[lab] = x
        log(f"{lab}: control {ctl['vectors'][lab]} pool-as-targets {ctl['pool_entries_as_targets'][lab]} | {tim}")
        ctx._pc = {}; torch.cuda.empty_cache()
    up_new = np.maximum(1.0, np.fmax.reduce(lrs)); ok_a = all(max(v) < 1e-3 for v in ctl["vectors"].values()) and all(max(v) < 1e-3 for v in ctl["pool_entries_as_targets"].values()); ctl["a_passed"] = bool(ok_a)
    xr = ctl.pop("x_raw"); np.savez(WD / "up_new_raw.npz", units=np.array(vunits, dtype=object), **{k.split(" -> ")[0]: v for k, v in xr.items()}, **{"LR|" + k.split(" -> ")[0]: v for k, v in zip(xr, lrs)})
    if F0_GUARD: ctl["a3_passed"] = bool(all(ctl["a3_guard_noop_on_pool"].values())); ctl["a_passed"] = bool(ok_a and ctl["a3_passed"])
    del ctx; torch.cuda.empty_cache()
    # full recompute of the old up vector (293 satoshi_vectors rule), with the MP entries of changed units removed -> their best other-key value
    u = H1.Universe(); svf = [k for k in sv.files if not k.endswith("|up")]; pool_of = {"comment sites pre": "CP", "usenet+lists pre": "MP", "cryptography + cypherpunks lists before Nov 2008": "CRP", "Stack Overflow 2008-12": "SOP"}
    Uu = np.ones(u.N); Uu_x = np.ones(u.N); chg = set(changed_v); excl = np.array([u.names[j] in chg for j in u.vmap["MP"]])
    for k in svf:
        pk = pool_of[k.split(" -> ")[1]]; arr = sv[k + "|up"].astype(np.float64)
        tp = hup["IM"] if (k.startswith("own e-mail corpus") and pk in ("MP", "CRP")) else (v10["null: " + k]["true_scores"] if k.startswith("list member") and v10.get("null: " + k, {}).get("true_scores") else hup["cross"])
        lr = H1.lr_vec(arr, tp); ok = np.isfinite(lr); np.fmax.at(Uu, u.vmap[pk][ok], lr[ok]); okx = ok & ~(excl if pk == "MP" else np.zeros(len(ok), bool)); np.fmax.at(Uu_x, u.vmap[pk][okx], lr[okx])
    Zs = np.load(W293 / "satoshi_orderings.npz"); ctl["up_recompute_equals_stored"] = bool(np.array_equal(Uu, Zs["ch_up"])); log("up recompute equals stored:", ctl["up_recompute_equals_stored"])
    # ---- idio channel
    sat_q = {qn: I["binq"](I["X"][[I["satrows"][qn]]], I["tmask"]) for qn in ("forum", "email")}; S_ = {qn: I["score"](sat_q[qn])[0] for qn in sat_q}
    PC = {qn: I["pcvec"](S_[qn], I["idm"]) for qn in S_}; Tj, bbj = I["unit_T"](np.minimum(PC["forum"], PC["email"])); ref = np.load(W293 / "idio/satoshi.npz")
    ctl["b_T_joint_max_abs_diff"] = float(np.nanmax(np.abs(Tj.astype(float) - ref["T_joint"].astype(float)))); ctl["b_passed"] = bool(ctl["b_T_joint_max_abs_diff"] < 1e-6 and (np.isnan(Tj) == np.isnan(ref["T_joint"])).all() and (bbj == ref["bb_joint"]).all())
    t1 = time.time(); Xn = NR["X"]; pcj = new_row_pcs(I, Xn, NR["band224"], NR["fam224"], [(sat_q[qn], S_[qn]) for qn in ("forum", "email")]); tim["idio new rows"] = time.time() - t1
    log(f"idio: {Xn.shape[0]} new rows scored ({time.time() - t1:.0f}s) | control b {ctl['b_T_joint_max_abs_diff']}")
    iu = {u_: j for j, u_ in enumerate(I["units"])}; Tnew = {}
    for j, u_ in enumerate(NR["unit224"]):
        x = pcj[j]
        if u_ not in Tnew or x < Tnew[u_][0]: Tnew[u_] = (x, int(NR["band224"][j]))
    for u_, (x, b) in list(Tnew.items()):                                            # changed units: old rows first (min keeps the first best row)
        if u_ in iu and np.isfinite(Tj[iu[u_]]) and Tj[iu[u_]] <= x: Tnew[u_] = (float(Tj[iu[u_]]), int(bbj[iu[u_]]))
    P1prod = json.load(open(W293 / "idio/tables.json"))["P1prod"]; iunits = sorted(Tnew); Tv = np.array([Tnew[x][0] for x in iunits]); bbv = np.array([Tnew[x][1] for x in iunits])
    v1, _ = H1.idio_rules(Tv, bbv, np.ones(len(Tv), int), np.zeros(len(Tv), int), P1prod); idio_new = dict(zip(iunits, np.where(np.isfinite(v1), v1, 1.0)))
    # ---- assemble: channel values of every new / changed unit
    allu = sorted(set(vunits) | set(iunits)); up_of = dict(zip(vunits, up_new)); res_up = []; res_id = []
    for u_ in allu:
        if u_ in up_of: res_up.append(max(up_of[u_], Uu_x[u.idx[u_]]) if u_ in u.idx else up_of[u_])
        else: res_up.append(float(Zo["ch_up"][iold[u_]]) if u_ in iold else 1.0)
        res_id.append(idio_new[u_] if u_ in idio_new else (float(Zo["ch_idio"][iold[u_]]) if u_ in iold else 1.0))
    np.savez(WD / "channels_new.npz", units=np.array(allu, dtype=object), up=np.array(res_up), idio=np.array(res_id), in_old=np.array([x in iold for x in allu]), has_ver=np.array([x in up_of for x in allu]), has_idio=np.array([x in idio_new for x in allu]))
    ctl["timings_sec"] = tim; ctl["units"] = {"total": len(allu), "new": int(sum(x not in iold for x in allu)), "changed": int(sum(x in iold for x in allu)), "verifier": len(vunits), "idio": len(iunits)}
    json.dump(ctl, open(WD / "score.json", "w"), indent=1); log("SCORE", json.dumps(ctl)[:3000])
    if not (ctl["a_passed"] and ctl["b_passed"] and ctl["up_recompute_equals_stored"]): sys.exit("positive control (a)/(b) failed -> stop")


# ---------------------------------------------------------------- probes: R7 check - G probes re-ranked inside the enlarged universe
def probes():
    import torch, pyarrow.parquet as pq
    T3 = t293(); H1 = T3.h291(); S0, C, F = lib(); inner, cv = tables(); t0 = time.time()
    I = idio_mats(); NR = load_new_rows(I); u = H1.Universe(); hup, v10 = T3.up_h1(); assert list(u.iunits) == list(I["units"])
    ctx, H = T3.build_ctx(); V, E, A = ctx.venue.astype(str), ctx.era, ctx.author; P, C_, M, PRE = H1.masks(V, E, A); BT = V == "btalk"; VW = ["S", "L", "U"]; fU = H.lin(T3.SPEC["weights"]); DEV = H.DEV
    vu, newY, newn = new_verifier_inputs(ctx, NR); vunits, T, changed_v = verifier_targets(ctx, P, F, vu, newY, newn)
    ch = np.load(WD / "channels_new.npz", allow_pickle=True); allu = [str(x) for x in ch["units"]]; newu = [x for x in allu if x not in u.idx]; nix = {x: j for j, x in enumerate(newu)}; N0 = u.N
    gidx = lambda x: u.idx[x] if x in u.idx else N0 + nix[x]
    vt_idx = np.array([gidx(x) for x in vunits]); chg_idx = np.array(sorted({u.idx[x] for x in changed_v}), np.int64)
    ugrp = collections.defaultdict(list)
    for j, x in enumerate(NR["unit224"]): ugrp[x].append(j)
    iu_list = sorted(ugrp); iu_rows = [np.array(ugrp[x]) for x in iu_list]; iu_g = np.array([gidx(x) for x in iu_list]); iu_old = np.array([I["units"].index(x) if False else -1 for x in iu_list])
    ipos = {x: j for j, x in enumerate(I["units"])}; iu_old = np.array([ipos.get(x, -1) for x in iu_list]); seg = np.repeat(np.arange(len(iu_list)), [len(r) for r in iu_rows]); flat = np.concatenate(iu_rows)
    R0 = {(r["pid"], r["variant"]): r for r in map(json.loads, open(W293 / "ranks.jsonl"))}; out = []; ctl = {"old_N_rank_reproduced": 0, "old_N_rank_mismatch": [], "pool_vector_control": {}}; tstc = {}
    od = WD / "probes"; od.mkdir(exist_ok=True)
    for set_, sfx, dz, qk in T3.CONFIGS:
        if set_ not in ("g", "g4") or dz: continue
        PR = json.load(open(W293 / f"probes{sfx}.json")); dd = json.load(open(W293 / f"dedup{sfx}.json"))["probes"]; PR = [p for p in PR if dd[p["pid"]].get("status") == "ok"]
        qY = torch.load(W293 / f"qY{sfx}{dz}.pt", weights_only=False); slot = {s_: j for j, s_ in enumerate(qY["slots"])}; LQ = np.load(W293 / f"luarq_{T3.QVN[qk]}.npz", allow_pickle=True); lslot = {s_: j for j, s_ in enumerate(LQ["slots"])}
        prow = np.zeros(len(V), bool)
        for p in PR + json.load(open(W293 / "probes.json")): prow[p["rows"]] = True
        def cohort(p):
            if p["typ"] == "M": return "mail3", M & (E == 3) & ~prow
            if p["qv"] in ("btalk", "named_pp"): return "btalk", BT & ~prow
            return p["qv"] + "3", (V == p["qv"]) & (E >= 3) & ~prow
        qt = pq.read_table(USTORE / T3.QVN[qk] / "part-00.parquet", columns=["author", "era", "docs"]).to_pydict(); qdocs = {a: d for a, d in zip(qt["author"], qt["docs"])}
        PR.sort(key=lambda p: cohort(p)[0]); cur = None
        for p in PR:
            pid = p["pid"]; r0 = R0.get((pid, "plain"))
            if r0 is None or not r0["cls"].startswith("G"): continue
            of = od / f"{pid}.json"
            if of.exists(): out.append(json.load(open(of))); continue
            cn, coh = cohort(p)
            if cn != cur: ctx._pc = {}; tstc = {}; torch.cuda.empty_cache(); cur = cn
            q = p["q"]; sl = f"{pid}|full"; keepv = {k: (ctx.views[k]["Y"][q].clone(), ctx.views[k]["nv"][q].clone()) for k in VW}; sj = slot[sl]
            for k in "SL": ctx.views[k]["Y"][q] = qY["Y"][k][sj].to(DEV); ctx.views[k]["nv"][q] = float(qY["n"][sj])
            ctx.views["U"]["Y"][q] = ctx.u_inject(LQ["X"][lslot[sl]], q).to(DEV); ctx.views["U"]["nv"][q] = float(qY["n"][sj])
            cname = f"MP|{cn}"; per, up_ = ctx.score_one(int(q), cname, P["MP"], coh, VW, ("as200",)); su_ = fU(per["as200"]).double().cpu().numpy()
            vz = np.load(W293 / f"vec/{pid}.npz"); arr = vz["MP_up"].astype(np.float64)
            if cn not in ctl["pool_vector_control"]:
                c = ctx._pc[cname]; o_ = fU(vscore(ctx, H, cname, q, {kk: (c[1][kk].cpu(), c[2][kk].cpu()) for kk in VW})); fin = np.isfinite(arr)
                own = np.isin(up_, [int(ctx.ident[i]) for i in p["rows"]]); m_ = fin & ~own
                ctl["pool_vector_control"][cn] = {"score_one_vs_stored": float(np.max(np.abs(su_[m_] - arr[m_]))), "vscore_vs_score_one": float(np.max(np.abs(o_ - su_)))}
            x = fU(vscore(ctx, H, cname, q, T, tstc=tstc))
            for k in VW: ctx.views[k]["Y"][q], ctx.views[k]["nv"][q] = keepv[k]
            tp = hup["IM" if p["typ"] == "M" else "cross"]; gi = {}; lrn = lr_fixed_f0(x, arr, tp, H1, info=gi); ref_ = H1.lr_vec(arr, tp); own_ = lr_fixed_f0(arr, arr, tp, H1)
            gi["a3_guard_noop_on_pool"] = bool(np.array_equal(np.isnan(ref_), np.isnan(own_)) and np.array_equal(ref_[np.isfinite(ref_)], own_[np.isfinite(own_)])); ctl.setdefault("f0_guard", {})[pid] = gi; upv = np.where(np.isfinite(lrn), np.maximum(1.0, lrn), 1.0)
            # old universe: 293 channels; positive control = the old-N K_sum2 rank of ranks.jsonl
            p2 = dict(p); p2["k224s"] = dd[pid]["k224s"]; d = u.probe(p2, pid); chn = T3.channels(u, d, pid, H1, hup); keep = d["strg"].copy(); keep[d["t"]] = True
            K0 = np.log(np.maximum(rank_lr2(chn["up"], keep, inner["up"], "prod"), 1e-300)) + np.log(np.maximum(rank_lr2(chn["idio"], keep, inner["idio"], "prod"), 1e-300)); o0 = H1.order_info(K0, d["t"], d["strg"])
            if o0["rank"] == r0["K_sum2"]["rank"] and o0["N"] == r0["K_sum2"]["N"]: ctl["old_N_rank_reproduced"] += 1
            else: ctl["old_N_rank_mismatch"].append([pid, o0["rank"], r0["K_sum2"]["rank"]])
            Uux = np.ones(N0)
            for k in H1.POOLS:
                s_ = vz[k + "_up"].astype(np.float64); tpk = hup["IM" if (d["typ"] == "M" and k in ("MP", "CRP")) else "cross"]; lr = H1.lr_vec(s_, tpk); ok = np.isfinite(lr)
                if k == "MP": ok &= ~np.isin(d["vm"][k], chg_idx)
                np.fmax.at(Uux, d["vm"][k][ok], lr[ok])
            # idiolect: the probe's query row (291 feats_from_text = 292 _i224_job on the query slot text), percentiles of the new rows (R4), probe rows excluded
            r_ = C._i224_job([(0, p["qv"], p["qa"], p["qe"], list(qdocs[sl]))])[0]; Qf = to_kept(I, r_[2], np.array([0, len(r_[2])])); Qb = I["binq"](Qf, I["tmask"]); s_old = I["score"](Qb)[0]
            exm = I["idm"].copy(); exm[dd[pid]["excl224"]] = True
            if dd[pid].get("qrow224") is not None: exm[dd[pid]["qrow224"]] = True
            pcn = new_row_pcs(I, NR["X"], NR["band224"], NR["fam224"], [(Qb, s_old)], exm); Tu = np.minimum.reduceat(pcn[flat], np.r_[0, np.cumsum([len(r) for r in iu_rows])][:-1])
            first = np.full(len(iu_list), -1); hit = np.flatnonzero(pcn[flat] == Tu[seg]); uu, fi = np.unique(seg[hit], return_index=True); first[uu] = flat[hit[fi]]; bbu = NR["band224"][np.maximum(first, 0)]
            Told = np.where(iu_old >= 0, d["T"][np.maximum(iu_old, 0)], np.nan); bold = np.where(iu_old >= 0, d["bb"][np.maximum(iu_old, 0)], 0); use_old = np.isfinite(Told) & (Told <= Tu)
            Tu = np.where(use_old, Told, Tu); bbu = np.where(use_old, bold, bbu); v1, _ = H1.idio_rules(Tu, bbu.astype(int), np.ones(len(Tu), int), np.zeros(len(Tu), int), u.tab["P1prod"]); v1 = np.where(np.isfinite(v1), v1, 1.0)
            up_all = np.r_[chn["up"], np.ones(len(newu))]; idi_all = np.r_[chn["idio"], np.ones(len(newu))]
            up_all[chg_idx] = Uux[chg_idx]; up_all[vt_idx] = np.maximum(np.where(vt_idx < N0, up_all[np.minimum(vt_idx, len(up_all) - 1)], 1.0), upv); idi_all[iu_g] = v1
            strg = np.r_[d["strg"], np.ones(len(newu), bool)]; keep2 = strg.copy(); keep2[d["t"]] = True
            K = np.round(np.log(np.maximum(rank_lr2(up_all, keep2, inner["up"], "quantile"), 1e-300)) + np.log(np.maximum(rank_lr2(idi_all, keep2, inner["idio"], "quantile"), 1e-300)), KROUND)
            o1 = H1.order_info(K, d["t"], strg); rec = {k: r0[k] for k in ("pid", "cls", "fold5", "band", "true_words", "typ", "link")}; rec["K_old"] = r0["K_sum2"]; rec["K_full"] = o1; rec["f0_guard"] = gi
            rec["true_up_old_new"] = [float(chn["up"][d["t"]]), float(up_all[d["t"]])]; rec["true_idio_old_new"] = [float(chn["idio"][d["t"]]), float(idi_all[d["t"]])]
            json.dump(rec, open(of, "w")); out.append(rec); log(f"probe {pid} ({cn}): rank {r0['K_sum2']['rank']:.1f} of {r0['K_sum2']['N']} -> {o1['rank']:.1f} of {o1['N']} | old-N control {o0['rank'] == r0['K_sum2']['rank']} ({time.time() - t0:.0f}s)")
    ctl["probes"] = len(out); json.dump({"control": ctl, "records": out}, open(WD / "probes_full.json", "w"), indent=1); log("PROBES control", ctl)
    transfer_check(out)


def transfer_check(out=None):
    """R7: transferred cross-fitted tables (fitted on the old-N records, 293 evaluate's folds / strata) against where the true units land in the enlarged universe"""
    from scipy.stats import chi2
    H1 = t293().h291(); out = out or json.load(open(WD / "probes_full.json"))["records"]; rng = np.random.default_rng(0); res = {}
    for r in out: r["K_sum2"] = r["K_old"]
    def incls(r, c): return (r["cls"] == c) if c != "G_pooled" else r["cls"].startswith("G")
    def stratum(recs, band):
        s_ = [r for r in recs if r["band"] == band]; return s_ if len(s_) >= 10 else recs
    for cls in ("G_verified", "G_pooled"):
        for key, rule in (("K_old", "quantile"), ("K_full", "quantile"), ("K_full", "absolute")):
            rows = []; pred = np.zeros(8); obs = np.zeros(8); E0 = []; lts = []; rk = []
            for r in [r for r in out if incls(r, cls)]:
                tab = H1.fit_table(stratum([q for q in out if incls(q, cls) and q["fold5"] != r["fold5"]], r["band"]), "K_sum2"); o = r[key]; N = o["N"]; Nref = tab["N_ref"]
                f = qlr_of_blocks if rule == "quantile" else H1.lr_of_blocks; bl = f(tab, o["blocks"], N); vals = np.array([b[0] for b in bl]); cnt = np.array([b[1] for b in bl], float); lt = vals[o["block"]]; cnt[o["block"]] -= 1
                c0 = np.repeat([b[0] for b in o["blocks"]], [b[1] for b in o["blocks"]]).astype(int); c0[o["block"]] -= 1; c0 = c0[c0 > 0]; bl0 = f(tab, H1.rle(c0), N - 1); E0.append(sum(L_ * c_ for L_, c_ in bl0) / (N - 1))
                uv, inv = np.unique(np.round(np.log10(np.maximum(vals, 1e-300)), 6), return_inverse=True); cc = np.bincount(inv, weights=cnt)
                rows.append((np.r_[uv * math.log(10), math.log(max(lt, 1e-300))], np.r_[cc, 1.0], np.r_[np.zeros(len(uv)), 1.0], np.full(len(uv) + 1, -math.log(N))))
                pred += np.array(tab["P1"]); obs[H1.bin_of(o["rank"] * Nref / N if rule == "quantile" else o["rank"], Nref if rule == "quantile" else N)] += 1; lts.append(lt); rk.append((o["rank"], N))
            th = H1.logit_fit(rows); bs = np.array([H1.logit_fit(rows, np.bincount(rng.integers(0, len(rows), len(rows)), minlength=len(rows)), th) for _ in range(H1.NBOOT_LOGIT)])
            sl = [float(th[1]), float(np.quantile(bs[:, 1], .025)), float(np.quantile(bs[:, 1], .975))]
            pois = [{"bin": H1.BINS[i], "pred": float(pred[i]), "obs": int(obs[i]), "in_95": bool(chi2.ppf(0.025, 2 * obs[i]) / 2 <= pred[i] <= chi2.ppf(0.975, 2 * obs[i] + 2) / 2) if obs[i] > 0 else bool(pred[i] <= 3.69)} for i in range(8)]
            res[f"{cls}|{key}|{rule}"] = {"probes": len(rows), "N_median": float(np.median([n for _, n in rk])), "slope": sl, "E_H0_true_absent_mean": float(np.mean(E0)), "bins": pois,
                                        "G3_bins_pass": all(b["in_95"] for b in pois if b["pred"] >= 5), "slope_not_overclaiming": bool(sl[2] >= 1),
                                        "recall": {"top1": float(np.mean([x <= 1 for x, _ in rk])), "top10": float(np.mean([x <= 10 for x, _ in rk])), "top1pct": float(np.mean([x <= 0.01 * n for x, n in rk]))},
                                        "true_rank_old_full": [[r["K_old"]["rank"], r["K_full"]["rank"]] for r in out if incls(r, cls)] if key == "K_full" and rule == "quantile" else None}
            log(f"R7 {cls} {key} {rule}: slope {np.round(sl, 3).tolist()} bins {[(b['bin'], round(b['pred'], 1), b['obs']) for b in pois]} G3 {res[f'{cls}|{key}|{rule}']['G3_bins_pass']} E0 {np.mean(E0):.4f}")
    dec = all(res[f"{c}|K_full|quantile"]["G3_bins_pass"] and res[f"{c}|K_full|quantile"]["slope_not_overclaiming"] for c in ("G_verified", "G_pooled"))
    res["decision"] = {"transfer_used": bool(dec), "rule": "R7: for G verified and G pooled, every transferred bin with >= 5 predicted hits inside its Poisson interval and the slope CI not entirely below 1"}
    json.dump(res, open(WD / "transfer_check.json", "w"), indent=1); json.dump(res, open(OUT / "phase3_full_transfer_check.json", "w"), indent=1); log("R7 decision", res["decision"])


# ---------------------------------------------------------------- rank: enlarged K_sum2 ordering (R5, R6) and positive control (c)
KROUND = 9


def qlr_of_blocks(tab, blocks, N):
    """R6 quantile transfer: LR per tie block = N * (table mass over the block's reference-rank interval ((lo-1) N_ref / N, hi N_ref / N]) / block size.
    The table's bins (1-based, inclusive) at N_ref cover the reference intervals (e0 - 1, e1]; at N = N_ref this is 291 lr_of_blocks exactly."""
    H1 = t293().h291(); Nref = int(tab["N_ref"]); ed = np.array(H1.bin_edges(Nref), float); dens = np.array(tab["density"]); c = np.repeat([b[0] for b in blocks], [b[1] for b in blocks]).astype(float)
    hi = np.cumsum(c); lo = hi - c; a = lo * (Nref / N); b = hi * (Nref / N)
    ov = np.clip(np.minimum(b[:, None], ed[None, :, 1]) - np.maximum(a[:, None], ed[None, :, 0] - 1), 0, None); L = N * (ov @ dens) / c; return list(zip(L.tolist(), c.tolist()))


def rank_lr2(x, keep, tab, rule="quantile", rnd=None):
    """293 rank_lr with the block-LR rule selectable ('prod' = 291 lr_of_blocks, 'quantile' = R6) and optional rounding before tie detection"""
    H1 = t293().h291(); idx = np.flatnonzero(keep); v = x[idx] if rnd is None else np.round(x[idx], rnd); o = np.argsort(-v, kind="stable"); vals, cnt = np.unique(-v[o], return_counts=True); N = len(idx)
    bl = (H1.lr_of_blocks if rule == "prod" else qlr_of_blocks)(tab, H1.rle(cnt), N); L = np.zeros(len(x)); L[idx[o]] = np.repeat([b[0] for b in bl], cnt); return L


def ksum2(up, idi, sat, inner, rule, rnd):
    """K_sum2 = log inner rank-LR(up) + log inner rank-LR(idio) over the units ~sat; rounded to `rnd` decimals (R5) when rnd is given"""
    keep = ~sat; K = np.log(np.maximum(rank_lr2(up, keep, inner["up"], rule), 1e-300)) + np.log(np.maximum(rank_lr2(idi, keep, inner["idio"], rule), 1e-300))
    return K if rnd is None else np.round(K, rnd)


def outer_lr(K, tab, sat, rule):
    """291 lr_by_rank_vector with the selectable block rule"""
    H1 = t293().h291(); idx = np.flatnonzero(~sat); x = K[idx]; o = np.argsort(-x, kind="stable"); vals, st, cnt = np.unique(-x[o], return_index=True, return_counts=True); N = len(idx)
    bl = (H1.lr_of_blocks if rule == "prod" else qlr_of_blocks)(tab, H1.rle(cnt), N); L = np.ones(len(K)); L[idx[o]] = np.repeat([b[0] for b in bl], cnt); L[sat] = 0; return L, N


def tables():
    ph = json.load(open(OUT / "phase3_clean.json")); assert ph["chosen"] == "K_sum2"; return json.load(open(W293 / "inner_tables.json"))["tables"], ph["curves"]["K_sum2"]


def rank():
    H1 = t293().h291(); F = mod("f215", "215_fusion.py"); inner, cv = tables(); tab = cv["G_verified"]; ctl = {}; t0 = time.time()
    names = json.load(open(W293 / f"names_named{NTAG}.json")); Z = np.load(W293 / f"satoshi_orderings_named{NTAG}.npz"); sat = Z["sat"]
    # (c) positive controls on the existing ordering
    K0 = ksum2(Z["ch_up"], Z["ch_idio"], sat, inner, "prod", None); L_ref, N0 = H1.lr_by_rank_vector(Z["K_sum2"], tab, sat); L0, _ = outer_lr(K0, tab, sat, "prod")
    ctl["c1_K_sum2_identical"] = bool(np.array_equal(K0, Z["K_sum2"])); ctl["c1_LR_identical"] = bool(np.array_equal(L0, L_ref))
    m = ~sat; Kr = ksum2(Z["ch_up"], Z["ch_idio"], sat, inner, "prod", KROUND); Lr, _ = outer_lr(Kr, tab, sat, "prod"); d = np.abs(Lr[m] - L_ref[m]) / L_ref[m]
    ctl["c2_rounding_only"] = {"K_tie_blocks_before": int(len(np.unique(Z["K_sum2"][m]))), "K_tie_blocks_rounded": int(len(np.unique(Kr[m]))), "units_LR_changed": int((d > 1e-12).sum()),
                               "max_rel_diff_LR": float(d.max()), "changed_LR_values_before_after": sorted({(round(float(a), 4), round(float(b), 4)) for a, b in zip(L_ref[m][d > 1e-12], Lr[m][d > 1e-12])})[:10]}
    same = lambda t: dict(t, N_ref=int(m.sum()))
    Lf, _ = outer_lr(Kr, same(tab), sat, "quantile"); Lp, _ = outer_lr(Kr, same(tab), sat, "prod"); ctl["c3_quantile_equals_prod_at_N_ref"] = float(np.max(np.abs(Lf[m] - Lp[m]) / Lp[m]))
    Kq = ksum2(Z["ch_up"], Z["ch_idio"], sat, inner, "quantile", KROUND); Lq, _ = outer_lr(Kq, tab, sat, "quantile"); rel = np.abs(Lq[m] - Lr[m]) / Lr[m]
    oq = np.argsort(-Lq, kind="stable")[:25]; orr = np.argsort(-Lr, kind="stable")[:25]
    ctl["c4_transfer_at_N_311454_vs_prod"] = {"N_ref_outer": int(tab["N_ref"]), "N_ref_inner": {k: int(v["N_ref"]) for k, v in inner.items() if k in ("up", "idio")}, "max_rel_diff_LR": float(rel.max()),
                                              "median_rel_diff_LR": float(np.median(rel)), "units_rel_diff_gt_1e-3": int((rel > 1e-3).sum()), "top25_same_units": sorted(oq.tolist()) == sorted(orr.tolist()),
                                              "top25_LR_prod": [round(float(Lr[j]), 2) for j in orr], "top25_LR_quantile": [round(float(Lq[j]), 2) for j in oq]}
    log("CONTROL c", ctl)
    if not (ctl["c1_K_sum2_identical"] and ctl["c1_LR_identical"]): json.dump(ctl, open(WD / "rank.json", "w"), indent=1); sys.exit("positive control (c) failed -> stop")
    # enlarged universe
    ch = np.load(WD / "channels_new.npz", allow_pickle=True); idx = {n_: i for i, n_ in enumerate(names)}; up = Z["ch_up"].astype(float).copy(); idi = Z["ch_idio"].astype(float).copy()
    add = [str(u_) for u_, o in zip(ch["units"], ch["in_old"]) if not o]; nn = names + add; up = np.r_[up, np.ones(len(add))]; idi = np.r_[idi, np.ones(len(add))]; ix2 = {n_: i for i, n_ in enumerate(nn)}
    for u_, a_, b_ in zip(ch["units"], ch["up"], ch["idio"]): up[ix2[str(u_)]] = a_; idi[ix2[str(u_)]] = b_
    s_ = np.r_[sat, np.array([x in F.SATOSHI_KEYS for x in add])]
    K = ksum2(up, idi, s_, inner, "quantile", KROUND); L, N = outer_lr(K, tab, s_, "quantile")
    o = np.argsort(-L, kind="stable"); Lv = L[~s_]; srt = np.sort(-Lv)
    ctl["N_old"] = int(N0); ctl["N_full"] = int(N); ctl["added_units"] = len(add); ctl["changed_units"] = int(ch["in_old"].sum()); ctl["sum_LR_over_units"] = float(Lv.sum()); ctl["mean_LR"] = float(Lv.mean())
    # absolute-bin alternative (rejected, R6) for the record
    La, _ = outer_lr(ksum2(up, idi, s_, inner, "prod", KROUND), tab, s_, "prod"); ctl["absolute_bins_sum_LR_over_units"] = float(La[~s_].sum()); ctl["absolute_bins_LR_rank1"] = float(La.max())
    np.savez(WD / "satoshi_orderings_full.npz", sat=s_, ch_up=up, ch_idio=idi, K_sum2=K, LR=L); json.dump(nn, open(WD / "names_full.json", "w"))
    json.dump(ctl, open(WD / "rank.json", "w"), indent=1); log("RANK", json.dumps(ctl)[:2000], f"({time.time() - t0:.0f}s)")
    top25(nn, L, s_, N, "full")


def top25(nn, L, s_, N, tag, words=None):
    rk = json.load(open(ROOT / "research/ranking/ranking_private.json"))["candidates"]; lid = {c.get("private_unit"): c.get("codename") for c in rk if c.get("private_unit")}
    for p_, mem in json.load(open(FUSION / "named.json")).get("persons", {}).items():     # members of a listed person| lead carry its codename (30 Nov)
        for m_ in mem:
            if lid.get("person|" + p_): lid.setdefault(m_, lid["person|" + p_])
    if PX.exists():
        for p_, mem in json.load(open(PX))["persons"].items():
            for m_ in mem: lid.setdefault(m_, os.environ.get("PX_CODENAME", "C-B"))
    M_UNITS, C_PRIOR = 7637313, 0.5; tot = L[~s_].sum() + (M_UNITS - N); post = (C_PRIOR / M_UNITS) * L / ((C_PRIOR / M_UNITS) * tot + 1 - C_PRIOR)
    o = np.argsort(-L, kind="stable")[:25]; srt = np.sort(-L[~s_])
    rows = []
    for i, j in enumerate(o):
        lo = int(np.searchsorted(srt, -L[j], "left")); hi = int(np.searchsorted(srt, -L[j], "right"))
        rows.append({"rank": i + 1, "unit": nn[j], "codename": lid.get(nn[j]), "LR": float(L[j]), "posterior": float(post[j]), "tie_block": [lo + 1, hi], "venue": nn[j].split("|")[0]})
    res = {"tag": tag, "N": int(N), "top25": rows}; OUT.mkdir(parents=True, exist_ok=True); json.dump(res, open(OUT / f"phase3_full_top25_{tag}.private.json", "w"), indent=1)
    pub = json.loads(json.dumps(res))
    for r in pub["top25"]: r["unit"] = r["codename"] or (r["unit"] if r["unit"].startswith("named|") else f"unlisted-{r['venue']}-{r['rank']}")
    for r in pub["top25"]: r.pop("codename", None) if r["codename"] is None else None
    json.dump(pub, open(OUT / f"phase3_full_top25_{tag}.json", "w"), indent=1); log(f"TOP25 {tag}:", [(r["unit"], round(r["LR"], 1)) for r in pub["top25"]])


def sensitivity():
    """S1: the ordering restricted to units of >= 4,640 words (fusion word count; named units kept), re-ranked with the same rules"""
    inner, cv = tables(); tab = cv["G_verified"]; nn = json.load(open(WD / "names_full.json")); Z = np.load(WD / "satoshi_orderings_full.npz")
    z = np.load(FUSION / "units.npz", allow_pickle=True); wmap = dict(zip(z["names"].tolist(), z["words"].tolist())); w = np.array([wmap.get(x, 10 ** 9) for x in nn])
    s_ = Z["sat"] | (w < 4640); K = ksum2(Z["ch_up"], Z["ch_idio"], s_, inner, "quantile", KROUND); L, N = outer_lr(K, tab, s_, "quantile"); top25(nn, L, s_, N, "S1_ge4640")


# ---------------------------------------------------------------- refit: R7's alternative - outer table refitted at the enlarged N (ADDENDUM 30 Nov 2026 (R7 REFIT))
def refit():
    from scipy.stats import chi2, beta
    T3 = t293(); H1 = T3.h291(); inner, cv = tables(); rng = np.random.default_rng(0); ch = "K_full"; t0 = time.time()
    R = json.load(open(WD / "probes_full.json"))["records"]
    def incls(r, c): return (r["cls"] == c) if c != "G_pooled" else r["cls"].startswith("G")
    def stratum(recs, band):
        s_ = [r for r in recs if r["band"] == band]; return s_ if len(s_) >= 10 else recs
    res = {"design": "295 ADDENDUM 30 Nov 2026 (R7 REFIT)", "channel": "K_sum2 (probes K_full)", "bins": list(H1.BINS), "tables": {}, "bin_report": {}, "eval": {}}
    for cls in ("G_verified", "G_pooled"):
        recs = [r for r in R if incls(r, cls)]; tab = H1.fit_table(recs, ch); res["tables"][cls] = tab; n = tab["n"]; Nr = tab["N_ref"]
        wid = np.array([hi - lo + 1 for lo, hi in H1.bin_edges(Nr)], float)
        res["bin_report"][cls] = [{"bin": H1.BINS[i], "ranks": list(H1.bin_edges(Nr)[i]), "hits": int(tab["hits"][i]), "P1": tab["P1"][i], "LR": tab["density"][i] * Nr,
                                   "LR_jeffreys95_raw_hits": [float(beta.ppf(0.025, tab["hits"][i] + .5, n - tab["hits"][i] + .5) / wid[i] * Nr), float(beta.ppf(0.975, tab["hits"][i] + .5, n - tab["hits"][i] + .5) / wid[i] * Nr)]} for i in range(8)]
        ev = [(r, H1.fit_table(stratum([q for q in R if incls(q, cls) and q["fold5"] != r["fold5"]], r["band"]), ch)) for r in recs]
        E0, Et, rows, pred, obs, lts = T3.eval_rows(ev, ch, H1); th = H1.logit_fit(rows)
        bs = np.array([H1.logit_fit(rows, np.bincount(rng.integers(0, len(rows), len(rows)), minlength=len(rows)), th) for _ in range(H1.NBOOT_LOGIT)])
        e = H1.boot_ci(E0, rng); et = H1.boot_ci(Et, rng); sl = [float(th[1]), float(np.quantile(bs[:, 1], .025)), float(np.quantile(bs[:, 1], .975))]
        pois = [{"bin": H1.BINS[i], "pred": float(pred[i]), "obs": int(obs[i]), "in_95": bool(chi2.ppf(0.025, 2 * obs[i]) / 2 <= pred[i] <= chi2.ppf(0.975, 2 * obs[i] + 2) / 2) if obs[i] > 0 else bool(pred[i] <= 3.69)} for i in range(8)]
        res["eval"][cls] = {"probes": len(ev), "slope": sl, "intercept": float(th[0]), "bins": pois, "E_H0_true_absent": e, "E_H0_true_present": et,
                            "gates": {"G2_slope_not_entirely_below_1": bool(sl[2] >= 1), "G3_bins": all(b["in_95"] for b in pois if b["pred"] >= 5)}}
        log(f"REFIT {cls}: table hits {tab['hits']} LR {np.round(np.array(tab['density']) * Nr, 2).tolist()} | cross-fit slope {np.round(sl, 3).tolist()} bins {[(b['bin'], round(b['pred'], 1), b['obs'], b['in_95']) for b in pois]} E0 {np.round(e, 3).tolist()}")
    Z = np.load(WD / "satoshi_orderings_full.npz"); nn = json.load(open(WD / "names_full.json")); sat = Z["sat"]; tab = res["tables"]["G_verified"]
    L, N = outer_lr(Z["K_sum2"], tab, sat, "quantile"); sumr = float(L[~sat].sum() / N); res["E_H0_universe"] = {"N": int(N), "sum_LR_over_N": sumr}
    g = res["eval"]["G_verified"]["gates"]; ok = bool(g["G2_slope_not_entirely_below_1"] and g["G3_bins"] and abs(sumr - 1) < 1e-9)
    res["decision"] = {"passed": ok, "rule": "G verified cross-fitted: slope CI not entirely below 1, every bin with >= 5 predicted inside its Poisson interval; sum of LR over the universe = N"}
    np.savez(WD / "satoshi_orderings_refit.npz", sat=sat, ch_up=Z["ch_up"], ch_idio=Z["ch_idio"], K_sum2=Z["K_sum2"], LR=L, LR_transfer=Z["LR"])
    json.dump(res, open(WD / "refit.json", "w"), indent=1, default=float); json.dump(res, open(OUT / "phase3_full_refit.json", "w"), indent=1, default=float); log("REFIT decision", res["decision"], res["E_H0_universe"])
    top25(nn, L, sat, N, "refit")
    z = np.load(FUSION / "units.npz", allow_pickle=True); wmap = dict(zip(z["names"].tolist(), z["words"].tolist())); w = np.array([wmap.get(x, 10 ** 9) for x in nn])
    s1 = sat | (w < 4640); K1 = ksum2(Z["ch_up"], Z["ch_idio"], s1, inner, "quantile", KROUND); L1, N1 = outer_lr(K1, tab, s1, "quantile"); top25(nn, L1, s1, N1, "S1_refit")
    log(f"refit done ({time.time() - t0:.0f}s)")


# ---------------------------------------------------------------- build: fusion units from the full ordering (294 NAMED=1 logic, copied; 294 is not edited)
def build():
    """294 main() with NAMED=1, reading the full ordering's LRs (R6 transfer, computed in `rank`) instead of recomputing them with absolute bins.
    Base = satoshis_ssd/fusion_pre_v84 (the production input 294 read); output satoshis_ssd/fusion_v86; edited named_candidates copy under analysis/results/fusion_v86."""
    import shutil
    dec = json.load(open(WD / "transfer_check.json"))["decision"]; rf = json.load(open(WD / "refit.json")) if (WD / "refit.json").exists() else None
    use_refit = bool(rf and rf["decision"]["passed"])                                  # ADDENDUM 30 Nov 2026 (R7 REFIT)
    if rf and not use_refit: sys.exit("R7 refit failed -> no fusion units file (pre-registered); see refit.json")
    if not use_refit and not dec["transfer_used"] and os.environ.get("FORCE_BUILD") != "1": sys.exit("R7 decision: transfer not used -> no fusion units file (pre-registered); see transfer_check.json")
    ALIAS = {"mike_hearn_pre2009": "mike_hearn"}; CHOSEN = "K_sum2"; inner, cv = tables(); tab = rf["tables"]["G_verified"] if use_refit else cv["G_verified"]
    TABLAB = "refit at the enlarged N" if use_refit else "quantile transfer"; log(f"build: table = {TABLAB} (N_ref {tab['N_ref']:,})")
    NC_SRC = ROOT / "analysis/results/fusion/named_candidates.json"; NC_DST = ROOT / "analysis/results/fusion_v86/named_candidates.json"
    Z = np.load(WD / ("satoshi_orderings_refit.npz" if use_refit else "satoshi_orderings_full.npz")); names = json.load(open(WD / "names_full.json")); sat = Z["sat"]; L = Z["LR"]; N = int((~sat).sum())
    lm = {n: float(L[i]) for i, n in enumerate(names) if not sat[i]}; order = sorted(lm, key=lambda k: -lm[k]); rank = {n: r + 1 for r, n in enumerate(order)}
    log(f"ordering units {N:,} | top LR {max(lm.values()):.1f} | units with LR > 1: {sum(v > 1 for v in lm.values()):,}")
    z = np.load(BASE / "units.npz", allow_pickle=True); un = [str(x) for x in z["names"]]; data = {k: z[k] for k in z.files}
    ex = json.load(open(BASE / "extras.json")); notes = ex["notes"]; persons = json.load(open(BASE / "named.json")).get("persons", {})
    nunits = sorted(n for n in lm if n.startswith("named|cand:")); slug = lambda n: ALIAS.get(n.split("|")[1][5:], n.split("|")[1][5:]); added = {}
    persons = {p_: list(m) for p_, m in persons.items()}
    for n in nunits:
        if slug(n) in persons and n not in persons[slug(n)]: persons[slug(n)].append(n); added.setdefault(slug(n), []).append(n)
    pat = re.compile(r"^prose: (.*) -> LR ([0-9.eE+-]+)$"); hab = np.ones(len(un)); full = np.ones(len(un)); has = np.zeros(len(un), bool)
    for i, n in enumerate(un):
        for s_ in notes.get(n, []):
            m = pat.match(s_)
            if not m: continue
            v = float(m.group(2)); has[i] = True; full[i] = max(full[i], v)
            if m.group(1).startswith("habit"): hab[i] = max(hab[i], v)
    prose0 = data["prose"].astype(float); ok = np.isclose(full[has], prose0[has], rtol=0.02, atol=0.02); log(f"note check: {ok.mean():.5f} of {has.sum():,}")
    if ok.mean() < 0.999: sys.exit("notes are not complete -> stop")
    FAMS = ("prose", "timing", "clock", "know", "addr", "alibi"); pext = {}
    if PX.exists():                                                            # 294 PERSONS_EXTRA (copied): extra persons as new universe units, members merged (215 prep rule)
        pext = json.load(open(PX))["persons"]; idx = {n: i for i, n in enumerate(un)}; keepm = np.ones(len(un), bool); add = []
        for p_, mem in pext.items():
            assert p_ not in persons and "person|" + p_ not in idx, p_
            r = {"names": "person|" + p_, "words": 0, "vpool": False, "vkey": -1, **{f: 1.0 for f in FAMS}}; nt = []
            for m_ in mem:
                j = idx.get(m_)
                if j is None: continue
                keepm[j] = False; r["words"] = max(r["words"], int(data["words"][j])); r["vpool"] |= bool(data["vpool"][j])
                for f in FAMS: r[f] = r[f] * float(data[f][j]) if f == "alibi" else max(r[f], float(data[f][j]))
                nt += ["[linked account] " + s_ for s_ in notes.pop(m_, [])]
            if nt: notes["person|" + p_] = nt
            add.append(r); persons[p_] = list(mem); log(f"PERSONS_EXTRA: person|{p_}: {len(mem)} members, {int(sum(1 for m_ in mem if m_ in idx))} universe units merged")
        for k in ("names", "words", "vpool", "vkey") + FAMS:
            data[k] = np.concatenate([data[k][keepm], np.array([r[k] for r in add], dtype=data[k].dtype)])
        hab = np.r_[hab[keepm], np.ones(len(add))]; un = [str(x) for x in data["names"]]
    newv = np.array([max([lm.get(m, 1.0) for m in persons.get(n[7:], [])] + [1.0]) if n.startswith("person|") else lm.get(n, 1.0) for n in un])
    inh = np.array([any(m in lm for m in persons.get(n[7:], [])) if n.startswith("person|") else (n in lm) for n in un])
    data["prose"] = np.maximum(hab, newv); data["vpool"] = inh; data["vkey"] = np.where(inh, 0, -1)
    v84 = np.load(FUSION / "units.npz", allow_pickle=True); i84 = {str(x): j for j, x in enumerate(v84["names"])}; j84 = np.array([i84.get(x, -1) for x in un]); h84 = j84 >= 0
    vp84 = np.where(h84, v84["vpool"][np.maximum(j84, 0)], False); pr84 = np.where(h84, v84["prose"][np.maximum(j84, 0)], 1.0)
    st = {"units": len(un), "in_ordering": int(inh.sum()), "in_ordering_v84": int(v84["vpool"].sum()), "prose_gt1": int((data["prose"] > 1).sum()), "prose_gt1_v84": int((v84["prose"] > 1).sum()),
          "new_prose_value": int((inh & ~vp84).sum()), "prose_changed_vs_v84": int((~np.isclose(data["prose"], pr84, rtol=1e-9)).sum()), "units_not_in_v84": int((~h84).sum())}
    log("prose", st)
    key = f"rank LR {CHOSEN} (295 full universe, cleaned, G verified, {TABLAB})"; P1 = np.array(tab["P1"]); dens = np.array(tab["density"]); cnt = np.round(P1 / P1.sum() * 10000).astype(int)
    ex["extras"]["verifier_true_lr_by_key"] = {key: [float(x) for x in np.repeat(np.maximum(dens * tab["N_ref"], 1e-6), cnt)]}
    ex["extras"]["verifier_keys"] = [key]
    ex["extras"]["verifier"] = {key: {"pool": int(N), "source": "analysis/results/prose_e2e/phase3_full_refit.json (295 R7 refit)" if use_refit else "analysis/results/prose_e2e/phase3_clean.json + 295 R6", "P1": list(P1), "bin_LR": list(dens * tab["N_ref"]), "N_ref": int(tab["N_ref"])}}
    ex["extras"]["prose_method"] = "v86: rank-calibrated prose over the FULL universe (295: every unit with a verifier or idiolect row, same method; outer rank table " + TABLAB + ", inner tables quantile-transferred) + production habit items; idiolect inside K_sum2 (227 must use IDIO_LR={})"
    for i, n in enumerate(un):
        if n not in notes: continue
        keep = [s_ for s_ in notes[n] if not s_.startswith("prose: verifier")]
        if newv[i] > 1:
            src = n if not n.startswith("person|") else max(persons.get(n[7:], []), key=lambda m: lm.get(m, 0))
            keep.insert(0, f"prose: rank-calibrated text match ({CHOSEN}, rank {rank.get(src, 0):,} of {N:,}) -> LR {newv[i]:.4g}")
        notes[n] = keep
    for i in np.flatnonzero((newv > 1) & np.array([n not in notes for n in un])):
        n = un[i]; src = n if not n.startswith("person|") else max(persons.get(n[7:], []), key=lambda m: lm.get(m, 0))
        notes[n] = [f"prose: rank-calibrated text match ({CHOSEN}, rank {rank.get(src, 0):,} of {N:,}) -> LR {newv[i]:.4g}"]
    ex["extras"]["prose_named_units"] = {"source": "295 full ordering (satoshi_orderings_full.npz)", "extra_person_members": added, "units": {n: {"LR": lm[n], "rank": rank[n], "of": int(N)} for n in nunits}}
    nc = json.load(open(NC_SRC)); per = {}
    for n in nunits: per.setdefault(slug(n), []).append(n)
    for s_, c in nc["candidates"].items():
        if s_ not in per: continue
        best = max(per[s_], key=lambda m: lm[m])
        c.setdefault("items", []).append({"family": "prose", "lr": float(lm[best]), "why": f"rank-calibrated text match of his own pre-Nov-2008 corpus ({CHOSEN}, cleaned, 295 full universe): best unit {best}, rank {rank[best]:,} of {N:,} (units: " + ", ".join(f"{m} {lm[m]:.3g}" for m in per[s_]) + ")"})
    nc["_doc_v86"] = "Edited copy (295 build): prose items from 295's full-universe K_sum2 ordering added for candidates with own pre-Nov-2008 corpus units; nothing else changed."
    NC_DST.parent.mkdir(parents=True, exist_ok=True); json.dump(nc, open(NC_DST, "w"), indent=1)
    DST.mkdir(exist_ok=True); np.savez(DST / "units.npz", **data); json.dump(ex, open(DST / "extras.json", "w")); shutil.copy(BASE / "named.json", DST / "named.json")
    if pext:                                                                   # 294 (copied): named.json lists only the named-unit members; the full member list stays private
        nj = json.load(open(BASE / "named.json")); nj["persons"].update({p_: [m_ for m_ in mem if m_.startswith("named|")] for p_, mem in pext.items()})
        nj["_doc_v86"] = "295 build (PERSONS_EXTRA as 294): persons " + ", ".join(sorted(pext)) + " added with their named-unit members; their other members are listed only in named_persons.private.json"
        json.dump(nj, open(DST / "named.json", "w"), indent=1); json.dump({"persons": pext}, open(DST / "named_persons.private.json", "w"), indent=1)
        ex["extras"]["persons_extra"] = sorted(pext); json.dump(ex, open(DST / "extras.json", "w"))
    json.dump({}, open(DST / "idio_lr_none.json", "w"))
    json.dump(st, open(WD / "build.json", "w"), indent=1); log("written", DST, st)


# ---------------------------------------------------------------- audit: coverage per venue before / after, nntp <-> mail overlap (doc hashes)
def audit():
    z = np.load(FUSION / "units.npz", allow_pickle=True); n = z["names"]; w = z["words"]; vp = z["vpool"]; pre = np.array([s.split("|", 1)[0] for s in n])
    full = set(json.load(open(WD / "names_full.json"))) if (WD / "names_full.json").exists() else set()
    persons = json.load(open(FUSION / "named.json")).get("persons", {})
    after = np.array([(x in full) or (x.startswith("person|") and any(m in full for m in persons.get(x[7:], []))) for x in n])
    B = [0, 120, 800, 1500, 3000, 5000, 10000, 40000, 10 ** 12]; tab = {}
    for v in sorted(set(pre), key=lambda v: -(pre == v).sum()):
        m = pre == v
        tab[v] = {"units": int(m.sum()), "units_any_text_words_gt0": int((m & (w > 0)).sum()), "words_bands": dict(zip([f"{a}-{b}" for a, b in zip(B[:-1], B[1:])], np.histogram(w[m], B)[0].tolist())),
                  "covered_before_v84": int(vp[m].sum()), "covered_after": int(after[m].sum()), "covered_after_by_band": dict(zip([f"{a}-{b}" for a, b in zip(B[:-1], B[1:])], np.histogram(w[m & after], B)[0].tolist()))}
    # overlap: identical documents (normalised first 400 characters) posted under an nntp display name and a mail address
    def load(vs):
        H, Aid, uid = [], [], {}                                           # one id per unit (an author appears in several shards)
        for v in vs:
            for f in sorted(glob.glob(str(WD / "rows" / v / "*_hash.npz")))[:int(os.environ.get("AUDIT_NFILES", "0")) or None]:     # AUDIT_NFILES: test runs only
                q = np.load(f, allow_pickle=True); loc = np.array([uid.setdefault(F_unit(v, a), len(uid)) for a in q["authors"]], np.int64); H.append(q["h"]); Aid.append(loc[q["a"]] if len(loc) else q["a"].astype(np.int64))
        return np.concatenate(H), np.concatenate(Aid), list(uid)
    F = mod("f215", "215_fusion.py"); F_unit = F.unit_key
    hm, am, nm = load(("usenet", "usenet3")); hn, an, nnn = load(("nntp",)); log(f"overlap: mail docs {len(hm):,} nntp docs {len(hn):,}")
    def upairs(h, a):                                                      # unique (hash, author) pairs, sorted by hash (numpy / stdlib only: pandas is not in the venv)
        o = np.lexsort((a, h)); h = h[o]; a = a[o]; k = np.r_[True, (h[1:] != h[:-1]) | (a[1:] != a[:-1])]; return h[k], a[k]
    hm, am = upairs(hm, am); hn, an = upairs(hn, an); log(f"unique pairs: mail {len(hm):,} nntp {len(hn):,}")
    um, cm = np.unique(hm, return_counts=True); un_, cn = np.unique(hn, return_counts=True); okh = np.intersect1d(um[cm <= 5], un_[cn <= 5], assume_unique=True)
    km = np.isin(hm, okh, assume_unique=False); kn = np.isin(hn, okh); hm, am, hn, an = hm[km], am[km], hn[kn], an[kn]; log(f"hashes shared by both sides (<= 5 authors each): {len(okh):,}")
    _, sm, gm = np.unique(hm, return_index=True, return_counts=True); _, sn, gn = np.unique(hn, return_index=True, return_counts=True)    # both cover okh, same order
    npair = gm * gn; hid = np.repeat(np.arange(len(okh)), npair); r = np.arange(int(npair.sum())) - np.repeat(np.cumsum(npair) - npair, npair)
    pm = am[sm[hid] + r // gn[hid]]; pn = an[sn[hid] + r % gn[hid]]; del hid, r
    key, shared = np.unique(pn.astype(np.int64) * (1 << 32) + pm.astype(np.int64), return_counts=True); bn_ = key >> 32; bm_ = key & ((1 << 32) - 1)
    ndoc = np.bincount(an, minlength=len(nnn)); o = np.lexsort((bm_, -shared, bn_)); bn_, bm_, shared = bn_[o], bm_[o], shared[o]; f = np.r_[True, bn_[1:] != bn_[:-1]]
    bn_, bm_, shared = bn_[f], bm_[f], shared[f]; bnd = ndoc[bn_]                                       # best mail partner per nntp unit (most shared documents)
    unm = np.array([nm[i] for i in bm_], dtype=object); unn = np.array([nnn[i] for i in bn_], dtype=object); log(f"pairs {len(key):,} | nntp units with a partner {len(bn_):,}")
    pxm = {m_ for mem in (json.load(open(PX))["persons"].values() if PX.exists() else []) for m_ in mem}          # a privately named person is never compared with other accounts
    keepo = np.array([a_ not in pxm and b_ not in pxm for a_, b_ in zip(unn, unm)], bool); shared, bnd, unm, unn = shared[keepo], bnd[keepo], unm[keepo], unn[keepo]
    covered0 = set(n[vp].tolist()); inord = lambda arr: np.array([x in full for x in arr], bool); ov = {}
    for thr in (1, 3, 10):
        s = shared >= thr
        ov[f">= {thr} shared documents"] = {"nntp_units_linked": int(s.sum()), "of_which_nntp_unit_in_full_ordering": int((s & inord(unn)).sum()), "both_in_full_ordering": int((s & inord(unn) & inord(unm)).sum()),
                                            "linked_mail_unit_covered_before_v84": int(sum(x in covered0 for x in unm[s]))}
    s = (shared >= 3) & (shared >= 0.5 * bnd); ov["majority (>= 3 and >= 50 % of the nntp unit's documents)"] = {"nntp_units": int(s.sum()), "both_in_full_ordering": int((s & inord(unn) & inord(unm)).sum())}
    ov["nntp_units_with_hashes"] = len(nnn); ov["note"] = "lower bound: 168 and 140 clean quoting differently, so the same post can hash differently; documents shared by > 5 authors on a side are ignored"
    import pyarrow as pa, pyarrow.parquet as pq
    pq.write_table(pa.table({"nntp": unn.tolist(), "mail": unm.tolist(), "shared": shared, "n_docs": bnd}), WD / "overlap_pairs.private.parquet")
    res = {"coverage": tab, "overlap_nntp_mail": ov}; json.dump(res, open(OUT / "phase3_full_coverage.json", "w"), indent=1); log("AUDIT", json.dumps(res)[:4000])


if __name__ == "__main__":
    {"rows": rows, "control_rows": control_rows, "embed": embed, "luar": luar, "score": score, "rank": rank, "sensitivity": sensitivity, "audit": audit, "probes": probes,
     "transfer_check": transfer_check, "build": build, "refit": refit}[sys.argv[1]]()
