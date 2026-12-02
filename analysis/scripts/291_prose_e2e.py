"""End-to-end calibration harness for the PROSE evidence of the fusion ranking (verifier 142/143 + idiolect 224/227/290).  (28 Nov 2026)

QUESTION  Is every likelihood ratio the prose family reports exactly as strong as it claims, when the whole production procedure (every selection step) is
          run on real text whose author is known?  Phase 1 measures the CURRENT rules; Phase 2 fits ONE joint prose LR on a fit fold and tests it on an
          evaluation fold against pre-registered gates.  Nothing here changes a ranking or a production file (ranking_private.json, docs/data, fusion/*).

PRE-REGISTRATION (written before any probe was scored)
  Folds      the 142 identity split, crc32(repr(identity key)) % 1000: < 700 train, 700-799 dev, >= 800 test.  Train identities fitted the verifier's
             LDA/PLDA, so they are never probes.  FIT fold = dev, EVAL fold = test.  No eval-fold pair enters any f1, table or model of the "fit" variants.
             (The production tables, used only by the "prod" variants that describe the method as published, do contain test-fold pairs: 143 drew its
             true-pair samples from split >= 1 and 227's idiolect table from 224's test split.)
  Probes     one per identity: query = its largest era-3+ profile (>= 5 chunks; one with an other-venue target preferred) in btalk / Slashdot / Reddit / HN (type F, Satoshi's forum account) or
             Usenet / lists / crypto lists (type M, Satoshi's own e-mail); target = its pre-Nov-2008 rows in the production pools (comment sites, Usenet +
             lists, crypto lists).  Class x (primary): a target row in another venue than the query (venue base = name without the trailing 2); every row
             of the identity in the query's venue is removed from all pools and from the idiolect universe, so - as for Satoshi - none of the query
             venue's text of that person is in the pool.  Class s (secondary, = production's IM / IC pairs): targets only in the query's own venue; its
             later (era >= 3) rows there are removed.  Class s is capped at 300 probes per type and fold (crc32 order).  Mail families cannot differ
             (crypto, lists, Usenet are all family "mail" in 215), so for type M "different venue" is the strongest separation available.
  Mapping    exactly as production maps Satoshi's queries (143 l.222-247, 215 h1):  F -> pools comment-sites-pre, usenet+lists-pre, crypto-lists-pre,
             Stack-Overflow-2008-12, cohort = the query venue's own era >= 3 population (BitcoinTalk: all members; production: BTm), f1 = cross pairs (X2 u XV);
             M -> the same four pools, cohort = mail era 3, f1 = IM for the mail and crypto pools, cross for comment sites and SO.  Cohorts exclude every
             probe identity.  Score = (1.7 S + 0.3 L) / 2 after symmetric AS-norm (top 200 of 3,000), 265 Ctx = 143 fused().
  Shared text  word 8-gram shingles of the text lower-cased with every non-alphanumeric run turned into one space; a QUERY document is dropped when
             >= 10 % of its shingles occur anywhere in the target side (all of the identity's store rows that stay in the universe).  Documents with
             fewer than 8 words are kept.  Probes left with < 5,000 words are dropped (production minimum 5 chunks).  Counts are reported.
  Text paths  a probe with no dropped document keeps its production profile row (verifier) / store row (idiolect); a probe with dropped documents is
             re-embedded by the unchanged 141 and projected with the production LDA (265 base_proj.pt), its idiolect row recomputed by 224's extract
             with the same seeded 40,000-word sample.  Control: 40 probes without drops are also re-embedded / recomputed and compared.
  Idiolect   290's matrices (MIN_PRE_DF 10, idf weights, topic mask as for Satoshi); probe query -> cohort percentile of every row (venue family x band),
             T(unit) = best percentile over its remaining rows.  v1 = 227 (doubled T / bin width), v2a = P1(bin T | band) / P0_emp(bin T | k, band) with
             P0_emp from the probe's own T distribution (as 290 does for Satoshi).  P1 "prod" = 227's table (224 test pairs); P1 "fit" = the same pairs
             rebuilt from 224 dev identities (700-799) minus every eval-probe identity.
  Current rule  verifier unit LR = max(1, max over keys f1/f0) (215 put), f0 = the probe's own score density (156), damp(x) = max(1, 0.2 x + 0.8);
             prose family = damp(verifier) x damp(idiolect) (227).  Variants: f1 prod/fit, PROSE_LR_FLOOR off/median, idiolect v1/v2a.  Habits: phase 3.
  Metrics    (eval fold, class x unless stated) recall@1/10/100/top-1 % of the designated true unit (unit of the identity's first target row in the pools,
             as 215 assigns a merged pool profile); E_H0 = per-probe mean raw LR over stranger units (bootstrap 2,000 over probes, seed 0; 300 for the logistic fit); share of
             strangers with damped LR >= 2; max stranger LR per probe (vs the published top log10 2.3-3.2); calibration: logistic regression of is_true
             on ln LR with offset ln(1/N) per probe -> slope / intercept with bootstrap CI (ideal 1 / 0); reliability table by claimed log10 LR bin.
  Phase 2    ONE joint prose LR per (probe, unit) from: V = -log10(best verifier percentile over the probe's keys, rank/N inside the probe's own score
             vector), I = -log10 T (idiolect), k (rows, 1/2/3+), long = band_max >= 2, probe type F/M.  Exponential-tilt density ratio:
             g(x) = b_V V + b_I I + b_IL I*long + b_VI V*I fitted by weighted logistic regression (H1 = designated true units of fit-fold class-x probes,
             H0 = their stranger units, 5 % sample of the units with V < 1 and I < 1, weight 20), b_V, b_I, b_IL >= 0, b_VI >= -b_V/5 and >= -b_I/5;
             LR(x) = exp(g(x)) / E_H0,fit[exp(g) | stratum], stratum = (type, has V, has I, k) - so the H0 mean of the LR is 1 in every stratum by
             construction and no stratum gets a "selection" factor.  Tail cap: R* = the dominance region {V' >= V, I' >= I} of the unit's stratum, enlarged
             along the diagonal in 0.25 steps until it holds >= 20 fit-fold H0 observations; LR <= P1(R*) / P0_up(R*) with P1 = (n1 + 0.5) / (N1 + 1) and
             P0_up the 95 % Clopper-Pearson upper bound of the H0 share.  Satoshi (read-only, never published): the single-query LR of his forum account
             and of his own e-mail are averaged (a mean of calibrated LRs keeps E_H0 = 1; a max does not).
  GATES      (Phase 2, eval fold, class x) G1 the 95 % CI of E_H0 contains 1 and lies inside [0.85, 1.15]; G2 the calibration-slope CI contains 1;
             G3 no claimed LR above its supported cap.  Stability: probes with >= 12,000 words after dedup are split into two disjoint document halves
             (seeded alternation, >= 5,000 words each); variance of log10 LR of the true unit between halves.

RESULT OF ROUND 1 (recorded 28 Nov 2026 13:10, unchanged): Phase 2 FAILED gates G1 (E_H0 0.881 [0.878, 0.885]) and G2 (slope 1.94 [1.86, 2.03]); G3 passed.
  The Phase-2 model is not to be used.  Phase 1 numbers: analysis/results/prose_e2e/phase1.json.

PRE-REGISTRATION, ROUND 2 (written 28 Nov 2026 ~13:40, before any round-2 probe was scored)
  G-class probes (genre-crossing, the shape of Satoshi's queries), stage probes_g, every link the store supports:
    handle  a 2009+ BitcoinTalk profile (>= 5 chunks) of an identity 142 links (distinctive handle) to pre-2008 Slashdot / Reddit / HN rows; identities of the
            142 train split are excluded (the LDA saw this link).  Query rows: all btalk rows of the identity are removed from the universe.
    named   named slots of era >= 3 (BitcoinTalk control members 'bt:<handle>' with a distinctive handle -> that handle's pre-2008 comment rows; candidate
            corpora 'cand:<person>' -> the pool identities of 270's poolpath links), query text = 270's named_pp documents (pool-shared documents removed).
    addr    a mail profile of era 3 whose address local part is a distinctive handle with pre-2008 comment rows, or a 2009+ BitcoinTalk / comment profile whose
            handle is the local part of an address with pre-2008 Usenet / list rows.  UNVERIFIED (two people can share a handle): reported separately and
            the gates are also given without them.  The query identity's own rows are all removed.
    Links that 142 does not make were never seen by the LDA, so any split may be used for them.  Shared-text rule unchanged (>= 10 % of 8-gram shingles).
    Folds: fewer than 60 eval probes are expected, so the G-class is evaluated by 5-fold CROSS-FITTING over all its probes: fold = crc32("g291b|" + pid) % 5;
    each G probe is scored by a model fitted on the round-1 fit fold (dev, class x and s) plus the other four G folds.  Round-1 eval probes (test, x / s)
    are scored by the model fitted on the round-1 fit fold plus all G probes.  Train identities never enter.
  Phase 2b model (one prose LR per probe x unit):
    verifier evidence per key k: margin M_k = s - q99_k (q99 of the probe's own score vector for that key), gap G_k = s - best other entry of that key;
    the unit's best key = argmax M_k; m = number of keys holding the unit (1 / 2+);  idiolect I = -log10 T, k (1/2/3+), long = band_max >= 2.
    g = sum_j a_j relu(M - c_j) (c = -3, -1.5, 0, 1, 2, 3, 5; a_j >= 0; a separate set for G-class probes and for round-1 probes) + a_G relu(G)
        + b_I I + b_IL I long + b_VI relu(M) I   (all >= 0), fitted by class-balanced weighted logistic regression with free stratum intercepts;
    LR = exp(g) / E_H0,fit[exp(g) | stratum], stratum = (probe set G / round-1, type F/M, m 0/1/2+, has I, k bucket): the order-statistic step - the
         number of keys and eras looked at - is absorbed by the stratum normalisation, no max(1, .) floor and no max over keys of separate LRs.
    H0 sample: all strangers with M > -1 or I >= 1, 5 % of the rest with weight 20 (seeded by pid).
    Far-tail cap: only where fewer than 20 fit-fold H0 observations of the stratum have g' >= g(x): LR <= P1(g' >= g) / P0_up, P1 = (n1 + 0.5) / (N1 + 1)
         over the H1 points of the same probe set, P0_up = one-sided 95 % Clopper-Pearson upper bound of the H0 share.
  Gates (separately for G-class (cross-fitted) and for round-1 eval probes (x and s together)): G1 E_H0 95 % CI contains 1 and lies inside [0.85, 1.15];
    G2 calibration-slope CI contains 1; G3 no claim above its cap.  Also reported: distribution of the best stranger's log10 LR per G probe (median,
    90th, 99th) = the bar a Satoshi lead must clear; read-only Satoshi top 25 (mean of forum-account and own-e-mail LRs; G-set model trained on everything).
RESULT OF ROUND 2 (28 Nov 2026 13:55): 58 G probes (23 verified links, 35 unverified address links).  Phase 2b FAILED: G_all E_H0 0.84 [0.74, 1.03], slope -0.13;
  round-1 eval E_H0 0.76, slope 0.08; G3 passed.  Cause: the far-tail cap uses P1(g' >= g), which shrinks as g grows, so the cap falls with stronger
  evidence (non-monotone) and flattens true units and top strangers to one value.  Diagnostics x_nocap / x_h0cap (cap 1 / P0_up) were added AFTERWARDS,
  post hoc, not gated (phase2b.json "exploratory_post_hoc").

PRE-REGISTRATION, ROUND 3 = PHASE 2c (written 28 Nov 2026 ~14:30, before any rank table was computed; rounds 1 and 2 stay recorded as FAILED)
  Statistic: the true unit's RANK r in the probe's own final ordering, ties averaged, for (i) the verifier unit LR as 215 builds it (max(1, max over keys));
    (ii) the published prose family = (i) here (the habit item is not in the harness; damping is monotone, so the ordering is the same) and (iii) prose x
    idiolect as 227 (damp(verifier) x damp(idiolect v1)).  Satoshi's orderings use all of his production keys (12 classic + v10, max over queries).
  LR(r) = N * P1(bin(r)) / width(bin(r)), bins 1 | 2-3 | 4-10 | 11-30 | 31-100 | 101-1 %N | 1-10 %N | rest (N = the probe's units).  Small-count rule: a bin
    among the first five with < 10 true hits gets the one-sided 95 % Jeffreys lower bound Beta(k + 0.5, n - k + 0.5); the rest bin takes 1 - sum(others);
    then pool-adjacent-violators makes the per-rank density non-increasing.  A tie block gets the mean LR of the ranks it spans (so sum over units = N
    and E_H0 = 1 up to the true unit's own term).
  Strata: probe class (G verified | G unverified | other venue x | same venue s) x size band of the true unit's text (< 10k, 10-40k, > 40k words, 224 rows
    of that unit minus excluded rows).  Fit: x and s on dev, evaluated on test; G cross-fitted by the 5 round-2 hash folds.  Sparse strata fall back to
    the class curve (all bands) when a stratum has < 10 fit probes.
  Disguise (D): G probes rerun with 268's strongest setting (btpt: en->de->en MarianMT back-translation, then the perturbation style drawn per probe,
    seeded by pid) on the query text (first 40,000 words, ~40-word windows); variant P1_min = min(P1_plain, P1_disguised) per bin before the rest bin
    and PAVA.  The gap feature (B, optional) is NOT used.
  Gates on eval (separately per class): E_H0 CI contains 1 within [0.85, 1.15]; calibration-slope CI contains 1; per-bin observed true hits inside the 95 %
    Poisson interval of the predicted count in every bin with >= 5 predicted hits.
  Satoshi (read-only): LR by rank from (G verified, smallest band), sensitivities G all / other bands / P1_min; posterior with 215's prior C = 0.5 over
    M = 7,637,313 units (units outside the harness universe LR 1), so P(#1) = C * N * P1(1) / M at most.  Shadow fusion: 215's units.npz with the prose
    family replaced by damp(LR_rank) of channel (iii), other families unchanged -> analysis/results/prose_e2e/shadow_fusion_rank_lr.json only.
NOTE ON ROUND 3 (28 Nov 2026 ~15:05): the E_H0 gate of round 3 was MIS-SPECIFIED BY THE COORDINATOR, not passed post hoc: for a rank-normalised LR the
  sum over all units is N by construction, so with the true unit present the strangers' mean is (N - LR_true)/(N - 1) < 1; the right H0 check is on
  TRUE-ABSENT runs (every unit a stranger), where the mean is 1 in expectation.  Round-3 numbers stand as reported.

PRE-REGISTRATION, ROUND 4 (written 28 Nov 2026 ~15:10, before any round-4 statistic was computed)
  Gap feature B (G classes; channels verifier and prose x idiolect): margin g = log10 LR(#1) - log10 LR(#2) of the final ordering.  P0(g) = margins of the
    top stranger in TRUE-ABSENT runs (true unit and its related units removed) of the fit probes; P1(1, g) = share of fit probes whose true unit is #1 with
    margin g over the best stranger; 3 g-bins = terciles of the fit-fold P0 margins; ties (margin 0) fall in the lowest bin.  LR(1, g) = N P1(1, g) / P0(g);
    the Jeffreys 5 % lower bound applies per g-bin with < 10 hits; ranks 2-3 stay one pooled bin; all other bins as round 3 (rest takes the remainder, PAVA
    on bins >= 2).  A stranger at #1 in a true-present run gets LR(1, g) with g over max(true, #2 stranger).  Cross-fitted by the 5 hash folds.
  Gates (G verified, G unverified, G pooled): true-absent E_H0 95 % CI (2,000 bootstrap over probes) contains 1 within [0.85, 1.15]; calibration-slope CI
    contains 1; per-bin Poisson check in every bin with >= 5 predicted hits.
  More verified links: BitcoinTalk STORE rows (>= 3,000 words after dedup) whose author is not a backend profile (the LDA never saw the query text), with
    a distinctive handle (224 ikey rule) equal to a handle with pre-2008 comment rows; the target identity's split is not restricted for these (flagged).
    Same 10 % shingle rule; embedded with 141 and the production projection through a carrier row.  reddit2 / hn2 rows are comment -> comment, not used.
  Pooling verified + unverified: pool only if BOTH a two-sided Fisher exact test on rank-1 hits and a Mann-Whitney test on log10 rank give p > 0.05.
  x / s dev -> test shift: description only (P1 by fold x size band x query venue).
  Satoshi read-only: top 5 with B under G verified, G pooled (if justified), min(plain, disguised) per bin; shadow 215 fusion as round 3.
STAGES (box; PYTHONPATH=~/satoshis_ssd/libs VIEWS_DIR=~/satoshis_ssd/sat_views; work dir ~/satoshis_ssd/e2e291)
  probes     probe sets and folds                                   -> WD/probes.json
  dedup      shingle overlap, query store venue e2e291q (USB store) -> WD/dedup.json
  embed      141 embed of e2e291q + production projection           -> WD/qY.pt
  verif      [CONTROL_ONLY=1: Satoshi's production vectors first] probes x keys, dev f1 samples, Satoshi vectors (GPU) -> WD/vec/*.npz
  idio       290 matrices, Satoshi control, probe T arrays, fit table (CPU, ~15 GB)   -> WD/idio/*
  phase1     metrics of the current rules                            -> analysis/results/prose_e2e/phase1.json
  phase2     joint model on the fit fold, gates on the eval fold, stability, Satoshi top 25 (read-only) -> phase2.json, satoshi_phase2_top25*.json
usage: python 291_prose_e2e.py STAGE"""
import collections, glob, importlib.util, json, math, os, random, re, sys, time, zlib
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; SSD = Path(os.path.expanduser("~/satoshis_ssd")); WD = SSD / "e2e291"
SET = os.environ.get("SET", "")                                         # "" = round-1 probes, "g" = round-2 genre-crossing probes
SFX = {"g": "_g", "gd": "_g", "g4": "_g4"}.get(SET, "")
DZ = "_dz" if SET == "gd" else ""                                       # SET=gd: round-3 disguised G queries (268 btpt)
OUT = ROOT / "analysis/results/prose_e2e"; USTORE = Path("/mnt/usb/satoshis_data/claude_ml/store"); SSTORE = SSD / "store"; QV = {"g": "e2e291g", "gd": "e2e291gd", "g4": "e2e291g4"}.get(SET, "e2e291q")
SV = Path(os.environ.get("VIEWS_DIR", str(SSD / "sat_views"))); PROD = SSD / "fusion/v4run/analysis/results/verifier_v4"
F_VEN = {"btalk", "slashdot", "reddit", "hn", "reddit2", "hn2"}; M_VEN = {"usenet", "lists", "usenet2", "lists2", "crypto"}
SH_N, SH_THR, MINW, CAP_S = 8, 0.10, 5000, 300; HALF_MIN, HALF_W = 12000, 5000; QD = 0.8; NBOOT = 2000; NBOOT_LOGIT = 300
XV = "forum member -> own comment-site profile, any year"; X2 = "forum member -> own 2011-14 comment profile (cross-venue true pairs)"
IM = "mail writer 2009-12 -> own earlier mail profile (in-family true pairs)"
POOLS = ("CP", "MP", "CRP", "SOP")                                     # comment sites pre, usenet+lists pre, crypto lists pre, Stack Overflow 2008-12
base = lambda v: v[:-1] if v.endswith("2") else v
damp = lambda x: np.maximum(1.0, (1 - QD) * np.asarray(x, float) + QD)


def mod(name, file):
    if name in sys.modules: return sys.modules[name]
    sp = importlib.util.spec_from_file_location(name, HERE / file); m = importlib.util.module_from_spec(sp); sys.modules[name] = m; sp.loader.exec_module(m); return m


def log(*a): print(time.strftime("%H:%M:%S"), *a, flush=True)


def backend_meta():
    import torch
    Z = torch.load(SV / "backend_minch5.pt", weights_only=False)
    return np.asarray(Z["venue"]).astype(str), list(Z["author"]), np.asarray(Z["era"]), np.asarray(Z["n"], np.float32), np.asarray(Z["ident"]), np.asarray(Z["split"])


