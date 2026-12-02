"""Publication ranking: merge the fusion model's outputs into one ranked candidate list for the website and the paper.  (26 Nov 2026, publication package)

WHAT IT DOES
  Reads the EXISTING fusion results and a hand-curated detail file, recomputes every posterior with ONE common denominator, and writes the public and private
  ranking files.  It does not invent likelihood ratios: every log10 LR comes from 215 (universe units), 217 (named candidates) or 227 (idiolect-variant family),
  plus the documented input changes listed in research/ranking/README.md (and in candidate_details.json -> "_input_changes").

MODEL (as 215 / 217; see research/fusion_2026-11-22.md)
  H_i: identity i is Satoshi; H_out: none of the M = 7,637,313 universe units.  Prior C = 0.5 uniform over the units.  Families multiply; inside a family only the
  strongest item counts.  Controllable families (prose, timing, clock, code, idiolect variants) enter as max(1, (1-Q) LR + Q), Q = 0.8; knowledge as
  max(1, (1-W) + W LR), W = 0.5; precursor prior PI = 0.2 over NPRE = 20 slots (raw knowledge LR = PI M / NPRE); real-name item EPS M / NNAME, EPS = 1e-5;
  hard two-sided items (court finding 0.01, unsigned claim 0.1, Finney's race 0.1, 2014 conditional 0.5, Dorsey's pairs 0.3).
  Posterior P(H_i | E) = (C/M) LR_i / D,  D = (C/M) (S_universe + sum_named (LR_n - 1) + n_unnamed_precursor_slots (LR_pre - 1)) + 1 - C,
  exactly 217's denominator (a named candidate replaces his member units by adding his excess).  P(none) = (1 - C) / D.
  Activity family (241, input change 11; controllable, damped by Q, raise-only): factor max(1, (1-Q) LR + Q) per entry; S_universe and the unnamed precursor
  slots are multiplied by E0 = the universe mean of that factor.  Main setting = own-analysis main + activity family (columns no_activity, activity_undamped).
  Own-analysis weighting (user instruction, 26 Nov): PI = 0 (no precursor prior), the idiolect-variant family of 227 counted for universe
  units and named candidates' own accounts, soft opportunity items (2014 death / custody conditional, Dorsey's second-hand pairs) at LR 1; hard items kept
  (court 0.01, unsigned claim 0.1, Finney's race 0.1); Q 0.8, W 0.5.  Columns: PI0.05 / PI0.2 / PI0.5, Q0.5 / Q0.95, EPS1e-4 / EPS1e-6, no_idio, opp_full,
  and 23nov_main (the exact 23 Nov setting, reproduced against every named_rank*.json: self-check).  The 14 never-proposed precursor authors are not listed
  (meta.precursor_authors_removed); the 15 unlisted precursor slots stay in the denominator of the PI columns.

INPUTS
  analysis/results/fusion/named_candidates.json, named_rank*.json (217, 23 Nov), named.json (person links), ranking_idio.json (227 top 300), ranking.json (215 top 1000),
  summary.json (215 grid: universe sums per Q), summary_idio.json (227), analysis/results/deobf/variant_idio_ranks_minpre10.json (224 dump, for named members)
  research/ranking/universe_stats.json   written by the `stats` step on the box (needs units.npz): universe sums with the idio family per Q, histogram of
                                         log10 LR over all M units, top-50,000 log10 values (for universe ranks), per-family LRs and Q sensitivity of the top 300
  research/ranking/candidate_details.json  hand-curated text per named entry (summary, proposed_by, tests, for / against / description, key dates, score source),
                                         meta text (channels, nulls, disclaimer, reported sensitivity table, codename policy), documented input changes
  research/ranking/candidate_details.private.json   LOCAL ONLY: codename salt, generic public wording + real names for screen leads, leak-check terms
  (universe_stats.json is keyed by private unit ids and is LOCAL ONLY too)
  analysis/results/activity/entries.json, calibration.json, satoshi.json   written by 241_activity.py on the box (activity family, input change 11):
                                         per entry r, p, population, raw LR (planted time-budget calibration) and the monthly / daily series; E0 for the universe.
                                         entries.json is keyed by private unit ids: LOCAL ONLY
  analysis/results/timezone/entries.json, calibration.json, satoshi.json   written by 242_timezone.py on the box: timing profile and time-zone estimate per
                                         entry (DESCRIPTION ONLY: never an LR, a fit axis, the posterior or a status); entries.json is LOCAL ONLY
OUTPUTS
  research/ranking/ranking_private.json, docs/data/candidates.private.js     real names and handles (LOCAL ONLY; must be gitignored)
  docs/data/candidates.json, docs/data/candidates.js                         public: private individuals codenamed L-### (sha256 of the private id, sorted)
  docs/data/activity.json, docs/data/activity.js (window.SATOSHI_ACTIVITY)  public activity calendars: codenamed leads only at quarterly 3-level resolution
  docs/data/activity.private.js (window.SATOSHI_ACTIVITY_PRIVATE)           full resolution for every entry (LOCAL ONLY; gitignored by *.private.*)
  docs/data/timezone.json, docs/data/timezone.js (window.SATOSHI_TIMEZONE)  public timing profiles: codenamed leads zone estimate and summary numbers (no hour histogram)
  docs/data/timezone.private.js (window.SATOSHI_TIMEZONE_PRIVATE)           full detail for every entry (LOCAL ONLY)
  The public writer refuses to write if any private id, handle, e-mail address or URL of a codenamed lead appears in the public text (leak check; it covers
  the activity files too, and checks that no codenamed entry carries a monthly, daily or yearly series).

USAGE
  box:     cd ~/satoshis && .venv/bin/python analysis/scripts/240_publication_ranking.py stats > /dev/shm/universe_stats.json
           (copy it to the laptop as research/ranking/universe_stats.json; read-only on the box, about 1 minute, 3 GB RAM)
  laptop:  .venv/bin/python analysis/scripts/240_publication_ranking.py            (= build; stdlib + numpy only, a few seconds)
           .venv/bin/python analysis/scripts/240_publication_ranking.py check      (recompute and print the self-checks only, write nothing)
SHADOW RUNS (27 Nov 2026; every default unchanged; research/ranking/README.md, "Shadow runs")
  RANK_FUSION_DIR  input dir of the fusion files (ranking.json, ranking_idio.json, named_rank*.json, named_candidates.json, named.json); default analysis/results/fusion
  RANK_STATS       universe_stats.json to read (default research/ranking/universe_stats.json)      RANK_ACT  activity dir (default analysis/results/activity)
  RANK_OUT         dir for ranking_private.json (default research/ranking)                          DOCS_OUT  dir for the docs/data outputs (default docs/data)
  If any of them is set, the script refuses to run unless RANK_OUT and DOCS_OUT both point away from research/ranking and docs/data.  candidate_details(.private).json
  are always read from research/ranking (read-only).  The leak check runs unchanged.  `stats` also honours RANK_FUSION_DIR and 215's FUDIR.
"""
import hashlib, importlib.util, json, math, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
FUS = ROOT / os.environ.get("RANK_FUSION_DIR", "analysis/results/fusion"); RK = ROOT / "research/ranking"; DOCS = ROOT / os.environ.get("DOCS_OUT", "docs/data"); ACT = ROOT / os.environ.get("RANK_ACT", "analysis/results/activity"); TZD = ROOT / "analysis/results/timezone"
RK_OUT = ROOT / os.environ.get("RANK_OUT", "research/ranking"); USTATS = ROOT / os.environ.get("RANK_STATS", "research/ranking/universe_stats.json")   # shadow runs (defaults = production)
SHADOW = any(os.environ.get(k) for k in ("RANK_FUSION_DIR", "DOCS_OUT", "RANK_ACT", "RANK_OUT", "RANK_STATS", "IDIO_LR", "NAMED_FULL", "CAND_DETAILS"))
# NAMED_FULL=1 (30 Nov 2026, 298; live default since v87 via live_config 'named_full'): named entries take their radar axes from analysis/results/named_full/named_items.json (their own
# family items + member units, v86 prose only, 263 code, corrected topic counter) instead of has_pool gating, and carry `fit_status` per axis
# (measured / no public data + reason / not a single identity).  The LR and posterior are unchanged until named_items are merged into 217's input.
IDIO_OVR = json.load(open(ROOT / os.environ["IDIO_LR"])) if os.environ.get("IDIO_LR") else None   # 290 rule v2: {unit key: raw idiolect LR}, missing = 1 (default off = 227 rule)
LIVE = json.load(open(FUS / "live_config.json")) if (FUS / "live_config.json").exists() else {}       # 29 Nov 2026 (v84): the live configuration of the fusion dir itself
if IDIO_OVR is None and LIVE.get("idio_lr"): IDIO_OVR = json.load(open(ROOT / LIVE["idio_lr"]))      # v84: idiolect is inside the rank-calibrated prose value -> {} (all 1)
# v87 (2 Dec 2026): NAMED_FULL is the live default when live_config.json says "named_full": true (env NAMED_FULL=1 still forces it in shadow runs)
NAMED_FULL = os.environ.get("NAMED_FULL") == "1" or bool(LIVE.get("named_full"))
NF = json.load(open(ROOT / os.environ.get("NAMED_FULL_FILE", LIVE.get("named_full_file", "analysis/results/named_full/named_items.json")))) if NAMED_FULL else None
if SHADOW and (RK_OUT.resolve() == RK.resolve() or DOCS.resolve() == (ROOT / "docs/data").resolve()):
    sys.exit("shadow run (an override is set) but RANK_OUT or DOCS_OUT points at the production research/ranking or docs/data: refusing")
M = int(json.load(open(USTATS)).get("units", 7637313)) if USTATS.exists() else 7637313   # 2 Dec 2026 (v87): the universe size of the live units.npz (the 297 merge leaves 7,380,315; was hard-coded 7,637,313, as 215/217 use len(names))
BASE = {"C": 0.5, "Q": 0.8, "W": 0.5, "PI": 0.2, "NPRE": 20, "EPS": 1e-5, "NNAME": 3}
IDIO_EDGES = [0.0, 1e-3, 1e-2, 2e-2, 1.0]


def load(p):
    with open(p) as f: return json.load(f)


def l10(x): return math.log10(x) if x > 0 else float("-inf")


# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
# idiolect-variant family (227), shared by the box step and the laptop step
# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
def idio_tables(dump):
    """227's per-length-band LR table from the cross-site same-handle calibration pairs (smoothed toward uniform with 5 pseudo-pairs)."""
    cal = dump["calibration_ranks"]["handle_xsite"]; out = {}
    for band in range(4):
        pct = [x[3] for x in cal if x[1] == band]; n = len(pct); out[band] = []
        for a, b in zip(IDIO_EDGES[:-1], IDIO_EDGES[1:]):
            k = sum(1 for p in pct if a < p <= b); out[band].append((a, b, k, ((k + 5 * (b - a)) / (n + 5)) / (b - a)))
    return out


def idio_lr_of(p, band, tab):
    for a, b, k, l in tab[band]:
        if a < p <= b: return l
    return tab[band][-1][3]


def unit_key(venue, key):
    fam = {"usenet": "mail", "usenet2": "mail", "usenet3": "mail", "lists": "mail", "lists2": "mail", "crypto": "mail", "nntp": "nntp", "slashdot": "slashdot", "reddit": "reddit",
           "reddit2": "reddit", "hn": "hn", "hn2": "hn", "so": "so", "btalk": "btalk", "osr": "osr", "wiki": "wiki"}.get(str(venue), str(venue)); k = str(key).strip()
    return f"{fam}|{k.lower() if fam == 'mail' else k}"


def idio_best(dump):
    """best (smallest) cohort percentile per unit key over eras and the two queries, as in 227 (named-candidate profile rows skipped, as in 227)"""
    best = {}
    for q, rows in dump["rows"].items():
        for v, a, e, rk, sc, pc, g in rows:
            if v == "named": continue
            u = unit_key(v, a)
            if pc < best.get(u, (2.0,))[0]: best[u] = (pc, rk, g)
    return best


