"""Holistic evidence fusion: one likelihood ratio and one posterior for every identity the project holds.  (22 Nov 2026, user request: rank everyone by a likelihood metric)

MODEL
  Hypotheses  H_i = "identity i (an account, or a person whose accounts are linked in `named.json`) is the person behind Satoshi", for every unit i of the universe U,
              plus H_out = "he is none of them".  Prior: P(H_out) = 1 - C; the rest uniform over the M units (each unit equally likely a priori).
  Evidence    one likelihood ratio per evidence family, LR_f(i) = P(E_f(i) | H_i) / P(E_f(i) | i is somebody else); families treated as independent; inside a family only the
              strongest item counts (max, not product), so correlated tests of one channel are never multiplied.
  Obfuscation (project rule): a family he could control (prose and habits, timing and activity, clock) enters as a disguise mixture LR_eff = max(1, (1-Q) LR + Q), Q = probability
              that the channel says nothing about him because he disguised it; the floor at 1 means it can add weight and never subtract.  Knowledge presence cannot be faked
              upward: LR_eff = max(1, (1-W) + W LR), W = probability that his other identity shows such knowledge at all.  A posting host in the Covad Los Angeles pool that served
              his node on 10 Jan 2009 is physical, but its absence is a choice (another line), so the address family is presence-only.  Documented physical alibis are two-sided.
  Calibration channels with same-person controls use them: prose verifier (f1/f0 as in 156: true-pair scores against the pool's own score density), habits (de-biased planted test
              195, cut TA = other address and 3+ years apart, `capped` markers), timing coincidence (180, same-name HN -> Reddit pairs).  Channels that only give a p-value use the
              Beta(XI, 1) alternative LR(p) = XI p^(XI-1) after a Bonferroni factor for the number of statistics tried (XI = 0.5: if he is the one, such a statistic falls in its best
              1 % with probability 0.1); BOUND=sbb uses the Sellke-Bayarri-Berger bound 1/(-e p ln p), the most any p-value can be worth.
  Posterior   P(H_i | E) = (C/M) LR_i / ((C/M) sum_j LR_j + 1 - C); the sum also absorbs the upward bias the floors give everybody.
VALIDATION  `sim`: a planted Satoshi (host identity drawn from the universe, its channels redrawn from the same-person distributions with the model's own Q / W / ALPHA) is ranked among
              the real units -> P(rank 1), P(top 10 / 100 / 1000), median rank.  `fuse` adds a sensitivity grid and a leave-one-family-out table.
usage: PYTHONPATH=<ssd libs> python 215_fusion.py prep   -> satoshis_ssd/fusion/units.npz, extras.json     (box)
       python 215_fusion.py fuse                         -> analysis/results/fusion/ranking.json, summary.json
       python 215_fusion.py sim                          -> analysis/results/fusion/simulation.json
parameters (env): C=0.5 Q=0.8 W=0.5 XI=0.5 ALPHA_DYN=0.5 ALPHA_STATIC=0.15 ALPHA_OLD=0.25 FINNEY=0.1 BOUND=beta|sbb  TAG=suffix for output names
shadow runs (27 Nov 2026; defaults unchanged): FUDIR=<dir under satoshis_ssd> for units.npz / extras.json, VROOT=<verifier dump dir> (default
       satoshis_ssd/fusion/v4run/analysis/results/verifier_v4), FUSION_OUT=<repo-relative or absolute output dir> (default analysis/results/fusion).
       PROSE_LR_FLOOR=median (default off): verifier LR set to 1 for any score below its pool median, also for the true-pair LRs used by `sim`.
       See research/ranking/README.md, "Shadow runs"."""
import glob, json, math, os, re, sys, time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]; RES = ROOT / "analysis/results"; SSD = Path(__import__('os').path.expanduser('~') + "/satoshis_ssd"); FU = SSD / os.environ.get("FUDIR", "fusion"); OUT = ROOT / os.environ.get("FUSION_OUT", "analysis/results/fusion")
P = {k: float(os.environ.get(k, v)) for k, v in (("C", 0.5), ("Q", 0.8), ("W", 0.5), ("XI", 0.5), ("ALPHA_DYN", 0.5), ("ALPHA_STATIC", 0.15), ("ALPHA_OLD", 0.25), ("FINNEY", 0.1))}
BOUND = os.environ.get("BOUND", "beta"); TAG = os.environ.get("TAG", "")
FAMILY = {"usenet": "mail", "usenet2": "mail", "usenet3": "mail", "lists": "mail", "lists2": "mail", "crypto": "mail", "nntp": "nntp", "slashdot": "slashdot", "reddit": "reddit",
          "reddit2": "reddit", "hn": "hn", "hn2": "hn", "so": "so", "btalk": "btalk", "osr": "osr", "wiki": "wiki"}
SATOSHI_KEYS = {"mail|satoshi-list", "btalk|satoshi", "mail|satoshi@gmx.com", "mail|satoshin@gmx.com", "mail|satoshi@vistomail.com", "mail|satoshi@anonymousspeech.com"}   # his own accounts are not candidates
FAMS = ("prose", "timing", "clock", "know", "addr", "alibi")
NPOOL = {"nntp": 27755, "reddit": 79165, "hn": 3342, "so": 6232, "wiki": 68176, "slashdot": 5811, "btalk": 112}    # accounts ranked by each timing screen (180's rule, counted from the caches)
NCTL = 79165                                                                                                             # Reddit accounts ranked in the HN -> Reddit control


def unit_key(venue, key):
    fam = FAMILY.get(str(venue), str(venue)); k = str(key).strip()
    return f"{fam}|{k.lower() if fam == 'mail' else k}"