def masks(V, E, A):
    C = np.isin(V, ["slashdot", "reddit", "hn"]); M = np.isin(V, ["usenet", "lists", "usenet2", "lists2"]); PRE = E <= 2
    return {"CP": C & PRE, "MP": M & PRE, "CRP": (V == "crypto") & PRE, "SOP": (V == "so") & (E <= 3)}, C, M, PRE


# ---------------------------------------------------------------- stage 1: probes
def probes():
    V, A, E, n, I, S = backend_meta(); P, C, M, PRE = masks(V, E, A); inpool = P["CP"] | P["MP"] | P["CRP"]
    rows = collections.defaultdict(list)
    for i in range(len(V)): rows[int(I[i])].append(i)
    out = []; cnt = collections.Counter()
    for k, r in rows.items():
        if any(V[i] == "named" or A[i].lower() in ("satoshi", "satoshi-list") for i in r): continue
        qs = [i for i in r if E[i] >= 3 and n[i] >= 5 and V[i] in F_VEN | M_VEN]
        if not qs: continue
        pre = [i for i in r if inpool[i]]; hasx = lambda q: any(base(V[i]) != base(V[q]) for i in pre)
        q = max(qs, key=lambda i: (hasx(i), n[i], -i)); fold = int(S[q])                # a query with an other-venue target first (class x), then the largest
        if fold == 0: continue
        xt = [i for i in pre if base(V[i]) != base(V[q])]; st = [i for i in pre if base(V[i]) == base(V[q])]
        if xt: cls, tg, ex = "x", xt, [i for i in r if base(V[i]) == base(V[q])]
        elif st: cls, tg, ex = "s", st, [i for i in r if base(V[i]) == base(V[q]) and E[i] >= 3]
        else: continue
        typ = "F" if V[q] in F_VEN else "M"; cp = [i for i in tg if P["CP"][i] or P["MP"][i] or P["CRP"][i]]
        out.append({"pid": f"p{k}", "ident": k, "typ": typ, "cls": cls, "fold": "dev" if fold == 1 else "test", "q": int(q), "qv": V[q], "qa": A[q], "qe": int(E[q]), "qn": float(n[q]),
                    "targets": [int(i) for i in tg], "excl": [int(i) for i in ex], "rows": [int(i) for i in r], "true_row": int(min(cp))})
    keep = []
    for typ in "FM":
        for fold in ("dev", "test"):
            xs = [p for p in out if p["typ"] == typ and p["fold"] == fold and p["cls"] == "x"]; ss = [p for p in out if p["typ"] == typ and p["fold"] == fold and p["cls"] == "s"]
            ss = sorted(ss, key=lambda p: zlib.crc32(p["pid"].encode()))[:CAP_S]; keep += xs + ss; cnt[f"{typ}/{fold}/x"] = len(xs); cnt[f"{typ}/{fold}/s"] = len(ss)
    WD.mkdir(parents=True, exist_ok=True); json.dump(keep, open(WD / "probes.json", "w")); log("probes", dict(cnt), "total", len(keep))
    log("class x query->target venues:", collections.Counter((p["fold"], p["qv"], V[p["true_row"]]) for p in keep if p["cls"] == "x").most_common(40))


# ---------------------------------------------------------------- stage 2: shared-text removal
NORMRX = re.compile(r"[^a-z0-9]+")
def shingles(t):
    w = NORMRX.sub(" ", t.lower()).split()
    return {zlib.crc32(" ".join(w[i:i + SH_N]).encode()) for i in range(len(w) - SH_N + 1)}


def store_docs(venue, want):
    import pyarrow.parquet as pq
    root = SSTORE if (SSTORE / venue).exists() else USTORE; out = {}
    for f in sorted(glob.glob(str(root / venue / "*.parquet"))):
        t = pq.read_table(f, columns=["author", "era"]).to_pydict(); rr = [i for i, (a, e) in enumerate(zip(t["author"], t["era"])) if (a, int(e)) in want]
        if rr:
            d = pq.read_table(f, columns=["author", "era", "docs"]).take(rr).to_pydict()
            for a, e, dd in zip(d["author"], d["era"], d["docs"]): out[(a, int(e))] = list(dd)
    return out


def i224_rows():
    """224 store rows (venue, author, era, words) and their 224 identity keys"""
    V2 = mod("v224", "224_variant_profile.py"); meta = json.load(open(V2.VDIR / "rows.json")); keys = [V2.ikey(v, a) for v, a, _, _ in meta]; return V2, meta, keys


def dedup():
    import pyarrow as pa, pyarrow.parquet as pq
    PR = json.load(open(WD / "probes.json")); V, A, E, n, I, S = backend_meta(); V2, meta, keys = i224_rows(); byk = collections.defaultdict(list)
    for j, k in enumerate(keys): byk[k].append(j)
    want = collections.defaultdict(set); side = {}
    for p in PR:
        k224 = V2.ikey(p["qv"], p["qa"]); exv = {(V[i], A[i], int(E[i])) for i in p["excl"]}
        tgt = {(V[i], A[i], int(E[i])) for i in p["rows"]} | {(meta[j][0], meta[j][1], int(meta[j][2])) for j in byk.get(k224, [])}
        tgt = {t for t in tgt if t not in exv and t[0] != "named" and not (p["cls"] == "x" and base(t[0]) == base(p["qv"])) and not (t[0] == p["qv"] and t[1] == p["qa"] and t[2] == p["qe"])}
        side[p["pid"]] = (k224, sorted(tgt)); want[p["qv"]].add((p["qa"], p["qe"]))
        for v, a, e in tgt: want[v].add((a, e))
    docs = {}
    for v, w in sorted(want.items()):
        t0 = time.time(); d = store_docs(v, w); docs.update({(v, a, e): x for (a, e), x in d.items()}); log(f"store {v}: {len(d)} of {len(w)} rows read ({time.time() - t0:.0f}s)")
    rec = {}; rows = {k: [] for k in ("author", "era", "n_words", "n_docs", "ym_min", "ym_max", "docs")}; ctl = 0
    for p in PR:
        k224, tgt = side[p["pid"]]; qd = docs.get((p["qv"], p["qa"], p["qe"]))
        if qd is None: rec[p["pid"]] = {"status": "no store row"}; continue
        TS = set()
        for t in tgt:
            for x in docs.get(t, []): TS |= shingles(x)
        keepd = []; drop = 0
        for x in qd:
            sh = shingles(x)
            if sh and len(sh & TS) >= SH_THR * len(sh): drop += 1
            else: keepd.append(x)
        w0 = sum(len(x.split()) for x in qd); w1 = sum(len(x.split()) for x in keepd)
        r = {"status": "ok" if w1 >= MINW else "too short after dedup", "docs": len(qd), "dropped": drop, "words": w0, "words_after": w1, "target_rows": len(tgt),
             "target_rows_found": sum(1 for t in tgt if t in docs), "k224": list(k224)}
        slots = []
        if r["status"] == "ok" and (drop > 0 or ctl < 40):
            slots.append(("full", keepd)); ctl += drop == 0; r["reembed"] = True; r["control"] = drop == 0
        if r["status"] == "ok" and p["fold"] == "test" and w1 >= HALF_MIN:
            idx = list(range(len(keepd))); random.Random(zlib.crc32(p["pid"].encode())).shuffle(idx); ha = [keepd[j] for j in sorted(idx[0::2])]; hb = [keepd[j] for j in sorted(idx[1::2])]
            if min(sum(len(x.split()) for x in ha), sum(len(x.split()) for x in hb)) >= HALF_W: slots += [("A", ha), ("B", hb)]; r["halves"] = True
        for lab, dd in slots:
            for k, x in (("author", f"{p['pid']}|{lab}"), ("era", p["qe"]), ("n_words", sum(len(t.split()) for t in dd)), ("n_docs", len(dd)), ("ym_min", ""), ("ym_max", ""), ("docs", dd)): rows[k].append(x)
        rec[p["pid"]] = r
    od = USTORE / QV; od.mkdir(exist_ok=True); pq.write_table(pa.table(rows), od / "part-00.parquet")
    st = collections.Counter(r["status"] for r in rec.values()); dr = [r for r in rec.values() if r.get("dropped")]
    summ = {"status": dict(st), "probes_with_dropped_docs": len(dr), "docs_dropped": sum(r["dropped"] for r in dr), "slots_written": len(rows["author"]),
            "halves": sum(1 for r in rec.values() if r.get("halves")), "by_class": {c: {"probes": sum(1 for p in PR if p["cls"] == c and rec[p["pid"]].get("status") == "ok"),
            "with_drops": sum(1 for p in PR if p["cls"] == c and rec[p["pid"]].get("dropped"))} for c in "xs"}}
    json.dump({"summary": summ, "probes": rec}, open(WD / "dedup.json", "w")); log("dedup", json.dumps(summ))


# ---------------------------------------------------------------- stage 3: embed the re-built query slots with the unchanged 141 and the production projection
def embed():
    import subprocess, torch
    VD = WD / "views"; VD.mkdir(parents=True, exist_ok=True)
    for f in ("stats.npz", "vocab500.json"):
        if not (VD / f).exists(): os.symlink(SV / f, VD / f)
    r = subprocess.run([sys.executable, str(HERE / "141_views.py"), "embed", QV], env=dict(os.environ, VIEWS_DIR=str(VD), NWORK="4")); assert r.returncode == 0
    bp = torch.load(SSD / "prose_upgrade/base_proj.pt", weights_only=False); meta = json.load(open(VD / QV / "slots.json")); nch = np.load(VD / QV / "n_chunks.npy").astype(np.float32)
    PR = {p["pid"]: p for p in json.load(open(WD / f"probes{SFX}.json"))}; out = {"slots": [m[0] for m in meta], "n": nch, "Y": {}}
    grp = lambda v: "hn" if v == "hn2" else v
    for k in "SL":
        X = torch.from_numpy(np.load(VD / QV / f"{k}_slot.npy").astype(np.float32)); P = bp["P"][k]; Y = torch.empty(len(meta), P.shape[1])
        for j, (a, e, _) in enumerate(meta):
            pr_ = PR[a.split("|")[0]]; mu, sd = bp["stats"][k][pr_.get("ngroup") or grp(pr_["qv"])]; Y[j] = ((X[j] - mu) / sd) @ P
        out["Y"][k] = Y
    torch.save(out, WD / f"qY{SFX}{DZ}.pt")
    if SET in ("g", "gd", "g4"): log("embedded", len(meta), "slots"); return
    Z = torch.load(SV / "backend_minch5.pt", weights_only=False); dd = json.load(open(WD / "dedup.json"))["probes"]; chk = []
    for j, (a, e, _) in enumerate(meta):
        pid, lab = a.split("|")
        if lab == "full" and dd[pid].get("control"):
            q = PR[pid]["q"]; chk.append({"pid": pid, "n_backend": float(Z["n"][q]), "n_reembed": float(nch[j]), **{f"max_abs_dY_{k}": float((out["Y"][k][j] - Z["Y"][k][q].float()).abs().max()) for k in "SL"},
                                          **{f"cos_{k}": float(torch.nn.functional.cosine_similarity(out["Y"][k][j], Z["Y"][k][q].float(), dim=0)) for k in "SL"}})
    json.dump(chk, open(WD / "embed_control.json", "w"))
    log("embed control (re-embedded no-drop probes vs production rows):", {k: [round(float(np.quantile([c[k] for c in chk], x)), 4) for x in (0, .5, 1)] for k in ("max_abs_dY_S", "max_abs_dY_L", "cos_S", "cos_L")} if chk else None)


# ---------------------------------------------------------------- stage 4: verifier
def f0_fn(pool):
    """156 / 215: binned density smoothed with a 0.25-wide Gaussian; exponential tail above the 95th percentile"""
    u = np.quantile(pool, 0.95); exc = pool[pool > u] - u; lam = 1.0 / max(exc.mean(), 1e-3); w = 0.05; edges = np.arange(pool.min() - 2, pool.max() + 2 + w, w); h = np.histogram(pool, edges)[0] / (len(pool) * w)
    g = np.exp(-0.5 * (np.arange(-20, 21) * w / 0.25) ** 2); g /= g.sum(); hs = np.convolve(h, g, mode="same"); mid = (edges[:-1] + edges[1:]) / 2
    def f(s):
        s = np.asarray(s, float); o = np.interp(s, mid, hs, left=0, right=0); hi = s > u; o[hi] = 0.05 * lam * np.exp(-lam * (s[hi] - u)); return np.maximum(o, 1e-300)
    return f


def kde(x, pts, bw):
    x = np.asarray(x, float)[:, None]; pts = np.asarray(pts, float)[None, :]; return np.exp(-0.5 * ((x - pts) / bw) ** 2).sum(1) / (pts.shape[1] * bw * np.sqrt(2 * np.pi))


def lr_vec(vec, tp, floor=False):
    """215 step 4: f1 = Gaussian KDE of true-pair scores (bw max(0.5, Silverman)), f0 = the query's own score density; NaN entries -> NaN"""
    ok = np.isfinite(vec); v = vec[ok]; f0 = f0_fn(v); tp = np.asarray(tp, float); bw = max(0.5, 1.06 * tp.std() * len(tp) ** -0.2)
    lr = np.full(len(vec), np.nan); x = kde(v, tp, bw) / f0(v)
    if floor: x[v < np.median(v)] = 1.0
    lr[ok] = x; return lr


def verif():
    import torch
    H = mod("h265", "265_prose_bench.py"); DEV = H.DEV; ctx = H.Ctx(); f = H.lin(H.V0); V, E, A, n, ident = ctx.venue.astype(str), ctx.era, ctx.author, ctx.n, ctx.ident; split = ctx.split
    P, C, M, PRE = masks(V, E, A); BT = V == "btalk"; CR = V == "crypto"; VW = ["S", "L"]; (WD / "vec").mkdir(exist_ok=True)
    def score(q, name, pool, coh):
        per, up = ctx.score_one(int(q), name, pool, coh, VW, ("as200",)); return f(per["as200"]), up
    up_of = {k: np.unique(ident[P[k]]) for k in POOLS}; np.savez(WD / "vec/pools.npz", **{k: up_of[k] for k in POOLS})
    if SET in ("g", "gd", "g4"): return verif_probes(ctx, H, f, P, C, M, PRE, BT, VW, score, V, E, n, ident)
    # ---- (a) Satoshi's production queries (control: must reproduce 143's LRDUMP / v10 vectors)
    Q = {"list member": [i for i in np.flatnonzero(CR) if A[i] == "satoshi-list"], "own e-mail corpus": [i for i in ctx.named if A[i] == "SATOSHI|email"],
         "own forum corpus": [i for i in ctx.named if A[i] == "SATOSHI|forum"], "forum account": [i for i in np.flatnonzero(BT) if A[i].lower() == "satoshi"]}
    COH = {"list member": CR, "own e-mail corpus": M & (E == 3), "own forum corpus": C & (E == 3), "forum account": BT}
    PN = {"CP": "comment sites pre", "MP": "usenet+lists pre", "CRP": "cryptography + cypherpunks lists before Nov 2008", "SOP": "Stack Overflow 2008-12"}
    SK = {"forum account": POOLS, "own e-mail corpus": POOLS, "own forum corpus": ("CRP", "SOP"), "list member": POOLS}
    sat = {}
    for ql, pk in SK.items():
        for k in pk:
            s, up = score(Q[ql][0], f"sat|{ql}|{k}", P[k], COH[ql]); assert np.array_equal(up, up_of[k]); sat[f"{ql} -> {PN[k]}"] = s.cpu().numpy().astype(np.float32)
    np.savez(WD / "vec/satoshi.npz", **sat); ctx._pc = {}; torch.cuda.empty_cache()
    prod = np.load(PROD / "lr_scores_wl0.3.npz"); ctl = {}
    for key in prod.files:
        if key not in sat: continue
        a, b = prod[key].astype(float), sat[key].astype(float); oa, ob = np.argsort(-a)[:25], np.argsort(-b)[:25]
        ctl[key] = {"pool": len(a), "pearson": float(np.corrcoef(a, b)[0, 1]), "max_abs_diff": float(np.abs(a - b).max()), "median_abs_diff": float(np.median(np.abs(a - b))),
                    "top25_overlap": len(set(oa) & set(ob)), "top1_same": bool(oa[0] == ob[0]), "max_abs_diff_top25": float(np.abs(a[oa] - b[oa]).max())}
    json.dump(ctl, open(WD / "control_verifier.json", "w"), indent=1)
    for k, v in ctl.items(): log("CONTROL", k[:70], v)
    if os.environ.get("CONTROL_ONLY"): return
    # ---- (b) dev-only f1 samples under the production definitions (IM, XV, X2), production cohorts
    R2 = np.isin(V, ["reddit2", "hn2"]); cal = {}
    for lab, qmask, pool, coh in ((X2, BT & (n >= 5), R2, BT), (XV, BT & (n >= 5), C, BT), (IM, M & (E == 3) & (n >= 5), M & PRE, M & (E == 3))):
        ids_pool = set(ident[pool].tolist()); qs = [i for i in np.flatnonzero(qmask) if int(ident[i]) in ids_pool and split[i] == 1 and A[i].lower() != "satoshi"]; ts = []
        for i in qs:
            s, up = score(i, "cal|" + lab, pool, coh); j = int(np.searchsorted(up, ident[i])); ts.append(float(s[j]))
        cal[lab] = {"n": len(qs), "true_scores": ts}; log("dev f1 sample", lab, len(ts))
    json.dump(cal, open(WD / "vec/cal_fit.json", "w")); ctx._pc = {}; torch.cuda.empty_cache()
    verif_probes(ctx, H, f, P, C, M, PRE, BT, VW, score, V, E, n, ident)


def verif_probes(ctx, H, f, P, C, M, PRE, BT, VW, score, V, E, n, ident):
    import torch
    DEV = H.DEV
    PR = json.load(open(WD / f"probes{SFX}.json")); dd = json.load(open(WD / f"dedup{SFX}.json"))["probes"]; PR = [p for p in PR if dd[p["pid"]].get("status") == "ok"]
    qY = torch.load(WD / f"qY{SFX}{DZ}.pt", weights_only=False); slot = {s: j for j, s in enumerate(qY["slots"])}
    prow = np.zeros(len(V), bool)
    for p in PR + (json.load(open(WD / "probes.json")) if SET in ("g", "gd", "g4") else []): prow[p["rows"]] = True
    def cohort(p):
        if p["typ"] == "M": return "mail3", M & (E == 3) & ~prow
        if p["qv"] in ("btalk", "named_pp"): return "btalk", BT & ~prow
        return p["qv"] + "3", (V == p["qv"]) & (E >= 3) & ~prow
    def tgt_score(cname, q, rows):
        """score of q against the merged profile of `rows`, normalised as score_one normalises a pool entry (pool-side stats vs the cohort)"""
        c = ctx._pc[cname]; tot = 0.0; qi = torch.as_tensor([int(q)], device=DEV); ri = torch.as_tensor(rows, device=DEV); w = torch.from_numpy(n[rows]).to(DEV)
        for k, wk in H.V0.items():
            Yk, nk = ctx.views[k]["Y"], ctx.views[k]["nv"]; Mt = ((Yk[ri] * w[:, None]).sum(0) / w.sum())[None]; nt = nk[ri].sum()[None]
            Sq = ctx.raw(k, Yk[qi], nk[qi], c[1][k], c[2][k]); qst = H.cstats(Sq[:, c[3]]); x = ctx.raw(k, Yk[qi], nk[qi], Mt, nt); tst = H.cstats(ctx.raw(k, Mt, nt, Yk[c[4]], nk[c[4]]))
            tot += wk * float(H.apply_norm(x, qst, tst, "as200")[0, 0])
        return tot / sum(H.V0.values())
    PR.sort(key=lambda p: cohort(p)[0]); cur = None; t0 = time.time(); done = 0
    for p in PR:
        cn, coh = cohort(p)
        if cn != cur: ctx._pc = {}; torch.cuda.empty_cache(); cur = cn
        labs = [("full", p["pid"] + DZ)] + ([("A", p["pid"] + "_A"), ("B", p["pid"] + "_B")] if dd[p["pid"]].get("halves") else [])
        for lab, fn in labs:
            if (WD / f"vec/{fn}.npz").exists() or f"{p['pid']}|{lab}" not in slot and SET in ("g", "gd", "g4"): continue
            q = p["q"]; sj = slot.get(f"{p['pid']}|{lab}"); use = lab != "full" or dd[p["pid"]].get("dropped", 0) > 0 or SET in ("g", "gd", "g4"); keepY = None
            if use:
                keepY = {k: (ctx.views[k]["Y"][q].clone(), ctx.views[k]["nv"][q].clone()) for k in VW}
                for k in VW: ctx.views[k]["Y"][q] = qY["Y"][k][sj].to(DEV); ctx.views[k]["nv"][q] = float(qY["n"][sj])
            res = {}; excl = set(p["excl"])
            for k in POOLS:
                s, up = score(q, f"{k}|{cn}", P[k], coh); s = s.cpu().numpy().astype(np.float64)
                for idn in sorted({int(ident[i]) for i in p["rows"] if P[k][i]}):            # every identity of the probe (query and targets) present in this pool
                    own = [i for i in p["rows"] if P[k][i] and int(ident[i]) == idn]; j = int(np.searchsorted(up, idn)); rest = [i for i in own if i not in excl]
                    if not rest: s[j] = np.nan
                    elif len(rest) < len(own): s[j] = tgt_score(f"{k}|{cn}", q, rest)
                res[k] = s.astype(np.float32)
            if keepY:
                for k in VW: ctx.views[k]["Y"][q], ctx.views[k]["nv"][q] = keepY[k]
            np.savez(WD / f"vec/{fn}.npz", **res); done += 1
        if done % 50 == 0: log(f"verifier probes {done} ({time.time() - t0:.0f}s)")
    log("verifier done", done)


