"""Bayesian synthesis.

Hypotheses: H_c = 'candidate c is (the principal author behind) Satoshi', for every candidate, plus
H_0 = 'someone not on the list'.  Every likelihood ratio is defined relative to H_0, i.e.
LR_c(E) = P(E | H_c) / P(E | Satoshi is a random plausible person from the reference population).
So H_0 has LR = 1 in every lens by construction.

Lenses (treated as approximately conditionally independent; each LR capped to [1/CAP, CAP] and
mixed with a 'robustness' probability d that the lens simply doesn't apply, e.g. deliberate
disguise -> LR_eff = d + (1-d) * LR):
  S  stylometry          (data: 05_stylometry.py, calibration from cross-genre known-author tests)
  M  markers             (double spacing, British spelling;   data: 04_markers.py)
  T  temporal            (candidate's own diurnal profile, or residence offset vs Satoshi's
                          inferred offset; GMX London-clock header; whitepaper PDF offsets)
  C  code style          (agent code-style report; fallback: documented C++/Windows record)
  B  biography/knowledge (explicit expert rubric with sources, see RUBRIC below)
Output: posterior table + sensitivity analyses -> analysis/results/bayes/
"""
import json, sys, math, itertools
from pathlib import Path
from datetime import datetime
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from common import *

CAP = 20.0
RES = ROOT / "analysis/results"

CANDS = ["nick_szabo", "hal_finney", "adam_back", "wei_dai", "len_sassaman", "peter_todd", "craig_wright",
         "dave_kleiman", "paul_le_roux", "dorian_nakamoto", "gavin_andresen", "mike_hearn", "james_a_donald",
         "jed_mccaleb", "ian_grigg", "bram_cohen", "tim_may", "michael_clear", "shinichi_mochizuki", "ross_ulbricht"]

# --- Residence UTC standard offsets 2008-2011 (from research/candidates.json; first listed = main) ---
RESIDENCE = {"nick_szabo": [-5, -8], "hal_finney": [-8], "adam_back": [0, 1], "wei_dai": [-8], "len_sassaman": [1],
             "peter_todd": [-5], "craig_wright": [10], "dave_kleiman": [-5], "paul_le_roux": [8],
             "dorian_nakamoto": [-8], "gavin_andresen": [-5], "mike_hearn": [1], "james_a_donald": [10],
             "jed_mccaleb": [-5, -8], "ian_grigg": [1], "bram_cohen": [-8], "tim_may": [-8], "michael_clear": [0],
             "shinichi_mochizuki": [9], "ross_ulbricht": [-6]}
DST_EU_UK = {0}   # zones whose clock = Europe/London rules (UK, Ireland, Portugal)