def p_to_lr(p, k=1):
    """likelihood ratio worth of a p-value after a Bonferroni factor k (Beta(XI,1) alternative, or the Sellke-Bayarri-Berger bound)"""
    p = np.clip(np.asarray(p, float) * k, 1e-12, 1.0)
    if BOUND == "sbb": return np.where(p < 1 / math.e, 1.0 / (-math.e * p * np.log(p)), 1.0)
    return P["XI"] * p ** (P["XI"] - 1.0)


def binned_lr(tails_true, edges=(0, 1e-4, 1e-3, 1e-2, 1e-1, 1.0000001)):
    """LR(tail) for a statistic that is uniform under the null: P_true(bin) / width(bin); one pseudo-observation spread over the bins in proportion to their width
    (a prior centred on the null, so sparse bins shrink towards LR 1 instead of inflating), then made non-increasing in the tail by pooling adjacent violators
    (a more extreme tail can never be weaker evidence; bins finer than the calibration pools can resolve are pooled with their neighbour)"""
    e = list(edges); w = list(np.diff(e)); c = list(np.histogram(np.clip(np.asarray(tails_true, float), 0, 1), np.array(e))[0] + np.array(w) / sum(w)); tot = sum(c)
    changed = True
    while changed:
        changed = False
        for i in range(len(c) - 1):
            if c[i] / w[i] < c[i + 1] / w[i + 1]:                    # violator: pool bins i and i+1
                c[i:i + 2] = [c[i] + c[i + 1]]; w[i:i + 2] = [w[i] + w[i + 1]]; del e[i + 1]; changed = True; break
    return np.array(e), (np.array(c) / tot) / np.array(w)


def binned_lr_mix(groups, edges=(0, 1e-4, 1e-3, 1e-2, 1e-1, 1.0000001)):
    """the same for several control groups (e.g. venue pairs) weighted equally: per-group bin probabilities (width-proportional pseudo-count) averaged, then pooled to be non-increasing"""
    e = np.array(edges); wd = np.diff(e) / np.diff(e).sum(); pr = np.mean([(np.histogram(np.clip(np.asarray(g, float), 0, 1), e)[0] + wd) / (len(g) + 1.0) for g in groups if len(g)], axis=0)
    E = list(e); c = list(pr); w = list(np.diff(e)); changed = True
    while changed:
        changed = False
        for i in range(len(c) - 1):
            if c[i] / w[i] < c[i + 1] / w[i + 1]: c[i:i + 2] = [c[i] + c[i + 1]]; w[i:i + 2] = [w[i] + w[i + 1]]; del E[i + 1]; changed = True; break
    return np.array(E), np.array(c) / np.array(w)


COMMENT_FAM = ("slashdot|", "reddit|", "hn|", "so|")


def lookup_lr(tail, table):
    e, lr = table; i = np.clip(np.searchsorted(e, np.asarray(tail, float), side="right") - 1, 0, len(lr) - 1); return lr[i]


class Universe:
    """unit name -> index; per-family raw likelihood ratios in growable numpy arrays (1 = no information); provenance notes for every non-trivial value"""
    def __init__(self, names):
        self.names = list(names); self.idx = {n: i for i, n in enumerate(self.names)}; n = len(self.names); cap = n + 200000
        self.raw = {f: np.ones(cap) for f in FAMS}; self.words = np.zeros(cap, np.int64); self.vpool = np.zeros(cap, bool); self.note = defaultdict(list); self.vkey = {}
    def get(self, name):
        j = self.idx.get(name)
        if j is None:
            j = self.idx[name] = len(self.names); self.names.append(name)
            if j >= len(self.words):
                for f in FAMS: self.raw[f] = np.concatenate([self.raw[f], np.ones(200000)])
                self.words = np.concatenate([self.words, np.zeros(200000, np.int64)]); self.vpool = np.concatenate([self.vpool, np.zeros(200000, bool)])
        return j
    def put(self, name, fam, lr, why):
        j = self.get(name); lr = float(lr)
        if fam == "alibi": self.raw[fam][j] *= lr
        elif lr > self.raw[fam][j]: self.raw[fam][j] = lr
        if (fam == "alibi" and abs(lr - 1.0) > 1e-12) or lr > 1.0: self.note[j].append(f"{fam}: {why} -> LR {lr:.3g}")      # items below 1 are not used outside the alibi family