# ---------------------------------------------------------------- stage 5: idiolect (290's matrices and rules)
EDGES = [0.0, 1e-3, 1e-2, 2e-2, 1.0]; NB = 4; PSEUDO = 5
def binof(p):
    p = np.asarray(p, float); return np.clip(np.searchsorted(np.array(EDGES), p, side="left") - 1, 0, NB - 1)
def table(counts):
    nn = sum(counts); return [(counts[i] + PSEUDO * (EDGES[i + 1] - EDGES[i])) / (nn + PSEUDO) for i in range(NB)]


def idio_rules(T, bb, k, bm, P1):
    """v1 (227) and v2a (290) raw LRs per unit; P0_emp from this query's own T distribution by (min(k,3), band_max); NaN where the unit has no row"""
    ok = np.isfinite(T); b1 = binof(np.minimum(1.0, 2 * np.where(ok, T, 1))); P1a = np.array([P1[b] if b in P1 else P1[str(b)] for b in range(4)]); wid = np.diff(EDGES)
    v1 = P1a[bb, b1] / wid[b1]; g = np.minimum(k, 3) * 4 + np.maximum(bm, 0); bt_ = binof(np.where(ok, T, 1)); P0 = np.ones((16, NB))
    for gg in np.unique(g[ok]): P0[gg] = table(list(np.bincount(bt_[ok & (g == gg)], minlength=NB)))
    v2a = P1a[bb, bt_] / P0[g, bt_]; v1 = np.where(ok, v1, np.nan); v2a = np.where(ok, v2a, np.nan); return v1, v2a


def idio():
    import scipy.sparse as sp, pickle
    from scipy.stats import rankdata
    t0 = time.time(); V2 = mod("v224", "224_variant_profile.py"); F = mod("f215", "215_fusion.py"); (WD / "idio").mkdir(exist_ok=True)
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
    keys = [V2.ikey(v, a) for v, a, _, _ in meta]; kid = {}; ident = np.array([kid.setdefault(k, len(kid)) for k in keys]); split = np.array([zlib.crc32(repr(k).encode()) % 1000 for k in keys])
    site = np.array([v.rstrip("2") for v in ven]); fam_of = {"usenet": "mail", "usenet2": "mail", "lists": "mail", "lists2": "mail", "reddit2": "reddit", "hn2": "hn"}
    gkey = np.array([f"{fam_of.get(v, v)}/{b}" for v, b in zip(ven, bd)]); gu, gid = np.unique(gkey, return_inverse=True); gm = [np.flatnonzero(gid == g) for g in range(len(gu))]
    satrows = {aut[i].split("|")[1]: i for i, (v, a) in enumerate(zip(ven, aut)) if v == "named" and a.startswith("SATOSHI|")}
    satid = {ident[r] for r in satrows.values()}; idm = np.isin(ident, list(satid))
    bt = (ven == "btalk") | ((ven == "named") & (era >= 3) & np.array([a.startswith(("cand:", "bt:")) for a in aut])); bt[list(satrows.values())] = False
    rest = (ven != "btalk") & (ven != "named"); dbt = np.asarray(Xb[bt].sum(0)).ravel(); sh_rest = (np.asarray(Xb[rest].sum(0)).ravel() + 0.5) / (rest.sum() + 1)
    topical = (dbt - 2 * np.sqrt(dbt)) / max(bt.sum(), 1) > 3 * sh_rest; tmask = (~topical).astype(np.float32); allmask = np.ones(Fn, np.float32)
    RB = [np.flatnonzero(bd == b) for b in range(len(V2.BANDS))]; XT = [Xb[rb].T.tocsr() for rb in RB]
    log(f"idiolect matrices: rows {R} forms {Fn} ({time.time() - t0:.0f}s)")
    def score(Q):
        S = np.zeros((Q.shape[0], R), np.float32)
        for b, rb in enumerate(RB):
            if len(rb): S[:, rb] = (sp.csr_matrix(Q.multiply(W[b][None, :])) @ XT[b]).toarray()
        return S
    def binq(Q, mask):
        Q = sp.csr_matrix(Q, dtype=np.float32); Q.data = (Q.data >= 1).astype(np.float32); Q = sp.csr_matrix(Q.multiply(mask[None, :])); Q.eliminate_zeros(); return Q
    # units (290: every non-named, non-Satoshi row; unit = 215 unit_key)
    U = collections.defaultdict(list)
    for i in range(R):
        if ven[i] == "named" or idm[i]: continue
        U[F.unit_key(ven[i], aut[i])].append(i)
    units = list(U); urows = np.concatenate([np.array(U[u]) for u in units]); ucnt = np.array([len(U[u]) for u in units]); uptr = np.r_[0, np.cumsum(ucnt)]; useg = np.repeat(np.arange(len(units)), ucnt)
    ubmax = np.maximum.reduceat(bd[urows], uptr[:-1]); json.dump(units, open(WD / "idio/units.json", "w")); np.savez(WD / "idio/units_static.npz", k=ucnt, band_max=ubmax)
    def unit_T(pc):
        """T per unit = min over its rows (pc = 2 for excluded rows -> NaN); band of the best row; k / band_max over the remaining rows"""
        x = pc[urows]; T = np.minimum.reduceat(x, uptr[:-1]); first = np.full(len(units), -1); hit = np.flatnonzero(x == T[useg]); u_, fi = np.unique(useg[hit], return_index=True); first[u_] = urows[hit[fi]]
        bb = np.where(first >= 0, bd[np.maximum(first, 0)], 0).astype(np.int8); ok = x < 1.5; k = np.add.reduceat(ok.astype(np.int32), uptr[:-1])
        bm = np.maximum.reduceat(np.where(ok, bd[urows], -1), uptr[:-1]); T = np.where(T > 1.5, np.nan, T); return T.astype(np.float32), bb, k, bm
    def pcvec(s, exm):
        pc = np.full(R, 2.0)
        for g in range(len(gu)):
            m = gm[g][~exm[gm[g]]]
            if len(m): pc[m] = rankdata(-s[m], method="average") / (len(m) + 1)
        return pc
    # ---- Satoshi control (must reproduce 290's idio_lr_v1 / v2a) and his per-query T arrays
    dump = json.load(open(ROOT / "analysis/results/deobf/variant_idio_ranks_minpre10.json")); cal = dump["calibration_ranks"]["handle_xsite"]
    P1prod = {b: table([sum(1 for x in cal if x[1] == b and binof(x[3]) == i) for i in range(NB)]) for b in range(4)}
    PC = {}
    for qn in ("forum", "email"):
        s = score(binq(X[[satrows[qn]]], tmask))[0]; PC[qn] = pcvec(s, idm)
    Tj, bbj, kj, bmj = unit_T(np.minimum(PC["forum"], PC["email"])); np.savez(WD / "idio/satoshi.npz", **{f"T_{qn}": unit_T(PC[qn])[0] for qn in PC}, **{f"bb_{qn}": unit_T(PC[qn])[1] for qn in PC}, T_joint=Tj, bb_joint=bbj)
    v1, v2a = idio_rules(Tj, bbj, kj, bmj, P1prod); ctl = {}
    for lab, mine in (("v1", v1), ("v2a", v2a)):
        ref = json.load(open(ROOT / f"analysis/results/idio_v2/idio_lr_{lab}.json")); mm = {u: float(x) for u, x in zip(units, mine) if np.isfinite(x) and x > 1}
        common = set(ref) & set(mm); d = [abs(mm[u] - ref[u]) / ref[u] for u in common]
        ctl[lab] = {"ref_units_gt1": len(ref), "mine_units_gt1": len(mm), "common": len(common), "max_rel_diff": float(max(d)) if d else None, "E_H0_mine": float(np.nanmean(mine))}
    json.dump(ctl, open(WD / f"control_idio{SFX}.json", "w"), indent=1); log("CONTROL idiolect vs 290 outputs:", ctl)
    # ---- fit-fold P1 table: 290's true cross-site pairs from 224 dev identities (700-799), eval-probe identities removed
    PR = json.load(open(WD / f"probes{SFX}.json")); dd = json.load(open(WD / f"dedup{SFX}.json"))["probes"]
    evk = {tuple(dd[p["pid"]]["k224"]) for p in PR if p["fold"] == "test" and "k224" in dd[p["pid"]]}
    if SET in ("g", "gd", "g4"):
        evk = {tuple(k) for p in PR for k in dd[p["pid"]].get("k224s", [])}; d1 = json.load(open(WD / "dedup.json"))["probes"]
        evk |= {tuple(d1[p["pid"]]["k224"]) for p in json.load(open(WD / "probes.json")) if p["fold"] == "test" and "k224" in d1[p["pid"]]}
    byid = collections.defaultdict(list)
    for i, k in enumerate(ident): byid[k].append(i)
    pairs = []
    for k, rows in byid.items():
        if len(rows) < 2: continue
        key = keys[rows[0]]
        if key[0] in ("sat", "n") or ven[rows[0]] == "named" or not (700 <= split[rows[0]] < 800) or key in evk: continue
        sites = sorted(set(site[rows]))
        if len(sites) < 2: continue
        a = sites[zlib.crc32(repr(key).encode()) % len(sites)]; qa = [r for r in rows if site[r] == a]; q = max(qa, key=lambda r: nw[r]); pairs.append((q, [r for r in rows if site[r] != a], key[0]))
    H1 = []
    for j0 in range(0, len(pairs), 200):
        Pp = pairs[j0:j0 + 200]; S = score(binq(X[[p[0] for p in Pp]], allmask))
        for (q, t, kk), s in zip(Pp, S):
            pt = {}
            for r in t:
                m = gm[gid[r]]; sg = s[m][ident[m] != ident[q]]; pt[r] = (1 + int((sg > s[r]).sum()) + 0.5 * int((sg == s[r]).sum())) / (len(sg) + 1)
            tb = t[int(np.argmax(s[t]))]; H1.append((kk, int(bd[tb]), pt[tb]))
    hp = [h for h in H1 if h[0] == "h"]
    P1fit = {b: table([sum(1 for x in hp if x[1] == b and binof(x[2]) == i) for i in range(NB)]) for b in range(4)}
    json.dump({"P1prod": P1prod, "P1fit": P1fit, "fit_pairs_handle": len(hp), "fit_pairs_all": len(H1), "prod_pairs_handle": len(cal)}, open(WD / f"idio/tables{SFX}.json", "w"), indent=1)
    log("fit-fold idiolect table:", len(hp), "handle pairs | P1fit", P1fit, "| P1prod", P1prod)
    # ---- probes: query rows (store row, or recomputed from the de-duplicated text), percentiles, T per unit
    import pyarrow.parquet as pq
    rowidx = {(v, a, int(e)): i for i, (v, a, e, _) in enumerate(meta)}; ex_ = C
    qt = pq.read_table(USTORE / QV / "part-00.parquet", columns=["author", "era", "docs"]).to_pydict(); qdocs = {a: (int(e), d) for a, e, d in zip(qt["author"], qt["era"], qt["docs"])}
    def feats_from_text(v, a, e, docs):
        n0 = sum(len(d.split()) for d in docs)
        if n0 > V2.CAP:
            docs = list(docs); random.Random(zlib.crc32(f"{v}|{a}|{e}".encode())).shuffle(docs); kp, w = [], 0
            for d in docs:
                kp.append(d); w += len(d.split())
                if w >= V2.CAP: break
            docs = kp
        txt = "\n".join(docs); lw = [x.lower() if x[0].isalpha() else None for x in V2.toks(txt)]; c = collections.Counter()
        for w_, k_ in collections.Counter(x for x in lw if x).items():
            i = ex_["U"].get(w_)
            if i is not None: c[i] += k_
        for x, y in zip(lw, lw[1:]):
            if x is not None and y is not None and x in ex_["FIRST"]:
                i = ex_["B"].get(x + " " + y)
                if i is not None: c[i] += 1
        cols = [int(new[i]) for i in c if new[i] >= 0]; return sp.csr_matrix((np.ones(len(cols), np.float32), (np.zeros(len(cols), int), cols)), shape=(1, Fn))
    PR = [p for p in PR if dd[p["pid"]].get("status") == "ok"]; fctl = []; todo = []
    for p in PR:
        if SET in ("g", "gd", "g4"):
            qrow = dd[p["pid"]].get("qrow224"); exm = idm.copy(); exm[dd[p["pid"]]["excl224"]] = True
        else:
            qrow = rowidx.get((p["qv"], p["qa"], p["qe"])); k224 = tuple(dd[p["pid"]]["k224"]); idrows = byid.get(kid.get(k224, -1), [])
            exm = idm.copy()
            for r in idrows:
                if base(ven[r]) == base(p["qv"]) and (p["cls"] == "x" or era[r] >= 3): exm[r] = True
        if qrow is not None: exm[qrow] = True
        labs = [("full", p["pid"] + DZ)] + ([("A", p["pid"] + "_A"), ("B", p["pid"] + "_B")] if dd[p["pid"]].get("halves") else [])
        for lab, fn in labs:
            if (WD / f"idio/{fn}.npz").exists(): continue
            sl = f"{p['pid']}|{lab}"
            if SET not in ("g", "gd") and lab == "full" and not dd[p["pid"]].get("dropped") and qrow is not None:
                Q = binq(X[[qrow]], tmask)
                if dd[p["pid"]].get("control") and sl in qdocs:
                    Qt = binq(feats_from_text(p["qv"], p["qa"], p["qe"], qdocs[sl][1]), tmask); a_, b_ = set(Q.indices), set(Qt.indices); fctl.append(len(a_ & b_) / max(1, len(a_ | b_)))
            elif sl in qdocs: Q = binq(feats_from_text(p["qv"], p["qa"], p["qe"], qdocs[sl][1]), tmask)
            else: continue
            todo.append((fn, Q, exm, p["pid"]))
    log(f"idiolect query control (store row vs recomputed from text, Jaccard of form sets, {len(fctl)} probes): min {min(fctl) if fctl else None} median {np.median(fctl) if fctl else None}")
    if SET not in ("g", "gd"): json.dump({"jaccard": fctl}, open(WD / "control_idio_text.json", "w"))
    for j0 in range(0, len(todo), 100):
        B_ = todo[j0:j0 + 100]; S = score(sp.vstack([b[1] for b in B_]).tocsr())
        for (fn, Q, exm, pid), s in zip(B_, S):
            T, bb, k, bm = unit_T(pcvec(s, exm)); chg = np.flatnonzero((k != ucnt) | (bm != ubmax))
            np.savez(WD / f"idio/{fn}.npz", T=T, bb=bb, chg=chg, k=k[chg], bm=bm[chg], nfeat=Q.nnz)
        log(f"idiolect probes {j0 + len(B_)} / {len(todo)} ({time.time() - t0:.0f}s)")
# ---------------------------------------------------------------- round 2: genre-crossing probes
def hok(h):
    h = h.lower(); return len(h) >= 6 and (len(h) >= 9 or bool(re.search(r"[\d_\-]", h))) and not re.match(r"^(anonymous|unknown|deleted|nobody)", h)


def probes_g():
    V, A, E, n, I, S = backend_meta(); P, C, M, PRE = masks(V, E, A); inpool = P["CP"] | P["MP"] | P["CRP"]; hand = lambda v, a: (a.split(":", 1)[1] if v == "slashdot" else a).lower()
    rows = collections.defaultdict(list)
    for i in range(len(V)): rows[int(I[i])].append(i)
    cph = collections.defaultdict(set); mph = collections.defaultdict(set)
    for i in np.flatnonzero(P["CP"]):
        h = hand(V[i], A[i])
        if hok(h): cph[h].add(int(I[i]))
    for i in np.flatnonzero(P["MP"] | P["CRP"]):
        if "@" in A[i] and hok(A[i].split("@")[0]): mph[A[i].split("@")[0].lower()].add(int(I[i]))
    old = {p["ident"] for p in json.load(open(WD / "probes.json"))}; out = {}; Mv = {"usenet", "lists", "usenet2", "lists2", "crypto"}
    def add(link, q, tids, typ, qv, qa, qe, ngroup=None):
        qid = int(I[q]); pid = f"g{qid}"
        if pid in out: return
        tg = [i for t in tids for i in rows[t] if inpool[i]]
        if not tg: return
        same = qid in tids; qb = base(V[q]) if V[q] != "named" else "named"
        ex = [i for i in rows[qid] if (base(V[i]) == qb if same else True)] + [i for t in tids if t != qid for i in rows[t] if base(V[i]) == qb]
        tg = [i for i in tg if i not in set(ex)]
        if not tg: return
        allr = sorted(set(rows[qid]) | {i for t in tids for i in rows[t]})
        out[pid] = {"pid": pid, "ident": qid, "tidents": sorted(tids, key=lambda t: min(i for i in rows[t] if inpool[i]) if any(inpool[i] for i in rows[t]) else 10 ** 9), "typ": typ, "cls": "g", "link": link,
                    "fold": "g", "fold5": zlib.crc32(("g291b|" + pid).encode()) % 5, "q": int(q), "qv": qv, "qa": qa, "qe": int(qe), "qn": float(n[q]), "targets": [int(i) for i in tg],
                    "excl": sorted(set(int(i) for i in ex)), "rows": [int(i) for i in allr], "true_row": int(min(tg)), "ngroup": ngroup}
    # handle: BitcoinTalk -> own pre-2008 comment rows (142 link; train split excluded)
    for k, r in rows.items():
        bt = [i for i in r if V[i] == "btalk" and n[i] >= 5 and A[i].lower() != "satoshi"]
        if bt and any(P["CP"][i] for i in r) and S[bt[0]] != 0: q = max(bt, key=lambda i: (n[i], -i)); add("handle", q, [k], "F", "btalk", A[q], E[q])
    # named: bt:<handle> control members and cand:<person> poolpath links (query text = 270 named_pp)
    import pyarrow.parquet as pq
    npp = pq.read_table(USTORE / "named_pp" / "part-00.parquet", columns=["author", "era", "n_words"]).to_pydict(); have = {(a, int(e)): w for a, e, w in zip(npp["author"], npp["era"], npp["n_words"])}
    links = json.load(open(ROOT / "analysis/results/prose_upgrade/poolpath_links.json")); byaddr = collections.defaultdict(set)
    for i in range(len(V)):
        if V[i] != "named": byaddr[A[i].lower()].add(int(I[i]))
    for q in np.flatnonzero(V == "named"):
        a = A[q]; who, g = a.split("|")[0], a.split("|")[-1]
        if E[q] < 3 or g not in ("forum", "comment", "email") or who.startswith("SATOSHI") or have.get((a, int(E[q])), 0) < MINW: continue
        typ = "M" if g == "email" else "F"; tids = set()
        if who.startswith("bt:") and hok(who[3:]): tids = cph.get(who[3:].lower(), set())
        elif who.startswith("cand:") and who[5:] in links: tids = {t for ad in links[who[5:]] for t in byaddr.get(ad.lower(), set())}
        if tids: add("named", q, sorted(tids), typ, "named_pp", a, E[q], "lists" if typ == "M" else "btalk")
    # addr: mail era 3 <-> comment handle by address local part (UNVERIFIED)
    for k, r in rows.items():
        mq = [i for i in r if V[i] in Mv and E[i] >= 3 and n[i] >= 5 and "@" in A[i] and hok(A[i].split("@")[0]) and A[i].split("@")[0].lower() in cph]
        if mq: q = max(mq, key=lambda i: (n[i], -i)); add("addr", q, sorted(cph[A[q].split("@")[0].lower()] - {k}), "M", V[q], A[q], E[q])
        fq = [i for i in r if V[i] in F_VEN and E[i] >= 3 and n[i] >= 5 and hok(hand(V[i], A[i])) and hand(V[i], A[i]) in mph and A[i].lower() != "satoshi"]
        if fq: q = max(fq, key=lambda i: (n[i], -i)); add("addr", q, sorted(mph[hand(V[q], A[q])] - {k}), "F", V[q], A[q], E[q])
    PR = list(out.values()); json.dump(PR, open(WD / "probes_g.json", "w"))
    log("G probes", dict(collections.Counter((p["link"], p["typ"]) for p in PR)), "| per fold5", dict(collections.Counter(p["fold5"] for p in PR)),
        "| target venues", dict(collections.Counter(V[p["true_row"]] for p in PR)), "| overlap with round-1 probe identities", sum(p["ident"] in old for p in PR))