# --- Biography / knowledge / alibi rubric: (LR, justification).  Subjective; edit & rerun. ---
RUBRIC = {
    "nick_szabo": [(2.0, "bit gold (1998/2005): closest pre-Bitcoin design incl. PoW chain"),
                   (0.7, "whitepaper cites b-money & hashcash but not bit gold; Satoshi first mentions bit gold Jul 2010")],
    "hal_finney": [(2.0, "RPOW (2004) reusable proof-of-work: directly relevant prior art; C/PGP programmer"),
                   (0.10, "On-chain alibi (verified in our data): Satoshi manually sent 32.51+50 BTC (spending Patoshi coinbase 5326) between blocks 11407 (08:28 PDT) and 11408 (08:55 PDT) on 18 Apr 2009; v0.1 had no RPC/scripting; Finney ran a 10-mile race 08:00-~09:18 (bib 591, photos)"),
                   (0.8, "Public, separate interaction with Satoshi (first tx block 170, own node, e-mails)"),
                   (0.8, "ALS diagnosis Aug 2009, Satoshi's busiest period mid-2010")],
    "adam_back": [(2.0, "hashcash (1997) cited by whitepaper; cypherpunk e-cash expertise"),
                  (0.6, "Satoshi e-mailed Back first (Aug 2008) and learnt of b-money from him: a self-correspondence would have to be staged"),
                  (1.5, "NYT 2026: Back quiet on lists while Satoshi was active, resumed afterwards (circumstantial)")],
    "wei_dai": [(2.0, "b-money (1998) cited by whitepaper; Crypto++ author"),
                (0.15, "Satoshi did not know b-money until Back told him and guessed its date ('2006?'): Dai would know his own proposal")],
    "len_sassaman": [(1.2, "remailer/anonymity expert, PGP/cypherpunk circles"),
                     (1.3, "Satoshi's exit (Apr 2011) precedes Sassaman's death (Jul 2011) - coins unmoved"),
                     (0.8, "no documented e-cash design work")],
    "peter_todd": [(0.4, "aged 23 in 2008, art-school student; no prior e-cash/C++ record before 2010"),
                   (0.6, "interacted publicly with Satoshi as a distinct new user in 2010"),
                   (1.2, "HBO 'Money Electric' (2024) circumstantial argument")],
    "craig_wright": [(0.002, "UK High Court COPA v Wright (2024): not the author; forged documents to support claim")],
    "dave_kleiman": [(1.2, "home-bound after 1995 accident; time available; Windows security MVP"),
                     (0.5, "no record of cryptography / e-cash design work; case rests mainly on Wright's discredited claims")],
    "paul_le_roux": [(0.5, "running a large criminal enterprise 2007-2012 (time/attention); claim rests on unverified leak"),
                     (1.3, "E4M author: strong Windows crypto C/C++ skills")],
    "dorian_nakamoto": [(0.05, "no online footprint in cypherpunk/e-cash circles, consistent denial, language/skill mismatch")],
    "gavin_andresen": [(0.2, "corresponded with Satoshi as a distinct person; took over project"),
                       (0.5, "endorsed Craig Wright in 2016 (Satoshi would know)")],
    "mike_hearn": [(0.2, "corresponded with Satoshi as a distinct person, asked basic questions")],
    "james_a_donald": [(0.2, "first public critic of the whitepaper; argued with Satoshi as a distinct person")],
    "jed_mccaleb": [(0.3, "joined Bitcoin publicly in 2010 as a separate user; Mt.Gox")],
    "ian_grigg": [(0.8, "financial-cryptography expert; no specific link")],
    "bram_cohen": [(0.8, "P2P (BitTorrent) expertise; no specific link; Python rather than Windows C++")],
    "tim_may": [(0.5, "cypherpunk founder but sceptical of Bitcoin; not a C++ programmer")],
    "michael_clear": [(0.3, "aged ~21; explicit denial; story rests on a journalist's guess")],
    "shinichi_mochizuki": [(0.1, "no programming record; Japanese name is the main argument")],
    "ross_ulbricht": [(0.1, "self-described basic PHP skills; no crypto background")],
}

# --- Code style fallback (documented Windows C++ record, research/candidates.json) ---
CODE_FALLBACK = {"strong": 2.0, "some": 1.0, "unknown": 0.7, "none": 0.4}
CODE_RECORD = {"nick_szabo": "none", "hal_finney": "unknown", "adam_back": "some", "wei_dai": "strong", "len_sassaman": "none",
               "peter_todd": "some", "craig_wright": "some", "dave_kleiman": "some", "paul_le_roux": "strong",
               "dorian_nakamoto": "unknown", "gavin_andresen": "some", "mike_hearn": "strong", "james_a_donald": "strong",
               "jed_mccaleb": "some", "ian_grigg": "some", "bram_cohen": "unknown", "tim_may": "none",
               "michael_clear": "some", "shinichi_mochizuki": "none", "ross_ulbricht": "none"}


def cap(x):
    return float(min(CAP, max(1 / CAP, x)))


def robust(lr, d):
    return d + (1 - d) * lr