def idio_raw(u, best, tab):
    if IDIO_OVR is not None: return float(IDIO_OVR.get(u, 1.0))
    if u not in best: return 1.0
    pc, rk, g = best[u]; return idio_lr_of(min(1.0, 2 * pc), int(g.split("/")[-1]), tab)


def damp(raw, q): return max(1.0, (1 - q) * raw + q)


# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
# box step: universe statistics that need units.npz
# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
def stats():
    import numpy as np
    sp = importlib.util.spec_from_file_location("f215", HERE / "215_fusion.py"); F = importlib.util.module_from_spec(sp); sp.loader.exec_module(F)
    z = np.load(F.FU / "units.npz", allow_pickle=True); names = [str(x) for x in z["names"]]; R = {f: z[f] for f in F.FAMS}; n = len(names)
    dump = load(ROOT / "analysis/results/deobf/variant_idio_ranks_minpre10.json"); tab = idio_tables(dump); best = idio_best(dump)
    pos = {nm: i for i, nm in enumerate(names)}; rawid = np.ones(n)
    for u in set(best) | set(IDIO_OVR or ()):
        i = pos.get(u)
        if i is not None: rawid[i] = idio_raw(u, best, tab)
    out = {"_doc": "written by 240_publication_ranking.py stats on the box from satoshis_ssd/fusion/units.npz (215, 22 Nov) and the 224 idio dump (227 logic). "
                   "log values are log10. S = sum of LR over all units.", "units": n, "S": {}, "n_gt1": {}, "hist": {}}
    edges = [-3.0, -2.0, -1.0, -0.5, -1e-9, 1e-9] + [round(0.25 * k, 2) for k in range(1, 19)] + [99.0]
    top = {r["unit"] for r in load(FUS / "ranking_idio.json")} | {r["unit"] for r in load(FUS / "ranking.json")}
    tops = {}
    for q in (0.5, 0.8, 0.95):
        P = dict(F.P, Q=q); L = F.effective(R, P); lg0 = sum(np.log(L[f]) for f in F.FAMS) / math.log(10)
        lid = np.log10(np.maximum(1.0, (1 - q) * rawid + q)); lg1 = lg0 + lid
        for tag, lg in (("no_idio", lg0), ("idio", lg1)):
            key = f"Q{q}_{tag}"; out["S"][key] = float(np.power(10.0, lg).sum()); out["n_gt1"][key] = int((lg > 1e-9).sum())
            if q == 0.8:
                h, _ = np.histogram(lg, bins=edges); out["hist"][tag] = {"edges": edges, "counts": [int(c) for c in h]}
                srt = np.sort(lg)[::-1]; out[f"top50000_{tag}"] = [round(float(x), 4) for x in srt[:50000]]
        for u in top:
            i = pos.get(u)
            if i is None: continue
            d = tops.setdefault(u, {})
            d[f"log10_Q{q}"] = round(float(lg1[i]), 4); d[f"log10_Q{q}_no_idio"] = round(float(lg0[i]), 4)
            if q == 0.8:
                d["LR_eff"] = {f: round(float(L[f][i]), 4) for f in F.FAMS}; d["LR_eff"]["idio"] = round(float(10 ** lid[i]), 4)
                d["raw"] = {f: round(float(R[f][i]), 4) for f in F.FAMS}; d["raw"]["idio"] = round(float(rawid[i]), 4); d["words"] = int(z["words"][i])
    out["units_top"] = tops
    NC = load(FUS / "named_candidates.json")["candidates"]; persons = load(FUS / "named.json" if (FUS / "named.json").exists() else F.FU / "named.json")["persons"]; mem = {}
    for slug, c in NC.items():
        ks = []
        for k in c.get("members", []):
            ks += persons.get(k.split("|", 1)[1], []) if k.startswith("person|") else [k]
        mem[slug] = {k: round(idio_raw(k, best, tab), 4) for k in ks}
    out["named_member_idio_raw"] = mem
    json.dump(out, sys.stdout)




# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
# laptop step: merge and write
# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
# settings: key -> Q, PI, EPS, idio family counted, soft opportunity items counted.  "main" = own-analysis weighting (26 Nov user instruction);
# "23nov_main" = the exact 23 Nov setting of 217 (self-check); every other column changes one thing relative to main.
# act: activity family (241) counted damped by the column's Q (True), as max(1, raw LR) ("undamped"), or not at all (False)
SETTINGS = {"main":       dict(Q=0.8, PI=0.0, EPS=1e-5, idio=True, opp=False, act=True),
            "PI0.05":     dict(Q=0.8, PI=0.05, EPS=1e-5, idio=True, opp=False, act=True),
            "PI0.2":      dict(Q=0.8, PI=0.2, EPS=1e-5, idio=True, opp=False, act=True),
            "PI0.5":      dict(Q=0.8, PI=0.5, EPS=1e-5, idio=True, opp=False, act=True),
            "Q0.5":       dict(Q=0.5, PI=0.0, EPS=1e-5, idio=True, opp=False, act=True),
            "Q0.95":      dict(Q=0.95, PI=0.0, EPS=1e-5, idio=True, opp=False, act=True),
            "EPS1e-4":    dict(Q=0.8, PI=0.0, EPS=1e-4, idio=True, opp=False, act=True),
            "EPS1e-6":    dict(Q=0.8, PI=0.0, EPS=1e-6, idio=True, opp=False, act=True),
            "no_idio":    dict(Q=0.8, PI=0.0, EPS=1e-5, idio=False, opp=False, act=True),
            "opp_full":   dict(Q=0.8, PI=0.0, EPS=1e-5, idio=True, opp=True, act=True),
            "no_activity": dict(Q=0.8, PI=0.0, EPS=1e-5, idio=True, opp=False, act=False),
            "activity_undamped": dict(Q=0.8, PI=0.0, EPS=1e-5, idio=True, opp=False, act="undamped"),
            "23nov_main": dict(Q=0.8, PI=0.2, EPS=1e-5, idio=False, opp=True, act=False)}
SETTING_LABEL = {"main": "own-analysis main + activity family: PI 0, rank-calibrated prose (idiolect inside it since v84), activity family (241) damped, soft opportunity items at LR 1, Q 0.8, W 0.5",
                 "no_activity": "main without the activity family (the own-analysis main of 26 Nov before input change 11)",
                 "activity_undamped": "main with the activity family treated as uncontrollable: max(1, raw LR) instead of the disguise mixture",
                 "PI0.05": "main with PI 0.05", "PI0.2": "main with PI 0.2 (the 23 Nov main PI)", "PI0.5": "main with PI 0.5", "Q0.5": "main with Q 0.5 (less disguise)",
                 "Q0.95": "main with Q 0.95 (more disguise)", "EPS1e-4": "main with EPS 1e-4", "EPS1e-6": "main with EPS 1e-6", "no_idio": "main without the idiolect-variant family (identical to main since v84: idiolect is inside the prose value)",
                 "opp_full": "main with the soft opportunity factors (2014 conditional 0.5, Dorsey's pairs 0.3)",
                 "23nov_main": "23 Nov main setting exactly (PI 0.2, no idiolect family, no activity family, full opportunity factors): reproduces reports/Historical Satoshi candidates ranked.md"}
QFILE = {0.5: "_q05", 0.8: "", 0.95: "_q095"}; PIFILE = {0.0: "_pi0", 0.05: "_pi0.05", 0.2: "", 0.5: "_pi0.5"}; EPSFILE = {1e-5: "", 1e-4: "_eps1e-4", 1e-6: "_eps1e-6"}
CHECKFILES = {"23nov_main": "", "PI0": "_pi0", "PI0.05": "_pi0.05", "PI0.5": "_pi0.5", "Q0.5": "_q05", "Q0.95": "_q095", "PI0_Q0.5": "_pi0_q05", "EPS1e-4": "_eps1e-4", "EPS1e-6": "_eps1e-6"}
CHECKPAR = {"23nov_main": (0.8, 0.2), "PI0": (0.8, 0.0), "PI0.05": (0.8, 0.05), "PI0.5": (0.8, 0.5), "Q0.5": (0.5, 0.2), "Q0.95": (0.95, 0.2), "PI0_Q0.5": (0.5, 0.0), "EPS1e-4": (0.8, 0.2), "EPS1e-6": (0.8, 0.2)}
FAM217 = ("prose", "timing", "clock", "know", "addr", "alibi", "code", "other")
CHANNEL = {"prose": ("prose", True), "timing": ("timing", True), "clock": ("clock", True), "code": ("code_robust", True), "idio": ("idiolect_variants", True),
           "know": ("knowledge", False), "precursor": ("precursor", False), "addr": ("address", False), "alibi": ("alibi", False), "other": ("hard_item", False),
           "name": ("name_prior", False), "soft": ("soft_opportunity", False), "act": ("activity", True)}
VENUE = {"mail": "mailing-list / Usenet e-mail author", "nntp": "Usenet author (display name)", "slashdot": "Slashdot account", "reddit": "Reddit account",
         "hn": "Hacker News account", "so": "Stack Overflow account", "wiki": "Wikipedia account", "btalk": "BitcoinTalk account", "osr": "OSR developer-list account",
         "person": "linked person (several accounts merged on an established link)"}
PERIOD = {"mail": "text before Nov 2008", "nntp": "text before Nov 2008", "slashdot": "comments before Nov 2008", "reddit": "comments to 2012", "hn": "comments before Nov 2008",
          "so": "posts to 2012", "wiki": "edits 2007-12", "btalk": "posts 2009-10", "osr": "list posts", "person": "text before Nov 2008"}
N_PRE_UNLISTED = 15                                                    # 20 slots - 5 named precursor candidates (Back, Dai, Szabo, Chaum, Finney); 14 authors + 1 unassigned


def precursor_lr(PI, W=0.5): return (1 - W) + W * PI * M / BASE["NPRE"] if PI > 0 else 1.0


def eff_family(f, raw, Q, W=0.5):
    if f in ("prose", "timing", "clock", "code", "idio"): return damp(raw, Q)
    if f == "know": return max(1.0, (1 - W) + W * raw)
    if f == "addr": return max(1.0, raw)
    return raw                                                          # alibi, other: two-sided


def is_soft(it):
    """soft opportunity items (neutralised in the main setting): the 2014 death / custody conditional and Dorsey's second-hand activity pairs"""
    return it["family"] == "other" and "lr" in it and float(it["lr"]) < 1 and ("Satoshi-account post" in it["why"] or "Lopp" in it["why"])


def soft_factor(nc):
    f = 1.0
    for it in nc.get("items", []):
        if is_soft(it): f *= float(it["lr"])
    return f


def codename_map(priv_ids, salt):
    """L-### from sha256(salt + private id): slot = int(hash) mod 900 + 100, collisions resolved by probing in hash order (stable while the set is stable)"""
    hs = sorted((hashlib.sha256((salt + "|" + p).encode()).hexdigest(), p) for p in priv_ids); used, out = set(), {}
    for h, p in hs:
        n = int(h[:12], 16) % 900 + 100
        while n in used: n = 100 + (n - 99) % 900
        used.add(n); out[p] = f"L-{n:03d}"
    return out


def strip_units(s): return re.sub(r"^(\[[^\]]*\]\s*)+", "", s)


def fam_of_item(s):
    s = strip_units(s); m = re.match(r"(prose|timing|clock|know|addr|alibi):\s*(.*?)\s*->\s*LR\s*([0-9.e+]+)\s*$", s)
    return (m.group(1), m.group(2), float(m.group(3))) if m else (None, s, None)


def fmt(x):
    if x is None: return "n/a"
    return f"{x:.3g}"