def dedup_g():
    import pyarrow as pa, pyarrow.parquet as pq
    PR = json.load(open(WD / f"probes{SFX}.json")); V, A, E, n, I, S = backend_meta(); V2, meta, keys = i224_rows(); byk = collections.defaultdict(list)
    for j, k in enumerate(keys): byk[k].append(j)
    rix = {(v, a, int(e)): j for j, (v, a, e, w) in enumerate(meta)}; want = collections.defaultdict(set); side = {}
    for p in PR:
        qb = "named" if p["qv"] == "named_pp" else base(p["qv"]); exs = set(p["excl"]); qk = V2.ikey(p["qv"], p["qa"]) if p["qv"] != "named_pp" else V2.ikey("named", p["qa"])
        tk = {V2.ikey(V[i], A[i]) for t in p["tidents"] for i in p["rows"] if int(I[i]) == t}; same = p["ident"] in p["tidents"] or p.get("same224", False)
        ex224 = [j for j in byk.get(qk, []) if (base(meta[j][0]) == qb if same else True)] + [j for k_ in tk if k_ != qk for j in byk.get(k_, []) if base(meta[j][0]) == qb]
        qr = rix.get(("named" if p["qv"] == "named_pp" else p["qv"], p["qa"], p["qe"]))
        tgt = {(V[i], A[i], int(E[i])) for i in p["rows"] if i not in exs and i != p["q"] and V[i] != "named"} | {(meta[j][0], meta[j][1], int(meta[j][2])) for k_ in tk for j in byk.get(k_, []) if j not in set(ex224)}
        side[p["pid"]] = (sorted(tgt), sorted(set(ex224)), qr, [list(k_) for k_ in tk | {qk}]); want[p["qv"]].add((p["qa"], p["qe"]))
        for v, a, e in tgt: want[v].add((a, e))
    docs = {}
    for v, w in sorted(want.items()):
        d = store_docs(v, w); docs.update({(v, a, e): x for (a, e), x in d.items()}); log(f"store {v}: {len(d)} of {len(w)} rows")
    rec = {}; rows = {k: [] for k in ("author", "era", "n_words", "n_docs", "ym_min", "ym_max", "docs")}
    for p in PR:
        tgt, ex224, qr, k224s = side[p["pid"]]; qd = docs.get((p["qv"], p["qa"], p["qe"]))
        if qd is None: rec[p["pid"]] = {"status": "no store row"}; continue
        TS = set()
        for t in tgt:
            for x in docs.get(t, []): TS |= shingles(x)
        keepd = []; drop = 0
        for x in qd:
            sh = shingles(x)
            if sh and len(sh & TS) >= SH_THR * len(sh): drop += 1
            else: keepd.append(x)
        w1 = sum(len(x.split()) for x in keepd)
        mw = 3000 if SET == "g4" else MINW
        rec[p["pid"]] = {"status": "ok" if w1 >= mw else "too short after dedup", "docs": len(qd), "dropped": drop, "words": sum(len(x.split()) for x in qd), "words_after": w1,
                         "target_rows": len(tgt), "target_rows_found": sum(1 for t in tgt if t in docs), "k224s": k224s, "excl224": ex224, "qrow224": qr, "link": p["link"]}
        if w1 >= mw:
            for k, x in (("author", f"{p['pid']}|full"), ("era", p["qe"]), ("n_words", w1), ("n_docs", len(keepd)), ("ym_min", ""), ("ym_max", ""), ("docs", keepd)): rows[k].append(x)
    od = USTORE / QV; od.mkdir(exist_ok=True); pq.write_table(pa.table(rows), od / "part-00.parquet")
    summ = {"status": dict(collections.Counter(r["status"] for r in rec.values())), "with_drops": sum(1 for r in rec.values() if r.get("dropped")), "docs_dropped": sum(r.get("dropped", 0) for r in rec.values()),
            "ok_by_link_type": dict(collections.Counter(p["link"] + "/" + p["typ"] for p in PR if rec[p["pid"]].get("status") == "ok")),
            "ok_by_fold5": dict(collections.Counter(p["fold5"] for p in PR if rec[p["pid"]].get("status") == "ok"))}
    json.dump({"summary": summ, "probes": rec}, open(WD / f"dedup{SFX}.json", "w")); log("dedup_g", json.dumps(summ))


# ---------------------------------------------------------------- shared by phases 1 and 2
LB = np.round(np.arange(-6.0, 10.0001, 0.02), 4); LC = (LB[:-1] + LB[1:]) / 2


class Universe:
    """global unit table = verifier pool units (215: unit of an identity's first pool row) u idiolect units (290); Satoshi's own units removed"""
    def __init__(self):
        V, A, E, n, I, S = backend_meta(); self.V, self.A, self.E, self.I = V, A, E, I; F = mod("f215", "215_fusion.py"); self.F = F
        P, *_ = masks(V, E, A); pools = np.load(WD / "vec/pools.npz"); names = {}; self.vmap = {}; self.up = {}
        for k in POOLS:
            up = pools[k]; first = {}
            for i in np.flatnonzero(P[k]): first.setdefault(int(I[i]), i)
            self.vmap[k] = np.array([names.setdefault(F.unit_key(V[first[int(u)]], A[first[int(u)]]), len(names)) for u in up]); self.up[k] = up
        self.iunits = json.load(open(WD / "idio/units.json")); self.imap = np.array([names.setdefault(x, len(names)) for x in self.iunits])
        self.names = list(names); self.idx = names; self.N = len(names); st = np.load(WD / "idio/units_static.npz"); self.k0, self.bm0 = st["k"], st["band_max"]
        self.sat = np.array([x in F.SATOSHI_KEYS for x in self.names]); V2, meta, keys = i224_rows(); self.u224 = collections.defaultdict(set)
        for (v, a, e, w), k in zip(meta, keys):
            if v != "named": self.u224[k].add(F.unit_key(v, a))
        self.tab = json.load(open(WD / "idio/tables.json")); self.cal_fit = json.load(open(WD / "vec/cal_fit.json")); self.cal_prod = json.load(open(PROD / "lr_cal_wl0.3.json"))
        cr = lambda c: sorted(set(c.get(XV, {}).get("true_scores", []) + c.get(X2, {}).get("true_scores", [])))
        self.h1 = {"prod": {"cross": cr(self.cal_prod), "IM": self.cal_prod[IM]["true_scores"]}, "fit": {"cross": cr(self.cal_fit), "IM": self.cal_fit[IM]["true_scores"]}}

    def probe(self, p, fn):
        """per-probe arrays on the global universe: verifier vectors, idiolect T / band / k, designated true unit, stranger mask"""
        vz = np.load(WD / f"vec/{fn}.npz"); iz = np.load(WD / f"idio/{fn}.npz") if (WD / f"idio/{fn}.npz").exists() else None
        t = self.idx[self.F.unit_key(self.V[p["true_row"]], self.A[p["true_row"]])]
        rel = {self.F.unit_key(self.V[i], self.A[i]) for i in p["rows"] if self.V[i] != "named"}
        for k_ in p.get("k224s") or [p["k224"]]: rel |= self.u224.get(tuple(k_), set())
        strg = ~self.sat.copy(); strg[[self.idx[x] for x in rel if x in self.idx]] = False; strg[t] = False
        vm = {}; vec = {}
        for k in POOLS:
            s = vz[k].astype(np.float64); m = self.vmap[k].copy(); tid = (p.get("tidents") or [p["ident"]])[0]; j = np.searchsorted(self.up[k], tid)
            if j < len(m) and self.up[k][j] == tid: m[j] = t                              # the target identity's (re-merged) entry belongs to the designated true unit
            vm[k] = m; vec[k] = s
        if iz is not None:
            T = iz["T"].astype(np.float64); bb = iz["bb"].astype(int); kk = self.k0.copy(); bm = self.bm0.copy(); kk[iz["chg"]] = iz["k"]; bm[iz["chg"]] = iz["bm"]
        else: T = np.full(len(self.iunits), np.nan); bb = np.zeros(len(T), int); kk = self.k0.copy(); bm = self.bm0.copy()
        return {"t": t, "strg": strg, "vm": vm, "vec": vec, "T": T, "bb": bb, "k": kk, "bm": bm, "typ": p["typ"]}

    def verifier(self, d, src, floor):
        """215 unit LR: max(1, max over keys of f1/f0); also per-key unfloored stranger means (density-ratio check)"""
        U = np.ones(self.N); cov = np.zeros(self.N, bool); perkey = {}
        for k in POOLS:
            s = d["vec"][k]; tp = self.h1[src]["IM" if (d["typ"] == "M" and k in ("MP", "CRP")) else "cross"]; lr = lr_vec(s, tp, floor); ok = np.isfinite(lr)
            np.fmax.at(U, d["vm"][k][ok], lr[ok]); cov[d["vm"][k][ok]] = True; st = d["strg"][d["vm"][k]] & ok; perkey[k] = (float(lr[st].sum()), int(st.sum()))
        return U, cov, perkey

    def idiolect(self, d, tab):
        v1, v2a = idio_rules(d["T"], d["bb"], d["k"], d["bm"], self.tab[tab]); out = {}
        for lab, x in (("v1", v1), ("v2a", v2a)):
            U = np.ones(self.N); ok = np.isfinite(x); U[self.imap[ok]] = x[ok]; out[lab] = U
        cov = np.zeros(self.N, bool); cov[self.imap[np.isfinite(d["T"])]] = True; return out, cov

    def features(self, d):
        """phase 2: V = -log10 best verifier percentile over keys (rank / N in the probe's own vector), I = -log10 T, k bucket, long band"""
        from scipy.stats import rankdata
        pm = np.full(self.N, np.inf)
        for k in POOLS:
            s = d["vec"][k]; ok = np.isfinite(s)
            if ok.sum() < 2: continue
            pct = rankdata(-s[ok], method="average") / ok.sum(); np.fmin.at(pm, d["vm"][k][ok], pct)
        hasV = np.isfinite(pm); Vf = np.where(hasV, -np.log10(np.where(hasV, pm, 1)), 0.0)
        Ti = np.full(self.N, np.nan); okT = np.isfinite(d["T"]); Ti[self.imap[okT]] = d["T"][okT]; hasI = np.isfinite(Ti); If = np.where(hasI, -np.log10(np.where(hasI, Ti, 1)), 0.0)
        kb = np.zeros(self.N, int); kb[self.imap] = np.minimum(d["k"], 3); kb[~hasI] = 0; lg = np.zeros(self.N, bool); lg[self.imap] = d["bm"] >= 2; lg &= hasI
        st = (1 if d["typ"] == "M" else 0) * 16 + hasV * 8 + hasI * 4 + kb
        return {"V": Vf, "I": If, "long": lg.astype(float), "st": st, "hasV": hasV, "hasI": hasI}


def stats(lr, t, strg, cov=None):
    x = lr[strg]; lt = float(lr[t]); h = np.histogram(np.log10(np.clip(x, 1e-6, 1e10)), LB)[0]; nz = np.flatnonzero(h); dx = damp(x)
    r = {"lr_true": lt, "rank": float(1 + (x > lt).sum() + 0.5 * (x == lt).sum()), "N": int(len(x) + 1), "n": int(len(x)), "sum": float(x.sum()), "dsum": float(dx.sum()),
         "ge2": int((dx >= 2).sum()), "max": float(x.max()), "h_i": nz.tolist(), "h_c": h[nz].tolist()}
    for c in (2, 10, 100, 1000): r[f"share_ge_{c}"] = float((x >= c).mean())
    if cov is not None: xc = lr[strg & cov]; r["n_cov"] = int(len(xc)); r["sum_cov"] = float(xc.sum())
    return r


def boot_ci(vals, rng, f=np.mean):
    vals = np.asarray(vals, float); b = [f(vals[rng.integers(0, len(vals), len(vals))]) for _ in range(NBOOT)]; return [float(f(vals)), float(np.quantile(b, 0.025)), float(np.quantile(b, 0.975))]


def logit_fit(rows, mult=None, th0=None):
    """weighted logistic regression is_true ~ a + b ln LR + offset; rows = per-probe (x, w, y, off) arrays"""
    X = np.concatenate([r[0] for r in rows]); W = np.concatenate([r[1] * (1 if mult is None else mult[i]) for i, r in enumerate(rows)]); Y = np.concatenate([r[2] for r in rows]); O = np.concatenate([r[3] for r in rows])
    th = np.zeros(2) if th0 is None else th0.copy(); A = np.c_[np.ones_like(X), X]
    def ll(t):
        z = A @ t + O; return float((W * (Y * z - np.logaddexp(0, z))).sum())
    cur = ll(th)
    for _ in range(100):                                                                 # damped Newton (step halving on the log-likelihood)
        z = A @ th + O; pz = 1 / (1 + np.exp(-np.clip(z, -50, 50))); g = A.T @ (W * (Y - pz)); Hm = (A * (W * pz * (1 - pz))[:, None]).T @ A + 1e-9 * np.eye(2)
        st = np.linalg.solve(Hm, g); n_ = np.abs(st).max()
        if n_ > 2: st *= 2 / n_
        lam = 1.0
        while lam > 1e-6:
            new = ll(th + lam * st)
            if new >= cur - 1e-12: break
            lam /= 2
        th = th + lam * st; old, cur = cur, new
        if abs(cur - old) < 1e-10 * max(1, abs(cur)) and lam * np.abs(st).max() < 1e-7: break
    return th


def aggregate(recs, ch, rng):
    """metrics over the probes of one group for one channel"""
    R = [r[ch] for r in recs]
    if not R: return None
    rk = np.array([r["rank"] for r in R]); N = np.array([r["N"] for r in R]); E0 = np.array([r["sum"] / r["n"] for r in R])
    out = {"probes": len(R), "N_median": float(np.median(N)), "recall": {"top1": float((rk <= 1).mean()), "top10": float((rk <= 10).mean()), "top100": float((rk <= 100).mean()), "top1pct": float((rk <= 0.01 * N).mean())},
           "median_rank": float(np.median(rk)), "E_H0_raw": boot_ci(E0, rng), "E_H0_damped": boot_ci([r["dsum"] / r["n"] for r in R], rng),
           "share_damped_ge2": float(sum(r["ge2"] for r in R) / sum(r["n"] for r in R)), "max_stranger_log10_q50_q90_q99_max": [float(x) for x in np.quantile(np.log10([r["max"] for r in R]), [.5, .9, .99, 1])],
           "true_log10_q10_q50_q90": [float(x) for x in np.quantile(np.log10(np.maximum([r["lr_true"] for r in R], 1e-6)), [.1, .5, .9])],
           "markov_share_ge": {c: float(np.mean([r[f"share_ge_{c}"] for r in R])) for c in (2, 10, 100, 1000)}}
    if "n_cov" in R[0]: out["E_H0_raw_covered"] = boot_ci([r["sum_cov"] / max(r["n_cov"], 1) for r in R], rng)
    rows = []
    for r in R:
        x = np.r_[LC[r["h_i"]] * math.log(10), math.log(max(r["lr_true"], 1e-6))]; w = np.r_[np.array(r["h_c"], float), 1.0]; y = np.r_[np.zeros(len(r["h_i"])), 1.0]; rows.append((x, w, y, np.full(len(x), -math.log(r["N"]))))
    th = logit_fit(rows); bs = []
    for _ in range(NBOOT_LOGIT):
        m = np.bincount(rng.integers(0, len(rows), len(rows)), minlength=len(rows)); bs.append(logit_fit(rows, m, th))
    bs = np.array(bs); out["calibration"] = {"intercept": [float(th[0]), float(np.quantile(bs[:, 0], .025)), float(np.quantile(bs[:, 0], .975))], "slope": [float(th[1]), float(np.quantile(bs[:, 1], .025)), float(np.quantile(bs[:, 1], .975))]}
    ed = [-np.inf, -1, -0.3, 0.3, 1, 2, 3, np.inf]; tl = np.log10(np.maximum([r["lr_true"] for r in R], 1e-6)); tot = sum(r["n"] for r in R); rel = []
    from scipy.stats import chi2
    for a, b in zip(ed[:-1], ed[1:]):
        nt = int(((tl >= a) & (tl < b)).sum()); c0 = 0.0; s0 = 0.0
        for r in R:
            hc = LC[r["h_i"]]; m = (hc >= a) & (hc < b); cc = np.array(r["h_c"], float)[m]; c0 += cc.sum(); s0 += (cc * 10 ** hc[m]).sum()
        h0 = c0 / tot; lo = chi2.ppf(0.025, 2 * nt) / 2 if nt else 0.0; hi = chi2.ppf(0.975, 2 * nt + 2) / 2
        rel.append({"log10_bin": [a, b], "true_units": nt, "H0_share": h0, "claimed_mean_LR": (s0 / c0) if c0 else None, "observed_LR": (nt / len(R)) / h0 if h0 > 0 else None,
                    "observed_LR_95": [(lo / len(R)) / h0, (hi / len(R)) / h0] if h0 > 0 else None})
    out["reliability"] = rel; return out


GROUPS = {"test_x": lambda p: p["fold"] == "test" and p["cls"] == "x", "test_x_F": lambda p: p["fold"] == "test" and p["cls"] == "x" and p["typ"] == "F",
          "test_x_M": lambda p: p["fold"] == "test" and p["cls"] == "x" and p["typ"] == "M", "test_s": lambda p: p["fold"] == "test" and p["cls"] == "s",
          "dev_x": lambda p: p["fold"] == "dev" and p["cls"] == "x"}