# ---------------------------------------------------------------- S: stylometry
def lr_stylometry(tag, d=0.25, method="imp_masked"):
    p = RES / "stylometry" / f"stylometry_{tag}.json"
    if not p.exists():
        return {}, {}
    R = json.load(open(p))
    cal = R["calibration_cross_genre"]
    true_ranks = [v[method] for k, v in cal.items() if not k.startswith("satoshi")]
    non_ranks = []
    for k, v in cal.items():
        if "all_ranks" in v:
            true = k.split(":")[0]
            non_ranks += [r for a, r in v["all_ranks"][method].items() if a != true and a != "Q"]
    main = R["main"][method]; hb = method != "delta"
    order = sorted(main, key=lambda k: -main[k] if hb else main[k])
    N = len(order)
    out, info = {}, {}
    # Rule: use PRE-2009 writing where a separate pre-Bitcoin corpus exists (post-2009 writing of people who
    # worked with Satoshi converges on his style -- shown for Hearn: rank 1 post-2010 vs 13 pre-2009).
    PRE = {"mike_hearn": "mike_hearn_pre2009"}
    for c in CANDS:
        ck = PRE.get(c, c)
        if ck not in main:
            continue
        r = order.index(ck) + 1
        # likelihood of the observed rank BIN under 'true author' vs 'non-author', from calibration
        bins = [(1, 1), (2, 3), (4, 8), (9, 10 ** 6)]
        b = next(i for i, (lo, hi) in enumerate(bins) if lo <= r <= hi)
        lo, hi = bins[b]
        pt = (sum(lo <= x <= hi for x in true_ranks) + 0.5) / (len(true_ranks) + 2)
        pn = (sum(lo <= x <= hi for x in non_ranks) + 0.5) / (len(non_ranks) + 2) if non_ranks else (min(hi, N) - lo + 1) / N
        lr = cap(pt / pn)
        out[c] = robust(lr, d)
        info[c] = {"rank": r, "of": N, "p_true_tail": round(pt, 3), "p_non_tail": round(pn, 3), "raw_lr": round(lr, 3)}
    return out, info


# ---------------------------------------------------------------- M: markers
# Habit-change/tool-artifact overrides (documented): Hal Finney's switch from double to single spacing happened
# abruptly in Aug 2007 on the same address and list (100% -> 0%), and his Gmail-sent posts were always single-spaced
# -> most likely a mail-client change, not a typing change; his 2010 BitcoinTalk single spacing is confounded by
# progressing ALS (motor impairment).  So his double-space evidence is treated as weak (h=0.7).
HABIT_OVERRIDE = {"hal_finney": 0.7}


SPELL = json.load(open(RES / "markers" / "spelling_classes.json")) if (RES / "markers" / "spelling_classes.json").exists() else {}