def rank_in_universe(lg, top, n_gt1):
    """1 + number of universe units with a higher log10 LR; exact inside the top 50,000, else a tie or an approximation"""
    if lg < -1e-9: return {"rank": M + 1, "note": "below every universe unit (a hard negative item)"}
    if abs(lg) <= 1e-9: return {"rank": n_gt1 + 1, "note": f"tied with about {M - n_gt1:,} units that carry no evidence"}
    lo, hi = 0, len(top)
    while lo < hi:
        mid = (lo + hi) // 2
        if top[mid] > lg + 1e-9: lo = mid + 1
        else: hi = mid
    if lo < len(top): return {"rank": lo + 1, "note": "exact"}
    return {"rank": None, "note": f"below the top {len(top):,}, above the {M - n_gt1:,} units without evidence"}


def named_fams(slug, st, by217, nc, idio_raw):
    """effective family LRs of a 217 named candidate under setting st: controllable families from the Q file, knowledge from the PI file (W-damped, Q-free),
    `other` from the EPS file; soft opportunity items divided out unless st['opp']; idiolect family of his member units if st['idio']"""
    cq = by217[QFILE[st["Q"]]][slug]; cp = by217[PIFILE[st["PI"]]][slug]; ce = by217[EPSFILE[st["EPS"]]][slug]
    F = {f: cq[f"LR_{f}"] for f in ("prose", "timing", "clock", "code", "addr", "alibi")}
    F["know"] = cp["LR_know"]; F["other"] = ce["LR_other"] / (1.0 if st["opp"] else soft_factor(nc))
    F["idio"] = damp(idio_raw, st["Q"]) if st["idio"] else 1.0
    return F


# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
# activity family (241, input change 11)
# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
def load_activity():
    if not (ACT / "entries.json").exists(): sys.exit("analysis/results/activity/entries.json missing: run 241_activity.py on the box and copy analysis/results/activity/ back")
    late = load(ACT / "late_reddit_hn.json") if (ACT / "late_reddit_hn.json").exists() else None          # 248 late: Reddit / HN 2005-14 (description only)
    return {"entries": load(ACT / "entries.json")["entries"], "cal": load(ACT / "calibration.json"), "sat": load(ACT / "satoshi.json"), "late": late}


def late_of(a, A):
    """248 late rows of the Reddit / HN member accounts of an entry (description only)"""
    L = (A or {}).get("late")
    if not L or not a: return []
    return [(m, L["accounts"][m]) for m in a.get("members", []) if m in L["accounts"]]


def load_tz():
    """242 output (description only); None if it has not been run"""
    if not (TZD / "entries.json").exists(): return None
    return {"entries": load(TZD / "entries.json")["entries"], "cal": load(TZD / "calibration.json"), "sat": load(TZD / "satoshi.json")}


def tz_of(e, Z): return Z["entries"].get(e["priv"] if e["det"] is None else "named:" + e["id"]) if Z else None


def nbin(n): return "<30" if n < 30 else ("30-100" if n < 100 else ("100-300" if n < 300 else "300+"))


def tz_acc(n, Z):
    for b, (a, c) in zip(Z["cal"]["bins"], ((30, 100), (100, 300), (300, 10 ** 9))):
        if a <= n < c: return b["map_within_1h"]
    return None


def tz_tests(e, rec, ctx):
    """one 'Timing profile (description)' row; codenamed leads get the region band and summary numbers only"""
    Z = ctx.get("tz"); z = tz_of(e, Z); name = "Timing profile and time zone (description)"
    if not Z: return []
    cal0 = ("description only (controllable): posting hours and clock can be disguised, so this never enters a likelihood ratio, the posterior or a status, and a zone "
            "different from Satoshi's is not evidence against anyone; template from Usenet authors with a stable Date-header zone")
    if not z or z.get("status") in ("no data", "not applicable"):
        return [{"name": name, "result": (z or {}).get("reason", "no dated posts with a reliable time held"), "calibration": cal0, "verdict": "description only"}]
    n = z["n_events"]; S = Z["sat"]; r = z.get("r_profile_satoshi"); rs = "n/a" if r is None else f"{r:+.2f}"
    if z.get("status") == "too few events":
        return [{"name": name, "result": f"too few events ({nbin(n) if not rec['named'] else n}); hour-profile r with Satoshi {rs}", "calibration": cal0, "verdict": "description only"}]
    acc = tz_acc(n, Z); cal = cal0 + (f"; at this n the MAP is within 1 h of the known zone for {100 * acc:.0f} % of held-out Usenet authors" if acc is not None else "")
    common = (f"hour-profile r with Satoshi {rs}; share in his silent window 07-13 UTC {z['silent_share']:.2f} (Satoshi {S['silent_share']:.2f}); "
              f"posterior overlap {z['overlap_bhattacharyya']:.2f}")
    if z.get("interval68"):
        lo, hi = z["interval68"]; m2 = z["modes"][1]["label"] if len(z["modes"]) > 1 else "none"
        res = (f"most likely {z['map_label']} (68 %: UTC{lo:+d} to {hi:+d}; second mode {m2}); {common}; weekend share {z['weekend_share']:.2f} (Satoshi {S['weekend_share']:.2f}); "
               f"zone difference to Satoshi's MAP {z['zone_difference_h']} h; {n:,} events")
    else: res = f"region band {z['region_band']}; {common}; {nbin(n)} events"
    return [{"name": name, "result": res, "calibration": cal, "verdict": "description only"}]


def act_of(e, A):
    """241 result of an entry: fusion units by their private unit id, named entries by 'named:<site id>'"""
    return A["entries"].get(e["priv"] if e["det"] is None else "named:" + e["id"]) if A else None


def act_factor(a, st):
    """activity factor in setting st: raise-only; damped by the column's Q (controllable channel), or max(1, raw) in activity_undamped"""
    if not st.get("act") or not a or not a.get("testable"): return 1.0
    raw = float(a["lr_raw"]); return max(1.0, raw) if st["act"] == "undamped" else damp(raw, st["Q"])


def act_e0(st, A):
    """universe correction: mean activity factor over the 7.6 M units (241), the factor for S_universe and the unnamed precursor slots"""
    if not st.get("act") or not A: return 1.0
    E = A["cal"]["meta"]["E0"]; return float(E["undamped"] if st["act"] == "undamped" else E[f"Q{st['Q']}"])


def build(write=True):
    det = load(ROOT / os.environ["CAND_DETAILS"] if os.environ.get("CAND_DETAILS") else RK / "candidate_details.json"); A = load_activity(); TZ = load_tz(); priv = load(RK / "candidate_details.private.json"); us = load(USTATS)   # CAND_DETAILS: shadow copy
    NC = load(FUS / "named_candidates.json")["candidates"]
    tags = set(QFILE.values()) | set(PIFILE.values()) | set(EPSFILE.values()) | set(CHECKFILES.values())
    R217 = {t: load(FUS / f"named_rank{t}.json") for t in tags}; by217 = {t: {c["slug"]: c for c in d["candidates"]} for t, d in R217.items()}
    RI = load(FUS / "ranking_idio.json"); RI_by = {r["unit"]: r for r in RI}; R215 = {r["unit"]: r for r in load(FUS / "ranking.json")}
    persons = load(FUS / "named.json")["persons"]; member_idio = us["named_member_idio_raw"]; checks = []
    if (FUS / "named_persons.private.json").exists(): persons.update(load(FUS / "named_persons.private.json")["persons"])     # shadow v85: member lists of private persons (leak terms)
    idmax = {slug: max(member_idio.get(slug, {}).values() or [1.0]) for slug in NC}

    # ---- self-check 1: reproduce every named_rank*.json from the 215 universe sums + 217's own rows ----
    for k, tag in CHECKFILES.items():
        Q, PI = CHECKPAR[k]; d = R217[tag]; S = us["S"][f"Q{Q}_no_idio"]
        ext = sum(10 ** c["log10_LR"] - 1 for c in d["candidates"]) + N_PRE_UNLISTED * (precursor_lr(PI) - 1)
        den = (BASE["C"] / M) * (S + ext) + 1 - BASE["C"]; pn = (1 - BASE["C"]) / den; top = d["candidates"][0]
        # self-check 2: the family recombination used for the columns (Q file x PI file x EPS file) gives 217's own log10 LR for every candidate
        st = dict(Q=Q, PI=PI, EPS=1e-4 if "1e-4" in k else (1e-6 if "1e-6" in k else 1e-5), idio=False, opp=True)
        dev = max(abs(sum(l10(v) for v in named_fams(c["slug"], st, by217, NC[c["slug"]], 1.0).values()) - c["log10_LR"]) for c in d["candidates"])
        checks.append({"setting": k, "file": f"named_rank{tag}.json", "p_none_217": d["p_none_of_them"], "p_none_recomputed": pn, "top": top["label"],
                       "post_217": top["posterior"], "post_recomputed": (BASE["C"] / M) * 10 ** top["log10_LR"] / den, "max_abs_log10_dev_recombined": dev})
    # ---- entries ----
    entries = []
    for cid, c in det["candidates"].items():
        entries.append({"id": cid, "det": c, "src": c["score"], "lg": {}})
    exclude = set()
    for c in det["candidates"].values():
        exclude.update(c["score"].get("members", []))
        if c["score"]["type"] == "raw" and c["score"].get("unit"): exclude.add(c["score"]["unit"])
    exclude.update({"person|kevin_hearn", "mail|davids@webmaster.com"})
    for slug, c in NC.items():
        for k in c.get("members", []): exclude.add(k); exclude.update(persons.get(k.split("|", 1)[1], []) if k.startswith("person|") else [])
    for u in sorted(set(R215) | set(RI_by)):                         # 215 top 1,000 and 227 top 300
        if u in exclude or u not in us["units_top"]: continue
        entries.append({"id": None, "det": None, "src": {"type": "fusion", "unit": u}, "lg": {}, "priv": u, "tie": hashlib.sha256((priv["salt"] + "|" + u).encode()).hexdigest()})
    # ---- log10 LR per setting ----
    for e in entries:
        s = e["src"]
        for k, st in SETTINGS.items():
            if s["type"] == "named217":
                exact = [t for kk, t in CHECKFILES.items() if st["opp"] and not st["idio"] and CHECKPAR[kk] == (st["Q"], st["PI"]) and (("1e-4" in kk) == (st["EPS"] == 1e-4)) and (("1e-6" in kk) == (st["EPS"] == 1e-6))]
                lg = by217[exact[0]][s["slug"]]["log10_LR"] if exact else sum(l10(v) for v in named_fams(s["slug"], st, by217, NC[s["slug"]], idmax[s["slug"]]).values())
            elif s["type"] == "fixed": lg = s["log10"] + (s.get("soft_log10", 0.0) if st["opp"] else 0.0)
            elif s["type"] == "raw": lg = sum(l10(eff_family(f, v, st["Q"])) for f, v in s["raw"].items())
            else: lg = us["units_top"][s["unit"]][f"log10_Q{st['Q']}" + ("" if st["idio"] else "_no_idio")]
            e["lg"][k] = lg + l10(act_factor(act_of(e, A), st))
    # ---- denominators: universe sum x E0 (activity) + named excess + the 15 unlisted precursor slots x E0 (zero at PI 0, apart from E0 - 1) ----
    den = {}; e0 = {k: act_e0(st, A) for k, st in SETTINGS.items()}
    for k, st in SETTINGS.items():
        S = us["S"][f"Q{st['Q']}_{'idio' if st['idio'] else 'no_idio'}"]
        ext = sum(10 ** e["lg"][k] - 1 for e in entries if e["src"]["type"] in ("named217", "fixed") or (e["src"]["type"] == "raw" and not e["src"].get("in_universe")))
        den[k] = (BASE["C"] / M) * (S * e0[k] + ext + N_PRE_UNLISTED * (precursor_lr(st["PI"]) * e0[k] - 1)) + 1 - BASE["C"]
    p_none = {k: (1 - BASE["C"]) / v for k, v in den.items()}
    for e in entries: e["post"] = {k: (BASE["C"] / M) * 10 ** e["lg"][k] / den[k] for k in SETTINGS}
    pre_post = {k: (BASE["C"] / M) * precursor_lr(st["PI"]) * e0[k] / den[k] for k, st in SETTINGS.items()}
    # self-check 3: the 23nov_main column (with the 14 precursor authors in the denominator only) against 217's main file
    d0 = R217[""]; mx = max(abs(next(e for e in entries if e["src"].get("slug") == c["slug"])["lg"]["23nov_main"] - c["log10_LR"]) for c in d0["candidates"])
    checks.append({"setting": "23nov_main column", "p_none_217": d0["p_none_of_them"], "p_none_recomputed": p_none["23nov_main"], "max_abs_log10_dev": mx,
                   "top": "Adam Back", "post_217": d0["candidates"][0]["posterior"], "post_recomputed": next(e for e in entries if e["id"] == "adam-back")["post"]["23nov_main"]})
    # ---- order and selection ----
    def pname(e): return e["det"]["display_name"].lstrip("'").lower() if e["det"] else ("~" + e["tie"])
    entries.sort(key=lambda e: (-e["post"]["main"], -e["lg"]["main"], pname(e)))
    top100 = entries[:100]; rest = [e for e in entries[100:] if e["det"] is not None]
    cmap = codename_map(sorted(e["priv"] for e in top100 if e["det"] is None), priv["salt"])
    for e in top100:
        if e["det"] is None: e["id"] = cmap[e["priv"]].lower()
    top100.sort(key=lambda e: (-e["post"]["main"], -e["lg"]["main"], e["det"]["display_name"].lstrip("'").lower() if e["det"] else e["id"]))
    listed = top100 + rest; s100 = sum(e["post"]["main"] for e in top100)
    ctx = dict(det=det, priv=priv, us=us, listed=listed, top100=top100, cmap=cmap, p_none=p_none, s100=s100, checks=checks, by217=by217, NC=NC, RI_by=RI_by, R215=R215,
               member_idio=member_idio, idmax=idmax, entries=entries, persons=persons, pre_post=pre_post, act=A, e0=e0, tz=TZ)
    return finish(ctx, write)