def load_probes():
    PR = json.load(open(WD / "probes.json")); dd = json.load(open(WD / "dedup.json"))["probes"]; out = []
    for p in PR:
        r = dd[p["pid"]]
        if r.get("status") == "ok" and (WD / f"vec/{p['pid']}.npz").exists() and (WD / f"idio/{p['pid']}.npz").exists(): p["k224"] = r["k224"]; p["halves"] = bool(r.get("halves")); out.append(p)
    return out


def current_channels(u, d):
    ch = {}; cv = {}
    for src in ("prod", "fit"):
        for fl in (False, True):
            U, cov, pk = u.verifier(d, src, fl); ch[f"ver_{src}_{'floor' if fl else 'nofloor'}"] = U; cv[f"ver_{src}_{'floor' if fl else 'nofloor'}"] = (cov, pk)
    for tab in ("P1prod", "P1fit"):
        o, cov = u.idiolect(d, tab)
        for lab, U in o.items(): ch[f"idio_{lab}_{tab[2:]}"] = U; cv[f"idio_{lab}_{tab[2:]}"] = (cov, None)
    ch["comb_published"] = damp(ch["ver_prod_nofloor"]) * damp(ch["idio_v1_prod"]); ch["comb_v2a"] = damp(ch["ver_prod_floor"]) * damp(ch["idio_v2a_prod"])
    ch["comb_fit"] = damp(ch["ver_fit_floor"]) * damp(ch["idio_v2a_fit"]); return ch, cv


def phase1():
    u = Universe(); PR = load_probes(); recs = []; t0 = time.time(); fo = open(WD / "phase1_probes.jsonl", "w")
    for j, p in enumerate(PR):
        d = u.probe(p, p["pid"]); ch, cv = current_channels(u, d); r = {"pid": p["pid"], "typ": p["typ"], "cls": p["cls"], "fold": p["fold"]}
        for c, U in ch.items():
            r[c] = stats(U, d["t"], d["strg"], cv[c][0] if c in cv else None)
            if c in cv and cv[c][1]: r[c]["perkey_sum_n"] = cv[c][1]
        recs.append(r); fo.write(json.dumps(r) + "\n")
        if j % 100 == 0: log(f"phase1 {j} / {len(PR)} ({time.time() - t0:.0f}s)")
    fo.close(); summarise1(recs)


def summarise1(recs=None):
    if recs is None: recs = [json.loads(l) for l in open(WD / "phase1_probes.jsonl")]
    rng = np.random.default_rng(0); chans = [c for c in recs[0] if isinstance(recs[0][c], dict)]; res = {"probes": collections.Counter(f"{r['fold']}/{r['cls']}/{r['typ']}" for r in recs), "groups": {}}
    for g, f in GROUPS.items():
        rr = [r for r in recs if f(r)]; res["groups"][g] = {c: aggregate(rr, c, rng) for c in chans}
        for c in chans:
            pk = [r[c].get("perkey_sum_n") for r in rr if r[c].get("perkey_sum_n")]
            if pk: res["groups"][g][c]["E_H0_per_key_unfloored"] = {k: boot_ci([x[k][0] / max(x[k][1], 1) for x in pk], rng) for k in POOLS}
    OUT.mkdir(parents=True, exist_ok=True); json.dump(res, open(OUT / "phase1.json", "w"), indent=1, default=float)
    for g in ("test_x", "test_s"):
        for c in chans:
            a = res["groups"][g][c]
            if a: log(f"P1 {g:7s} {c:18s} n {a['probes']:4d} top1 {a['recall']['top1']:.3f} top10 {a['recall']['top10']:.3f} top1% {a['recall']['top1pct']:.3f} | E_H0 {a['E_H0_raw'][0]:.3f} [{a['E_H0_raw'][1]:.3f}, {a['E_H0_raw'][2]:.3f}] dmp>=2 {a['share_damped_ge2']:.4f} | max log10 q50/q90 {a['max_stranger_log10_q50_q90_q99_max'][0]:.2f}/{a['max_stranger_log10_q50_q90_q99_max'][1]:.2f} | slope {a['calibration']['slope'][0]:.2f} [{a['calibration']['slope'][1]:.2f}, {a['calibration']['slope'][2]:.2f}] int {a['calibration']['intercept'][0]:.2f}")


# ---------------------------------------------------------------- phase 2: one joint prose LR
G_STEP, G_V, G_I, MIN_H0, EXP_STEP = 0.05, 6.0, 7.0, 20, 5