def lr_markers(h=0.3):
    p = RES / "markers" / "markers.json"
    if not p.exists():
        return {}, {}
    R = json.load(open(p))
    bt = [v for k, v in R.items() if k.startswith("bt:")]
    q_ds = np.mean([v["double_space_after_period_prop"] > 0.5 for v in bt if v["double_space_after_period_prop"] is not None])
    q_br = np.mean([v["british_spelling_prop"] >= 0.25 for v in bt if v["british_spelling_prop"] is not None])
    out, info = {}, {}
    for c in CANDS:
        v = R.get(c + "__informal") or R.get(c)
        if not v:
            continue
        lr = 1.0; parts = {}
        base = R.get(c, {})
        if base.get("era_double_space_n", 0) >= 50:
            ds, hh, src = base["era_double_space_prop"], HABIT_OVERRIDE.get(c, h), "2008-11 (fallback 2006-12), ws-preserving venues"
        else:
            ds, hh, src = v.get("double_space_after_period_prop"), 0.5, "lifetime (era data insufficient)"
        if ds is not None and (v.get("double_space_n", 0) >= 50 or base.get("era_double_space_n", 0) >= 50):
            l = ((1 - hh) * ds + hh * q_ds) / q_ds   # P(Satoshi double-spaces | c) / P(.. | population)
            parts["double_space"] = (ds, src, round(l, 2)); lr *= l
        # (v3) calibrated two-class spelling signature replaces the crude British share (no double counting).
        # Satoshi = '-ize' (A: 31% -ise; code comments 10%) + British -our/-ll-/grey/cheque class (B: 59%; private 84%).
        # Population rate of that combination: 46/1243 = 3.7%.  Same person, allowing persona/habit change h=0.25.
        sc = SPELL.get(c)
        if sc and sc.get("A") is not None and sc.get("B") is not None:
            match = sc["A"] < 0.5 and sc["B"] >= 0.5
            q = 0.037; hs = 0.25
            l = ((1 - hs) * (1.0 if match else 0.0) + hs * q) / q
            parts["spelling_signature"] = (sc["pattern"], round(l, 2)); lr *= l
        out[c] = cap(lr); info[c] = parts
    info["_population"] = {"p_double_spacer": float(q_ds), "p_british_speller": float(q_br)}
    return out, info


# ---------------------------------------------------------------- T: temporal
def satoshi_hours():
    ts = []
    for d in load_satoshi(include_private=False):
        if d.get("datetime_utc"):
            ts.append(datetime.fromisoformat(d["datetime_utc"].replace("Z", "+00:00")))
    h = np.zeros(24)
    for t in ts:
        h[t.hour] += 1
    return h


def chronotype_offset_likelihood(h):
    """P(Satoshi's hour counts | UTC offset o), marginalised over a chronotype prior.
    Activity model: sleep block of 7.5h centred on local midpoint m gets weight 0.02, else 1; plus mild
    evening bump.  Chronotype prior on m (local hour): 85% N(4.0, 1.2) [general population, free days],
    15% N(6.5, 2.5) [night-owl tail: students, self-employed, programmers]."""
    ms = np.arange(0, 12, 0.25)
    pm = 0.85 * np.exp(-0.5 * ((ms - 4.0) / 1.2) ** 2) / 1.2 + 0.15 * np.exp(-0.5 * ((ms - 6.5) / 2.5) ** 2) / 2.5
    pm /= pm.sum()
    tempered_n = 30.0     # treat the histogram as worth ~30 independent observations (posts cluster in sessions)
    hn = h / h.sum() * tempered_n
    L = {}
    for o in range(-12, 15):
        acc = 0
        for m, w in zip(ms, pm):
            loc = (np.arange(24) + o) % 24
            dist = np.minimum(np.abs(loc - m), 24 - np.abs(loc - m))
            p = np.where(dist < 3.75, 0.02, 1.0); p = p / p.sum()
            acc += w * np.exp((hn * np.log(p)).sum())
        L[o] = acc
    return L


REF_OFFSETS = {-8: .15, -7: .05, -6: .08, -5: .17, 0: .1, 1: .2, 2: .05, 8: .05, 9: .05, 10: .05, 3: .05}  # reference population