CAL = {"verifier": "writing verifier v6 (143): LR = density of true same-person pairs / density of the pool at this score (156); finds natural writers first in about 95 % "
                   "of cases in the crypto-list pool, but only 6.7 % of deliberately disguised passages (EBG); controllable channel, damped by Q",
       "habit": "habit tail within venue and size band; calibrated on 186 planted same-person pairs (195) or 600 same-handle pairs across comment sites (188): "
                "LR 225 (top 0.1 %) to 965 (top 0.01 %); controllable, damped by Q",
       "topic": "topic counter in pre-Nov-2008 text (time-stamping, proof-of-work, digital cash, cryptography, P2P): no same-person calibration possible; p-value via the "
                "Beta(0.5, 1) alternative after a x5 Bonferroni factor; damped by W = 0.5",
       "battery": "lead battery 204 (design sources before 2009 against size-matched peers; timing and activity dip); p-values via the Beta alternative",
       "V49": "build-stack co-mention screen (wxWidgets + MinGW + VC6 + OpenSSL before 2009) over 207,667 Slashdot authors; p-value via the Beta alternative",
       "V51": "silence-bracket screen (208) over 38,397 authors, x20 penalty because the window was chosen after seeing Satoshi",
       "addr": "posting host in Satoshi's Covad Los Angeles pool: base rate 1 / 2,516 authors (2007 - Jan 2009, dynamic), 3 / 2,516 (static), 5 and 7 / 12,806 (2003-06); "
               "alpha (judgement) 0.5 / 0.15 / 0.25 / 0.075; physical, presence-only",
       "timing": "timing coincidence screens (180) calibrated on same-name pairs across venues (HN -> Reddit etc.); controllable, damped by Q",
       "clock": "clock-pattern screens (185 / 186); base rates of the screens; controllable, damped by Q",
       "idio": "idiolect-variant cohort percentile (224 / 227): cross-site same-handle calibration (479 pairs): top-1 4.6-5.8 %, top-1 % 31-33 %; best bin raw LR 64-329; "
               "controllable, damped by Q; shares register with the verifier",
       "code": "identifier- and layout-blind code view (150) against Bitcoin v0.1 among 8,668 early GitHub programs: a held-out author's other program ranks 1st in 11.8 %, "
               "top 1 % in 33.8 %, median rank 469",
       "activity": "activity family (241): Pearson r of monthly event counts with Satoshi's sent events, Nov 2008 - Dec 2010, against the accounts of the same source "
                   "with 0.5-2x the events; raw LR from a planted time-budget model (each month thinned by a U(0,1) share of Satoshi's relative workload) as "
                   "f_H / f_0 in the population's p scale, non-increasing, capped at the Sellke-Bayarri-Berger bound; controllable, damped by Q, raise-only",
       "toolkit": "scan for Satoshi's private toolkit (CRITICAL_BLOCK, loop / BEGIN / END, PAIRTYPE, IMPLEMENT_SERIALIZE, CDataStream / CAutoFile, strprintf, ...): "
                  "Bitcoin v0.1 has 12 of 12 (positive control); presence would be hard evidence, absence is neutral"}


def item_cal(txt):
    t = txt.lower()
    if "verifier" in t: return "verifier"
    if "habit tail" in t: return "habit"
    if "topic '" in t: return "topic"
    if "battery 204" in t: return "battery"
    if "v49" in t: return "V49"
    if "v51" in t: return "V51"
    if "covad" in t: return "addr"
    if "clock pattern" in t: return "clock"
    return "timing" if "timing" in t else "topic"


TITLE = {"prose": "Writing match (rank-calibrated) / habit markers", "timing": "Timing and activity", "clock": "Clock pattern", "know": "Domain knowledge in pre-2009 text",
         "precursor": "Published precursor design (PI scenario)", "addr": "Posting host in Satoshi's Covad Los Angeles pool", "alibi": "Documented physical alibi",
         "code": "Robust code comparison (150) and toolkit scan", "other": "Hard two-sided item", "idio": "Idiolect-variant habits (224 / 227)", "name": "Real-name prior (EPS scenario)",
         "act": "Activity runs against Satoshi's (time budget, 241)"}



def tests_fusion(items):
    out = []
    for s in items:
        f, txt, lr = fam_of_item(s)
        if f is None: continue
        out.append({"name": {"prose": "Writing match (rank-calibrated) / habit screen", "timing": "Timing screen", "clock": "Clock screen", "know": "Knowledge screen", "addr": "Posting-host scan",
                             "alibi": "Alibi"}[f], "result": f"{txt} -> raw LR {fmt(lr)}", "calibration": CAL[item_cal(txt)], "verdict": "for (weak)" if (lr or 1) > 1 else "neutral"})
    return out




def item_lr217(it):
    s = it.get("scenario")
    if s == "precursor": return BASE["PI"] * M / BASE["NPRE"]
    if s == "name": return BASE["EPS"] * M / BASE["NNAME"]
    if s == "phrase": return it["phr_h"] / (it["phr_k"] * it["phr_base"])
    return float(it["lr"]) if "lr" in it else None


def ledger_named(slug, ctx):
    """main-setting ledger of a 217 named candidate: counted items sum to log10_lr; precursor and soft opportunity items are shown as sensitivity only"""
    by217, nc = ctx["by217"], ctx["NC"][slug]; c = by217[""][slug]; items = nc.get("items", [])
    F = named_fams(slug, SETTINGS["main"], by217, nc, ctx["idmax"][slug]); raw0 = by217["_pi0"][slug]["raw"]; ev = []
    src = "analysis/results/fusion/named_rank_pi0.json; analysis/results/fusion/named_candidates.json"
    for f in ("prose", "timing", "clock", "know", "addr", "alibi", "code"):
        L = F[f]; its = [it for it in items if it["family"] == f and it.get("scenario") != "precursor"]
        mem = [strip_units(s) for s in c["evidence"] if not s.startswith("[item]") and fam_of_item(s)[0] == f]
        if abs(L - 1) < 1e-9 and not its: continue
        det = [f"{it['why']} (raw LR {fmt(item_lr217(it)) if item_lr217(it) is not None else 'from p-value'})" for it in its]
        if mem:
            best = max(mem, key=lambda s: fam_of_item(s)[2] or 0)
            det.append("strongest item in his own list / Usenet accounts: " + best + (f" ({len(mem)} items in this family; only the strongest counts)" if len(mem) > 1 else ""))
        ev.append({"channel": CHANNEL[f][0], "controllable": CHANNEL[f][1], "direction": "for" if L > 1 + 1e-9 else ("against" if L < 1 - 1e-9 else "neutral"),
                   "log10_lr": round(l10(L), 3), "raw_lr": round(raw0[f], 4), "title": TITLE[f], "detail": "; ".join(det) if det else f"effective LR {fmt(L)}", "source": src})
    for it in items:
        if it.get("scenario") == "precursor":
            Lp = by217[""][slug]["LR_know"]
            ev.append({"channel": "precursor", "controllable": False, "direction": "for", "log10_lr": round(l10(Lp) - l10(F["know"]), 3), "counts": False, "raw_lr": round(item_lr217(it), 1),
                       "title": TITLE["precursor"] + " (sensitivity only: PI columns)", "detail": f"{it['why']}; at PI 0.2 the knowledge family becomes {fmt(Lp)} instead of {fmt(F['know'])}; "
                       "an external assumption, not a measurement, so it is not in the main score", "source": "analysis/results/fusion/named_rank.json; analysis/scripts/217_named_rank.py"})
        if it["family"] == "other":
            lr = item_lr217(it); soft = is_soft(it); ch = "name" if it.get("scenario") == "name" else ("soft" if soft else "other")
            ev.append({"channel": CHANNEL[ch][0], "controllable": False, "direction": "for" if lr > 1 else ("against" if lr < 1 else "neutral"), "log10_lr": round(l10(lr), 3),
                       **({"counts": False} if soft else {}), "raw_lr": round(lr, 4), "title": (TITLE["name"] if ch == "name" else TITLE["other"]) + (" (sensitivity only: opp_full)" if soft else ""),
                       "detail": it["why"] + (" (EPS scenario, EPS 1e-5)" if ch == "name" else "") + ("; neutralised (LR 1) in the main score" if soft else ""),
                       "source": "analysis/results/fusion/named_candidates.json"})
    if F["idio"] > 1 + 1e-9:
        ev.append({"channel": "idiolect_variants", "controllable": True, "direction": "for", "log10_lr": round(l10(F["idio"]), 3), "raw_lr": round(ctx["idmax"][slug], 3), "title": TITLE["idio"],
                   "detail": f"best cohort percentile of his own list accounts under Satoshi's topic-masked queries; raw LR {fmt(ctx['idmax'][slug])}, {fmt(F['idio'])} after damping (input change 1)",
                   "source": "analysis/results/deobf/variant_idio_ranks_minpre10.json; research/ranking/universe_stats.json"})
    return ev, F


def ledger_fusion(t, items):
    ev = []
    for f in ("prose", "timing", "clock", "know", "addr", "alibi", "idio"):
        L = t["LR_eff"].get(f, 1.0)
        if abs(L - 1) < 1e-9: continue
        its = [fam_of_item(s) for s in items if fam_of_item(s)[0] == f]
        if f == "idio": det = f"cohort percentile of his profile under Satoshi's topic-masked queries; raw LR {fmt(t['raw']['idio'])}, {fmt(L)} after damping"
        else:
            b = max(its, key=lambda x: x[2] or 0) if its else None
            det = (f"strongest item: {b[1]} (raw LR {fmt(b[2])})" if b else f"raw LR {fmt(t['raw'][f])}") + (f"; {len(its)} items in this family, only the strongest counts" if len(its) > 1 else "")
        ev.append({"channel": CHANNEL[f][0], "controllable": CHANNEL[f][1], "direction": "for" if L > 1 else "against", "log10_lr": round(l10(L), 3), "raw_lr": round(t["raw"][f], 4),
                   "title": TITLE[f], "detail": det, "source": "analysis/results/fusion/ranking.json, ranking_idio.json; research/ranking/universe_stats.json"})
    return ev