class Joint:
    def fit(self, rows1, rows0):
        import torch
        def cat(rs, k): return torch.tensor(np.concatenate([r[k] for r in rs]), dtype=torch.float64)
        V = torch.cat([cat(rows1, "V"), cat(rows0, "V")]); I = torch.cat([cat(rows1, "I"), cat(rows0, "I")]); L = torch.cat([cat(rows1, "long"), cat(rows0, "long")])
        S = torch.cat([cat(rows1, "st"), cat(rows0, "st")]).long(); W = torch.cat([cat(rows1, "w"), cat(rows0, "w")]); Y = torch.cat([torch.ones(sum(len(r["V"]) for r in rows1)), torch.zeros(sum(len(r["V"]) for r in rows0))]).double()
        th = torch.zeros(4, dtype=torch.float64, requires_grad=True); a = torch.zeros(32, dtype=torch.float64, requires_grad=True); sp_ = torch.nn.functional.softplus
        w1 = W[Y == 1].sum(); w0 = W[Y == 0].sum(); Wn = torch.where(Y == 1, W / w1, W / w0)          # balanced classes (the stratum intercepts absorb the prior; only slopes are used)
        def coefs():
            bV, bI, bIL = sp_(th[0]), sp_(th[1]), sp_(th[2]); bVI = -torch.minimum(bV, bI) / 5 + sp_(th[3]); return bV, bI, bIL, bVI
        opt = torch.optim.LBFGS([th, a], max_iter=500, line_search_fn="strong_wolfe")
        def closure():
            opt.zero_grad(); bV, bI, bIL, bVI = coefs(); z = a[S] + bV * V + bI * I + bIL * I * L + bVI * V * I
            l = (Wn * torch.nn.functional.binary_cross_entropy_with_logits(z, Y, reduction="none")).sum() + 1e-4 * (a ** 2).sum(); l.backward(); return l
        opt.step(closure); self.b = [float(x) for x in coefs()]
        g0 = self.g(np.concatenate([r["V"] for r in rows0]), np.concatenate([r["I"] for r in rows0]), np.concatenate([r["long"] for r in rows0])); s0 = np.concatenate([r["st"] for r in rows0]).astype(int); w0n = np.concatenate([r["w"] for r in rows0])
        num = np.bincount(s0, weights=w0n * np.exp(g0), minlength=32); den = np.bincount(s0, weights=w0n, minlength=32); self.norm = np.where(den > 0, num / np.maximum(den, 1e-300), np.nan)
        pooled = {}
        for s in range(32):
            if not np.isfinite(self.norm[s]):
                alt = s ^ 16; self.norm[s] = self.norm[alt] if np.isfinite(self.norm[alt]) else 1.0
        # tail caps on a 0.05 grid: per stratum H0 suffix counts, H1 suffix counts per (hasV, hasI)
        nv, ni = int(G_V / G_STEP) + 1, int(G_I / G_STEP) + 1; gi = Joint.gi
        v1 = np.concatenate([r["V"] for r in rows1]); i1 = np.concatenate([r["I"] for r in rows1]); s1 = np.concatenate([r["st"] for r in rows1]).astype(int)
        v0 = np.concatenate([r["V"] for r in rows0]); i0 = np.concatenate([r["I"] for r in rows0])
        def suffix(iv, ii, w, m):
            Hm = np.zeros((nv, ni)); np.add.at(Hm, (iv[m], ii[m]), w[m]); return Hm[::-1, ::-1].cumsum(0).cumsum(1)[::-1, ::-1]
        from scipy.stats import beta
        self.cap = np.full((32, nv, ni), np.inf); self.capinfo = {}
        A0v, A0i, A1v, A1i = gi(v0, nv), gi(i0, ni), gi(v1, nv), gi(i1, ni)
        for s in range(32):
            m0 = s0 == s
            if not m0.any(): continue
            C0 = suffix(A0v, A0i, w0n, m0); grp = (s1 // 4) % 4 == (s // 4) % 4; C1 = suffix(A1v, A1i, np.ones(len(v1)), grp); N0 = C0[0, 0]; N1 = max(C1[0, 0], 0)
            IV, II = np.meshgrid(np.arange(nv), np.arange(ni), indexing="ij"); cap = np.full((nv, ni), np.inf); done = np.zeros((nv, ni), bool)
            for e in range(0, max(nv, ni) // EXP_STEP + 2):
                jv = np.maximum(IV - e * EXP_STEP, 0); ji = np.maximum(II - e * EXP_STEP, 0); n0 = C0[jv, ji]; ok = (n0 >= MIN_H0) & ~done
                if ok.any():
                    p0u = beta.ppf(0.975, n0[ok] + 1, np.maximum(N0 - n0[ok], 1e-9)); p1 = (C1[jv, ji][ok] + 0.5) / (N1 + 1); cap[ok] = p1 / p0u; done |= ok
                if done.all(): break
            cap[~done] = 1.0; self.cap[s] = cap
        self.nv, self.ni = nv, ni; return self

    @staticmethod
    def gi(x, m): return np.clip((np.asarray(x) / G_STEP).astype(int), 0, m - 1)

    def g(self, V, I, L):
        bV, bI, bIL, bVI = self.b; return bV * V + bI * I + bIL * I * L + bVI * V * I

    def lr(self, f):
        m = np.exp(self.g(f["V"], f["I"], f["long"])) / self.norm[f["st"]]; c = self.cap[f["st"], self.gi(f["V"], self.nv), self.gi(f["I"], self.ni)]
        return np.minimum(m, c), m, c


def phase2():
    u = Universe(); PR = load_probes(); rng = np.random.default_rng(0); t0 = time.time()
    fit = [p for p in PR if GROUPS["dev_x"](p)]; rows1, rows0 = [], []
    for p in fit:
        d = u.probe(p, p["pid"]); f = u.features(d); t = d["t"]; rows1.append({k: f[k][[t]].astype(float) for k in ("V", "I", "long", "st")} | {"w": np.ones(1)})
        sg = np.flatnonzero(d["strg"]); hi = (f["V"][sg] >= 1) | (f["I"][sg] >= 1); r_ = np.random.default_rng(zlib.crc32(p["pid"].encode())); lo = sg[~hi]; lo = lo[r_.random(len(lo)) < 0.05]; keep = np.r_[sg[hi], lo]
        rows0.append({k: f[k][keep].astype(float) for k in ("V", "I", "long", "st")} | {"w": np.r_[np.ones(hi.sum()), np.full(len(lo), 20.0)]})
    log(f"phase 2 fit data: {len(rows1)} H1, {sum(len(r['V']) for r in rows0)} H0 rows ({time.time() - t0:.0f}s)")
    J = Joint().fit(rows1, rows0); log("phase 2 coefficients bV, bI, bIL, bVI:", [round(x, 4) for x in J.b], "| strata norms:", {s: round(float(x), 3) for s, x in enumerate(J.norm) if x != 1.0})
    import pickle; pickle.dump(J, open(WD / "phase2_model.pkl", "wb"))
    recs = []; stab = []; capped = 0; over = 0; fo = open(WD / "phase2_probes.jsonl", "w")
    for j, p in enumerate(PR):
        if p["fold"] != "test" and not GROUPS["dev_x"](p): continue
        d = u.probe(p, p["pid"]); f = u.features(d); L, Lm, Lc = J.lr(f); ch, cv = current_channels(u, d)
        r = {"pid": p["pid"], "typ": p["typ"], "cls": p["cls"], "fold": p["fold"], "phase2": stats(L, d["t"], d["strg"]), "phase2_damped": stats(damp(L), d["t"], d["strg"]), "comb_published": stats(ch["comb_published"], d["t"], d["strg"])}
        r["phase2"]["capped_strangers"] = int(((Lm > Lc) & d["strg"]).sum()); r["phase2"]["over_cap"] = int((L > Lc + 1e-9).sum()); r["phase2"]["true_V"] = float(f["V"][d["t"]]); r["phase2"]["true_I"] = float(f["I"][d["t"]])
        capped += r["phase2"]["capped_strangers"]; over += r["phase2"]["over_cap"]; recs.append(r); fo.write(json.dumps(r) + "\n")
        if p["halves"] and p["fold"] == "test":
            top = np.flatnonzero(d["strg"])[np.argsort(-L[d["strg"]])[:10]]; hv = {}
            for lab in ("A", "B"):
                dh = u.probe(p, f"{p['pid']}_{lab}"); fh = u.features(dh); Lh = J.lr(fh)[0]; chh, _ = current_channels(u, dh); hv[lab] = (Lh, chh["comb_published"])
            stab.append({"pid": p["pid"], "cls": p["cls"], "true_phase2": [float(np.log10(hv[x][0][d["t"]])) for x in "AB"], "true_published": [float(np.log10(hv[x][1][d["t"]])) for x in "AB"],
                         "top10_phase2": [[float(np.log10(hv[x][0][i])) for x in "AB"] for i in top], "full_true_phase2": float(np.log10(L[d["t"]]))})
        if j % 100 == 0: log(f"phase2 eval {j} ({time.time() - t0:.0f}s)")
    fo.close(); json.dump(stab, open(WD / "phase2_stability.jsonl", "w"))
    res = {"coefficients": dict(zip(("b_V", "b_I", "b_I_long", "b_VI"), J.b)), "fit_H1": len(rows1), "fit_H0_rows": int(sum(len(r["V"]) for r in rows0)), "strata_norm": {int(s): float(x) for s, x in enumerate(J.norm)},
           "strangers_capped_eval": capped, "claims_over_cap": over, "groups": {}}
    for g, fn in GROUPS.items():
        rr = [r for r in recs if fn(r)]; res["groups"][g] = {c: aggregate(rr, c, rng) for c in ("phase2", "phase2_damped", "comb_published")} if rr else None
    a = res["groups"]["test_x"]["phase2"]; e = a["E_H0_raw"]; sl = a["calibration"]["slope"]
    res["gates"] = {"G1_E_H0_CI_contains_1_and_within_0.85_1.15": bool(e[1] <= 1 <= e[2] and 0.85 <= e[1] and e[2] <= 1.15), "G2_slope_CI_contains_1": bool(sl[1] <= 1 <= sl[2]), "G3_no_claim_over_cap": over == 0,
                    "E_H0": e, "slope": sl}
    def sd(pairs): x = np.array(pairs); return float(np.sqrt(np.mean((x[:, 0] - x[:, 1]) ** 2) / 2)) if len(x) else None
    res["stability"] = {"probes": len(stab), "sd_log10_true_phase2": sd([s["true_phase2"] for s in stab]), "sd_log10_true_published": sd([s["true_published"] for s in stab]),
                        "sd_log10_top10_strangers_phase2": sd([x for s in stab for x in s["top10_phase2"]]), "class_x_probes": sum(1 for s in stab if s["cls"] == "x"),
                        "sd_log10_true_phase2_class_x": sd([s["true_phase2"] for s in stab if s["cls"] == "x"]), "sd_log10_true_published_class_x": sd([s["true_published"] for s in stab if s["cls"] == "x"])}
    json.dump(res, open(OUT / "phase2.json", "w"), indent=1, default=float); log("GATES", json.dumps(res["gates"])); log("STABILITY", json.dumps(res["stability"]))
    for g in ("test_x", "test_x_F", "test_x_M", "test_s", "dev_x"):
        for c in ("phase2", "comb_published"):
            a = (res["groups"].get(g) or {}).get(c)
            if a: log(f"P2 {g:8s} {c:15s} n {a['probes']:4d} top1 {a['recall']['top1']:.3f} top10 {a['recall']['top10']:.3f} top1% {a['recall']['top1pct']:.3f} | E_H0 {a['E_H0_raw'][0]:.3f} [{a['E_H0_raw'][1]:.3f}, {a['E_H0_raw'][2]:.3f}] | slope {a['calibration']['slope'][0]:.2f} [{a['calibration']['slope'][1]:.2f}, {a['calibration']['slope'][2]:.2f}] | max log10 q50/q90/max {a['max_stranger_log10_q50_q90_q99_max'][0]:.2f}/{a['max_stranger_log10_q50_q90_q99_max'][1]:.2f}/{a['max_stranger_log10_q50_q90_q99_max'][3]:.2f}")
    satoshi(u, J)


def satoshi(u=None, J=None):
    """read-only: what the phase-2 calibration would give for Satoshi's forum-account and own-e-mail queries (mean of the two single-query LRs)"""
    import pickle
    u = u or Universe(); J = J or pickle.load(open(WD / "phase2_model.pkl", "rb")); sv = np.load(WD / "vec/satoshi.npz"); si = np.load(WD / "idio/satoshi.npz")
    PN = {"CP": "comment sites pre", "MP": "usenet+lists pre", "CRP": "cryptography + cypherpunks lists before Nov 2008", "SOP": "Stack Overflow 2008-12"}; per = {}; feats = {}
    for ql, typ, iq in (("forum account", "F", "forum"), ("own e-mail corpus", "M", "email")):
        d = {"t": 0, "strg": ~u.sat, "vm": u.vmap, "vec": {k: sv[f"{ql} -> {PN[k]}"].astype(np.float64) for k in POOLS}, "T": si[f"T_{iq}"].astype(np.float64), "bb": si[f"bb_{iq}"].astype(int),
             "k": u.k0, "bm": u.bm0, "typ": typ}
        f = u.features(d); per[ql] = J.lr(f)[0]; feats[ql] = f
    Lm = (per["forum account"] + per["own e-mail corpus"]) / 2; Lm[u.sat] = 0; o = np.argsort(-Lm)[:25]
    rk = json.load(open(ROOT / "research/ranking/ranking_private.json"))["candidates"]; lid = {c.get("private_unit"): (c.get("codename"), c.get("rank"), c.get("log10_lr")) for c in rk if c.get("private_unit")}
    rows = []
    for r, j in enumerate(o):
        nm = u.names[j]; c = lid.get(nm)
        rows.append({"rank": r + 1, "unit": nm, "codename": c[0] if c else None, "published_rank": c[1] if c else None, "published_log10_LR_all_families": c[2] if c else None, "family": nm.split("|")[0],
                     "phase2_LR_mean": float(Lm[j]), "phase2_log10": float(np.log10(Lm[j])), "phase2_damped": float(damp(Lm[j])), "LR_forum_account": float(per["forum account"][j]), "LR_own_email": float(per["own e-mail corpus"][j]),
                     "V_forum": float(feats["forum account"]["V"][j]), "V_email": float(feats["own e-mail corpus"]["V"][j]), "I_forum": float(feats["forum account"]["I"][j]), "I_email": float(feats["own e-mail corpus"]["I"][j])})
    summ = {"units": int((~u.sat).sum()), "E_over_universe_of_mean_LR": float(Lm[~u.sat].mean()), "units_mean_LR_ge_2": int((Lm >= 2).sum()), "units_damped_ge_2": int((damp(Lm) >= 2).sum()), "max_log10": float(np.log10(Lm.max()))}
    json.dump({"summary": summ, "top25": rows}, open(OUT / "satoshi_phase2_top25.private.json", "w"), indent=1)
    pub = [{k: v for k, v in x.items() if k != "unit"} | {"unit": x["codename"] or f"unlisted-{x['family']}-{x['rank']}"} for x in rows]
    json.dump({"summary": summ, "top25": pub, "note": "read-only calibration exercise; not a ranking; real unit keys only in the .private.json file"}, open(OUT / "satoshi_phase2_top25.json", "w"), indent=1)
    log("SATOSHI phase 2:", json.dumps(summ)); [log(f"  {x['rank']:2d} {x['codename'] or '-':7s} {x['family']:9s} log10 {x['phase2_log10']:.2f} (forum {x['LR_forum_account']:.3g}, email {x['LR_own_email']:.3g}) published rank {x['published_rank']}") for x in rows]


# ---------------------------------------------------------------- phase 2b (round 2): margin features, order-statistic strata, far-tail cap, cross-fitting
KN = (-3.0, -1.5, 0.0, 1.0, 2.0, 3.0, 5.0); NK = len(KN)


def features2(u, d, gset):
    """per unit: best-key margin M = s - q99 (probe's own vector), gap G at that key, m keys, idiolect I / long / k bucket, stratum id"""
    M = np.full(u.N, -np.inf); G = np.zeros(u.N); m = np.zeros(u.N, int)
    for k in POOLS:
        s = d["vec"][k]; ok = np.isfinite(s)
        if ok.sum() < 3: continue
        v = s[ok]; q99 = np.quantile(v, 0.99); top2 = np.sort(v)[-2:]; Mk = v - q99; Gk = np.where(v >= top2[1], top2[1] - top2[0], v - top2[1]); idx = d["vm"][k][ok]
        o = np.argsort(Mk); idx, Mk, Gk = idx[o], Mk[o], Gk[o]; better = Mk > M[idx]; M[idx[better]] = Mk[better]; G[idx[better]] = Gk[better]; np.add.at(m, idx, 1)
    hasV = m > 0; M = np.where(hasV, M, 0.0); G = np.where(hasV, G, 0.0)
    Ti = np.full(u.N, np.nan); okT = np.isfinite(d["T"]); Ti[u.imap[okT]] = d["T"][okT]; hasI = np.isfinite(Ti); I_ = np.where(hasI, -np.log10(np.where(hasI, Ti, 1)), 0.0)
    kb = np.zeros(u.N, int); kb[u.imap] = np.minimum(d["k"], 3); kb[~hasI] = 0; lg = np.zeros(u.N, bool); lg[u.imap] = d["bm"] >= 2; lg &= hasI
    st = gset * 48 + (1 if d["typ"] == "M" else 0) * 24 + np.minimum(m, 2) * 8 + hasI * 4 + kb
    return {"M": M.astype(np.float32), "G": G.astype(np.float32), "hasV": hasV, "I": I_.astype(np.float32), "long": lg.astype(np.float32), "st": st.astype(np.int16), "gset": gset}


class Joint2:
    """exponential-tilt LR: g = set-specific monotone hinges in M + a_G relu(G) + idiolect terms; stratum-normalised; far-tail cap"""
    def design(self, M, G, I, L, hv, gs):
        M = M.astype(np.float32); H = np.maximum(np.float32(0), M[:, None] - np.array(KN, np.float32)[None, :]) * hv.astype(np.float32)[:, None]; Z = np.zeros_like(H)
        return np.concatenate([np.where(gs[:, None] == 1, H, Z), np.where(gs[:, None] == 0, H, Z), (np.maximum(G, 0) * hv)[:, None], I[:, None], (I * L)[:, None], (np.maximum(M, 0) * hv * I)[:, None]], 1).astype(np.float32)

    def fit(self, D1, D0):
        import torch
        dev = "cuda" if torch.cuda.is_available() else "cpu"
        def X_(D): return torch.from_numpy(self.design(D["M"], D["G"], D["I"], D["long"], D["hasV"].astype(np.float32), D["gset"])).to(dev)
        X1, X0 = X_(D1), X_(D0); S1 = torch.from_numpy(D1["st"].astype(np.int64)).to(dev); S0 = torch.from_numpy(D0["st"].astype(np.int64)).to(dev); W0 = torch.from_numpy(D0["w"].astype(np.float32)).to(dev)
        th = torch.zeros(X1.shape[1], device=dev, requires_grad=True); a = torch.zeros(96, device=dev, requires_grad=True); sp_ = torch.nn.functional.softplus; w1 = float(len(X1)); w0 = float(W0.sum())
        opt = torch.optim.LBFGS([th, a], max_iter=400, line_search_fn="strong_wolfe")
        def closure():
            opt.zero_grad(); z1 = a[S1] + X1 @ sp_(th); z0 = a[S0] + X0 @ sp_(th)
            l = torch.nn.functional.softplus(-z1).sum() / w1 + (W0 * torch.nn.functional.softplus(z0)).sum() / w0 + 1e-4 * (a ** 2).sum(); l.backward(); return l
        opt.step(closure); self.b = torch.nn.functional.softplus(th).detach().cpu().numpy().astype(np.float64)
        g0 = self.gval(D0); g1 = self.gval(D1); s0 = D0["st"].astype(int); w = D0["w"].astype(np.float64)
        num = np.bincount(s0, weights=w * np.exp(g0), minlength=96); den = np.bincount(s0, weights=w, minlength=96); self.norm = np.where(den > 0, num / np.maximum(den, 1e-300), 1.0)
        self.tail = {}
        for st in np.unique(s0):
            mm = s0 == st; o = np.argsort(-g0[mm]); self.tail[int(st)] = (g0[mm][o], np.cumsum(w[mm][o]), float(w[mm].sum()))
        self.h1 = {gs: np.sort(g1[D1["gset"] == gs]) for gs in (0, 1)}; self.n_fit = (len(g1), int(len(g0))); return self

    def gval(self, D):
        return self.design(D["M"], D["G"], D["I"], D["long"], D["hasV"].astype(np.float32), np.full(len(D["M"]), D["gset"]) if np.isscalar(D["gset"]) else D["gset"]).astype(np.float64) @ self.b

    def lr(self, D):
        from scipy.stats import beta
        g = self.gval(D); st = D["st"].astype(int); L = np.exp(g) / self.norm[st]; cap = np.full(len(g), np.inf); self.cap_h0 = np.full(len(g), np.inf); gs = D["gset"] if np.isscalar(D["gset"]) else None
        for s_ in np.unique(st):
            if int(s_) not in self.tail: continue
            gv, cw, N0 = self.tail[int(s_)]; mm = np.flatnonzero(st == s_); pos = np.searchsorted(-gv, -g[mm], side="right"); n0 = np.where(pos > 0, cw[np.maximum(pos - 1, 0)], 0.0)
            far = n0 < MIN_H0
            if far.any():
                h1 = self.h1[gs if gs is not None else int(D["gset"][mm[0]])]; n1 = len(h1) - np.searchsorted(h1, g[mm][far], side="left")
                p0u = beta.ppf(0.95, n0[far] + 1, np.maximum(N0 - n0[far], 1.0)); cap[mm[far]] = ((n1 + 0.5) / (len(h1) + 1)) / p0u; self.cap_h0[mm[far]] = 1.0 / p0u   # post hoc variant: P1 <= 1
        return np.minimum(L, cap), L, cap


def phase2b():
    import pickle
    u = Universe(); rng = np.random.default_rng(0); t0 = time.time()
    P1 = load_probes(); SFX_ = "_g"; PRg = json.load(open(WD / "probes_g.json")); ddg = json.load(open(WD / "dedup_g.json"))["probes"]; PG = []
    for p in PRg:
        r = ddg[p["pid"]]
        if r.get("status") == "ok" and (WD / f"vec/{p['pid']}.npz").exists() and (WD / f"idio/{p['pid']}.npz").exists(): p["k224s"] = r["k224s"]; p["halves"] = False; PG.append(p)
    fit1 = [p for p in P1 if p["fold"] == "dev"]; ev1 = [p for p in P1 if p["fold"] == "test"]; ev1_ids = {p["ident"] for p in ev1}
    log(f"phase 2b: round-1 fit {len(fit1)}, round-1 eval {len(ev1)}, G probes {len(PG)} ({collections.Counter(p['link'] for p in PG)})")
    def sample(p, gset):
        d = u.probe(p, p["pid"]); f = features2(u, d, gset); t = d["t"]; sg = np.flatnonzero(d["strg"]); hi = (f["hasV"][sg] & (f["M"][sg] > -1)) | (f["I"][sg] >= 1)
        r_ = np.random.default_rng(zlib.crc32(p["pid"].encode())); lo = sg[~hi]; lo = lo[r_.random(len(lo)) < 0.05]; keep = np.r_[sg[hi], lo]
        h1 = {k: f[k][[t]] for k in ("M", "G", "I", "long", "st", "hasV")}; h1["gset"] = np.array([gset])
        h0 = {k: f[k][keep] for k in ("M", "G", "I", "long", "st", "hasV")}; h0["gset"] = np.full(len(keep), gset); h0["w"] = np.r_[np.ones(hi.sum()), np.full(len(lo), 20.0)].astype(np.float32)
        return d, f, h1, h0
    S = {}
    for p in fit1 + PG:
        d, f, h1, h0 = sample(p, 1 if p["cls"] == "g" else 0); S[p["pid"]] = (p, h1, h0)
        if p["cls"] == "g": S[p["pid"]] += (d, f)
    log(f"phase 2b samples built ({time.time() - t0:.0f}s), H0 rows {sum(len(v[2]['M']) for v in S.values()):,}")
    def cat(items):
        D1 = {k: np.concatenate([it[1][k] for it in items]) for k in ("M", "G", "I", "long", "st", "hasV", "gset")}; D0 = {k: np.concatenate([it[2][k] for it in items]) for k in ("M", "G", "I", "long", "st", "hasV", "gset", "w")}; return D1, D0
    def train(excl_ids, excl_fold=None):
        items = [v for v in S.values() if v[0]["ident"] not in excl_ids and not (v[0]["cls"] == "g" and v[0].get("fold5") == excl_fold)]; D1, D0 = cat(items); return Joint2().fit(D1, D0)
    recs = []; models = {}
    for fo in range(5):
        hold = [p for p in PG if p["fold5"] == fo]; J = train({p["ident"] for p in hold} - set(), fo) if hold else None; models[f"g{fo}"] = [float(x) for x in J.b] if J else None
        for p in hold:
            _, _, _, d, f = S[p["pid"]]; L, Lm, Lc = J.lr(f); ch, _ = current_channels(u, d)
            r = {"pid": p["pid"], "typ": p["typ"], "cls": "g", "link": p["link"], "fold": "g", "phase2b": stats(L, d["t"], d["strg"]), "comb_published": stats(ch["comb_published"], d["t"], d["strg"]),
                 "x_nocap": stats(Lm, d["t"], d["strg"]), "x_h0cap": stats(np.minimum(Lm, J.cap_h0), d["t"], d["strg"]),
                 "ver_prod_nofloor": stats(ch["ver_prod_nofloor"], d["t"], d["strg"])}
            r["phase2b"]["capped"] = int(((Lm > Lc) & d["strg"]).sum()); r["phase2b"]["over_cap"] = int((L > Lc * (1 + 1e-9)).sum()); recs.append(r)
        log(f"G fold {fo}: {len(hold)} probes ({time.time() - t0:.0f}s) coefs {np.round(J.b, 3).tolist() if J else None}")
    J1 = train(ev1_ids); models["round1_eval"] = [float(x) for x in J1.b]
    for j, p in enumerate(ev1):
        d = u.probe(p, p["pid"]); f = features2(u, d, 0); L, Lm, Lc = J1.lr(f)
        r = {"pid": p["pid"], "typ": p["typ"], "cls": p["cls"], "fold": "test", "phase2b": stats(L, d["t"], d["strg"]), "x_nocap": stats(Lm, d["t"], d["strg"]), "x_h0cap": stats(np.minimum(Lm, J1.cap_h0), d["t"], d["strg"])}; r["phase2b"]["capped"] = int(((Lm > Lc) & d["strg"]).sum()); r["phase2b"]["over_cap"] = int((L > Lc * (1 + 1e-9)).sum()); recs.append(r)
        if j % 100 == 0: log(f"round-1 eval {j} ({time.time() - t0:.0f}s)")
    with open(WD / "phase2b_probes.jsonl", "w") as fo_:
        for r in recs: fo_.write(json.dumps(r) + "\n")
    Jall = train(set()); pickle.dump(Jall, open(WD / "phase2b_model.pkl", "wb")); models["all"] = [float(x) for x in Jall.b]
    GR = {"G_all": lambda r: r["cls"] == "g", "G_verified_links": lambda r: r["cls"] == "g" and r.get("link") != "addr", "G_addr_links": lambda r: r["cls"] == "g" and r.get("link") == "addr",
          "G_F": lambda r: r["cls"] == "g" and r["typ"] == "F", "G_M": lambda r: r["cls"] == "g" and r["typ"] == "M", "round1_eval_x_s": lambda r: r["fold"] == "test", "round1_eval_x": lambda r: r["fold"] == "test" and r["cls"] == "x",
          "round1_eval_s": lambda r: r["fold"] == "test" and r["cls"] == "s"}
    res = {"design": "see 291 docstring, ROUND 2", "coefficients_order": [f"aG_M>{c}" for c in KN] + [f"aR1_M>{c}" for c in KN] + ["a_gap", "b_I", "b_I_long", "b_MxI"], "coefficients": models,
           "counts": {k: sum(1 for r in recs if f(r)) for k, f in GR.items()}, "groups": {}}
    for k, f in GR.items():
        rr = [r for r in recs if f(r)]
        if rr: res["groups"][k] = {c: aggregate(rr, c, rng) for c in ("phase2b", "comb_published", "ver_prod_nofloor", "x_nocap", "x_h0cap") if c in rr[0]}
    def gate(a, over):
        e = a["E_H0_raw"]; sl = a["calibration"]["slope"]; return {"G1": bool(e[1] <= 1 <= e[2] and 0.85 <= e[1] and e[2] <= 1.15), "G2": bool(sl[1] <= 1 <= sl[2]), "G3": over == 0, "E_H0": e, "slope": sl}
    res["gates"] = {k: gate(res["groups"][k]["phase2b"], sum(r["phase2b"]["over_cap"] for r in recs if GR[k](r))) for k in ("G_all", "G_verified_links", "round1_eval_x_s", "round1_eval_x", "round1_eval_s") if k in res["groups"]}
    a = res["groups"]["G_all"]["phase2b"]; res["best_stranger_bar_G"] = {"log10_q50_q90_q99_max": a["max_stranger_log10_q50_q90_q99_max"], "probes": a["probes"]}
    json.dump(res, open(OUT / "phase2b.json", "w"), indent=1, default=float); log("GATES 2b", json.dumps(res["gates"])); log("BAR", json.dumps(res["best_stranger_bar_G"]))
    for k in GR:
        for c in ("phase2b", "comb_published", "x_nocap", "x_h0cap"):
            a = (res["groups"].get(k) or {}).get(c)
            if a: log(f"P2b {k:18s} {c:15s} n {a['probes']:4d} top1 {a['recall']['top1']:.3f} top10 {a['recall']['top10']:.3f} top1% {a['recall']['top1pct']:.3f} | E_H0 {a['E_H0_raw'][0]:.3f} [{a['E_H0_raw'][1]:.3f}, {a['E_H0_raw'][2]:.3f}] | slope {a['calibration']['slope'][0]:.2f} [{a['calibration']['slope'][1]:.2f}, {a['calibration']['slope'][2]:.2f}] | best stranger log10 q50/q90/q99 {a['max_stranger_log10_q50_q90_q99_max'][0]:.2f}/{a['max_stranger_log10_q50_q90_q99_max'][1]:.2f}/{a['max_stranger_log10_q50_q90_q99_max'][2]:.2f}")
    res["exploratory_post_hoc"] = {"note": "x_nocap / x_h0cap: post hoc diagnostics added after the pre-registered result failed; not gated, not for use",
                                   "gates": {k: {c: gate(res["groups"][k][c], 0) for c in ("x_nocap", "x_h0cap")} for k in ("G_all", "G_verified_links", "round1_eval_x", "round1_eval_s") if k in res["groups"]}}
    json.dump(res, open(OUT / "phase2b.json", "w"), indent=1, default=float); log("EXPLORATORY", json.dumps(res["exploratory_post_hoc"]["gates"]))
    satoshi2b(u, Jall)


def satoshi2b(u=None, J=None):
    import pickle
    u = u or Universe(); J = J or pickle.load(open(WD / "phase2b_model.pkl", "rb")); sv = np.load(WD / "vec/satoshi.npz"); si = np.load(WD / "idio/satoshi.npz")
    PN = {"CP": "comment sites pre", "MP": "usenet+lists pre", "CRP": "cryptography + cypherpunks lists before Nov 2008", "SOP": "Stack Overflow 2008-12"}; per = {}; feats = {}
    for ql, typ, iq in (("forum account", "F", "forum"), ("own e-mail corpus", "M", "email")):
        d = {"vec": {k: sv[f"{ql} -> {PN[k]}"].astype(np.float64) for k in POOLS}, "vm": u.vmap, "T": si[f"T_{iq}"].astype(np.float64), "bb": si[f"bb_{iq}"].astype(int), "k": u.k0, "bm": u.bm0, "typ": typ}
        f = features2(u, d, 1); per[ql] = J.lr(f)[0]; feats[ql] = f
    Lm = (per["forum account"] + per["own e-mail corpus"]) / 2; Lm[u.sat] = 0; o = np.argsort(-Lm)[:25]
    rk = json.load(open(ROOT / "research/ranking/ranking_private.json"))["candidates"]; lid = {c.get("private_unit"): (c.get("codename"), c.get("rank")) for c in rk if c.get("private_unit")}
    rows = []
    for r, j in enumerate(o):
        nm = u.names[j]; c = lid.get(nm)
        rows.append({"rank": r + 1, "unit": nm, "codename": c[0] if c else None, "published_rank": c[1] if c else None, "family": nm.split("|")[0], "phase2b_log10_mean": float(np.log10(Lm[j])),
                     "LR_forum_account": float(per["forum account"][j]), "LR_own_email": float(per["own e-mail corpus"][j]), "M_forum": float(feats["forum account"]["M"][j]), "M_email": float(feats["own e-mail corpus"]["M"][j]),
                     "I_forum": float(feats["forum account"]["I"][j]), "I_email": float(feats["own e-mail corpus"]["I"][j])})
    summ = {"units": int((~u.sat).sum()), "mean_LR_over_universe": float(Lm[~u.sat].mean()), "units_LR_ge_10": int((Lm >= 10).sum()), "max_log10": float(np.log10(Lm.max()))}
    json.dump({"summary": summ, "top25": rows}, open(OUT / "satoshi_phase2b_top25.private.json", "w"), indent=1)
    pub = [{k: v for k, v in x.items() if k != "unit"} | {"unit": x["codename"] or f"unlisted-{x['family']}-{x['rank']}"} for x in rows]
    json.dump({"summary": summ, "top25": pub, "note": "read-only; not a ranking; unit keys only in the .private.json file"}, open(OUT / "satoshi_phase2b_top25.json", "w"), indent=1)
    log("SATOSHI 2b:", json.dumps(summ)); [log(f"  {x['rank']:2d} {x['codename'] or '-':7s} {x['family']:9s} log10 {x['phase2b_log10_mean']:.2f} (forum {x['LR_forum_account']:.3g}, email {x['LR_own_email']:.3g}) pub rank {x['published_rank']}") for x in rows]

# ---------------------------------------------------------------- round 3 (phase 2c): disguise, ranks, rank-based LR
def disguise_g():
    """268 btpt on the G probes' de-duplicated query text (first 40,000 words, ~40-word windows), one perturbation style per probe -> store venue e2e291gd"""
    import pyarrow as pa, pyarrow.parquet as pq
    S8 = mod("s268", "268_synth_disguise.py"); sys.path.insert(0, str(HERE)); import gpu_pick
    t = pq.read_table(USTORE / "e2e291g" / "part-00.parquet").to_pydict(); wins = []; owner = []
    for j, (a, docs) in enumerate(zip(t["author"], t["docs"])):
        tot = 0
        for di, d in enumerate(docs):
            if tot >= 40000: break
            w = d.split()
            for s0 in range(0, len(w), 40): wins.append(" ".join(w[s0:s0 + 40])); owner.append((j, di))
            tot += len(w)
    dev = gpu_pick.pick(2500); t0 = time.time(); de = S8.translate(wins, S8.MODELS / "opus-mt-en-de", dev); log(f"en->de {len(wins)} windows ({time.time() - t0:.0f}s)")
    bt = S8.translate(de, S8.MODELS / "opus-mt-de-en", dev); log(f"de->en done ({time.time() - t0:.0f}s) e.g. {wins[0][:100]!r} -> {bt[0][:100]!r}")
    per = collections.defaultdict(lambda: collections.defaultdict(list))
    for (j, di), x in zip(owner, bt): per[j][di].append(x)
    rows = {k: [] for k in ("author", "era", "n_words", "n_docs", "ym_min", "ym_max", "docs")}
    for j, a in enumerate(t["author"]):
        prng = random.Random(zlib.crc32(("dz|" + a).encode())); P = S8.draw_style(prng); docs = [S8.perturb(" ".join(per[j][di]), P, prng) for di in sorted(per[j])]
        for k, x in (("author", a), ("era", t["era"][j]), ("n_words", sum(len(d.split()) for d in docs)), ("n_docs", len(docs)), ("ym_min", ""), ("ym_max", ""), ("docs", docs)): rows[k].append(x)
    od = USTORE / "e2e291gd"; od.mkdir(exist_ok=True); pq.write_table(pa.table(rows), od / "part-00.parquet"); log("disguised slots", len(rows["author"]), "example:", rows["docs"][0][0][:300])


def rle(a):
    a = np.asarray(a); 
    if not len(a): return []
    ch = np.flatnonzero(np.diff(a)) + 1; st = np.r_[0, ch]; ln = np.diff(np.r_[st, len(a)]); return [[int(a[i]), int(l)] for i, l in zip(st, ln)]


def order_info(U, t, strg):
    """tie blocks of the final ordering over the probe's units (true unit + strangers): block sizes (descending value), the true unit's block and average rank"""
    keep = strg.copy(); keep[t] = True; x = U[keep]; xt = float(U[t]); vals, cnt = np.unique(-x, return_counts=True); bi = int(np.searchsorted(vals, -xt)); start = int(cnt[:bi].sum())
    return {"N": int(keep.sum()), "rank": start + (cnt[bi] + 1) / 2.0, "block": bi, "blocks": rle(cnt), "lr_true": xt}


def size_band(w): return 0 if w < 10000 else (1 if w <= 40000 else 2)


def ranks3():
    """per probe (round 1, G, G disguised) and channel: tie-block structure of the final ordering and the true unit's rank; Satoshi's orderings"""
    u = Universe(); P1 = load_probes(); PRg = json.load(open(WD / "probes_g.json")); ddg = json.load(open(WD / "dedup_g.json"))["probes"]; V2, meta, keys = i224_rows()
    uw = collections.Counter()
    for (v, a, e, w) in meta:
        if v != "named": uw[u.F.unit_key(v, a)] += 0
    rowsof = collections.defaultdict(list)
    for j, (v, a, e, w) in enumerate(meta):
        if v != "named": rowsof[u.F.unit_key(v, a)].append(j)
    d1 = json.load(open(WD / "dedup.json"))["probes"]
    def words(p, tname):
        if p["cls"] == "g": ex = set(ddg[p["pid"]]["excl224"])
        else: ex = {j for j in rowsof.get(tname, []) if base(meta[j][0]) == base(p["qv"]) and (p["cls"] == "x" or meta[j][2] >= 3)}
        return int(sum(meta[j][3] for j in rowsof.get(tname, []) if j not in ex))
    jobs = [(p, p["pid"], "plain") for p in P1]
    for p in PRg:
        if ddg[p["pid"]].get("status") == "ok": p["k224s"] = ddg[p["pid"]]["k224s"]; jobs += [(p, p["pid"], "plain"), (p, p["pid"] + "_dz", "disguised")]
    t0 = time.time(); fo = open(WD / "ranks3.jsonl", "w")
    for j, (p, fn, var) in enumerate(jobs):
        if not ((WD / f"vec/{fn}.npz").exists() and (WD / f"idio/{fn}.npz").exists()): continue
        d = u.probe(p, fn); ch, _ = current_channels(u, d); tname = u.names[d["t"]]
        cls = ("G_verified" if p.get("link") != "addr" else "G_unverified") if p["cls"] == "g" else p["cls"]
        r = {"pid": p["pid"], "variant": var, "cls": cls, "fold": p["fold"], "fold5": p.get("fold5"), "typ": p["typ"], "ident": p["ident"], "true_words": words(p, tname)}
        r["band"] = size_band(r["true_words"])
        for c in ("ver_prod_nofloor", "comb_published"): r[c] = order_info(ch[c], d["t"], d["strg"])
        fo.write(json.dumps(r) + "\n")
        if j % 100 == 0: log(f"ranks3 {j} / {len(jobs)} ({time.time() - t0:.0f}s)")
    fo.close()
    # Satoshi: production keys, h1 as 215, max over keys / queries; idiolect v1 on his joint T (227)
    sv = np.load(WD / "vec/satoshi.npz"); V10 = json.load(open(PROD / "satoshi_v10_wl0.3.json")); si = np.load(WD / "idio/satoshi.npz")
    pool_of = {"comment sites pre": "CP", "usenet+lists pre": "MP", "cryptography + cypherpunks lists before Nov 2008": "CRP", "Stack Overflow 2008-12": "SOP"}; Uv = np.ones(u.N)
    for k in sv.files:
        pk = pool_of[k.split(" -> ")[1]]
        if k.startswith("own e-mail corpus") and pk in ("MP", "CRP"): tp = u.h1["prod"]["IM"]
        elif k.startswith("list member") and V10.get("null: " + k, {}).get("true_scores"): tp = V10["null: " + k]["true_scores"]
        else: tp = u.h1["prod"]["cross"]
        lr = lr_vec(sv[k].astype(np.float64), tp); ok = np.isfinite(lr); np.fmax.at(Uv, u.vmap[pk][ok], lr[ok])
    v1, _ = idio_rules(si["T_joint"].astype(np.float64), si["bb_joint"].astype(int), u.k0, u.bm0, u.tab["P1prod"]); Ui = np.ones(u.N); ok = np.isfinite(v1); Ui[u.imap[ok]] = v1[ok]
    Uc = damp(Uv) * damp(Ui); np.savez(WD / "ranks3_satoshi.npz", ver_prod_nofloor=Uv, comb_published=Uc, sat=u.sat); json.dump(u.names, open(WD / "ranks3_names.json", "w"))
    log(f"ranks3 done ({time.time() - t0:.0f}s)")


BINS = ("1", "2-3", "4-10", "11-30", "31-100", "101-1%", "1%-10%", "rest")
def bin_edges(N):
    """rank intervals [lo, hi] (1-based, inclusive) of the 8 bins for a probe with N units"""
    a = max(101, int(0.01 * N)); b = max(a + 1, int(0.1 * N)); return [(1, 1), (2, 3), (4, 10), (11, 30), (31, 100), (101, a), (a + 1, b), (b + 1, N)]


def bin_of(r, N):
    for i, (lo, hi) in enumerate(bin_edges(N)):
        if r <= hi + 0.5: return i
    return 7


def fit_table(recs, ch, lower=True):
    """P1 per bin from the true ranks of `recs`: Jeffreys lower bound for the first five bins with < 10 hits, rest = 1 - sum, PAVA on the per-rank density"""
    from scipy.stats import beta
    n = len(recs); k = np.zeros(8)
    for r in recs: k[bin_of(r[ch]["rank"], r[ch]["N"])] += 1
    Nref = int(np.median([r[ch]["N"] for r in recs])) if recs else 311000; wid = np.array([hi - lo + 1 for lo, hi in bin_edges(Nref)], float)
    p = (k + 1e-12) / max(n, 1)
    if lower:
        for i in range(5):
            if k[i] < 10: p[i] = beta.ppf(0.05, k[i] + 0.5, n - k[i] + 0.5) if n else 0.0
    p[7] = max(0.0, 1 - p[:7].sum()); m = list(p); w = list(wid); grp = [[i] for i in range(8)]; changed = True
    while changed:
        changed = False
        for i in range(len(m) - 1):
            if m[i] / w[i] < m[i + 1] / w[i + 1] - 1e-15: m[i:i + 2] = [m[i] + m[i + 1]]; w[i:i + 2] = [w[i] + w[i + 1]]; grp[i:i + 2] = [grp[i] + grp[i + 1]]; changed = True; break
    dens = np.zeros(8)
    for mm, ww, g in zip(m, w, grp): dens[g] = mm / ww
    return {"n": n, "hits": k.tolist(), "P1": (dens * wid).tolist(), "density": dens.tolist(), "N_ref": Nref}


def lr_of_blocks(tab, blocks, N):
    """LR per tie block: N * mean density over the ranks the block spans (density per bin, bin edges of this N); returns [(LR, size), ...]"""
    ed = np.array(bin_edges(N), float); dens = np.array(tab["density"]); c = np.repeat([b[0] for b in blocks], [b[1] for b in blocks]).astype(float)
    hi = np.cumsum(c); lo = hi - c + 1; ov = np.clip(np.minimum(hi[:, None], ed[None, :, 1]) - np.maximum(lo[:, None], ed[None, :, 0]) + 1, 0, None)
    L = N * (ov @ dens) / c; return list(zip(L.tolist(), c.tolist()))


def eval_probe(tab, r, ch):
    """claimed LR of the true unit, stranger LR blocks (value, count), E_H0 for one probe"""
    o = r[ch]; bl = lr_of_blocks(tab, o["blocks"], o["N"]); lt = bl[o["block"]][0]; vals = np.array([b[0] for b in bl]); cnt = np.array([b[1] for b in bl], float); cnt[o["block"]] -= 1
    return lt, vals, cnt, float((vals * cnt).sum() / cnt.sum())


def phase2c():
    from scipy.stats import chi2
    R = [json.loads(l) for l in open(WD / "ranks3.jsonl")]; rng = np.random.default_rng(0); plain = [r for r in R if r["variant"] == "plain"]; dz = {r["pid"]: r for r in R if r["variant"] == "disguised"}
    out = {"design": "291 docstring ROUND 3", "bins": BINS, "channels": {}, "counts": {}}
    classes = ("G_verified", "G_unverified", "x", "s")
    out["counts"] = {f"{c}/{f}/band{b}": sum(1 for r in plain if r["cls"] == c and r["fold"] == f and r["band"] == b) for c in classes for f in ("dev", "test", "g") for b in range(3)}
    def stratum(recs, cls, band):
        s = [r for r in recs if r["cls"] == cls and r["band"] == band]; return s if len(s) >= 10 else [r for r in recs if r["cls"] == cls]
    for ch in ("ver_prod_nofloor", "comb_published"):
        res = {"curves": {}, "eval": {}}
        for cls in classes:                                        # full-data curves (for reporting and for Satoshi)
            src = [r for r in plain if r["cls"] == cls]
            res["curves"][cls] = {"all": fit_table(src, ch), **{f"band{b}": fit_table([r for r in src if r["band"] == b], ch) for b in range(3)}}
        gall = [r for r in plain if r["cls"].startswith("G")]; res["curves"]["G_all"] = {"all": fit_table(gall, ch), **{f"band{b}": fit_table([r for r in gall if r["band"] == b], ch) for b in range(3)}}
        gd = [dz[r["pid"]] for r in gall if r["pid"] in dz]; res["curves"]["G_all_disguised"] = {"all": fit_table(gd, ch), **{f"band{b}": fit_table([r for r in gd if r["band"] == b], ch) for b in range(3)}}
        res["recall"] = {k: {"top1": float(np.mean([r[ch]["rank"] <= 1 for r in v])), "top10": float(np.mean([r[ch]["rank"] <= 10 for r in v])), "top100": float(np.mean([r[ch]["rank"] <= 100 for r in v])),
                             "top1pct": float(np.mean([r[ch]["rank"] <= 0.01 * r[ch]["N"] for r in v])), "n": len(v)} for k, v in (("G_verified", [r for r in gall if r["cls"] == "G_verified"]), ("G_all", gall), ("G_all_disguised", gd),
                             ("x_test", [r for r in plain if r["cls"] == "x" and r["fold"] == "test"]), ("s_test", [r for r in plain if r["cls"] == "s" and r["fold"] == "test"])) if v}
        # evaluation: G cross-fitted (fit on the other 4 folds, same class + band rule), x / s fit on dev -> test
        for cls in classes:
            ev = []
            if cls.startswith("G"):
                for r in [r for r in plain if r["cls"] == cls]:
                    tab = fit_table(stratum([q for q in plain if q["cls"] == cls and q["fold5"] != r["fold5"]], cls, r["band"]), ch); ev.append((r, tab))
            else:
                fit = [q for q in plain if q["cls"] == cls and q["fold"] == "dev"]
                for r in [r for r in plain if r["cls"] == cls and r["fold"] == "test"]: ev.append((r, fit_table(stratum(fit, cls, r["band"]), ch)))
            if not ev: continue
            E0 = []; rows = []; pred = np.zeros(8); obs = np.zeros(8)
            for r, tab in ev:
                lt, vals, cnt, e0 = eval_probe(tab, r, ch); E0.append(e0); N = r[ch]["N"]
                uv, inv = np.unique(np.round(np.log10(np.maximum(vals, 1e-300)), 6), return_inverse=True); cnt = np.bincount(inv, weights=cnt); vals = 10.0 ** uv   # few distinct values: compress
                rows.append((np.r_[np.log(np.maximum(vals, 1e-300)), math.log(max(lt, 1e-300))], np.r_[cnt, 1.0], np.r_[np.zeros(len(vals)), 1.0], np.full(len(vals) + 1, -math.log(N))))
                pred += np.array(tab["P1"]); obs[bin_of(r[ch]["rank"], N)] += 1
            th = logit_fit(rows); bs = np.array([logit_fit(rows, np.bincount(rng.integers(0, len(rows), len(rows)), minlength=len(rows)), th) for _ in range(NBOOT_LOGIT)])
            e = boot_ci(E0, rng); sl = [float(th[1]), float(np.quantile(bs[:, 1], .025)), float(np.quantile(bs[:, 1], .975))]
            pois = [{"bin": BINS[i], "pred": float(pred[i]), "obs": int(obs[i]), "in_95": bool(chi2.ppf(0.025, 2 * obs[i]) / 2 <= pred[i] <= chi2.ppf(0.975, 2 * obs[i] + 2) / 2) if obs[i] > 0 else bool(pred[i] <= 3.69)} for i in range(8)]
            res["eval"][cls] = {"probes": len(ev), "E_H0": e, "slope": sl, "intercept": float(th[0]), "bins": pois,
                                "gates": {"G1": bool(e[1] <= 1 <= e[2] and 0.85 <= e[1] and e[2] <= 1.15), "G2": bool(sl[1] <= 1 <= sl[2]), "G3_bins": all(b["in_95"] for b in pois if b["pred"] >= 5)},
                                "true_log10LR_q10_q50_q90": [float(x) for x in np.quantile(np.log10([eval_probe(t_, r_, ch)[0] for r_, t_ in ev]), [.1, .5, .9])]}
        out["channels"][ch] = res
        log(ch, "recall", json.dumps(res["recall"]))
        for cls, v in res["eval"].items(): log(f"  EVAL {ch} {cls:13s} n {v['probes']:4d} E_H0 {v['E_H0'][0]:.3f} [{v['E_H0'][1]:.3f}, {v['E_H0'][2]:.3f}] slope {v['slope'][0]:.2f} [{v['slope'][1]:.2f}, {v['slope'][2]:.2f}] gates {v['gates']} bins {[(b['bin'], round(b['pred'], 1), b['obs']) for b in v['bins']]}")
    json.dump(out, open(OUT / "phase2c.json", "w"), indent=1, default=float); satoshi2c(out)


def lr_by_rank_vector(U, tab, sat):
    """LR for every unit of Satoshi's ordering (Satoshi's own units excluded), tie blocks averaged"""
    idx = np.flatnonzero(~sat); x = U[idx]; o = np.argsort(-x, kind="stable"); xs = x[o]; vals, st, cnt = np.unique(-xs, return_index=True, return_counts=True); N = len(idx)
    bl = lr_of_blocks(tab, rle(cnt), N); L = np.ones(len(U)); lrs = np.repeat([b[0] for b in bl], cnt); L[idx[o]] = lrs; L[sat] = 0; return L, N


def satoshi2c(out=None):
    out = out or json.load(open(OUT / "phase2c.json")); Z = np.load(WD / "ranks3_satoshi.npz"); names = json.load(open(WD / "ranks3_names.json")); sat = Z["sat"]; M = 7637313; C = 0.5
    rk = json.load(open(ROOT / "research/ranking/ranking_private.json"))["candidates"]; lid = {c.get("private_unit"): (c.get("codename"), c.get("rank")) for c in rk if c.get("private_unit")}
    res = {"prior_C": C, "M": M, "variants": {}}
    for ch in ("ver_prod_nofloor", "comb_published"):
        cv = out["channels"][ch]["curves"]
        def pmin(a, b):
            t = {"density": list(np.minimum(np.array(a["density"]), np.array(b["density"]))), "P1": None}; return t
        variants = {"G_verified_smallest_band": cv["G_verified"]["band0"] if cv["G_verified"]["band0"]["n"] >= 10 else cv["G_verified"]["all"],
                    "G_all_smallest_band": cv["G_all"]["band0"] if cv["G_all"]["band0"]["n"] >= 10 else cv["G_all"]["all"], "G_verified_all_bands": cv["G_verified"]["all"], "G_all_all_bands": cv["G_all"]["all"],
                    "G_all_min_with_disguise": pmin(cv["G_all"]["all"], cv["G_all_disguised"]["all"])}
        for vn, tab in variants.items():
            L, N = lr_by_rank_vector(Z[ch], tab, sat); o = np.argsort(-L)[:25]; tot = L[~sat].sum() + (M - N)       # units outside the harness universe: LR 1
            post = (C / M) * L / ((C / M) * tot + 1 - C)
            res["variants"][f"{ch}|{vn}"] = {"N": int(N), "LR_rank1": float(L[o[0]]), "posterior_rank1": float(post[o[0]]), "sum_LR_harness": float(L[~sat].sum()),
                                              "top25": [{"rank": i + 1, "unit": names[j], "codename": (lid.get(names[j]) or (None,))[0], "published_rank": (lid.get(names[j]) or (None, None))[1], "LR": float(L[j]), "posterior": float(post[j])} for i, j in enumerate(o)]}
            log(f"SATOSHI 2c {ch} {vn}: N {N} | LR(1) {L[o[0]]:.1f} posterior(1) {post[o[0]]:.2e} | top 5 {[(x['codename'] or '-', round(x['LR'], 1)) for x in res['variants'][f'{ch}|{vn}']['top25'][:5]]}")
    json.dump(res, open(OUT / "satoshi_phase2c_top25.private.json", "w"), indent=1)
    pub = json.loads(json.dumps(res))
    for v in pub["variants"].values():
        for x in v["top25"]: x["unit"] = x["codename"] or f"unlisted-{x['unit'].split('|')[0]}-{x['rank']}"
    json.dump(pub, open(OUT / "satoshi_phase2c_top25.json", "w"), indent=1); shadow_fusion(out)


def shadow_fusion(out):
    """read-only: 215 units with the prose family replaced by damp(LR by rank) of channel (iii) (G verified, smallest band); other families unchanged"""
    import math as _m
    F = mod("f215", "215_fusion.py"); z = np.load(F.FU / "units.npz", allow_pickle=True); names = list(z["names"]); R = {f: z[f].copy() for f in F.FAMS}
    Z = np.load(WD / "ranks3_satoshi.npz"); hn = json.load(open(WD / "ranks3_names.json")); cv = out["channels"]["comb_published"]["curves"]["G_verified"]; tab = cv["band0"] if cv["band0"]["n"] >= 10 else cv["all"]
    L, N = lr_by_rank_vector(Z["comb_published"], tab, Z["sat"]); lm = {n_: float(L[i]) for i, n_ in enumerate(hn) if not Z["sat"][i]}
    persons = json.load(open(F.FU.parent / "fusion" / "named.json")).get("persons", {}) if (F.FU.parent / "fusion" / "named.json").exists() else {}
    newp = np.ones(len(names))
    for i, n_ in enumerate(names):
        n_ = str(n_)
        if n_.startswith("person|"): newp[i] = max([lm.get(m, 1.0) for m in persons.get(n_[7:], [])] + [1.0])
        else: newp[i] = lm.get(n_, 1.0)
    R["prose"] = newp; Lf = F.effective(R, F.P); lg = sum(np.log(Lf[f]) for f in F.FAMS); post, pnone = F.posterior(lg, F.P["C"]); o = np.argsort(-lg)[:25]
    rk = json.load(open(ROOT / "research/ranking/ranking_private.json"))["candidates"]; lid = {c.get("private_unit"): (c.get("codename"), c.get("rank")) for c in rk if c.get("private_unit")}
    top = [{"rank": i + 1, "unit": lid.get(str(names[j]), (None,))[0] or f"unlisted-{str(names[j]).split('|')[0]}-{i + 1}", "published_rank": lid.get(str(names[j]), (None, None))[1], "log10_LR": float(lg[j] / _m.log(10)),
            "LR_prose_rank": float(Lf["prose"][j]), "posterior": float(post[j])} for i, j in enumerate(o)]
    json.dump({"note": "READ-ONLY shadow: 215 families with the prose family replaced by damp(LR by rank, channel iii, G verified smallest band); no 227 idiolect family, no 240 merge; not published",
               "p_none": float(pnone), "units": len(names), "top25": top}, open(OUT / "shadow_fusion_rank_lr.json", "w"), indent=1)
    log(f"SHADOW fusion: p_none {pnone:.4f} | top 10 {[(t['unit'], round(t['log10_LR'], 2)) for t in top[:10]]}")

# ---------------------------------------------------------------- round 4: store-only BitcoinTalk links, gap feature B
def probes_g4():
    V, A, E, n, I, S = backend_meta(); P, C, M, PRE = masks(V, E, A); V2, meta, keys = i224_rows(); hand = lambda v, a: (a.split(":", 1)[1] if v == "slashdot" and ":" in a else a).lower()
    cph = collections.defaultdict(set)
    for i in np.flatnonzero(P["CP"]):
        h = hand(V[i], A[i])
        if hok(h): cph[h].add(int(I[i]))
    rows = collections.defaultdict(list)
    for i in range(len(V)): rows[int(I[i])].append(i)
    bk = {A[i] for i in np.flatnonzero(V == "btalk")}; carrier = [i for i in np.flatnonzero(V == "named") if A[i] == "SATOSHI|forum"][0]; out = []
    for v, a, e, w in meta:
        if v != "btalk" or a in bk or a.lower() == "satoshi" or w < 3000 or not hok(a) or a.lower() not in cph: continue
        tids = sorted(cph[a.lower()]); tg = [i for t in tids for i in rows[t] if P["CP"][i] or P["MP"][i] or P["CRP"][i]]
        pid = "s4_" + re.sub(r"[^A-Za-z0-9]+", "_", a)[:40] + f"_{zlib.crc32(a.encode()) % 10000}"
        out.append({"pid": pid, "ident": -1, "tidents": tids, "typ": "F", "cls": "g", "link": "store_handle", "fold": "g", "fold5": zlib.crc32(("g291b|" + pid).encode()) % 5, "q": int(carrier),
                    "qv": "btalk", "qa": a, "qe": int(e), "qn": w / 1000.0, "targets": [int(i) for i in tg], "excl": [], "rows": sorted({i for t in tids for i in rows[t]}), "true_row": int(min(tg)),
                    "ngroup": "btalk", "same224": True, "target_split": sorted({int(S[i]) for i in tg})})
    json.dump(out, open(WD / "probes_g4.json", "w")); log("store-only BitcoinTalk link probes:", len(out), collections.Counter(tuple(p["target_split"]) for p in out))


def ranks4():
    """G probes (round 2 + store-only links, plain and disguised): rank info + log10 values of the true unit and the top 3 strangers, per channel"""
    u = Universe(); jobs = []
    for sfx in ("_g", "_g4"):
        if not (WD / f"probes{sfx}.json").exists(): continue
        PR = json.load(open(WD / f"probes{sfx}.json")); dd = json.load(open(WD / f"dedup{sfx}.json"))["probes"]
        for p in PR:
            if dd.get(p["pid"], {}).get("status") != "ok": continue
            p["k224s"] = dd[p["pid"]]["k224s"]; jobs += [(p, p["pid"], "plain")] + ([(p, p["pid"] + "_dz", "disguised")] if sfx == "_g" else [])
    fo = open(WD / "ranks4.jsonl", "w"); t0 = time.time()
    for p, fn, var in jobs:
        if not ((WD / f"vec/{fn}.npz").exists() and (WD / f"idio/{fn}.npz").exists()): continue
        d = u.probe(p, fn); ch, _ = current_channels(u, d)
        cls = "G_unverified" if p.get("link") == "addr" else "G_verified"
        r = {"pid": p["pid"], "variant": var, "cls": cls, "link": p.get("link"), "fold5": p["fold5"]}
        for c in ("ver_prod_nofloor", "comb_published"):
            o = order_info(ch[c], d["t"], d["strg"]); x = ch[c][d["strg"]]; top = np.sort(x)[-3:][::-1]; o["top_str_log10"] = [float(np.log10(v)) for v in top]; o["true_log10"] = float(np.log10(ch[c][d["t"]])); r[c] = o
        fo.write(json.dumps(r) + "\n")
    fo.close(); log(f"ranks4: {len(jobs)} jobs ({time.time() - t0:.0f}s)")


def gap_table(recs, ch, base):
    """round-4 table: round-3 bins with rank 1 split by the margin g into 3 bins (terciles of the true-absent top-stranger margins of `recs`)"""
    from scipy.stats import beta
    m0 = np.array([r[ch]["top_str_log10"][0] - r[ch]["top_str_log10"][1] for r in recs]); cut = np.quantile(m0, [1 / 3, 2 / 3]) if len(m0) else np.array([0.0, 0.0])
    gb = lambda g: int(np.searchsorted(cut, g, side="left")) if g > 0 else 0
    P0 = np.bincount([gb(g) for g in m0], minlength=3) / max(len(m0), 1); n = len(recs); k = np.zeros(3)
    for r in recs:
        if r[ch]["rank"] <= 1: k[gb(r[ch]["true_log10"] - r[ch]["top_str_log10"][0])] += 1
    p1 = np.array([(beta.ppf(0.05, k[i] + 0.5, n - k[i] + 0.5) if k[i] < 10 else k[i] / n) for i in range(3)])
    t = fit_table(recs, ch); dens = np.array(t["density"]); P1 = np.array(t["P1"]); P1[0] = p1.sum(); rest_adj = 1 - P1.sum(); P1[7] += rest_adj
    wid = np.array([hi - lo + 1 for lo, hi in bin_edges(t["N_ref"])], float); dens = P1 / wid
    return {"cut": cut.tolist(), "P0": P0.tolist(), "P1_rank1_by_gap": p1.tolist(), "hits_rank1_by_gap": k.tolist(), "n": n, "P1": P1.tolist(), "density": dens.tolist(), "N_ref": t["N_ref"], "gb": None}


def lr_rank1(tab, g, N):
    cut = tab["cut"]; i = int(np.searchsorted(cut, g, side="left")) if g > 0 else 0; return N * tab["P1_rank1_by_gap"][i] / max(tab["P0"][i], 1e-9)


def phase2d():
    from scipy.stats import chi2, fisher_exact, mannwhitneyu
    R = [json.loads(l) for l in open(WD / "ranks4.jsonl")]; rng = np.random.default_rng(0); plain = [r for r in R if r["variant"] == "plain"]; dz = {r["pid"]: r for r in R if r["variant"] == "disguised"}
    out = {"counts": dict(collections.Counter(f"{r['cls']}/{r['link']}" for r in plain)), "channels": {}}
    ver = [r for r in plain if r["cls"] == "G_verified"]; unv = [r for r in plain if r["cls"] == "G_unverified"]
    for ch in ("ver_prod_nofloor", "comb_published"):
        a1 = sum(r[ch]["rank"] <= 1 for r in ver); b1 = sum(r[ch]["rank"] <= 1 for r in unv)
        pf = fisher_exact([[a1, len(ver) - a1], [b1, len(unv) - b1]])[1]; pm = mannwhitneyu([math.log10(r[ch]["rank"]) for r in ver], [math.log10(r[ch]["rank"]) for r in unv]).pvalue
        pool = bool(pf > 0.05 and pm > 0.05); res = {"pooling_test": {"fisher_p_rank1": float(pf), "mannwhitney_p_logrank": float(pm), "pool": pool, "rank1": [a1, len(ver), b1, len(unv)]}, "eval": {}, "full": {}}
        sets = {"G_verified": ver, "G_unverified": unv} | ({"G_pooled": ver + unv} if pool else {})
        for name, S_ in sets.items():
            res["full"][name] = gap_table(S_, ch, None)
            E0 = []; rows = []; pred = np.zeros(10); obs = np.zeros(10)
            for r in S_:
                tab = gap_table([q for q in S_ if q["fold5"] != r["fold5"]], ch, None); o = r[ch]; N = o["N"]
                # true-absent run: strangers only (true removed): the top stranger gets LR(1, g0), the others the rank table shifted by one
                c = np.repeat([b_[0] for b_ in o["blocks"]], [b_[1] for b_ in o["blocks"]]).astype(int); c[o["block"]] -= 1; c = c[c > 0]
                bl0 = lr_of_blocks(tab, rle(c), N - 1); g0 = o["top_str_log10"][0] - o["top_str_log10"][1]
                tot = sum(L_ * c_ for L_, c_ in bl0) - (N - 1) * tab["density"][0] + lr_rank1(tab, g0, N - 1); E0.append(tot / (N - 1))
                bl = lr_of_blocks(tab, o["blocks"], N); vals = np.array([b[0] for b in bl]); cnt = np.array([b[1] for b in bl], float); cnt[o["block"]] -= 1
                # true-present run: claimed LR of the true unit (gap LR at #1) and of the stranger at #1
                if o["rank"] <= 1: lt = lr_rank1(tab, o["true_log10"] - o["top_str_log10"][0], N); cnt_s = cnt.copy()
                else:
                    lt = bl[o["block"]][0]; cnt_s = cnt.copy()
                    if cnt_s[0] > 0: cnt_s[0] -= 1; vals = np.r_[vals, lr_rank1(tab, o["top_str_log10"][0] - max(o["true_log10"], o["top_str_log10"][1]), N)]; cnt_s = np.r_[cnt_s, 1.0]
                uv, inv = np.unique(np.round(np.log10(np.maximum(vals, 1e-300)), 6), return_inverse=True); cc = np.bincount(inv, weights=cnt_s)
                rows.append((np.r_[uv * math.log(10), math.log(max(lt, 1e-300))], np.r_[cc, 1.0], np.r_[np.zeros(len(uv)), 1.0], np.full(len(uv) + 1, -math.log(N))))
                pr = np.r_[tab["P1_rank1_by_gap"], tab["P1"][1:]]; pred += pr / max(pr.sum(), 1e-12)
                b = bin_of(o["rank"], N); obs[(int(np.searchsorted(tab["cut"], o["true_log10"] - o["top_str_log10"][0], side="left")) if o["true_log10"] - o["top_str_log10"][0] > 0 else 0) if b == 0 else b + 2] += 1
            th = logit_fit(rows); bs = np.array([logit_fit(rows, np.bincount(rng.integers(0, len(rows), len(rows)), minlength=len(rows)), th) for _ in range(NBOOT_LOGIT)])
            e = boot_ci(E0, rng); sl = [float(th[1]), float(np.quantile(bs[:, 1], .025)), float(np.quantile(bs[:, 1], .975))]
            labs = ["1|g1", "1|g2", "1|g3"] + list(BINS[1:])
            pois = [{"bin": labs[i], "pred": float(pred[i]), "obs": int(obs[i]), "in_95": bool(chi2.ppf(0.025, 2 * obs[i]) / 2 <= pred[i] <= chi2.ppf(0.975, 2 * obs[i] + 2) / 2) if obs[i] > 0 else bool(pred[i] <= 3.69)} for i in range(10)]
            res["eval"][name] = {"probes": len(S_), "true_absent_E_H0": e, "slope": sl, "bins": pois,
                                 "gates": {"G1_true_absent": bool(e[1] <= 1 <= e[2] and 0.85 <= e[1] and e[2] <= 1.15), "G2": bool(sl[1] <= 1 <= sl[2]), "G3_bins": all(b["in_95"] for b in pois if b["pred"] >= 5)}}
            log(f"P2d {ch} {name:12s} n {len(S_)} true-absent E_H0 {e[0]:.3f} [{e[1]:.3f}, {e[2]:.3f}] slope {sl[0]:.2f} [{sl[1]:.2f}, {sl[2]:.2f}] gates {res['eval'][name]['gates']} | full table rank-1 P1 by gap {np.round(res['full'][name]['P1_rank1_by_gap'], 4).tolist()} P0 {np.round(res['full'][name]['P0'], 3).tolist()} cut {np.round(res['full'][name]['cut'], 3).tolist()}")
        gd = [dz[r["pid"]] for r in plain if r["pid"] in dz]; res["full"]["G_disguised"] = gap_table(gd, ch, None); res["pooling_test"]["note"] = "pool only if both p > 0.05"
        log(f"P2d {ch} pooling test {res['pooling_test']}")
        out["channels"][ch] = res
    out["shift_x_s"] = shift_description(); json.dump(out, open(OUT / "phase2d.json", "w"), indent=1, default=float); satoshi2d(out)


def shift_description():
    R = [json.loads(l) for l in open(WD / "ranks3.jsonl")]; PR = {p["pid"]: p for p in json.load(open(WD / "probes.json"))}; o = {}
    for cls in ("x", "s"):
        for key in ("band", "qv"):
            d = collections.defaultdict(lambda: [0, 0])
            for r in R:
                if r["variant"] != "plain" or r["cls"] != cls: continue
                kk = (r["fold"], r["band"] if key == "band" else PR[r["pid"]]["qv"]); d[kk][0] += 1; d[kk][1] += r["ver_prod_nofloor"]["rank"] <= 1
            o[f"{cls}_by_{key}"] = {f"{k[0]}|{k[1]}": {"probes": v[0], "P1_rank1": v[1] / v[0]} for k, v in sorted(d.items(), key=lambda kv: str(kv[0]))}
    log("SHIFT", json.dumps(o)[:1500]); return o


def satoshi2d(out):
    Z = np.load(WD / "ranks3_satoshi.npz"); names = json.load(open(WD / "ranks3_names.json")); sat = Z["sat"]; M = 7637313; C = 0.5
    rk = json.load(open(ROOT / "research/ranking/ranking_private.json"))["candidates"]; lid = {c.get("private_unit"): c.get("codename") for c in rk if c.get("private_unit")}; res = {}
    for ch in ("ver_prod_nofloor", "comb_published"):
        F_ = out["channels"][ch]["full"]; x = np.where(sat, -np.inf, Z[ch]); o = np.argsort(-x)[:6]; g = float(np.log10(x[o[0]]) - np.log10(x[o[1]])); N = int((~sat).sum())
        mins = {k: min(F_[k]["P1_rank1_by_gap"][i] / max(F_[k]["P0"][i], 1e-9) for k in ("G_verified", "G_disguised")) for i in range(3)} if False else None
        for vn in [v for v in ("G_verified", "G_pooled") if v in F_] + ["min_with_disguise"]:
            if vn == "min_with_disguise":
                a, b = F_["G_verified"], F_["G_disguised"]; tab = {"cut": a["cut"], "P0": a["P0"], "P1_rank1_by_gap": list(np.minimum(a["P1_rank1_by_gap"], b["P1_rank1_by_gap"])), "density": list(np.minimum(a["density"], b["density"])), "N_ref": a["N_ref"]}
            else: tab = F_[vn]
            L1 = lr_rank1(tab, g, N); L, _ = lr_by_rank_vector(Z[ch], tab, sat); L[o[0]] = L1; tot = L[~sat].sum() + (M - N); post = (C / M) * L / ((C / M) * tot + 1 - C)
            res[f"{ch}|{vn}"] = {"margin_log10_1_over_2": g, "top5": [{"rank": i + 1, "unit": names[j], "codename": lid.get(names[j]), "LR": float(L[j]), "posterior": float(post[j])} for i, j in enumerate(o[:5])]}
            log(f"SATOSHI 2d {ch} {vn}: margin {g:.3f} | " + "; ".join(f"{t['rank']} {t['codename'] or '-'} LR {t['LR']:.3g} post {t['posterior']:.2e}" for t in res[f"{ch}|{vn}"]["top5"]))
    json.dump(res, open(OUT / "satoshi_phase2d_top5.private.json", "w"), indent=1)
    pub = json.loads(json.dumps(res))
    for v in pub.values():
        for t in v["top5"]: t["unit"] = t["codename"] or f"unlisted-{t['unit'].split('|')[0]}-{t['rank']}"
    json.dump(pub, open(OUT / "satoshi_phase2d_top5.json", "w"), indent=1)
    # shadow fusion with the gap table (channel iii, G verified)
    F = mod("f215", "215_fusion.py"); z = np.load(F.FU / "units.npz", allow_pickle=True); un = list(z["names"]); Rf = {f: z[f].copy() for f in F.FAMS}
    tab = out["channels"]["comb_published"]["full"]["G_verified"]; x = np.where(sat, -np.inf, Z["comb_published"]); o = np.argsort(-x)[:2]; N = int((~sat).sum())
    L, _ = lr_by_rank_vector(Z["comb_published"], tab, sat); L[o[0]] = lr_rank1(tab, float(np.log10(x[o[0]]) - np.log10(x[o[1]])), N); lm = {n_: float(L[i]) for i, n_ in enumerate(names) if not sat[i]}
    persons = json.load(open(F.FU / "named.json")).get("persons", {}); newp = np.array([max([lm.get(m, 1.0) for m in persons.get(str(n_)[7:], [])] + [1.0]) if str(n_).startswith("person|") else lm.get(str(n_), 1.0) for n_ in un])
    Rf["prose"] = newp; Lf = F.effective(Rf, F.P); lg = sum(np.log(Lf[f]) for f in F.FAMS); post, pnone = F.posterior(lg, F.P["C"]); oo = np.argsort(-lg)[:25]
    lid2 = {c.get("private_unit"): (c.get("codename"), c.get("rank")) for c in rk if c.get("private_unit")}
    top = [{"rank": i + 1, "unit": lid2.get(str(un[j]), (None,))[0] or f"unlisted-{str(un[j]).split('|')[0]}-{i + 1}", "published_rank": lid2.get(str(un[j]), (None, None))[1], "log10_LR": float(lg[j] / math.log(10)), "posterior": float(post[j])} for i, j in enumerate(oo)]
    json.dump({"note": "READ-ONLY shadow (round 4): 215 families, prose family = damp(rank LR with gap feature, channel iii, G verified); no 227 / 240; not published", "p_none": float(pnone), "top25": top}, open(OUT / "shadow_fusion_rank_gap.json", "w"), indent=1)
    log(f"SHADOW 2d: p_none {pnone:.4f} top {[(t['unit'], round(t['log10_LR'], 2)) for t in top[:8]]}")


if __name__ == "__main__":
    {"probes": probes, "dedup": dedup, "probes_g": probes_g, "dedup_g": dedup_g, "embed": embed, "verif": verif, "idio": idio, "phase1": phase1, "summarise1": summarise1, "phase2": phase2, "satoshi": satoshi, "phase2b": phase2b, "satoshi2b": satoshi2b, "disguise_g": disguise_g, "ranks3": ranks3, "phase2c": phase2c, "satoshi2c": satoshi2c, "probes_g4": probes_g4, "ranks4": ranks4, "phase2d": phase2d}[sys.argv[1]]()