def lr_temporal(d=0.15):
    h = satoshi_hours()
    L = chronotype_offset_likelihood(h)
    # Empirical override (34_zone_rhythm_calibration.py): P(Satoshi's tempered histogram | home zone) averaged over
    # real Usenet authors whose Date offsets follow that zone's DST rules (n = 179..4176 per zone).  Replaces the
    # parametric chronotype model for the zones we could calibrate; other offsets keep the model, rescaled at UTC+0.
    emp_p = RES / "temporal" / "zone_rhythm_calibration.json"
    if emp_p.exists():
        E = json.load(open(emp_p))["tempered_N"]
        zmap = {-8: "US_Pacific", -7: "US_Mountain", -6: "US_Central", -5: "US_Eastern", 0: "UK", 1: "CET", 2: "EET"}
        base = L[0]
        for o, z in zmap.items():
            if "LR_vs_UK" in E.get(z, {}):
                L[o] = base * E[z]["LR_vs_UK"]
    ref =sum(w * L[o] for o, w in REF_OFFSETS.items()) / sum(REF_OFFSETS.values())
    # GMX Date header: Europe/London clock rules on 144/144 messages.  P(this | UK resident) ~ 0.7
    # (they could have used another clock); P(this | non-UK) ~ 0.1 (deliberate 'GMT' setting / webmail default).
    gmx = {o: (0.7 if o in DST_EU_UK else 0.1) for o in range(-12, 15)}
    gmx_ref = sum(w * gmx[o] for o, w in REF_OFFSETS.items()) / sum(REF_OFFSETS.values())
    # Whitepaper PDF metadata -07:00 / -06:00 (OpenOffice local time): favours North America mildly
    pdf = {o: (0.5 if -8 <= o <= -5 else 0.1) for o in range(-12, 15)}
    pdf_ref = sum(w * pdf[o] for o, w in REF_OFFSETS.items()) / sum(REF_OFFSETS.values())
    # Development-machine (Windows OS) clock from diff -u headers: UTC+1 on 3 Oct 2010, UTC+0 on 15 Dec 2010
    # => Europe/London DST rules.  Conditional on the GMX London clock (correlated disguise):
    # P(OS clock London | UK resident) ~ 0.95; P(OS clock London | non-UK who already set webmail to London) ~ 0.3.
    mach = {o: (0.95 if o in DST_EU_UK else 0.3) for o in range(-12, 15)}
    mach_ref = sum(w * mach[o] for o, w in REF_OFFSETS.items()) / sum(REF_OFFSETS.values())
    out, info = {}, {}
    # candidates' own diurnal profiles (2005-2013) where available
    t_res = json.load(open(RES / "temporal" / "temporal_results.json")) if (RES / "temporal" / "temporal_results.json").exists() else {}
    pop_profiles = []
    for a, docs in load_distractors(2000).items():
        hh = np.zeros(24)
        for x in docs:
            hh[datetime.fromisoformat(x["datetime_utc"].replace("Z", "+00:00")).hour] += 1
        pop_profiles.append((hh + 0.5) / (hh + 0.5).sum())
    hn = h / h.sum() * 30.0
    pop_ll = np.log(np.mean([np.exp((hn * np.log(p)).sum()) for p in pop_profiles]))
    for c in CANDS:
        offs = RESIDENCE.get(c, [])
        own = None
        docs = load_candidate(c)
        hh = np.zeros(24); n = 0
        for x in docs:
            t = x.get("datetime_utc")
            if t and "2005" <= t[:4] <= "2013":
                try:
                    hh[datetime.fromisoformat(t.replace("Z", "+00:00")).hour] += 1; n += 1
                except Exception:
                    pass
        if n >= 100:
            p = (hh + 0.5) / (hh + 0.5).sum()
            own = float(np.exp((hn * np.log(p)).sum() - pop_ll))
            lr_h = own
            basis = f"own 2005-13 profile (n={n})"
        elif offs:
            lr_h = np.mean([L[o] for o in offs]) / ref
            basis = f"residence offsets {offs}"
        else:
            continue
        lr_g = np.mean([gmx[o] for o in offs]) / gmx_ref if offs else 1
        lr_p = np.mean([pdf[o] for o in offs]) / pdf_ref if offs else 1
        lr_m = np.mean([mach[o] for o in offs]) / mach_ref if offs else 1
        lr = robust(cap(lr_h), d) * lr_g * lr_p * lr_m
        out[c] = cap(lr)
        info[c] = {"basis": basis, "lr_hours": round(float(lr_h), 4), "lr_gmx": round(float(lr_g), 2), "lr_pdf": round(float(lr_p), 2), "lr_machine_clock": round(float(lr_m), 2)}
    post_off = {o: L[o] * gmx[o] * pdf[o] * mach[o] * REF_OFFSETS.get(o, 0.0) for o in L}
    z = sum(post_off.values())
    info["_satoshi_offset_posterior_ref_prior"] = {o: round(v / z, 3) for o, v in post_off.items() if v / z > 0.005}
    zl = sum(L.values())
    info["_satoshi_offset_hours_only_flat_prior"] = {o: round(v / zl, 3) for o, v in L.items() if v / zl > 0.005}
    return out, info