AX = ("prose", "knowledge", "timing", "code", "hard_trace", "activity")   # v86 polish: idiolect is inside the rank-calibrated prose value (always 1), so it has no axis


def axes(F, has_pool, code_raw=None, hard=1.0):
    """radar axes from effective family LRs (definitions in research/ranking/README.md section 3)"""
    clip = lambda x: round(max(0.0, min(1.0, x)), 3)
    return {"prose": clip(l10(F.get("prose", 1)) / 2) if has_pool else None,
            "knowledge": clip(l10(F.get("know", 1)) / 2), "timing": clip(l10(F.get("timing", 1) * F.get("clock", 1)) / 2) if has_pool else None,
            "code": clip(l10(code_raw) / 2) if code_raw is not None else None, "hard_trace": clip(l10(max(F.get("addr", 1), hard)) / 3)}


def act_evidence(e, ctx):
    """the activity item of the evidence ledger (counted; log10 0 when the entry is not complementary)"""
    a = act_of(e, ctx["act"])
    if not a or not a.get("testable"): return []
    F = act_factor(a, SETTINGS["main"]); w = a["window"]
    det = (f"Pearson r {a['r']:+.3f} between its monthly event counts and Satoshi's ({w[0]} to {w[1]}, {a['n_window']} events); p = {a['p']:.3g}, the share of "
           f"{a['pop_n']:,} accounts of the same source ({a['population_label']}) with 0.5-2x its events whose r is as low or lower; raw LR {a['lr_raw']:.3g} "
           f"(planted time-budget calibration, SBB-capped), {F:.3g} after damping" + ("" if F > 1 + 1e-9 else "; not complementary, so no support (the family can only raise a score)"))
    return [{"channel": "activity", "controllable": True, "direction": "for" if F > 1 + 1e-9 else "neutral", "log10_lr": round(l10(F), 3), "raw_lr": round(float(a["lr_raw"]), 4),
             "title": TITLE["act"], "detail": det, "source": "analysis/scripts/241_activity.py; analysis/results/activity/calibration.json", "r": round(a["r"], 4), "p": round(a["p"], 5),
             "pop_n": a["pop_n"], "lr_damped": round(F, 4), "population_source": a["population_source"], "window": w}]


def act_tests(e, ctx):
    a = act_of(e, ctx["act"]); cal = ctx["act"]["cal"]["sources"]; name = "Activity vs Satoshi (241, time budget)"
    late = []
    for m, d in late_of(a, ctx["act"]):
        site = "Reddit" if m.startswith("reddit|") else "Hacker News"
        if d.get("r_extended") is not None:
            late.append({"name": f"Activity, {site} extended window Aug 2008 - Apr 2011 (248)", "result": f"r {d['r_extended']:+.3f}, p {d['p_extended']:.3g} among {d['pop_extended']:,} accounts with 0.5-2x its {d['n_extended']:,} comments",
                         "calibration": "description only: raw monthly counts from the 2005-14 dumps; the primary statistic stays Nov 2008 - Dec 2010", "verdict": "description only"})
        if d.get("after_vs_window") is not None:
            pre = (f"; against Jan 2006 - Oct 2008 {d['after_vs_pre']:.2f}x (share as high {d['after_vs_pre_pctl_ge']:.2f})" if d.get("after_vs_pre") is not None and d.get("after_vs_pre_pctl_ge") is not None else "; too few comments before Nov 2008 for the pre-paper ratio")
            late.append({"name": f"Activity after Satoshi left, {site} 2011-14 (248)", "result": f"{d['n_2011_14']:,} comments in 2011-14; monthly rate {d['after_vs_window']:.2f}x its Nov 2008 - Dec 2010 rate (share of {d['after_pop']:,} size-matched accounts as high or higher {d['after_vs_window_pctl_ge']:.2f})"
                         + pre + f"; return after the exit (Jan-Jun 2011 at least twice the 2010 rate): {'yes' if d['return_flag'] else 'no'} (base rate {100 * d['return_flag_rate_pop']:.1f} %)",
                         "calibration": "description only (controllable; never evidence for or against)", "verdict": "description only"})
    if not a: return [{"name": name, "result": "not testable: no dated posts in a held source", "calibration": CAL["activity"], "verdict": "not testable"}]
    if not a.get("testable"): return [{"name": name, "result": "not testable: " + str(a.get("reason")), "calibration": CAL["activity"], "verdict": "not testable"}] + late
    F = act_factor(a, SETTINGS["main"]); src = cal.get(a["population_source"], {})
    rows = [{"name": name, "result": f"r {a['r']:+.3f}, p {a['p']:.3g} among {a['pop_n']:,} size-matched accounts ({a['population_source']}, {a['window'][0]} to {a['window'][1]}); raw LR {a['lr_raw']:.3g}, damped {F:.3g}",
             "calibration": CAL["activity"] + f"; planted accounts of this source reach p <= 0.05 in {100 * src.get('planted_recovery_p05', 0):.1f} % of draws (5 % under the null)",
             "verdict": "for (weak)" if F > 1 + 1e-9 else "neutral"}]
    if a.get("r_weekly_hp") is not None:
        rows.append({"name": "Activity, high-passed weekly r (214 method)", "result": f"r {a['r_weekly_hp']:+.3f} (13-week moving average removed from both series)", "calibration": "description only; no population calibration", "verdict": "description only"})
    if a.get("r_extended") is not None:
        rows.append({"name": "Activity, extended window Aug 2008 - Apr 2011", "result": f"r {a['r_extended']:+.3f}", "calibration": "description only", "verdict": "description only"})
    d = a.get("deep_dive_protocol")
    if d: rows.append({"name": "Activity, deep-dive protocol (qb_activity.py)", "result": f"r {d['r']:+.3f}, percentile {100 * d['p']:.1f} among {d['population']:,} Slashdot accounts with >= 100 comments in 2005-07",
                       "calibration": "description only: Aug 2008 - Apr 2011, Satoshi series including mails he received; superseded by the unified test above", "verdict": "description only"})
    x = a.get("slashdot_extra")
    if x:
        rows.append({"name": "v0.1 API identifiers before Nov 2008 (qb_ids.py method)", "result": f"{x['api_ids_distinct']} distinct identifiers; IDF score rank {x['api_idf_rank']:,} of {x['api_band']:,} length-matched Slashdot accounts",
                     "calibration": "description only: knowledge is already counted by the knowledge family; absence is never counted against", "verdict": "description only"})
        if x.get("double_space_pctl") is not None:
            rows.append({"name": "Double spacing after a sentence end before 2009", "result": f"share {x['double_space_share']:.2f}, percentile {100 * x['double_space_pctl']:.0f} of {x['double_space_band']:,} length-matched Slashdot accounts",
                         "calibration": "description only: controllable habit, never evidence", "verdict": "description only"})
    return rows + late


def named_full_fit(rec):
    """NAMED_FULL=1 (298): radar axes of a named entry from its own family items and member units (named_items.json 'entries'), plus fit_status"""
    nf = NF["entries"].get(rec["id"])
    if nf is None: return
    rec["fit_status"] = nf["status"]
    if nf["kind"] == "group": rec["fit"] = None; return
    fit = dict(rec.get("fit") or {a: None for a in AX})
    for a in ("prose", "knowledge", "timing", "code"): fit[a] = nf["axes"].get(a)
    if fit.get("hard_trace") is None: fit["hard_trace"] = nf["axes"].get("hard_trace")
    rec["fit"] = fit


def record(e, i, ctx):
    rec = record_core(e, i, ctx); a = act_of(e, ctx["act"])
    rec["tests"] = list(rec.get("tests") or []) + act_tests(e, ctx) + tz_tests(e, rec, ctx)
    if NAMED_FULL and rec.get("named"): named_full_fit(rec)
    if rec.get("fit") is not None: rec["fit"]["activity"] = round(max(0.0, min(1.0, l10(act_factor(a, SETTINGS["main"])) / 2)), 3) if a and a.get("testable") else None
    if a and a.get("topical_coupling") and rec.get("named"): rec["description"] = list(rec.get("description") or []) + ["Activity (description only, not evidence): " + a["topical_coupling"] + "."]
    return rec