def prep():
    t0 = time.time(); FU.mkdir(parents=True, exist_ok=True); X = {}
    # 1. backbone = every author of the small screen (163; text before Nov 2008, Reddit / Stack Overflow to 2012)
    z = np.load(RES / "small_screen/scores.npz", allow_pickle=True); keys, ven, words, topics = z["keys"], z["venue"], z["words"], z["topics"]
    nm = [unit_key(v, k) for v, k in zip(ven, keys)]; u = Universe(dict.fromkeys(nm)); kidx = np.array([u.idx[x] for x in nm])
    np.maximum.at(u.words, kidx, words.astype(np.int64)); print(f"backbone: {len(u.names):,} units from {len(keys):,} authors ({time.time() - t0:.0f}s)", flush=True)
    # 2. habits (`capped` variant, >= 800 words), tail share within venue and size band, calibrated by the TA cut of 195
    dc = json.load(open(RES / "small_screen/debiased_control.json")); ta = [r["capped_tail"] for r in dc["TA"]]; HT = binned_lr(ta)          # mail: other address and 3+ years apart
    pr_ = json.load(open(RES / "small_screen/planted_rank.json"))["rows"]; tc = [r["capped_tail"] for r in pr_ if r["B"] in ("slashdot", "reddit", "hn", "so") and r.get("capped_tail") is not None]; HC = binned_lr(tc)   # comment sites: same handle
    X["habit_table"] = {"edges": [float(x) for x in HT[0]], "lr": [float(x) for x in HT[1]], "pairs": len(ta), "true_tails": ta, "source": "195 TA (mail, other address, 3+ years apart), capped"}
    X["habit_table_comment"] = {"edges": [float(x) for x in HC[0]], "lr": [float(x) for x in HC[1]], "pairs": len(tc), "true_tails": tc, "source": "188 same-handle comment-site pairs, capped"}
    print("habit LR by tail bin, mail:", [round(float(x), 2) for x in HT[1]], "| comment sites:", [round(float(x), 2) for x in HC[1]], flush=True)
    zv = np.load(RES / "small_screen/variant_scores.npz", allow_pickle=True); vk, vv, vw, vs = zv["keys"], zv["venue"], zv["words"], zv["capped"]; nh = 0
    for venue in np.unique(vv):
        tab = HC if venue in ("slashdot", "reddit", "reddit2", "hn", "hn2", "so") else HT
        for lo, hi in ((800, 1500), (1500, 3000), (3000, 6000), (6000, 15000), (15000, 10 ** 9)):
            m = np.flatnonzero((vv == venue) & (vw >= lo) & (vw < hi))
            if len(m) < 50: continue
            s = vs[m]; order = np.argsort(-s, kind="stable"); rank = np.empty(len(m)); rank[order] = np.arange(1, len(m) + 1); tail = rank / len(m); lr = lookup_lr(tail, tab)
            for g in np.flatnonzero(lr > 1): u.put(unit_key(venue, vk[m[g]]), "prose", lr[g], f"habit tail {tail[g]:.2g} ({venue}, {lo}-{hi} words)"); nh += 1
    print(f"habits: {nh:,} with LR > 1 ({time.time() - t0:.0f}s)", flush=True)
    # 3. knowledge from the eight topic counters (excluded: Reddit and Stack Overflow, counted to 2012, Bitcoin era included)
    TOP = ["time-stamping", "proof-of-work", "digital cash", "cryptography", "P2P", "Windows C++", "money", "poker"]; KNOW_TOPICS = (0, 1, 2, 3, 4); nk = 0
    for venue in np.unique(ven):
        if venue in ("so", "reddit", "reddit2"): continue
        for lo, hi in ((120, 800), (800, 3000), (3000, 15000), (15000, 10 ** 9)):
            m = np.flatnonzero((ven == venue) & (words >= lo) & (words < hi))
            if len(m) < 200: continue
            T = topics[m]; best = np.ones(len(m)); which = np.full(len(m), -1)
            for t in KNOW_TOPICS:                                  # his design subjects only: 'money' and 'poker' are spam-dominated, 'Windows C++' measures relevance, not knowledge
                c = T[:, t]; srt = np.sort(c); ge = (len(c) - np.searchsorted(srt, c, side="left")) / len(c); ge = np.where(c > 0, ge, 1.0); b = ge < best; best = np.where(b, ge, best); which = np.where(b, t, which)
            lrk = p_to_lr(best, k=len(KNOW_TOPICS))
            for g in np.flatnonzero((lrk > 1) & (which >= 0)): u.put(unit_key(venue, keys[m[g]]), "know", lrk[g], f"topic '{TOP[which[g]]}' x{int(T[g, which[g]])}, share >= {best[g]:.2g} ({venue}, {lo}-{hi} words; x5 topics)"); nk += 1
    print(f"knowledge (topics): {nk:,} with LR > 1 ({time.time() - t0:.0f}s)", flush=True); del z, keys, ven, words, topics, zv, nm, kidx
    # 4. prose verifier (score vectors of a fresh 143 LRDUMP=1 run with the current backend; LR = f1/f0 as in 156)
    vroot = Path(os.environ.get("VROOT", str(SSD / "fusion/v4run/analysis/results/verifier_v4"))); merged = {}          # VROOT: shadow runs only (default = production verifier dump)
    class _NoScores: files = []
    if os.environ.get("SKIPV"): S, CAL, V10 = _NoScores(), {}, {}; print("verifier skipped (SKIPV=1: dry run)", flush=True)
    else: S = np.load(vroot / "lr_scores_wl0.3.npz"); CAL = json.load(open(vroot / "lr_cal_wl0.3.json")); V10 = json.load(open(vroot / "satoshi_v10_wl0.3.json"))
    import torch
    Z = torch.load(SSD / "sat_views/backend_minch5.pt", weights_only=False); venue, author, era, ident = np.asarray(Z["venue"]), list(Z["author"]), np.asarray(Z["era"]), np.asarray(Z["ident"]); del Z
    COMMENT = np.isin(venue, ["slashdot", "reddit", "hn"]); MAIL = np.isin(venue, ["usenet", "lists", "usenet2", "lists2"]); PRE = era <= 2; CR = venue == "crypto"; SO = venue == "so"
    XV = "forum member -> own comment-site profile, any year"; X2 = "forum member -> own 2011-14 comment profile (cross-venue true pairs)"; IM = "mail writer 2009-12 -> own earlier mail profile (in-family true pairs)"
    cross = sorted(set(CAL.get(XV, {}).get("true_scores", []) + CAL.get(X2, {}).get("true_scores", [])))
    def pool_of(k):
        if "his contemporaries" in k: return CR & (era == 3) & (np.array([str(a) != "satoshi-list" for a in author]))
        return COMMENT & PRE if "comment sites pre" in k else MAIL & PRE if "usenet+lists pre" in k else CR & PRE if "cypherpunks lists before Nov 2008" in k else SO & (era <= 3) if "Stack Overflow" in k else None
    def h1(k):                                                     # same-person score sample under the closest condition (rules of 156)
        if k.startswith("own e-mail corpus") and "comment sites" not in k and "Stack Overflow" not in k: return CAL.get(IM, {}).get("true_scores", [])
        if k.startswith("list member") and V10.get("null: " + k, {}).get("true_scores"): return V10["null: " + k]["true_scores"]
        return cross
    def kde(x, pts, bw):
        x = np.asarray(x, float)[:, None]; pts = np.asarray(pts, float)[None, :]; return np.exp(-0.5 * ((x - pts) / bw) ** 2).sum(1) / (pts.shape[1] * bw * np.sqrt(2 * np.pi))
    def f0_fn(pool):
        u_ = np.quantile(pool, 0.95); exc = pool[pool > u_] - u_; lam = 1.0 / max(exc.mean(), 1e-3); w = 0.05; edges = np.arange(pool.min() - 2, pool.max() + 2 + w, w); h = np.histogram(pool, edges)[0] / (len(pool) * w)
        g = np.exp(-0.5 * (np.arange(-20, 21) * w / 0.25) ** 2); g /= g.sum(); hs = np.convolve(h, g, mode="same"); mid = (edges[:-1] + edges[1:]) / 2
        def f(s):
            s = np.asarray(s, float); o = np.interp(s, mid, hs, left=0, right=0); hi = s > u_; o[hi] = 0.05 * lam * np.exp(-lam * (s[hi] - u_)); return np.maximum(o, 1e-300)
        return f
    X["verifier"] = {}; lr_true_all = []
    for k in S.files:
        m = pool_of(k); vec = S[k].astype(float)
        if m is None: print("verifier: no pool rule for", k, flush=True); continue
        if len(vec) < 500: print(f"verifier {k}: pool of {len(vec)} too small for a density estimate -> skipped", flush=True); continue
        ids = np.unique(ident[m]); assert len(ids) == len(vec), f"verifier alignment failed for {k}: {len(ids)} ids vs {len(vec)} scores"
        first = {}
        for i in np.flatnonzero(m): first.setdefault(int(ident[i]), i)
        tp = np.array(h1(k), float); keep = vec > -1e8; f0 = f0_fn(vec[keep]); bw = max(0.5, 1.06 * tp.std() * len(tp) ** -0.2); f1 = lambda s: kde(s, tp, bw)
        lr = f1(vec) / f0(vec); lr[~keep] = 1.0; lrt = f1(tp) / f0(tp)
        if os.environ.get("PROSE_LR_FLOOR") == "median":            # shadow fix (default off): below the pool median LR > 1 is a sparse-tail artefact of f1 / f0 -> 1
            med = float(np.median(vec[keep])); lr[vec < med] = 1.0; lrt = np.where(tp < med, 1.0, lrt)
        X.setdefault("verifier_true_lr_by_key", {})[k] = [float(x) for x in lrt]; kid = list(X["verifier_true_lr_by_key"]).index(k)
        X["verifier"][k] = {"pool": int(len(vec)), "true_pairs": int(len(tp)), "mean_LR_over_pool": float(lr[keep].mean()), "max_LR": float(lr.max()), "true_pair_LR_q10_q50_q90": [float(x) for x in np.quantile(lrt, [.1, .5, .9])]}
        for j in range(len(vec)):
            i = first[int(ids[j])]; name = unit_key(venue[i], author[i])
            if name in SATOSHI_KEYS or str(author[i]).startswith(("SATOSHI", "satoshi-list")): continue
            jj = u.get(name); u.vpool[jj] = True; u.vkey.setdefault(jj, []).append(kid)
            if lr[j] > 1: u.put(name, "prose", lr[j], f"verifier '{k}': score {vec[j]:.2f}")
        print(f"verifier {k}: pool {len(vec):,} | mean LR {lr[keep].mean():.2f} | max {lr.max():.1f} | true-pair LR median {np.median(lrt):.1f}", flush=True)
    X["verifier_keys"] = list(X.get("verifier_true_lr_by_key", {}))
    # 5. timing: coincidence screens (180), calibrated with same-name HN -> Reddit pairs (best of three windows, factor 3 for the windows)
    groups = {}
    for f, Nt in (("control_hn_reddit", 79165), ("control_reddit_slashdot", 5811), ("control_hn_slashdot", 5811), ("control_hn_wiki", 68176)):    # four venue pairs, weighted equally
        byname = defaultdict(list)
        for r in json.load(open(RES / f"timing/{f}.json")): byname[r["name"]].append(r["rank"] / Nt)
        groups[f] = [min(1, 3 * min(v)) for v in byname.values()]
    TT = binned_lr_mix(list(groups.values())); X["timing_table"] = {"edges": [float(x) for x in TT[0]], "lr": [float(x) for x in TT[1]], "pairs": {k: len(v) for k, v in groups.items()}, "true_tails_by_group": groups,
                                                                      "source": "180 same-name controls HN->Reddit, Reddit->Slashdot, HN->Slashdot, HN->Wikipedia; equal weight per venue pair"}
    print("timing LR by tail bin (four controls, equal weight):", [round(float(x), 2) for x in TT[1]], "edges", [float(x) for x in TT[0]], flush=True)
    for src, f in (("nntp", "coincidence_nntp"), ("slashdot", "coincidence_slashdot"), ("reddit", "coincidence_reddit"), ("hn", "coincidence_hn"), ("so", "coincidence_so"), ("wiki", "coincidence_wiki"), ("btalk", "coincidence_btalk_noforum")):
        fp = RES / f"timing/{f}.json"
        if not fp.exists(): continue
        best = {}
        for W_, rows in json.load(open(fp)).items():
            rows = [r for r in rows if r.get("list", "all") == "all"]
            for pos, r in enumerate(rows): best[r["account"]] = min(best.get(r["account"], 10 ** 9), pos + 1)
        N = NPOOL[src]
        for a, pos in best.items():
            tail = min(1.0, 3 * pos / N); lr = float(lookup_lr(tail, TT))
            if lr > 1 and a != "satoshi": u.put(unit_key(src, a), "timing", lr, f"timing coincidence ({src}): place {pos} of {N:,}, best of 3 windows")
    for src in ("nntp", "slashdot", "so"):                         # absence in the miner's outages (200): 16 shifted copies of the outage windows
        fp = RES / f"timing/absence_{src}.json"
        if not fp.exists(): continue
        for r in json.load(open(fp))["rows"]:
            sh = float(r.get("shifts_at_least_as_high", 1.0)); p = (sh * 16 + 1) / 17; lr = float(p_to_lr(p))
            if lr > 1: u.put(unit_key(src, r["account"]), "timing", lr, f"absent in miner outages ({src}): {sh * 16:.0f} of 16 shifted copies as high")
    osrp = {r["user"]: r for r in json.load(open(RES / "hypothesis/osr_population.json"))["rows"]}; osrw = {r["user"]: r for r in json.load(open(RES / "hypothesis/osr_weekly.json"))["rows"]}
    for usr in set(osrp) | set(osrw):                              # OSR lists (211, 212): nine statistics per account, Bonferroni 10
        a = osrp.get(usr, {}); b = osrw.get(usr, {}); ps = [a.get(f"w{m}_p", 1) for m in (0, 1, 5, 30, 60)] + [a.get("outage_pct_fewer", 1), b.get("returns_pct_placebo_ge", 1), b.get("departs_pct_placebo_ge", 1), b.get("bracket_pct_placebo_ge", 1)]
        pmin = max(min(ps), 1 / 300); lr = float(p_to_lr(pmin, k=10)); u.get(unit_key("osr", usr))
        if lr > 1: u.put(unit_key("osr", usr), "timing", lr, f"OSR lists: smallest of 9 timing p-values {pmin:.3g} (x10)")
    try:                                                           # week-scale co-activity / substitution on Usenet (214), two-sided, found post hoc: Bonferroni 12
        import importlib.util
        sp = importlib.util.spec_from_file_location("w214", Path(__file__).parent / "214_weekly_hp.py"); W = importlib.util.module_from_spec(sp); sp.loader.exec_module(W)
        zz = np.load(SSD / "timing_cache/nntp.npz", allow_pickle=True); A_, T_, N_ = zz["A"], zz["T"].astype(np.float64), zz["names"]
        k_ = (T_ >= W.START) & (T_ < W.START + W.NW * W.WEEK); A_, T_ = A_[k_], T_[k_]; wk = ((T_ - W.START) // W.WEEK).astype(np.int64); n_ = np.bincount(A_, minlength=len(N_)); keep = np.flatnonzero(n_ >= 60)
        pos = -np.ones(len(N_), np.int64); pos[keep] = np.arange(len(keep)); mm = pos[A_] >= 0; Xw = np.zeros((len(keep), W.NW)); np.add.at(Xw, (pos[A_[mm]], wk[mm]), 1)
        E = np.array([e.timestamp() for e in W.B.satoshi_events()]); E = E[(E >= W.START) & (E < W.START + W.NW * W.WEEK)]; s = np.bincount(((E - W.START) // W.WEEK).astype(int), minlength=W.NW)[:W.NW].astype(float)
        r = W.corr(W.hp(Xw), W.hp(s[None, :])[0]); order = np.argsort(r); rk = np.empty(len(r)); rk[order] = np.arange(1, len(r) + 1); p2 = np.minimum(1, 2 * np.minimum(rk, len(r) + 1 - rk) / len(r)); lr = p_to_lr(p2, k=12); nw_ = 0
        for j in np.flatnonzero(lr > 1): u.put(unit_key("nntp", N_[keep[j]]), "timing", lr[j], f"weekly activity r {r[j]:+.2f} against Satoshi's, two-sided p {p2[j]:.3g} (x12, post hoc)"); nw_ += 1
        print(f"weekly co-activity: {len(r):,} nntp accounts, {nw_} with LR > 1", flush=True)
    except Exception as e: print("weekly step skipped:", repr(e), flush=True)
    # 6. lead batteries (204): knowledge percentile, battery timing statistics, dip-and-recovery
    for f in sorted(glob.glob(str(RES / "hypothesis/*.json"))):
        try: d = json.load(open(f))
        except Exception: continue
        if not isinstance(d, dict) or "specs" not in d: continue
        units = []
        for sp_ in d["specs"]:
            mm_ = re.match(r"[a-z]:([a-z0-9]+)=(.+)$", sp_)
            if mm_: units.append(unit_key(mm_.group(1), mm_.group(2)))
        if not units: continue
        main = units[0]; ks = d.get("know_summary") or {}
        if ks.get("peers"): pk = max(1.0 / (ks["peers"] + 1), 1.0 - float(ks.get("pct_sources", 0))); u.put(main, "know", float(p_to_lr(pk)), f"battery 204: design sources {ks.get('sources')} ({ks.get('pct_sources')} of {ks['peers']} peers below)")
        tm = d.get("timing") or {}; ps = []
        for w in ("prox30", "prox60", "prox180"):
            if isinstance(tm.get(w), dict): ps.append(2 * min(tm[w].get("p_fewer", 1), tm[w].get("p_more", 1)))
        if isinstance(tm.get("outage"), dict): ps.append(tm["outage"].get("p_fewer", 1))
        if isinstance(tm.get("days"), dict): ps.append(tm["days"].get("p_more_weekly", 1))
        dp = d.get("dip") or {}
        if dp.get("peers"): ps.append(max(1.0 / (dp["peers"] + 1), float(dp.get("pct_dip_and_recover", 1))))
        if ps: pm = max(min(ps), 1 / 2000); u.put(main, "timing", float(p_to_lr(pm, k=8)), f"battery 204: smallest of {len(ps)} timing / dip p-values {pm:.3g} (x8)")
        for o_ in units[1:]: u.get(o_)
    # 7. clock patterns (185 / 186): base rates from the register, three patterns tried
    for f, key, base, lab in (("ukclock.json", None, 133 / 196713, "British clock with his hours"), ("clock_change.json", "G", 10 / 3632, "-0700 Oct 2008 and -0600 Mar 2009 (the white paper's offsets)"),
                              ("clock_change.json", "S", 44 / 10458, "US offset to Jun 2008, British after")):
        d = json.load(open(RES / f"timing/{f}")); rows = d if key is None else d[key]; lr = float(p_to_lr(base, k=3))
        for r_ in rows: u.put(unit_key("nntp", r_["author"]), "clock", lr, f"clock pattern: {lab} (share {base:.2g}, x3)")
    # 8. hand-coded items and person links from the register (named.json)
    NJ = json.load(open(SSD / "fusion/named.json"))
    for it in NJ.get("items", []): u.put(it["unit"], it["family"], it["lr"] if "lr" in it else float(p_to_lr(it["p"], k=it.get("k", 1))), it["why"])
    # 9. address: Covad Los Angeles (lsanca54) posting hosts in eight Microsoft developer groups (all-author header scan); denominators = authors with a resolved posting host
    fa = SSD / "allhosts_msgroups8.jsonl"
    if fa.exists() and (SSD / "logs/AHALL.exit").exists():
        from email.utils import parsedate_to_datetime
        seen = set(); per = defaultdict(lambda: dict.fromkeys(("host_old", "host_recent", "dyn_recent", "static_recent", "dyn_old", "static_old"), False))
        R0, R1, O0 = datetime(2007, 1, 1, tzinfo=timezone.utc), datetime(2009, 2, 1, tzinfo=timezone.utc), datetime(2003, 1, 1, tzinfo=timezone.utc)
        for l in open(fa, errors="replace"):
            try: x = json.loads(l)
            except Exception: continue
            mid = x.get("message-id")
            if mid in seen: continue
            seen.add(mid); fr = (x.get("from") or "").lower(); m = re.search(r"<([^>]+@[^>]+)>", fr); who = (m.group(1) if m else fr).strip()
            try: y = parsedate_to_datetime(x.get("date") or "").astimezone(timezone.utc)
            except Exception: continue
            h = (x.get("nntp-posting-host") or "").lower().split(); h0 = h[0] if h else ""
            if not re.search(r"[a-z]", h0) or any(s in h0 for s in ("phx.gbl", "microsoft", "google", "localhost")): continue      # only resolved client hostnames count
            p_ = per[who]; cov = "lsanca54" in h0 and "covad" in h0
            if R0 <= y < R1: p_["host_recent"] = True; p_["dyn_recent"] |= cov and "dynamic" in h0; p_["static_recent"] |= cov and "dynamic" not in h0
            elif O0 <= y < R0: p_["host_old"] = True; p_["dyn_old"] |= cov and "dynamic" in h0; p_["static_old"] |= cov and "dynamic" not in h0
        cnt = {k: sum(v[k] for v in per.values()) for k in ("host_recent", "host_old", "dyn_recent", "static_recent", "dyn_old", "static_old")}; nr, no = cnt["host_recent"], cnt["host_old"]
        X["address"] = {"authors_with_resolved_host_2007_jan2009": nr, "authors_with_resolved_host_2003_06": no, "covad_la_dynamic_2007_jan2009": cnt["dyn_recent"], "covad_la_static_2007_jan2009": cnt["static_recent"],
                        "covad_la_dynamic_2003_06": cnt["dyn_old"], "covad_la_static_2003_06": cnt["static_old"], "messages": len(seen)}
        AL = {"dyn_recent": (P["ALPHA_DYN"], nr, "dynamic line 2007 - Jan 2009"), "static_recent": (P["ALPHA_STATIC"], nr, "static line 2007 - Jan 2009"),
              "dyn_old": (P["ALPHA_OLD"], no, "dynamic line 2003-06"), "static_old": (P["ALPHA_OLD"] * P["ALPHA_STATIC"] / P["ALPHA_DYN"], no, "static line 2003-06")}
        print("address base rates:", X["address"], flush=True)
        for who, v in per.items():
            c_ = [(a_ * n_ / max(cnt[t], 1), f"Covad Los Angeles {lab} ({cnt[t]} of {n_} authors with a resolved posting host; alpha {a_:.3g})") for t, (a_, n_, lab) in AL.items() if v[t]]
            if c_: lr, why = max(c_); u.put(unit_key("usenet", who), "addr", lr, why)
    else: print("address: header scan not finished -> channel left at 1", flush=True)
    # 10. person links: merge member units (max per family, product for alibis); members are then removed so nobody is counted twice
    merged = {}
    for person, members in NJ.get("persons", {}).items():
        pj = u.get("person|" + person); merged[person] = []
        for nm_ in members:
            j = u.idx.get(nm_)
            if j is None or j == pj: continue
            merged[person].append(nm_); u.words[pj] = max(u.words[pj], u.words[j]); u.vpool[pj] |= u.vpool[j]
            for f in FAMS:
                if f == "alibi": u.raw[f][pj] *= u.raw[f][j]
                elif u.raw[f][j] > u.raw[f][pj]: u.raw[f][pj] = u.raw[f][j]
                u.raw[f][j] = 1.0
            u.note[pj] += [f"[{nm_}] {s}" for s in u.note[j]]; u.note[j] = []; u.names[j] = "#merged"
    X["merged"] = merged
    for k in SATOSHI_KEYS:
        if k in u.idx: u.names[u.idx[k]] = "#satoshi_own"
    n = len(u.names); names = np.array(u.names, dtype=object); ok = np.array([not str(x).startswith("#") for x in u.names])
    vk_ = -np.ones(n, np.int64)
    for j, ks_ in u.vkey.items():
        if j < n: vk_[j] = ks_[0]
    for person, members in merged.items():                         # a merged person keeps a pool key of one of its members
        pj = u.idx["person|" + person]
        for nm_ in members:
            j = u.idx[nm_]
            if j in u.vkey and vk_[pj] < 0: vk_[pj] = u.vkey[j][0]
    np.savez(FU / "units.npz", names=names[ok], words=u.words[:n][ok], vpool=u.vpool[:n][ok], vkey=vk_[ok], **{f: u.raw[f][:n][ok] for f in FAMS})
    notes = {str(u.names[j]): u.note[j] for j in range(n) if ok[j] and u.note[j]}
    json.dump({"extras": X, "notes": notes}, open(FU / "extras.json", "w")); print(f"prep done: {int(ok.sum()):,} units, {len(notes):,} with evidence ({time.time() - t0:.0f}s)", flush=True)


def effective(R, prm):
    q, w = prm["Q"], prm["W"]; L = {f: np.maximum(1.0, (1 - q) * R[f] + q) for f in ("prose", "timing", "clock")}
    L["know"] = np.maximum(1.0, (1 - w) + w * R["know"]); L["addr"] = np.maximum(1.0, R["addr"]); L["alibi"] = R["alibi"]; return L


def posterior(logL, c):
    M = len(logL); mx = logL.max(); s = np.exp(logL - mx).sum(); den = np.logaddexp(math.log(c / M) + mx + math.log(s), math.log(1 - c))
    return np.exp(math.log(c / M) + logL - den), math.exp(math.log(1 - c) - den)


def fuse():
    z = np.load(FU / "units.npz", allow_pickle=True); names = z["names"]; R = {f: z[f] for f in FAMS}; ex = json.load(open(FU / "extras.json")); notes = ex["notes"]; OUT.mkdir(parents=True, exist_ok=True)
    def run(prm):
        L = effective(R, prm); lg = sum(np.log(L[f]) for f in FAMS); ps, po = posterior(lg, prm["C"]); return L, lg, ps, po
    L, logL, post, pout = run(P); o = np.argsort(-logL)[:1000]; M = len(names)
    top = [{"rank": r + 1, "unit": str(names[j]), "log10_LR": round(float(logL[j] / math.log(10)), 3), "posterior": float(post[j]), **{f"LR_{f}": round(float(L[f][j]), 3) for f in FAMS},
            "evidence": notes.get(str(names[j]), [])[:14]} for r, j in enumerate(o)]
    summ = {"params": P, "bound": BOUND, "units": M, "p_none_of_them": pout, "posterior_rank1": float(post[o[0]]), "posterior_top10_sum": float(post[o[:10]].sum()), "posterior_top100_sum": float(post[o[:100]].sum()),
            "posterior_top1000_sum": float(post[o[:1000]].sum()), "LR_needed_for_50pct_alone": (1 - P["C"]) * M / P["C"], "units_with_LR_gt_1": int((logL > 1e-9).sum()), "mean_LR_over_units": float(np.exp(logL).mean()),
            "units_with_family_LR_gt_1": {f: int((L[f] > 1 + 1e-9).sum()) for f in FAMS}, "units_with_family_LR_lt_1": {f: int((L[f] < 1 - 1e-9).sum()) for f in FAMS}}
    grid = []
    for Q_ in (0.5, 0.8, 0.95):
        for C_ in (0.2, 0.5, 0.8):
            for W_ in (0.3, 0.5, 0.8):
                prm = dict(P, Q=Q_, C=C_, W=W_); _, lg, ps, po = run(prm); oo = np.argsort(-lg)[:10]
                grid.append({"Q": Q_, "C": C_, "W": W_, "p_none": po, "top10": [(str(names[j]), round(float(lg[j] / math.log(10)), 2), float(ps[j])) for j in oo]})
    summ["sensitivity"] = grid; summ["leave_one_family_out_top10"] = {}
    for f in FAMS:
        lg = sum(np.log(L[g]) for g in FAMS if g != f); oo = np.argsort(-lg)[:10]; summ["leave_one_family_out_top10"][f] = [(str(names[j]), round(float(lg[j] / math.log(10)), 2)) for j in oo]
    summ["extras"] = {k: v for k, v in ex["extras"].items() if k not in ("verifier_true_lr_by_key", "habit_table", "habit_table_comment", "timing_table")}
    for k in ("habit_table", "habit_table_comment", "timing_table"):
        if k in ex["extras"]: summ["extras"][k] = {kk: vv for kk, vv in ex["extras"][k].items() if not kk.startswith("true_tails")}
    json.dump(top, open(OUT / f"ranking{TAG}.json", "w"), indent=1); json.dump(summ, open(OUT / f"summary{TAG}.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in summ.items() if k not in ("sensitivity", "leave_one_family_out_top10", "extras")}, indent=1))
    for r in top[:40]: print(f"{r['rank']:3d} {r['unit'][:58]:58s} log10LR {r['log10_LR']:6.2f}  post {r['posterior']:.2e}  " + " ".join(f"{f}={r['LR_' + f]:.3g}" for f in FAMS if abs(r['LR_' + f] - 1) > 1e-9))


def sim():
    """planted Satoshi: a host unit is drawn (scenario A: any unit; B: a unit with >= 800 words), and each family is redrawn as the model says it behaves for the true person"""
    z = np.load(FU / "units.npz", allow_pickle=True); R = {f: z[f] for f in FAMS}; words = z["words"]; vpool = z["vpool"]; names = z["names"]; ex = json.load(open(FU / "extras.json"))["extras"]; rng = np.random.default_rng(int(os.environ.get("SEED", "1")))
    L = effective(R, P); logL = sum(np.log(L[f]) for f in FAMS); srt = np.sort(logL); M = len(logL); Q, W_ = P["Q"], P["W"]
    comment = np.array([str(x).startswith(COMMENT_FAM) for x in names]); noknow = np.array([str(x).startswith(("reddit|", "so|")) for x in names])   # arrays loaded once (an NpzFile re-reads on every access)
    HT = (np.array(ex["habit_table"]["edges"]), np.array(ex["habit_table"]["lr"])); ta = np.array(ex["habit_table"]["true_tails"])
    HC = (np.array(ex["habit_table_comment"]["edges"]), np.array(ex["habit_table_comment"]["lr"])); tc = np.array(ex["habit_table_comment"]["true_tails"])
    TT = (np.array(ex["timing_table"]["edges"]), np.array(ex["timing_table"]["lr"])); twg = [np.array(v) for v in ex["timing_table"]["true_tails_by_group"].values()]
    vkey = z["vkey"]; vtrue = [np.array(ex["verifier_true_lr_by_key"][k]) for k in ex.get("verifier_keys", [])]; A = ex.get("address") or {}
    p_rec = A.get("authors_with_resolved_host_2007_jan2009", 0) / M; lr_addr = P["ALPHA_DYN"] * A.get("authors_with_resolved_host_2007_jan2009", 1) / max(A.get("covad_la_dynamic_2007_jan2009", 1), 1) if A else 1.0
    p_tim = sum(NPOOL.values()) / M; NS = int(os.environ.get("NSIM", "20000")); res = {"nsim": NS, "params": P, "bound": BOUND, "units": M, "real_top_log10LR": float(srt[-1] / math.log(10)),
                                                                                 "assumptions": {"timing_coverage": p_tim, "address_record_probability": p_rec, "address_LR_if_seen": lr_addr}}
    for scen, pool in (("A_any_unit", np.arange(M)), ("B_unit_with_800_words", np.flatnonzero(words >= 800))):
        hosts = rng.choice(pool, NS); out = np.empty(NS)
        for s_, h in enumerate(hosts):
            pr = R["prose"][h]; kn = R["know"][h]; tm = R["timing"][h]; ad = R["addr"][h]
            if rng.random() > Q:                                   # he did not disguise his prose: habits (and the verifier, if the unit is in a pool) behave like a true pair
                if words[h] >= 800: pr = max(pr, float(lookup_lr(rng.choice(tc), HC)) if comment[h] else float(lookup_lr(rng.choice(ta), HT)))
                if vpool[h] and vkey[h] >= 0: pr = max(pr, float(rng.choice(vtrue[vkey[h]])))
            if rng.random() < W_ and not noknow[h]: kn = max(kn, float(p_to_lr(rng.beta(P["XI"], 1.0))))        # adjusted p of the true person ~ Beta(XI, 1), the model's own alternative
            if rng.random() < p_tim and rng.random() > Q: tm = max(tm, float(lookup_lr(rng.choice(twg[rng.integers(len(twg))]), TT)))
            if rng.random() < p_rec and rng.random() < P["ALPHA_DYN"]: ad = max(ad, lr_addr)
            out[s_] = (math.log(max(1.0, (1 - Q) * pr + Q)) + math.log(max(1.0, (1 - Q) * tm + Q)) + math.log(L["clock"][h]) + math.log(max(1.0, (1 - W_) + W_ * kn)) + math.log(max(1.0, ad)) + math.log(R["alibi"][h]))
        rank = M - np.searchsorted(srt, out, side="right") + 1; post = (P["C"] / M) * np.exp(out) / ((P["C"] / M) * (np.exp(logL).sum() + np.exp(out)) + 1 - P["C"])
        res[scen] = {"P_rank1": float((rank == 1).mean()), "P_top10": float((rank <= 10).mean()), "P_top100": float((rank <= 100).mean()), "P_top1000": float((rank <= 1000).mean()), "median_rank": float(np.median(rank)),
                     "planted_log10LR_q50_q90_q99_max": [float(x / math.log(10)) for x in np.quantile(out, [.5, .9, .99, 1])], "planted_posterior_q50_q90_q99_max": [float(x) for x in np.quantile(post, [.5, .9, .99, 1])]}
    OUT.mkdir(parents=True, exist_ok=True); json.dump(res, open(OUT / f"simulation{TAG}.json", "w"), indent=1); print(json.dumps(res, indent=1))


if __name__ == "__main__":
    {"prep": prep, "fuse": fuse, "sim": sim}[sys.argv[1]]()