# ---------------------------------------------------------------- C: code style
def lr_code():
    p = RES / "codestyle" / "distances.json"
    out, info = {}, {}
    D = json.load(open(p)) if p.exists() else {}
    dist = D.get("distances") if isinstance(D, dict) and "distances" in D else D
    measured = {}
    if isinstance(dist, dict):
        for k, v in dist.items():
            if isinstance(v, (int, float)):
                measured[k.lower()] = float(v)
    ctrl = [v for k, v in measured.items() if any(s in k for s in ["7zip", "7-zip", "emule", "notepad", "control", "baseline"])]
    for c in CANDS:
        # gavin's code imitates Satoshi inside the same code base -> not informative, use record instead
        m = [] if c == "gavin_andresen" else [v for k, v in measured.items() if (c in k or c.split("_")[-1] in k) and not k.startswith("satoshi")]
        if m and ctrl:
            # closer than the median Windows-control -> favour; further -> disfavour (smooth, bounded)
            ratio = np.median(ctrl) / min(m)
            lr = cap(ratio ** 2)
            out[c] = lr; info[c] = {"basis": "measured code distance", "dist": min(m), "ctrl_median": float(np.median(ctrl))}
        else:
            lr = CODE_FALLBACK[CODE_RECORD.get(c, "unknown")]
            out[c] = lr; info[c] = {"basis": "documented record: " + CODE_RECORD.get(c, "unknown")}
    return out, info


# ---------------------------------------------------------------- N: node location (Jan 10, 2009)
# Hal Finney's debug.log: IRC channel operator @u4rfwoe8g3w5Tai = 68.164.57.219:8333 (Base58Check verified),
# resolved live by freenode as h-68-164-57-219.lsanca54.dynamic.covad.net: Covad dynamic home DSL aggregated at the
# Los Angeles hub (Southern California), behind a home router (192.168.0.1) with port 8333 forwarded.
# Reference: ~5% of plausible Satoshis lived in Southern California.  P(this | SoCal resident) ~0.6 -> LR 12;
# Hal: SoCal but his known home line was a different ISP (Silicon Beach) -> needs a 2nd line, P~0.25 -> LR 5;
# Northern California: Covad pools there were named for NorCal hubs -> LR ~0.4 like everyone else (remote box in LA).
# Correction against double counting: the temporal lens already rewards Pacific-time residents, so the reference
# for the node lens is CONDITIONAL on Satoshi's hours: ~10% (not 5%) of hour-compatible people live in SoCal.
NODE_LR = {"hal_finney": 2.5, "dorian_nakamoto": 6.0, "bram_cohen": 0.3, "tim_may": 0.3}


def lr_node():
    return {c: NODE_LR.get(c, 0.2) for c in CANDS}, {"note": "Covad LA-hub home DSL node, 10 Jan 2009"}


def lr_bio():
    return {c: cap(float(np.prod([x[0] for x in RUBRIC.get(c, [])]))) if c != "craig_wright" else 0.002 for c in CANDS}, RUBRIC