def record_core(e, i, ctx):
    det, priv, us, cmap = ctx["det"], ctx["priv"], ctx["us"], ctx["cmap"]; s = e["src"]; main = e["lg"]["main"]
    rec = {"rank": i + 1, "id": e["id"]}
    common = {"log10_lr": round(main, 3), "lr": float(f"{10 ** main:.4g}"), "posterior": e["post"]["main"], "share_listed": (e["post"]["main"] / ctx["s100"]) if i < 100 else None,
              "sensitivity": {k: e["post"][k] for k in SETTINGS if k != "main"}, "sensitivity_log10_lr": {k: round(e["lg"][k], 3) for k in SETTINGS if k != "main"},
              "universe_rank": rank_in_universe(main, us["top50000_idio"], us["n_gt1"]["Q0.8_idio"]), "beyond_top100": i >= 100}
    if s["type"] == "fusion":
        u = s["unit"]; t = us["units_top"][u]; r = ctx["RI_by"].get(u) or ctx["R215"].get(u) or {}; items = r.get("evidence", [])
        h = priv["leads"].get(u, {}); pub = h.get("public", {}); code = cmap[u]; pre = u.split("|", 1)[0]; words = t["words"]
        fams = [TITLE[f].lower() for f in ("addr", "prose", "idio", "know", "timing", "clock") if t["LR_eff"].get(f, 1) > 1 + 1e-9]
        venue = pub.get("venue", VENUE.get(pre, pre)); period = pub.get("period", PERIOD.get(pre, ""))
        summ = pub.get("summary") or (f"A {venue.lower()} ({period}{', about ' + format(round(words, -3), ',') + ' words in the store' if words >= 1000 else ''}) that entered through the "
                                       f"project's own population screens, not through any public proposal. Its log10 LR of {main:.2f} rests on {', '.join(fams) or 'no family'}. "
                                       + ("The posting-host item is the only physical trace; it is presence-only and years older than Satoshi's node for most of the pool. " if t["LR_eff"]["addr"] > 1 else
                                          "Every family that carries it is either controllable (damped by the disguise mixture) or a topic count; none is hard-to-fake evidence of authorship. ")
                                       + "Status OPEN under the obfuscation rule: a weak lead in a reading list, not a candidate.")
        ev = ledger_fusion(t, items) + act_evidence(e, ctx)
        desc = pub.get("description", []) + ([f"Data quantity (description only): about {words:,} words in the store; a topic count in so short a text is fragile (the fusion notes found keyword spam among such units under the stress-test bound)."]
                                              if 0 < words < 1000 and t["LR_eff"]["know"] > 1 else [])
        rec.update({"display_name": f"Lead {code}", "codename": code, "named": False, "kind": "screen_lead",
                    "proposed_by": [{"who": "this project's own screens", "year": 2026, "source": "analysis/results/fusion/ranking.json (215) and ranking_idio.json (227)"}],
                    "tagline": f"Lead {code}: {venue}" + (f", {pub['profile']}" if pub.get("profile") else ""), "status": pub.get("status", "OPEN"),
                    "status_reason": pub.get("status_reason", "Nothing he could not control excludes or confirms this account; it is ranked only by calibrated weak channels."),
                    **common, "fit": axes(t["LR_eff"], True), "context": {"precursor": False, "precursor_work": None, "opportunity_note": "no alibi, death, custody or court item known",
                    "opportunity_factor_full": 1.0}, "evidence": ev, "tests": tests_fusion(items) + pub.get("tests", []), "summary": summ,
                    "for": pub.get("for", [x["title"] + f" (log10 {x['log10_lr']:+.2f})" for x in ev if x["log10_lr"] > 0]),
                    "against": pub.get("against", ["No hard evidence against (no alibi, court finding, dated artefact or death / custody item is known)."]),
                    "description": desc, "key_dates": pub.get("key_dates", []), "score_source": "fusion unit (215; prose rank-calibrated, idiolect inside)",
                    "_private": {"unit": u, "display_name": h.get("private", {}).get("display_name", u.split("|", 1)[1]), "evidence_raw": items, "notes": h.get("private", {}).get("notes", "")}})
        return rec
    c = e["det"]
    rec.update({"display_name": c["display_name"], "named": True, "kind": c["kind"], "proposed_by": c.get("proposed_by", []), "tagline": c.get("tagline", ""),
                "status": c.get("status", "OPEN"), "status_reason": c.get("status_reason", "")})
    ev = list(c.get("evidence_extra", [])); fit = None
    ctxf = {"precursor": False, "precursor_work": None, "opportunity_note": "no physical exclusion item", "opportunity_factor_full": 1.0}
    if s["type"] == "named217":
        slug = s["slug"]; nc = ctx["NC"][slug]; e2, F = ledger_named(slug, ctx); ev = e2 + ev
        prec = [it for it in nc.get("items", []) if it.get("scenario") == "precursor"]
        if prec: ctxf.update({"precursor": True, "precursor_work": prec[0]["why"], "precursor_log10_at_PI0.2": round(e["lg"]["PI0.2"] - main, 3)})
        soft = [it for it in nc.get("items", []) if is_soft(it)]; hard_neg = [it for it in nc.get("items", []) if it["family"] in ("other", "alibi") and "lr" in it and float(it["lr"]) < 1 and not is_soft(it)]
        al = ctx["by217"][""][slug]["LR_alibi"]
        notes = [f"{it['why']} (LR {it['lr']}; sensitivity only: opp_full)" for it in soft] + [f"{it['why']} (LR {it['lr']}; counted)" for it in hard_neg]
        if al < 1: notes.append("Finney's 18 Apr 2009 race alibi (LR 0.1 as sole operator; counted)")
        ctxf.update({"opportunity_note": "; ".join(notes) or "no physical exclusion item", "opportunity_factor_full": round(soft_factor(nc) * al, 4)})
        code = [it for it in nc.get("items", []) if it["family"] == "code"]
        hard = max([item_lr217(it) for it in nc.get("items", []) if it["family"] == "other" and it.get("scenario") != "name" and (item_lr217(it) or 0) > 1] + [1.0])
        fit = axes(F, bool(ctx["by217"][""][slug]["members_found"]), max(float(code[0]["lr"]), 1.0) if code else None, hard)
    elif s["type"] == "raw":
        F = {f: eff_family(f, v, 0.8) for f, v in s["raw"].items()}
        for f, L in F.items():
            if abs(L - 1) < 1e-9: continue
            ev.insert(0, {"channel": CHANNEL[f][0], "controllable": CHANNEL[f][1], "direction": "for" if L > 1 else "against", "log10_lr": round(l10(L), 3), "raw_lr": s["raw"][f],
                          "title": TITLE[f], "detail": s.get("why", {}).get(f, f"raw LR {fmt(s['raw'][f])}"), "source": s.get("source", "")})
        fit = axes(F, True)
    elif c["kind"] != "group":
        fit = {a: None for a in AX}
        if s.get("soft_log10"): ctxf.update({"opportunity_note": "died in 2013, before the 7 Mar 2014 post: 2014 conditional (LR 0.5; sensitivity only: opp_full)", "opportunity_factor_full": 0.5})
    ev += act_evidence(e, ctx)
    tot = sum(x["log10_lr"] for x in ev if x.get("counts", True))
    if abs(tot - main) > 0.02: ev.append({"channel": "note", "controllable": False, "direction": "neutral", "log10_lr": 0.0, "counts": False, "title": "Ledger note",
                                          "detail": f"the listed items sum to {tot:.2f}; the remainder {main - tot:+.2f} comes from items not itemised here", "source": ""})
    rec.update({**common, "fit": fit, "context": None if c["kind"] == "group" else ctxf, "evidence": ev, "tests": c.get("tests", []), "summary": c.get("summary", ""),
                "for": c.get("for", []), "against": c.get("against", []), "description": c.get("description", []), "key_dates": c.get("key_dates", []),
                "score_source": c["score"].get("label", s["type"])})
    if c.get("unscored"): rec["unscored"] = True; rec["universe_rank"] = None
    return rec


def meta_block(ctx, recs):
    det = ctx["det"]; us = ctx["us"]; pn = ctx["p_none"]; top = recs[0]; h = us["hist"]
    best_f = max((r for r in recs if r["kind"] == "screen_lead"), key=lambda r: r["log10_lr"])
    best_n = max((r for r in recs if r["named"] and r["kind"] != "group"), key=lambda r: r["posterior"])
    old = sorted(ctx["entries"], key=lambda e: -e["post"]["23nov_main"])
    old5 = [{"name": (e["det"]["display_name"] if e["det"] else "a screen lead"), "log10_lr": round(e["lg"]["23nov_main"], 3), "posterior": e["post"]["23nov_main"]} for e in old[:5]]
    pre_old = {"log10_lr": round(l10(precursor_lr(0.2)), 3), "posterior_each": ctx["pre_post"]["23nov_main"]}
    old5_note = (f"Old top 5 (23 Nov main, PI 0.2; the list then also held the 14 never-proposed precursor authors, each tied with Chaum at log10 {pre_old['log10_lr']}): "
                 + ", ".join(f"{x['name']} {x['log10_lr']:.2f} ({100 * x['posterior']:.2f} %)" for x in old5) + ". New top 5 (own-analysis main): "
                 + ", ".join(f"{r['display_name']} {r['log10_lr']:.2f} ({100 * r['posterior']:.3f} %)" for r in recs[:5]) + ".")
    wc = ("On 26 Nov the user judged that the published ranking gave too much weight to the precursor assumption and to opportunity, and asked for more weight on "
          "the project's own analysis. The main score was changed accordingly, using only numbers already produced by 215, 217 and 227: (1) PI = 0, so the "
          "precursor scenario, an external assumption rather than a measurement, no longer enters the main score (PI 0.05, 0.2 and 0.5 remain as columns); (2) the "
          "calibrated idiolect-variant family of 227 counts in the main score for universe units and named candidates (column no_idio without it); (3) the soft "
          "opportunity items, i.e. the 2014 death / custody conditional and Dorsey's second-hand activity pairs, are set to LR 1 (column opp_full with the old factors), "
          "while the hard items stay: the court finding against Wright (0.01), unsigned claims (0.1) and Finney's race alibi (0.1); (4) the 14 precursor-slot authors "
          "nobody publicly proposed were removed from the list, because they had been listed only because of the precursor prior; (5) the radar axes now show only the "
          "project's own channels. Q 0.8 and W 0.5 are unchanged, and the exact 23 Nov setting is kept as the column 23nov_main, which still reproduces 217. "
          + old5_note + " The effect: the best posterior falls from 0.50 % to " + f"{100 * top['posterior']:.3f} %" + ", the top of the list passes from precursor authors to accounts "
          "found by the project's own screens, and P(none) barely moves (" + f"{pn['23nov_main']:.3f} -> {pn['main']:.3f}" + "). Neither weighting identifies anyone.")
    A = ctx["act"]; AM = A["cal"]["meta"]; acs = A["cal"]["sources"]; e0 = ctx["e0"]
    noact = sorted(ctx["entries"], key=lambda e: (-e["post"]["no_activity"], -e["lg"]["no_activity"]))[:10]; ids_old = {id(e): i + 1 for i, e in enumerate(noact)}
    lst = {id(e): r for e, r in zip(ctx["listed"], recs)}
    act_rows = [r for r in recs if any(x.get("channel") == "activity" for x in r["evidence"])]
    rec_pool = sum(v["planted_recovery_p05"] * v["planted_n"] for v in acs.values()) / max(1, sum(v["planted_n"] for v in acs.values()))
    ac = ("Input change 11 (26 Nov, user decision after the deep dive on lead L-591): the activity family of 241 counts in the main score. For every entry with >= 5 dated "
          "events in a held source in Nov 2008 - Dec 2010, the Pearson r between its monthly counts and Satoshi's is ranked against the accounts of the same source with "
          "0.5-2x its events; the raw LR comes from a planted time-budget model, and as a controllable channel it enters damped (Q 0.8) and raise-only. The universe sum "
          f"and the unnamed precursor slots are multiplied by E0 = {e0['main']:.5f}. Of the {len(recs)} listed entries, {len(act_rows)} are testable, and "
          f"{sum(1 for r in act_rows if any(x.get('channel') == 'activity' and x['log10_lr'] > 0 for x in r['evidence']))} gain from it. Planted accounts reach p <= 0.05 in "
          f"{100 * rec_pool:.1f} % of draws (5 % under the null), so the family is weak by construction. P(none) {pn['no_activity']:.4f} -> {pn['main']:.4f}. Top 10 without it (column no_activity): "
          + ", ".join((lst[id(e)]["display_name"] if id(e) in lst else "an unlisted unit") + f" {e['lg']['no_activity']:.2f}" for e in noact) + ".")
    ic = list(det["_input_changes"])
    if not any(int(x.get("n", 0)) == 11 for x in ic):
        ic.append({"n": 11, "change": "Activity family (241): time-budget test against Satoshi's monthly activity, counted in the main score as a controllable family",
                   "detail": f"r of monthly counts Nov 2008 - Dec 2010 against size-matched accounts of the same source; raw LR from a planted thinning model (a ~ U(0,1), "
                             f"c' = Binomial(c, 1 - a S_m / max S)), non-increasing, SBB-capped; damped max(1, 0.2 LR + 0.8); S_universe and the unnamed precursor slots x E0 "
                             f"{e0['main']:.5f}; columns no_activity and activity_undamped; 23nov_main unchanged",
                   "why": "user decision 26 Nov: the deep dive on lead L-591 found its activity running against Satoshi's (1.5th percentile); the same test is applied to every listed entry so that no lead is treated differently"})
    chans = list(det["meta"]["channels"])
    if not any(c.get("id") == "activity" for c in chans):
        chans.append({"id": "activity", "label": "Activity vs Satoshi (time budget)", "controllable": True,
                      "description": "Monthly posting activity running against Satoshi's own activity, Nov 2008 - Dec 2010 (241): r against size-matched accounts of the same source, "
                                     "LR from a planted time-budget model; activity is controllable, so it is damped by Q and can only raise a score."})
    best_ch = ", ".join(x["title"].split(" (")[0].lower() for x in top["evidence"] if x.get("counts", True) and x["log10_lr"] > 0) or "no family"
    m = {"generated": LIVE.get("date", "2026-11-26"), "model": "fusion v2 (215/217) + rank-calibrated prose over 1,247,682 accounts (295; idiolect inside) + v87 input fixes and nntp/mail merge (297) + named full rating (298) + activity family (241) + publication merge 240, own-analysis weighting", "weighting": "own-analysis + activity",
         "universe_size": M, "prior_in_data": BASE["C"], "p_none": pn["main"], "p_none_23nov_main": pn["23nov_main"],
         "p_none_no_activity": pn["no_activity"],
         "settings": {"PI": 0.0, "Q": 0.8, "W": 0.5, "EPS": 1e-5, "NPRE": 20, "NNAME": 3, "C": 0.5, "XI": 0.5, "idio_family": True, "soft_opportunity_items": "LR 1",
                      "activity_family": f"241, damped by Q, raise-only; S_universe and unnamed precursor slots x E0 {e0['main']:.5f}",
                      "hard_items": "court 0.01, unsigned claim 0.1, Finney race 0.1 (sole operator)"},
         "sensitivity_settings": {k: {**v, "label": SETTING_LABEL[k]} for k, v in SETTINGS.items()},
         "n_listed": 100, "n_entries": len(recs), "n_beyond_top100": sum(1 for r in recs if r["beyond_top100"]),
         "headline": f"Nobody is identified: weighting the project's own analysis, the best posterior is {100 * top['posterior']:.3f} % ({top['display_name']}, a screen lead), the best publicly proposed candidate is {best_n['display_name']} at {100 * best_n['posterior']:.4f} %, and the model gives {100 * pn['main']:.0f} % to Satoshi being none of the {M:,} identities.",
         "key_numbers": [
             {"label": "Universe", "value": f"{M:,} identities", "note": "every author of the project's text store (Usenet, mailing lists, Slashdot, Reddit, HN, Stack Overflow, verifier and timing pools) plus linked persons; Satoshi's own accounts removed"},
             {"label": "P(Satoshi is none of them)", "value": f"{pn['main']:.3f}", "note": f"prior 0.5; 23 Nov main setting {pn['23nov_main']:.3f}; range over all columns {min(pn.values()):.3f}-{max(pn.values()):.3f}"},
             {"label": "Best posterior", "value": f"{100 * top['posterior']:.3f} %", "note": f"{top['display_name']}, log10 LR {top['log10_lr']:.2f}: {best_ch}, all weak channels"},
             {"label": "Best publicly proposed candidate", "value": f"{100 * best_n['posterior']:.4f} %", "note": f"{best_n['display_name']}, log10 LR {best_n['log10_lr']:.2f}, universe rank {best_n['universe_rank']['rank']} (23 Nov main with the precursor prior: 0.50 %)"},
             {"label": "Best LR vs even odds", "value": f"LR {10 ** best_f['log10_lr']:,.0f} (log10 {best_f['log10_lr']:.2f})", "note": f"even odds alone would need LR about {M:,} (C = 0.5), i.e. {M / 10 ** best_f['log10_lr']:,.0f} times more"},
             {"label": "Identifiability", "value": "0.1-0.5 % rank 1", "note": "a planted true author with the model's own same-person evidence ranks first in 0.09-0.54 % of 20,000 draws per setting, top 1,000 in 1.6-22 % (research/fusion_2026-11-22.md section 4)"},
             {"label": "Units with any evidence", "value": f"{us['n_gt1']['Q0.8_idio']:,}", "note": "LR > 1 in at least one family (main setting)"},
             {"label": "Listed top 100", "value": f"{100 * ctx['s100']:.2f} % of all probability", "note": "share_listed renormalises the posterior over these 100"},
             {"label": "Activity family", "value": f"{len(act_rows)} of {len(recs)} entries testable", "note": f"planted recovery at p <= 0.05: {100 * rec_pool:.1f} % (5 % under the null); universe correction E0 {e0['main']:.4f}; P(none) without it {pn['no_activity']:.3f}"}],
         "weighting_change": wc, "activity_change": ac, "old_top5_23nov": old5,
         "activity": {"script": "analysis/scripts/241_activity.py", "window": AM["window"], "extended": AM["extended"], "E0": {k: v for k, v in AM["E0"].items() if k != "families"},
                      "E0_by_family": {f: {k: v for k, v in d.items()} for f, d in AM["E0"]["families"].items()}, "planted_recovery_p05_pooled": rec_pool,
                      "sources": {k: {"label": v["label"], "window": v["window"], "testable_accounts": v["testable_accounts"], "planted_recovery_p05": v["planted_recovery_p05"],
                                      "pooled_curve": v["pooled_curve"]} for k, v in acs.items()}, "p_bins": AM["p_bins"],
                      "testable_entries_all": AM["testable"], "entries_all": AM["entries"], "testable_listed": len(act_rows), "runtime_s": AM["runtime_s"]},
         "precursor_authors_removed": {"note": f"14 precursor-slot authors who were never publicly proposed were listed until 26 Nov only because of the precursor prior; each scores log10 {pre_old['log10_lr']} (posterior {100 * pre_old['posterior_each']:.2f} % each) at PI 0.2 and exactly LR 1 at PI 0. They stay in the denominator of the PI columns.",
                                       "authors": det.get("precursor_authors_removed", []), "log10_lr_at_PI0.2": pre_old["log10_lr"], "posterior_each_at_23nov_main": pre_old["posterior_each"]},
         "fit_axes": {"prose": "rank-calibrated writing match (idiolect included) and habit markers, clip(log10 LR_eff / 2)",
                      "knowledge": "domain knowledge in pre-2009 text (no precursor term), clip(log10 LR_eff / 2)", "timing": "timing and clock families, clip(log10 (LR_timing LR_clock) / 2)",
                      "code": "robust code view (150), clip(log10 raw LR / 2); null if not tested", "hard_trace": "posting host / positive dated artefact, clip(log10 LR / 3)",
                      "activity": "activity family (241), clip(log10 LR_eff / 2) of the damped factor; null if not testable",
                      "null": "prose and timing are null for named entries with no account in the universe"},
         "channels": chans, "nulls": det["meta"]["nulls"], "disclaimer": det["meta"]["disclaimer"],
         "sensitivity_table": {"reported_23nov": det["meta"]["sensitivity_table_reported"], "recomputed": [
             {"setting": k, "label": SETTING_LABEL[k], "p_none": pn[k],
              "best": max(recs, key=lambda r: r["posterior"] if k == "main" else r["sensitivity"][k])["display_name"],
              "best_posterior": max((r["posterior"] if k == "main" else r["sensitivity"][k]) for r in recs),
              "best_named": max((r for r in recs if r["named"] and r["kind"] != "group"), key=lambda r: r["posterior"] if k == "main" else r["sensitivity"][k])["display_name"]} for k in SETTINGS]},
         "lr_histogram": {"scope": f"all {M:,} universe units (v87 universe after the 297 merge, 1 Dec 2026), log10 LR at Q 0.8", "edges_log10": h["idio"]["edges"], "counts_main": h["idio"]["counts"],
                          "counts_no_idio": h["no_idio"]["counts"], "note": "main = with the idiolect family, without the activity family (its universe effect is the factor E0); bin [-1e-9, 1e-9) holds the units with no evidence (LR = 1); named candidates are not units and are not counted; the last edge is open"},
         "self_checks": ctx["checks"], "input_changes": ic, "codename_policy": det["meta"]["codename_policy"]}
    return m



def leak_terms(ctx):
    """every string that could identify a codenamed lead: unit ids, handles, uid numbers, e-mail addresses, linked accounts, hand-entered private terms"""
    terms = set()
    for u in ctx["cmap"]:
        k = u.split("|", 1)[1]; terms.add(u.lower()); terms.add(k.lower())
        if ":" in k and u.startswith(("slashdot|", "so|")):
            uid, nm = k.split(":", 1); terms.add(nm.lower()); terms.add(f"{uid}:"); terms.add(f"uid {uid}")
        if u.startswith("person|"):
            for m in ctx["persons"].get(k, []): mk = m.split("|", 1)[1].lower(); terms.add(mk); terms.update(x for x in re.split(r"[\s@]+", mk) if len(x) >= 5)
            terms.update(x for x in k.split("_")[1:] if len(x) >= 5)            # surname-like tokens (first names are too common to test)
        if "@" in k: loc, dom = k.lower().split("@", 1); terms.add(loc); terms.add(dom)
    for u, h in ctx["priv"]["leads"].items(): terms.update(t.lower() for t in h.get("private", {}).get("terms", []))
    stop = {x.lower() for x in ctx["priv"].get("leak_check_allow", [])}
    return {t for t in terms if len(t) >= 4 and t not in stop}


def leak_check(pub_obj, ctx):
    bad = []
    code_recs = [r for r in pub_obj["candidates"] if not r["named"]]
    txt_all = json.dumps(pub_obj, ensure_ascii=False).lower(); txt_codes = json.dumps(code_recs, ensure_ascii=False).lower()
    for t in leak_terms(ctx):
        m = re.search(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", txt_all)
        if m: bad.append(f"{t!r} in ...{txt_all[max(0, m.start() - 60):m.end() + 30]}...")
    for pat in (r"https?://", r"www\.", r"[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}"):
        if re.search(pat, txt_codes): bad.append(f"pattern {pat} in a codenamed entry")
    if re.search(r"[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}", txt_all): bad.append("an e-mail address somewhere in the public file")
    return bad


QUARTERS = [(y, q) for y in (2008, 2009, 2010) for q in (1, 2, 3, 4) if (y, q) >= (2008, 4)]
MONTHS_X = [f"{y}-{m:02d}" for y in range(2008, 2012) for m in range(1, 13) if "2008-08" <= f"{y}-{m:02d}" <= "2011-04"]


def quarterly3(a):
    """window quarters at 3 levels: 0 none, 1 below the entry's own median non-zero quarter, 2 at or above; null where the source holds no month of the quarter"""
    mon = a.get("monthly") or {}; c0, c1 = (a.get("monthly_coverage") or [None, None]); vals = []
    for y, q in QUARTERS:
        ms = [m for m in (f"{y}-{3 * (q - 1) + k:02d}" for k in (1, 2, 3)) if c0 and c0 <= m <= c1]
        vals.append(sum(mon.get(m, 0) for m in ms) if ms else None)
    nz = [v for v in vals if v]; med = float(sorted(nz)[len(nz) // 2] if len(nz) % 2 else (sorted(nz)[len(nz) // 2 - 1] + sorted(nz)[len(nz) // 2]) / 2) if nz else 0.0
    return [None if v is None else (0 if v == 0 else (1 if v < med else 2)) for v in vals]


def activity_objects(ctx, recs):
    """docs/data/activity.* : public (codenamed leads at quarterly 3-level resolution only) and private (full resolution for everyone)"""
    A = ctx["act"]; AM = A["cal"]["meta"]; sat = A["sat"]; acs = A["cal"]["sources"]
    rec_pool = sum(v["planted_recovery_p05"] * v["planted_n"] for v in acs.values()) / max(1, sum(v["planted_n"] for v in acs.values()))
    meta = {"window": ["2008-11-01", "2010-12-31"], "extended": ["2008-08-01", "2011-04-30"], "months": MONTHS_X, "quarters": [f"{y}Q{q}" for y, q in QUARTERS],
            "method": ("Satoshi's series counts the events he sent (forum posts, list e-mails, private e-mails, SVN commits), one per minute. For each entry with at least 5 dated "
                       "events in a held source in Nov 2008 - Dec 2010 (wiki: Jan 2009 - Oct 2010), the Pearson r between its monthly counts and Satoshi's is ranked against the "
                       "accounts of the same source with 0.5-2x its events (p = share with r as low or lower). Negative r is complementary: the entry posted less when Satoshi "
                       "worked more, as a time budget would predict. The raw LR comes from a planted model in which each population account is thinned month by month by a "
                       "random share of Satoshi's relative workload; it is the planted / population density at the entry's p, non-increasing and capped at the Sellke-Bayarri-"
                       "Berger bound. Activity is controllable, so the family enters damped, max(1, 0.2 LR + 0.8), and can only raise a score; co-active entries (r > 0, e.g. "
                       "people posting in Bitcoin venues for topical reasons) get LR 1. Calendars show all held dated posts; r uses the population source only."),
            "calibration": {"planted_recovery_p05": round(rec_pool, 4), "e0_damped": round(ctx["e0"]["main"], 6), "e0_undamped": round(AM["E0"]["undamped"], 6),
                            "by_source": {k: {"label": v["label"], "planted_recovery_p05": round(v["planted_recovery_p05"], 4), "testable_accounts": v["testable_accounts"],
                                              "lr_curve": v["pooled_curve"]} for k, v in acs.items()}, "p_bins": AM["p_bins"]},
            "levels_note": "public build: codenamed leads at quarterly 3-level resolution (privacy: a finer posting-time series could be matched back to the account in public dumps)",
            "generated": LIVE.get("date", "2026-11-26"), "script": "analysis/scripts/241_activity.py"}
    S = {"daily": sat["daily"], "monthly": sat["monthly"], "n_events": sat["n_events"], "n_window": sat["n_window"], "definition": sat["definition"]}
    pub = {"meta": meta, "satoshi": S, "candidates": {}}; prv = {"meta": {**meta, "levels_note": "private build: full resolution for every entry (LOCAL ONLY)", "private": True}, "satoshi": S, "candidates": {}}
    for e, r in zip(ctx["listed"], recs):
        a = act_of(e, A)
        for full, out in ((False, pub), (True, prv)):
            o = {"rank": r["rank"], "testable": bool(a and a.get("testable"))}
            if not a: o.update({"reason": "no dated posts in a held source", "resolution": None}); out["candidates"][r["id"]] = o; continue
            if not o["testable"]: o["reason"] = a.get("reason")
            o.update({"source": a.get("population_label"), "source_id": a.get("population_source"), "window": a.get("window"), "n_window": a.get("n_window")})
            if o["testable"]:
                o.update({"r": round(a["r"], 4), "p": round(a["p"], 5), "pop_n": a["pop_n"], "lr_raw": round(a["lr_raw"], 4), "lr_damped": round(act_factor(a, SETTINGS["main"]), 4),
                          "lr_undamped": round(a["lr_undamped"], 4), "r_weekly_hp": None if a.get("r_weekly_hp") is None else round(a["r_weekly_hp"], 4),
                          "r_extended": None if a.get("r_extended") is None else round(a["r_extended"], 4)})
            if a.get("topical_coupling"): o["note"] = a["topical_coupling"]
            o["quarterly3"] = quarterly3(a) if a.get("monthly") is not None else None
            if full or r["named"]:
                o.update({"resolution": "daily" if a.get("daily") else ("monthly" if a.get("monthly") else None), "monthly": a.get("monthly", {}), "monthly_coverage": a.get("monthly_coverage"),
                          "daily": a.get("daily", {}), "years": a.get("years", {})})
                lt = late_of(a, A)
                if lt:                                                         # 248: Reddit / HN 2005-14 calendars (monthly and yearly) of the member accounts
                    o["late_reddit_hn"] = {m.split("|", 1)[0] + ("" if len(lt) == 1 else f"_{j}"): {"monthly": d["monthly"], "years": d["years"], "coverage": ["2005-12", "2014-12"]} for j, (m, d) in enumerate(lt)}
            else: o["resolution"] = "quarterly3" if o["quarterly3"] is not None else None
            out["candidates"][r["id"]] = o
    return pub, prv


# 2 Dec 2026 (user instruction): codenamed leads also publish the zone ESTIMATE (MAP offset, 68 % interval, modes, weekend share, zone difference,
# event count, band masses); the raw hour histogram, weekday grid, offset posterior curve, years and sources stay private
TZ_PUBLIC_CODENAMED = {"rank", "status", "reason", "region_band", "n_events_bin", "r_profile_satoshi", "silent_share", "overlap_bhattacharyya",
                       "map_offset", "map_label", "map_posterior", "interval68", "interval68_width_h", "interval68_mass", "modes", "weekend_share",
                       "zone_difference_h", "n_events", "band_mass"}


def timezone_objects(ctx, recs):
    """docs/data/timezone.* : public (codenamed leads: region band and summary numbers only) and private (full detail)"""
    Z = ctx["tz"]; cal = Z["cal"]; S = Z["sat"]
    meta = {"generated": LIVE.get("date", "2026-11-26"), "script": "analysis/scripts/242_timezone.py",
            "method": ("Every dated event held for the entry (all years, UTC, one per minute; Slashdot dump clock + 11 h with +-1 h added uncertainty) is binned by UTC hour. "
                       "A local-time diurnal template learned from Usenet authors with a stable Date-header zone is shifted by every offset from UTC-12 to UTC+14; the "
                       "multinomial likelihood under a uniform prior gives a posterior over the offset. Reported: the most likely offset, a 68 % interval, the region band, "
                       "the top two modes (a night-owl or shift-work pattern shows as a second mode), and the comparison with Satoshi's 954 sent events: hour-profile r, "
                       "share in his silent window 07-13 UTC, weekend share, zone difference and posterior overlap (Bhattacharyya). The duplicate shifts -12/+12, -11/+13 "
                       "and -10/+14 cannot be told apart by hours; the estimate names UTC+12, UTC+13 and UTC-10. The 68 % interval is circular: it runs eastward from its first "
                       "to its second offset and may wrap past UTC+-12 (interval68_width_h gives its width)."),
            "disclaimer": ("Description only (controllable): posting hours, clocks and time zones can be disguised. This estimate never enters a likelihood ratio, the "
                           "posterior or a status, and a zone different from Satoshi's is not evidence against anyone."),
            "template_source": cal["template_source"], "template_authors": cal["template_authors"], "template_local_hours": cal["template"],
            "calibration": {"bins": cal["bins"], "satoshi_sized": cal["satoshi_sized"], "test_authors": cal["test_authors"], "min_events": cal["min_events"],
                            "likelihood_temperature": cal.get("likelihood_temperature"), "median_signed_error_h": cal.get("median_signed_error_h"), "list_check": cal.get("list_check")},
            "region_bands": {"Americas": [-10, -3], "Europe/Africa": [-2, 3], "Asia-Pacific": [4, 14], "note": "UTC-12 and UTC-11 count as Asia-Pacific (Pacific islands)"},
            "silent_window_utc": [7, 13], "offsets": list(range(-12, 15)),
            "levels_note": "public build: codenamed leads show the zone estimate (most likely offset, 68 % interval, modes, region band, event count) and the summary numbers; their raw hour histogram, weekday grid and offset posterior curve stay private (a time zone is coarse location data about a private person)"}
    pub = {"meta": meta, "satoshi": S, "candidates": {}}; prv = {"meta": {**meta, "private": True, "levels_note": "private build: full detail for every entry (LOCAL ONLY)"}, "satoshi": S, "candidates": {}}
    for e, r in zip(ctx["listed"], recs):
        z = tz_of(e, Z)
        full = {"rank": r["rank"], "status": "no data", "reason": "no dated posts with a reliable time held"} if not z else {"rank": r["rank"], **{k: v for k, v in z.items() if k != "kind"}}
        if z: full["n_events_bin"] = nbin(z.get("n_events", 0))
        prv["candidates"][r["id"]] = full
        if r["named"]: pub["candidates"][r["id"]] = {k: v for k, v in full.items() if k != "sources"}
        else:
            o = {k: v for k, v in full.items() if k in TZ_PUBLIC_CODENAMED and (k not in ("region_band", "map_offset", "map_label", "map_posterior", "interval68", "interval68_width_h", "interval68_mass", "modes", "band_mass", "zone_difference_h") or full.get("status") == "estimated")}
            if "reason" in o: o["reason"] = {"too few events": "fewer than 30 events"}.get(full.get("status"), "no dated posts with a reliable time held")
            pub["candidates"][r["id"]] = o
    return pub, prv


def leak_check_timezone(obj, ctx, recs):
    bad = [b.replace("activity:", "timezone:") for b in leak_check_activity(obj, ctx, recs) if "carries a fine series" not in b]
    for r in recs:
        o = obj["candidates"].get(r["id"], {})
        if not r["named"] and set(o) - TZ_PUBLIC_CODENAMED: bad.append(f"timezone: codenamed {r['id']} carries {sorted(set(o) - TZ_PUBLIC_CODENAMED)}")
    return bad


def leak_check_activity(obj, ctx, recs):
    bad = []; txt = json.dumps(obj, ensure_ascii=False).lower()
    for t in leak_terms(ctx):
        m = re.search(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", txt)
        if m: bad.append(f"activity: {t!r} in ...{txt[max(0, m.start() - 60):m.end() + 30]}...")
    for pat in (r"https?://", r"www\.", r"[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}"):
        if re.search(pat, txt): bad.append(f"activity: pattern {pat}")
    for r in recs:
        o = obj["candidates"].get(r["id"], {})
        if not r["named"] and any(k in o for k in ("monthly", "daily", "years", "monthly_coverage")): bad.append(f"activity: codenamed {r['id']} carries a fine series")
    return bad


def finish(ctx, write):
    recs = [record(e, i, ctx) for i, e in enumerate(ctx["listed"])]
    meta = meta_block(ctx, recs)
    priv_obj = {"meta": {**meta, "private": True, "note": "LOCAL ONLY: real names and handles; never publish or commit"}, "candidates": []}
    pub_obj = {"meta": meta, "candidates": []}
    for r in recs:
        p = dict(r); pr = p.pop("_private", None)
        if pr: p["display_name"] = pr["display_name"]; p["private_unit"] = pr["unit"]; p["private_evidence_raw"] = pr["evidence_raw"]; p["private_notes"] = pr["notes"]
        priv_obj["candidates"].append(p)
        q = dict(r); q.pop("_private", None); pub_obj["candidates"].append(q)
    bad = leak_check(pub_obj, ctx)
    act_pub, act_prv = activity_objects(ctx, recs); bad += leak_check_activity(act_pub, ctx, recs)
    tz_pub, tz_prv = timezone_objects(ctx, recs) if ctx.get("tz") else (None, None)
    if tz_pub: bad += leak_check_timezone(tz_pub, ctx, recs)
    ck = ctx["checks"]
    for c in ck: print(f"self-check {c['setting']:18s} P(none) 217 {c['p_none_217']:.5f} / recomputed {c['p_none_recomputed']:.5f}; top {c['post_217']:.5f} / {c['post_recomputed']:.5f}; "
                       f"max |dlog10| {c.get('max_abs_log10_dev_recombined', c.get('max_abs_log10_dev')):.2e}")
    print(f"activity: E0 {ctx['e0']['main']:.5f}; testable listed {meta['activity']['testable_listed']} of {len(recs)}; P(none) without activity {meta['p_none_no_activity']:.4f}")
    print(f"P(none) main {meta['p_none']:.4f} (23 Nov main {meta['p_none_23nov_main']:.4f}); entries {len(recs)}, named {sum(r['named'] for r in recs)}, codenamed {sum(not r['named'] for r in recs)}")
    for r in recs[:25]: print(f"{r['rank']:4d} {r['id']:28s} {r['display_name'][:34]:34s} log10 {r['log10_lr']:6.2f}  post {r['posterior']:.3e}")
    if bad: print("LEAK CHECK FAILED:"); [print("  ", b) for b in sorted(bad)[:40]]; sys.exit(2)
    print("leak check: clean")
    if not write: return
    RK_OUT.mkdir(parents=True, exist_ok=True); DOCS.mkdir(parents=True, exist_ok=True)
    json.dump(priv_obj, open(RK_OUT / "ranking_private.json", "w"), indent=1, ensure_ascii=False)
    open(DOCS / "candidates.private.js", "w").write("window.SATOSHI_RANKING_PRIVATE = " + json.dumps(priv_obj, ensure_ascii=False) + ";\nwindow.SATOSHI_RANKING = window.SATOSHI_RANKING_PRIVATE;\n")
    json.dump(pub_obj, open(DOCS / "candidates.json", "w"), indent=1, ensure_ascii=False)
    open(DOCS / "candidates.js", "w").write("window.SATOSHI_RANKING = " + json.dumps(pub_obj, ensure_ascii=False) + ";\n")
    json.dump(act_pub, open(DOCS / "activity.json", "w"), ensure_ascii=False)
    open(DOCS / "activity.js", "w").write("window.SATOSHI_ACTIVITY = " + json.dumps(act_pub, ensure_ascii=False) + ";\n")
    open(DOCS / "activity.private.js", "w").write("window.SATOSHI_ACTIVITY_PRIVATE = " + json.dumps(act_prv, ensure_ascii=False) + ";\n")
    if tz_pub:
        json.dump(tz_pub, open(DOCS / "timezone.json", "w"), ensure_ascii=False)
        open(DOCS / "timezone.js", "w").write("window.SATOSHI_TIMEZONE = " + json.dumps(tz_pub, ensure_ascii=False) + ";\n")
        open(DOCS / "timezone.private.js", "w").write("window.SATOSHI_TIMEZONE_PRIVATE = " + json.dumps(tz_prv, ensure_ascii=False) + ";\n"); print("wrote timezone.json / .js / .private.js")
    print("wrote", RK_OUT / "ranking_private.json", DOCS / "candidates.private.js", DOCS / "candidates.json", DOCS / "candidates.js", DOCS / "activity.json", DOCS / "activity.js", DOCS / "activity.private.js")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "stats": stats()
    elif cmd == "check": build(write=False)
    else: build(write=True)