def posterior(lrs, prior_unknown=0.5, prior_weights=None, drop=()):
    cs = CANDS
    pw = prior_weights or {c: 1.0 for c in cs}
    z = sum(pw.values())
    prior = {c: (1 - prior_unknown) * pw[c] / z for c in cs}
    prior["UNKNOWN"] = prior_unknown
    post = {}
    for c in cs:
        lr = 1.0
        for lens, L in lrs.items():
            if lens in drop:
                continue
            lr *= L.get(c, 1.0)
        post[c] = prior[c] * lr
    post["UNKNOWN"] = prior_unknown
    s = sum(post.values())
    return {k: v / s for k, v in post.items()}


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else "email_forum_comment_blog"
    S, Si = lr_stylometry(tag)
    M, Mi = lr_markers()
    T, Ti = lr_temporal()
    C, Ci = lr_code()
    B, Bi = lr_bio()
    Nl, _ = lr_node()
    lrs = {"stylometry": S, "markers": M, "temporal": T, "code": C, "node_loc": Nl, "biography": B}
    base = posterior(lrs)
    sens = {
        "prior_unknown_0.3": posterior(lrs, 0.3), "prior_unknown_0.8": posterior(lrs, 0.8),
        "data_only(no biography rubric)": posterior(lrs, drop=("biography",)),
        **{f"drop_{l}": posterior(lrs, drop=(l,)) for l in lrs},
        "temporal_capped_at_5": posterior({**lrs, "temporal": {c: min(5.0, max(0.2, v)) for c, v in lrs["temporal"].items()}}),
        "no_disguise_allowance(d=0)": None,
        "popularity_prior": posterior(lrs, prior_weights={c: (5 if c in ("nick_szabo", "hal_finney", "adam_back") else 2 if c in ("wei_dai", "len_sassaman", "peter_todd", "craig_wright", "dave_kleiman") else 1) for c in CANDS}),
    }
    S0, _ = lr_stylometry(tag, d=0.0); T0, _ = lr_temporal(d=0.0)
    sens["no_disguise_allowance(d=0)"] = posterior({**lrs, "stylometry": S0, "temporal": T0})
    S2, _ = lr_stylometry(tag + "_2004-2013")
    if S2:
        sens["stylometry_era_2004_2013"] = posterior({**lrs, "stylometry": S2})
    out = RES / "bayes"; out.mkdir(parents=True, exist_ok=True)
    json.dump({"lrs": lrs, "info": {"stylometry": Si, "markers": Mi, "temporal": Ti, "code": Ci},
               "rubric": {k: v for k, v in RUBRIC.items()}, "posterior": base, "sensitivity": sens},
              open(out / "posterior.json", "w"), indent=1, default=str)
    print("Satoshi UTC offset (hours only, flat prior):", Ti.get("_satoshi_offset_hours_only_flat_prior"))
    print("Satoshi UTC offset (+GMX +PDF, reference prior):", Ti.get("_satoshi_offset_posterior_ref_prior"))
    print(f"\n{'candidate':20s}" + "".join(f"{l[:9]:>10s}" for l in lrs) + f"{'LR_total':>10s}{'posterior':>11s}")
    for c in sorted(base, key=lambda k: -base[k]):
        if c == "UNKNOWN":
            print(f"{'UNKNOWN (unlisted)':20s}" + "".join(f"{1:>10.2f}" for _ in lrs) + f"{1:>10.2f}{base[c]:>11.3f}"); continue
        tot = np.prod([lrs[l].get(c, 1) for l in lrs])
        print(f"{c:20s}" + "".join(f"{lrs[l].get(c, 1):>10.2f}" for l in lrs) + f"{tot:>10.3f}{base[c]:>11.3f}")
    print("\nSensitivity (top 5 each):")
    for k, p in sens.items():
        print(f"  {k:32s}", ", ".join(f"{c}={v:.3f}" for c, v in sorted(p.items(), key=lambda kv: -kv[1])[:5]))
    print("\nstylometry detail:", Si)
    print("markers detail:", Mi)
    print("temporal detail:", {k: v for k, v in Ti.items() if not k.startswith("_")})


if __name__ == "__main__":
    main()
