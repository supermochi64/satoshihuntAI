"""Activity family: does an entry's posting activity run against Satoshi's own activity?  (time-budget test, 26 Nov 2026; spec research_notes/Publication package/activity_spec.md)

IDEA (generalised from the deep dive on lead L-591, qb_activity.py)
  If the person behind Satoshi kept another public identity, his own Bitcoin workload should displace that identity's posting: the other account's
  monthly activity runs AGAINST Satoshi's.  The test is run on every entry of the publication ranking (240) that has dated posts in a held source.

DEFINITIONS
  Satoshi series  dated events he SENT (forum posts, list e-mails, private e-mails sent by him, SVN commits), one event per minute, monthly counts
                  (corpus/satoshi/{emails,forum_posts}.jsonl, supplementary/{private_emails,commits}.jsonl; received mails dropped as in 180)
  window W        2008-11 .. 2010-12 (26 months; wiki edits are held only for 2009-01 .. 2010-10, so wiki entries use those 22 months)
  extended        2008-08 .. 2011-04, wherever the source covers it (description only)
  entry series    monthly event counts in W (one event per minute, deduplicated across the entry's accounts and documents) in its population source:
                  the held source WITH a population in which it has the most events.  Posts in sources without a population (blogs, LessWrong,
                  press) and in its other sources are description only (they appear in the calendars).  Testable if >= 5 events.
  statistic       Pearson r between the entry's monthly counts and Satoshi's (primary); high-passed weekly r as in 214 (description)
  population      accounts of the population source whose W count is within 0.5-2x of the entry's (the entry's own accounts and Satoshi's excluded)
  p               (number of population accounts with r <= entry's r + 1) / (N + 1)        (lower tail: activity runs against Satoshi's)
  planted model   every population account: a ~ U(0,1); each month thinned c' = Binomial(c, 1 - a S_m / max S) (Satoshi's work displaces the
                  other identity in proportion to his workload; a = 0 is no effect).  f_H = density of the planted p' (computed against the same
                  size-matched population), f_0 = density of the population's own p, on fixed p bins (= f_H / f_0 in r, since p is monotone in r);
                  smoothed toward uniform (2 pseudo-counts), made non-increasing in p (= non-increasing in r; PAVA) and capped at the
                  Sellke-Bayarri-Berger bound 1 / (-e p ln p) for p < 1/e (1 above).  Raw LR = that curve at the entry's p.
  damping         activity is controllable: max(1, (1 - Q) LR + Q), Q 0.8 (columns Q 0.5 / 0.95; "undamped" = max(1, LR)).  It can only raise.
  universe        E0[damped LR] = mean over the 7.6 M universe units (units.npz) of the damped LR each unit would get (banded population, the same
                  curve; units without >= 5 events in a held source count 1).  240 multiplies S_universe and the unnamed precursor slots by it.

SOURCES (box)
  slashdot  satoshis_ssd/qb/pop/monthly.npz (monthly counts 1998-2014 of all 349,797 accounts, from the full 35.5 M dump; qb_pop.py);
            exact times for daily / weekly from the 180 timing cache (site clock + 11 h)
  reddit, hn, soall (Stack Overflow posts + comments), nntp (all text Usenet), wiki   the 180 timing caches (A, T, names)
  mail      list Date headers: corpus/population/*/messages.jsonl, gmane*/ and toolchain/*.jsonl, the metzdowd cryptography list Oct 2008 - Dec 2010
  btalk     BitcoinTalk bulk export 2009-2012 (bitcointalk_bulk/early_posts)
  osr       OSR developer community posts (corpus/population/osr_community, corpus/candidates/_osr)
  named public candidates: their held dated posts in corpus/candidates/<name>/ (lists, forum, blog) plus their member accounts (named_candidates.json)
  The entries are read at runtime from research/ranking/ranking_private.json (private_unit), universe_stats.json (units_top) and candidate_details.json;
  this file names nobody.

OUTPUT  analysis/results/activity/entries.json (per entry; LOCAL / private: keyed by unit id), calibration.json (aggregate), satoshi.json
USAGE   box: cd ~/satoshis && .venv/bin/python analysis/scripts/241_activity.py          (PLANT_K=4 PLANT_CAP=300000; numpy only, minutes)
SHADOW  (27 Nov 2026; defaults unchanged) ACT_FUSION_DIR, ACT_RANKING, ACT_STATS, ACT_OUT (repo-relative or absolute), UNITS_NPZ; see research/ranking/README.md, "Shadow runs".
"""
import calendar, glob, gzip, json, math, os, re, sys, time, zlib
from email.utils import parsedate_tz
from multiprocessing import Pool
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
SSD = Path.home() / "satoshis_ssd"; TC = SSD / "timing_cache"; QBPOP = SSD / "qb/pop"; WORK = Path(os.environ.get("ACT_WORK", str(SSD / "activity")))
USB = Path("/mnt/usb/satoshis_data"); RK = ROOT / "research/ranking"; FUS = ROOT / os.environ.get("ACT_FUSION_DIR", "analysis/results/fusion"); OUT = ROOT / os.environ.get("ACT_OUT", "analysis/results/activity")
RANKING = ROOT / os.environ.get("ACT_RANKING", "research/ranking/ranking_private.json"); USTATS = ROOT / os.environ.get("ACT_STATS", "research/ranking/universe_stats.json")   # shadow runs only
UNITS = Path(os.environ.get("UNITS_NPZ", str(SSD / "fusion/units.npz")))
Y0 = 1998; NMON = (2015 - Y0) * 12
def mi(y, m): return (y - Y0) * 12 + m - 1
def mlabel(k): return f"{Y0 + k // 12}-{k % 12 + 1:02d}"
W0, W1 = mi(2008, 11), mi(2010, 12) + 1; X0, X1 = mi(2008, 8), mi(2011, 4) + 1
WSTART = calendar.timegm((2008, 11, 3, 0, 0, 0)); WEEK = 604800; NW = 113; HPH = 6
QS = (0.5, 0.8, 0.95); QMAIN = 0.8
PB = np.array([0.0, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.35, 0.5, 0.75, 1.0])
PLANT_K = int(os.environ.get("PLANT_K", "4")); PLANT_CAP = int(os.environ.get("PLANT_CAP", "300000")); ALPHA = 2.0; MIN_EV = 5
SLASH_OFFSET = 11 * 3600                                                    # Slashdot site clock -> UTC (UTC-11 in practice)
MIN0 = calendar.timegm((1985, 1, 1, 0, 0, 0)) // 60
rng = np.random.default_rng(241)
# held coverage of each source in month indices [start, end)
COV = {"slashdot": (0, NMON), "reddit": (W0, W1), "hn": (W0, W1), "soall": (W0, W1), "nntp": (W0, W1), "wiki": (mi(2009, 1), mi(2010, 10) + 1),
       "mail": (0, NMON), "btalk": (mi(2008, 11), mi(2012, 12) + 1), "osr": (mi(2008, 10), NMON), "docs": (0, NMON)}
LABEL = {"slashdot": "Slashdot", "reddit": "Reddit", "hn": "Hacker News", "soall": "Stack Overflow (posts and comments)", "nntp": "Usenet (all text groups)",
         "wiki": "English Wikipedia edits", "mail": "mailing lists (crypto, P2P, digital-cash, toolchain, gmane)", "btalk": "BitcoinTalk", "osr": "OSR developer community"}
UNIT_FAM = {"slashdot": "slashdot", "reddit": "reddit", "hn": "hn", "so": "soall", "nntp": "nntp", "wiki": "wiki", "mail": "mail", "btalk": "btalk", "osr": "osr"}
# named entries whose own documented account is a universe unit not listed in named_candidates.json (public figures; the same keys appear in 240)
EXTRA_MEMBERS = {"david-schwartz": ["mail|davids@webmaster.com"]}
DOC_SKIP_GENRE = {"press", "company", "paper", "essay", "doc", "code_comment"}


def log(*a): print(time.strftime("%H:%M:%S"), *a, flush=True)
def load(p):
    with open(p) as f: return json.load(f)
def tmonths(T): return T.astype("datetime64[s]").astype("datetime64[M]").astype(np.int64) - (Y0 - 1970) * 12
def iso_ts(s):
    s = str(s)
    try: return calendar.timegm((int(s[0:4]), int(s[5:7]), int(s[8:10]), int(s[11:13] or 0), int(s[14:16] or 0), int(s[17:19] or 0)))
    except Exception:
        try: return calendar.timegm((int(s[0:4]), int(s[5:7]), int(s[8:10]), 12, 0, 0))
        except Exception: return None
def rfc_ts(s):
    p = parsedate_tz(s or "")
    if not p: return None
    y = p[0]; y += 2000 if y < 50 else (1900 if y < 100 else 0)
    try: return calendar.timegm((y,) + tuple(p[1:6])) - (p[9] or 0)
    except Exception: return None
def sbb(p): return 1.0 / (-math.e * p * math.log(p)) if 0 < p < 1 / math.e else 1.0
def damp(x, q): return max(1.0, (1 - q) * x + q)


def dedup(A, T):
    """one event per account and minute"""
    m = (T // 60 >= MIN0) & (T // 60 < MIN0 + (1 << 25)); key = (A[m].astype(np.int64) << 25) | (T[m] // 60 - MIN0); key = np.unique(key)
    return (key >> 25).astype(np.int32), ((key & ((1 << 25) - 1)) + MIN0) * 60


def corr(X, s):
    """Pearson r of every row of X with s (rows without variance -> 0), in chunks"""
    s = np.asarray(s, np.float64); sc = s - s.mean(); ss = np.sqrt((sc ** 2).sum()); out = np.zeros(len(X))
    for a in range(0, len(X), 200000):
        Xc = np.asarray(X[a:a + 200000], np.float64); Xc = Xc - Xc.mean(1, keepdims=True); d = np.sqrt((Xc ** 2).sum(1)) * ss
        out[a:a + 200000] = np.where(d > 0, (Xc @ sc) / np.where(d > 0, d, 1), 0.0)
    return out


def hp(X):
    """rows minus their centred moving average of 2H+1 weeks (window shrinks at the edges), as in 214"""
    X = np.atleast_2d(np.asarray(X, float)); n = X.shape[1]; c = np.cumsum(np.pad(X, ((0, 0), (1, 0))), axis=1); i = np.arange(n)
    lo = np.maximum(0, i - HPH); hi = np.minimum(n, i + HPH + 1); return X - (c[:, hi] - c[:, lo]) / (hi - lo)


def pava_dec(y, w):
    """weighted isotonic regression, non-increasing"""
    y = [float(v) for v in y]; w = [float(v) for v in w]; blocks = []
    for v, ww in zip(y, w):
        blocks.append([v, ww, 1])
        while len(blocks) > 1 and blocks[-2][0] < blocks[-1][0]:
            v2, w2, n2 = blocks.pop(); v1, w1, n1 = blocks.pop(); blocks.append([(v1 * w1 + v2 * w2) / (w1 + w2), w1 + w2, n1 + n2])
    out = []
    for v, ww, n in blocks: out += [v] * n
    return np.array(out)


def lr_curve(ph, p0):
    """LR per p bin: (planted density / population density), smoothed, non-increasing in p"""
    w = np.diff(PB); kh = np.histogram(ph, PB)[0].astype(float); k0 = np.histogram(p0, PB)[0].astype(float)
    fh = (kh + ALPHA * w) / (kh.sum() + ALPHA); f0 = (k0 + ALPHA * w) / (k0.sum() + ALPHA)
    return pava_dec(fh / f0, kh + k0 + 1), kh, k0


def curve_at(curve, p): return curve[min(len(curve) - 1, max(0, int(np.searchsorted(PB, p, side="right")) - 1))]


# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
# Satoshi
# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
def satoshi_events(sent_only=True):
    ev = []
    for f, k in (("emails.jsonl", "date"), ("forum_posts.jsonl", "date"), ("supplementary/private_emails.jsonl", "date_utc"), ("supplementary/commits.jsonl", "date_utc")):
        for l in open(ROOT / "corpus/satoshi" / f):
            x = json.loads(l)
            if sent_only and "from" in x and "satoshi" not in str(x["from"]).lower(): continue
            v = x.get(k) if x.get(k) not in (None, "None", "") else x.get("date_utc_assumed")
            if v in (None, "None", ""): continue
            t = iso_ts(v)
            if t: ev.append(t // 60 * 60)
    return np.unique(np.array(ev, np.int64))


def monthly_of(T, w=None):
    m = tmonths(np.asarray(T, np.int64)); k = (m >= 0) & (m < NMON); return np.bincount(m[k], weights=None if w is None else w[k], minlength=NMON)[:NMON].astype(np.int64)


def weekly_of(T):
    w = (np.asarray(T, np.int64) - WSTART) // WEEK; k = (w >= 0) & (w < NW); return np.bincount(w[k], minlength=NW)[:NW].astype(float)


def daily_of(T, a, b):
    T = np.asarray(T, np.int64); d = T[(T >= a) & (T < b)].astype("datetime64[s]").astype("datetime64[D]"); u, c = np.unique(d, return_counts=True)
    return {str(x): int(y) for x, y in zip(u, c)}


# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
# event caches built here (mail, btalk, osr); the 180 caches are read as they are
# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
PIPER = re.compile(r"(?m)^From \S+ at \S+ +\w{3} \w{3} [ \d]\d [\d:]{8} \d{4}\n"); YMD = re.compile(r"^(\d\d)-(\d{1,2})-(\d{1,2}) (\d\d):(\d\d):(\d\d)")


def _mail_file(f):
    keys, ts = [], []
    if f.endswith(".txt.gz"):                                              # pipermail month file (metzdowd cryptography list)
        raw = gzip.open(f, "rt", errors="replace").read()
        for m in PIPER.split(raw)[1:]:
            sep = m.find("\n\n"); h = dict(re.findall(r"(?m)^(From|Date): *(.*)$", m[:sep if sep > 0 else 3000])); fr = re.match(r"(\S+) at (\S+)", h.get("From", "")); t = rfc_ts(h.get("Date", ""))
            if fr and t: keys.append((fr[1] + "@" + fr[2]).lower()); ts.append(t)
        return keys, ts
    for l in open(f, errors="replace"):
        try: d = json.loads(l)
        except Exception: continue
        who = ""
        for k in ("author_email", "addr", "author_name", "name"):
            v = d.get(k)
            if v and v != "None": who = str(v).strip().lower(); break
        if not who: continue
        t = None; v = d.get("datetime_utc")
        if v and v != "None": t = iso_ts(v)
        if t is None:
            raw = d.get("date_raw") or d.get("date") or ""
            if raw and raw != "None":
                t = rfc_ts(raw)
                if t is None:
                    m = YMD.match(raw)
                    if m: t = calendar.timegm((2000 + int(m[1]), int(m[2]), int(m[3]), int(m[4]), int(m[5]), int(m[6])))
        if t: keys.append(who[:100]); ts.append(t)
    return keys, ts


def _btalk_file(f):
    keys, ts = [], []
    for l in gzip.open(f, "rt", errors="replace"):
        try: x = json.loads(l)
        except Exception: continue
        if x.get("author_handle") and x.get("datetime_source"):
            t = iso_ts(str(x["datetime_source"]).replace(" ", "T"))
            if t: keys.append(str(x["author_handle"])); ts.append(t)
    return keys, ts


def _osr_file(f):
    keys, ts = [], []; own = re.sub(r"_(timed|actions)$", "", Path(f).stem) if f.endswith(("_timed.jsonl", "_actions.jsonl")) else None
    for l in open(f, errors="replace"):
        try: x = json.loads(l)
        except Exception: continue
        u = own or x.get("username")
        v = x.get("time_utc") or x.get("created_at") or x.get("stored")
        t = iso_ts(v) if v else None
        if u and t: keys.append(str(u).lower()); ts.append(t)
    return keys, ts


def build_cache(name, files, fn, nproc=8):
    f = WORK / f"{name}_events.npz"
    if f.exists():
        z = np.load(f, allow_pickle=True); return z["names"], z["A"], z["T"]
    ids = {}; A, T = [], []
    with Pool(nproc) as pool:
        for keys, ts in pool.imap_unordered(fn, files):
            if not keys: continue
            A.append(np.array([ids.setdefault(k, len(ids)) for k in keys], np.int32)); T.append(np.array(ts, np.int64))
    A = np.concatenate(A) if A else np.zeros(0, np.int32); T = np.concatenate(T) if T else np.zeros(0, np.int64); names = np.array(list(ids), dtype=object)
    WORK.mkdir(parents=True, exist_ok=True); np.savez(f, names=names, A=A, T=T); return names, A, T


def mail_files():
    P = ROOT / "corpus/population"
    fs = glob.glob(str(P / "*/messages.jsonl")) + glob.glob(str(P / "gmane*/*.jsonl")) + glob.glob(str(P / "toolchain/*.jsonl"))
    fs += sorted(glob.glob("/mnt/usb/satoshis_data/claude_ml/cryptography_late/*.txt.gz"))
    return sorted(set(fs), key=lambda x: -os.path.getsize(x))


# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
# sources
# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
class Src:
    def __init__(self, name, names, A=None, T=None, counts=None, key=lambda k: k):
        self.name = name; self.names = names; self.A = A; self.T = T; self.counts = counts; self.key = key; self._idx = None
        c0, c1 = COV[name]; self.wm = (max(W0, c0), min(W1, c1)); self.xm = (max(X0, c0), min(X1, c1))

    def index(self):
        if self._idx is None: self._idx = {str(x): i for i, x in enumerate(self.names)}
        return self._idx

    def lookup(self, k): return self.index().get(self.key(k), -1)


def load_source(name):
    t0 = time.time()
    if name == "slashdot":
        z = np.load(QBPOP / "monthly.npz"); uids = z["uids"]; C = z["counts"]; assert int(z["y0"]) == Y0
        s = Src(name, uids, counts=C, key=lambda k: str(k).split(":", 1)[0])
        zt = np.load(TC / "slashdot.npz", allow_pickle=True); uid = np.array([str(x).split(":", 1)[0] for x in zt["names"]], dtype=object)
        pos = {str(u): i for i, u in enumerate(uids)}; mp_ = np.array([pos.get(u, -1) for u in uid], np.int64); A = mp_[zt["A"]]; k = A >= 0
        s.A, s.T = dedup(A[k].astype(np.int32), zt["T"][k].astype(np.int64) + SLASH_OFFSET)          # exact times (2008-2010) for daily / weekly only
    elif name in ("reddit", "hn", "soall", "nntp", "wiki"):
        z = np.load(TC / f"{name}.npz", allow_pickle=True); A, T = dedup(z["A"], z["T"].astype(np.int64))
        s = Src(name, z["names"], A, T, key=(lambda k: str(k)[3:] if str(k).startswith("so:") else str(k)) if name == "soall" else (lambda k: str(k)))
    elif name == "mail":
        names, A, T = build_cache("mail", mail_files(), _mail_file); A, T = dedup(A, T); s = Src(name, names, A, T, key=lambda k: str(k).lower())
    elif name == "btalk":
        names, A, T = build_cache("btalk", sorted(glob.glob(str(USB / "bitcointalk_bulk/early_posts/posts_20*.jsonl.gz"))), _btalk_file, 4); A, T = dedup(A, T); s = Src(name, names, A, T)
    elif name == "osr":
        fs = sorted(glob.glob(str(ROOT / "corpus/population/osr_community/*.jsonl"))) + sorted(glob.glob(str(ROOT / "corpus/candidates/_osr/*_topics_outside.jsonl")))
        fs += [f for f in sorted(glob.glob(str(ROOT / "corpus/candidates/_osr/*_timed.jsonl")))]
        fs += [f for f in sorted(glob.glob(str(ROOT / "corpus/candidates/_osr/*_actions.jsonl"))) if not os.path.exists(f.replace("_actions", "_timed"))]
        names, A, T = build_cache("osr", fs, _osr_file, 4); A, T = dedup(A, T); s = Src(name, names, A, T, key=lambda k: str(k).lower())
    log(f"source {name}: accounts {len(s.names):,} events {0 if s.T is None else len(s.T):,} ({time.time() - t0:.0f} s)")
    return s


def satoshi_like(s):
    """account indices of Satoshi's own accounts in a source (excluded from populations)"""
    return np.array([i for i, x in enumerate(s.names) if "satoshi" in str(x).lower()], np.int64) if s.name in ("mail", "btalk") else np.zeros(0, np.int64)


def pool_of(s, S):
    """window counts of every account with >= 3 events in the source's window; r with Satoshi's series"""
    m0, m1 = s.wm; nm = m1 - m0
    if s.counts is not None:
        n = s.counts[:, m0:m1].sum(1); idx = np.flatnonzero(n >= 3); X = s.counts[idx, m0:m1].astype(np.int32)
    else:
        M = tmonths(s.T); k = (M >= m0) & (M < m1); Ak = s.A[k]; Mk = M[k] - m0; n = np.bincount(Ak, minlength=len(s.names)); idx = np.flatnonzero(n >= 3)
        pos = -np.ones(len(s.names), np.int64); pos[idx] = np.arange(len(idx)); j = pos[Ak]; ok = j >= 0
        X = np.bincount(j[ok] * nm + Mk[ok], minlength=len(idx) * nm).reshape(len(idx), nm).astype(np.int32)
    bad = np.isin(idx, satoshi_like(s)); idx, X = idx[~bad], X[~bad]
    s.pidx = idx; s.pX = X; s.pn = X.sum(1); s.pr = corr(X, S[m0:m1]); s.ppos = -np.ones(len(s.names), np.int64); s.ppos[idx] = np.arange(len(idx))
    o = np.argsort(s.pn, kind="stable"); s.pn_sorted = s.pn[o]; s.p_order = o


def plant(s, S):
    """planted time-budget draws: r' and n' of thinned copies of (up to PLANT_CAP) pool accounts, PLANT_K draws each"""
    m0, m1 = s.wm; sv = S[m0:m1].astype(float); frac = sv / sv.max(); n = len(s.pX)
    rows = rng.choice(n, PLANT_CAP, replace=False) if n > PLANT_CAP else np.arange(n); R, N = [], []
    for a in range(0, len(rows), 50000):
        Xc = s.pX[rows[a:a + 50000]].astype(np.int64)
        for _ in range(PLANT_K):
            aa = rng.random(len(Xc))[:, None]; Xp = rng.binomial(Xc, 1 - aa * frac[None, :]); R.append(corr(Xp, sv)); N.append(Xp.sum(1))
    s.hr = np.concatenate(R); s.hn = np.concatenate(N); o = np.argsort(s.hn, kind="stable"); s.hr, s.hn = s.hr[o], s.hn[o]


def window_sel(s, lo, hi):
    a = np.searchsorted(s.pn_sorted, lo, side="left"); b = np.searchsorted(s.pn_sorted, hi, side="right"); return s.p_order[a:b]


def planted_sel(s, lo, hi, cap=200000):
    a = np.searchsorted(s.hn, lo, side="left"); b = np.searchsorted(s.hn, hi, side="right"); r = s.hr[a:b]
    return r if len(r) <= cap else r[rng.choice(len(r), cap, replace=False)]


def bands(s):
    """per pool account with >= 5 events: raw LR from its own size band (centres 5 * 2^(b/4), population 0.5-2x); planted recovery at p <= 0.05; pooled curve"""
    n = s.pn; lr = np.ones(len(n)); p_acc = np.ones(len(n)); t = n >= MIN_EV; b = np.full(len(n), -1); b[t] = np.round(4 * np.log2(n[t] / MIN_EV)).astype(int)
    hb = np.full(len(s.hn), -1); th = s.hn >= MIN_EV; hb[th] = np.round(4 * np.log2(s.hn[th] / MIN_EV)).astype(int)
    rec_hit = rec_n = 0; KH = np.zeros(len(PB) - 1); K0 = np.zeros(len(PB) - 1); per = []
    for bb in np.unique(b[t]):
        c = MIN_EV * 2 ** (bb / 4); sel = window_sel(s, 0.5 * c, 2 * c); rp = np.sort(s.pr[sel]); N = len(rp)
        if N < 20: continue
        p0 = np.searchsorted(rp, rp + 1e-12, side="right") / N
        ph = (np.searchsorted(rp, planted_sel(s, 0.5 * c, 2 * c) + 1e-12, side="right") + 1) / (N + 1)
        cur, kh, k0 = lr_curve(ph, p0); KH += kh; K0 += k0
        mem = np.flatnonzero(b == bb); pm = np.searchsorted(rp, s.pr[mem] + 1e-12, side="right") / N; p_acc[mem] = pm
        lr[mem] = np.minimum(cur[np.clip(np.searchsorted(PB, pm, side="right") - 1, 0, len(cur) - 1)], [sbb(x) for x in pm])
        hm = s.hr[hb == bb]
        if len(hm):
            pp = (np.searchsorted(rp, hm + 1e-12, side="right") + 1) / (N + 1); rec_hit += int((pp <= 0.05).sum()); rec_n += len(pp)
        per.append({"band_centre_events": round(float(c), 1), "population": int(N), "curve": [round(float(x), 4) for x in cur]})
    w = np.diff(PB); pooled = pava_dec(((KH + ALPHA * w) / (KH.sum() + ALPHA)) / ((K0 + ALPHA * w) / (K0.sum() + ALPHA)), KH + K0 + 1)
    s.lr_raw = lr; s.p_acc = p_acc
    return {"planted_recovery_p05": rec_hit / max(rec_n, 1), "planted_n": int(rec_n), "pooled_curve": [round(float(x), 4) for x in pooled], "p_bins": PB.tolist(),
            "planted_density_counts": KH.astype(int).tolist(), "population_density_counts": K0.astype(int).tolist(), "bands": per,
            "testable_accounts": int(t.sum()), "pool_accounts_ge3": int(len(n))}


# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
# entries
# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
def expand(keys, persons):
    out = []
    for k in keys:
        if k.startswith("person|") and k.split("|", 1)[1] in persons: out += expand(persons[k.split("|", 1)[1]], persons)
        else: out.append(k)
    return out


def doc_family(x):
    g = str(x.get("genre") or "").lower(); src = str(x.get("source") or "").lower()
    if g in DOC_SKIP_GENRE: return None
    if "bitcointalk" in src or g == "forum": return "btalk"
    if g == "email" or re.search(r"list|mail|cypherpunks|cryptography|extrop|coderpunks|p2p|hashcash", src): return "mail"
    return "docs"


def doc_events(d):
    """dated posts in a candidate folder: (family, unix time) pairs; date-only rows get a pseudo minute so that same-day posts stay distinct"""
    ev = []
    for f in sorted(glob.glob(str(d / "*.jsonl")) + glob.glob(str(d / "*.json_lines"))):
        if "probable" in f or Path(f).name in ("texts.jsonl",): continue
        for l in open(f, errors="replace"):
            try: x = json.loads(l)
            except Exception: continue
            if not isinstance(x, dict): continue
            fam = doc_family(x)
            if fam is None: continue
            v = next((x[k] for k in ("datetime_utc", "time_utc", "date_utc") if x.get(k) not in (None, "None", "")), None)
            t = iso_ts(v) if v else None
            if t is None:
                v = x.get("date") or x.get("sort_date")
                if not v or not str(v)[:4].isdigit(): continue
                t = iso_ts(str(v)[:10])
                if t is None: continue
                t = t - 12 * 3600 + (zlib.crc32(str(x.get("id") or x.get("title") or l[:200]).encode("utf-8", "replace")) % 1440) * 60
            ev.append((fam, t))
    return ev


def entry_specs():
    det = load(ROOT / os.environ["CAND_DETAILS"] if os.environ.get("CAND_DETAILS") else RK / "candidate_details.json"); NC = load(FUS / "named_candidates.json")["candidates"]; persons = load(FUS / "named.json")["persons"]
    if (FUS / "named_persons.private.json").exists(): persons.update(load(FUS / "named_persons.private.json")["persons"])     # shadow v85: member lists of private persons
    us = load(USTATS); rp = load(RANKING); cdirs = {p.name: p for p in (ROOT / "corpus/candidates").iterdir() if p.is_dir()}
    units = set(us["units_top"]) | {c["private_unit"] for c in rp["candidates"] if c.get("private_unit")}
    specs = {u: {"kind": "unit", "members": expand([u], persons), "dirs": []} for u in sorted(units)}
    for cid, c in det["candidates"].items():
        s = c["score"]; slug = s.get("slug"); mem = []
        if c["kind"] == "group": specs["named:" + cid] = {"kind": "group", "members": [], "dirs": []}; continue
        if s["type"] == "named217": mem = expand(NC.get(slug, {}).get("members", []), persons)
        mem += EXTRA_MEMBERS.get(cid, [])
        names = {cid.replace("-", "_")} | ({slug} if slug else set())
        dirs = [cdirs[n] for n in sorted(cdirs) if n in names or any(n.startswith(x + "_pre") for x in names)]
        specs["named:" + cid] = {"kind": c["kind"], "members": mem, "dirs": dirs}
    return specs, rp


def slashdot_extra(acct, uids_needed):
    """deep-dive description tests for Slashdot accounts (qb_ids.py logic): v0.1 API-identifier IDF score rank and double-space share percentile,
    each against accounts with 0.5-2x the pre-Nov-2008 words"""
    import pickle
    A = pickle.load(open(QBPOP / "acct.pkl", "rb")); W = A["words_pre"]; ID = A["ids"]; d2, d1 = A["ds2"], A["ds1"]
    N = len(W); from collections import Counter
    df = Counter(k for s in ID.values() for k in s); idf = {k: math.log(N / df[k]) for k in df}
    us = np.array(list(W)); wv = np.array([W[u] for u in us], float)
    sc = np.array([sum(idf[k] for k in ID.get(u, []) if df[k] <= 0.01 * N) for u in us]); dd = np.array([d2.get(u, 0) + d1.get(u, 0) for u in us], float)
    fr = np.array([d2.get(u, 0) for u in us], float) / np.maximum(dd, 1); pos = {u: i for i, u in enumerate(us)}; out = {}
    for u in uids_needed:
        i = pos.get(u)
        if i is None: out[u] = None; continue
        band = (wv >= 0.5 * wv[i]) & (wv <= 2 * wv[i]); fb = band & (dd >= 200)
        out[u] = {"words_pre_nov2008": int(wv[i]), "api_ids_distinct": len(ID.get(u, [])), "api_idf_rank": int((sc[band] > sc[i]).sum()) + 1, "api_band": int(band.sum()),
                  "double_space_share": round(float(fr[i]), 3) if dd[i] >= 200 else None,
                  "double_space_pctl": round(float((fr[fb] < fr[i]).mean()), 4) if dd[i] >= 200 and fb.sum() else None, "double_space_band": int(fb.sum())}
    return out


def evaluate(s, x, S, excl):
    """r, p, population size and raw LR of an entry series x (counts over s.wm) against s's size-matched population"""
    m0, m1 = s.wm; n = int(x.sum()); r = float(corr(x[None, :], S[m0:m1])[0])
    sel = window_sel(s, 0.5 * n, 2 * n)
    if len(excl): sel = sel[~np.isin(s.pidx[sel], excl)]
    rp = np.sort(s.pr[sel]); N = len(rp)
    if N < 20: return {"r": r, "pop_n": N, "p": None, "lr_raw": 1.0, "note": "population below 20 accounts"}
    p = (int(np.searchsorted(rp, r + 1e-12, side="right")) + 1) / (N + 1)
    p0 = np.searchsorted(rp, rp + 1e-12, side="right") / N; ph = (np.searchsorted(rp, planted_sel(s, 0.5 * n, 2 * n) + 1e-12, side="right") + 1) / (N + 1)
    cur, kh, k0 = lr_curve(ph, p0); raw = float(min(curve_at(cur, p), sbb(p)))
    return {"r": r, "p": p, "pop_n": N, "lr_raw": raw, "lr_curve_uncapped": float(curve_at(cur, p)), "sbb_cap": sbb(p), "planted_n": int(kh.sum())}


def main():
    T0 = time.time(); OUT.mkdir(parents=True, exist_ok=True); WORK.mkdir(parents=True, exist_ok=True)
    Sev = satoshi_events(); S = monthly_of(Sev).astype(float); Su = monthly_of(satoshi_events(False)).astype(float); Swk = weekly_of(Sev)
    log(f"Satoshi: {len(Sev)} sent events (one per minute), {int(S[W0:W1].sum())} in W, {int(S[X0:X1].sum())} in the extended window")
    specs, rp = entry_specs(); log(f"entries: {len(specs)} ({sum(1 for k in specs if k.startswith('named:'))} named / group, {sum(1 for k in specs if not k.startswith('named:'))} universe units)")
    # members per source family
    need = {}
    for key, sp in specs.items():
        for m in sp["members"]:
            fam = UNIT_FAM.get(m.split("|", 1)[0])
            if fam: need.setdefault(fam, set()).add(m.split("|", 1)[1])
    # universe unit keys per family (for E0)
    zu = np.load(UNITS, allow_pickle=True); unames = zu["names"]; Mu = len(unames); ufam = {}
    for x in unames:
        f, k = str(x).split("|", 1); ufam.setdefault(UNIT_FAM.get(f, "none"), []).append(k)
    del zu, unames; log(f"universe units {Mu:,}: " + ", ".join(f"{f} {len(v):,}" for f, v in sorted(ufam.items(), key=lambda t: -len(t[1]))))
    E0 = {"units_by_family": {f: len(v) for f, v in ufam.items()}}; sums = {q: float(len(ufam.get("none", []))) for q in QS + ("undamped",)}; fam_e0 = {}
    SRC = {}; CAL = {}; member_data = {}
    for name in ("slashdot", "reddit", "hn", "soall", "nntp", "wiki", "mail", "btalk", "osr"):
        s = load_source(name); pool_of(s, S); plant(s, S); CAL[name] = bands(s)
        CAL[name].update({"label": LABEL[name], "window": [mlabel(s.wm[0]), mlabel(s.wm[1] - 1)], "accounts": int(len(s.names))})
        # E0 over this family's universe units
        keys = ufam.get(name, []); ix = np.array([s.lookup(k) for k in keys], np.int64) if keys else np.zeros(0, np.int64); pp = np.where(ix >= 0, s.ppos[np.maximum(ix, 0)], -1)
        lr = np.where(pp >= 0, s.lr_raw[np.maximum(pp, 0)], 1.0); tst = (pp >= 0) & (np.where(pp >= 0, s.pn[np.maximum(pp, 0)], 0) >= MIN_EV)
        lr = np.where(tst, lr, 1.0); fe = {"units": len(keys), "units_testable": int(tst.sum())}
        for q in QS: v = np.maximum(1.0, (1 - q) * lr + q); fe[f"E0_Q{q}"] = float(v.mean()) if len(v) else 1.0; sums[q] += float(v.sum())
        v = np.maximum(1.0, lr); fe["E0_undamped"] = float(v.mean()) if len(v) else 1.0; sums["undamped"] += float(v.sum())
        tp = s.lr_raw[s.pn >= MIN_EV]; fe["E0_Q0.8_over_testable_accounts"] = float(np.maximum(1, 0.2 * tp + 0.8).mean()) if len(tp) else 1.0
        fam_e0[name] = fe; CAL[name]["E0"] = fe
        # member accounts: monthly vectors, exact times
        want = {k: s.lookup(k) for k in sorted(need.get(name, []))}; wi = np.array([i for i in want.values() if i >= 0], np.int64)
        if s.T is not None and len(wi): mk = np.isin(s.A, wi); subA, subT = s.A[mk], s.T[mk]
        for k, i in want.items():
            if i < 0: member_data[f"{name}|{k}"] = None; continue
            t = subT[subA == i] if s.T is not None else np.zeros(0, np.int64)
            mon = s.counts[i].astype(np.int64) if s.counts is not None else monthly_of(t)
            member_data[f"{name}|{k}"] = {"src": name, "idx": int(i), "monthly": mon, "times": np.sort(t)}
        if name == "slashdot":
            sl_counts = s.counts                                                     # kept for the deep-dive protocol below
        s.A = s.T = None; s._idx = None
        if name != "slashdot": s.counts = None
        SRC[name] = s; log(f"  {name}: pool {len(s.pidx):,}, testable {CAL[name]['testable_accounts']:,}, planted recovery p<=0.05 {CAL[name]['planted_recovery_p05']:.3f}, "
                           f"E0(Q0.8) units {fe['E0_Q0.8']:.4f} ({fe['units_testable']:,} of {fe['units']:,} units testable), {time.time() - T0:.0f} s")
    for q in QS: E0[f"Q{q}"] = sums[q] / Mu
    E0["undamped"] = sums["undamped"] / Mu; E0["families"] = fam_e0
    log("E0: " + ", ".join(f"{k} {v:.5f}" for k, v in E0.items() if isinstance(v, float)))
    # deep-dive protocol (qb_activity.py) for Slashdot accounts: extended window, population = accounts with >= 100 comments in 2005-07 and >= 5 in the window, all events (incl. received mails)
    Cx = sl_counts[:, X0:X1].astype(float); base = sl_counts[:, mi(2005, 1):mi(2008, 1)].sum(1); nX = Cx.sum(1); rX = corr(Cx, Su[X0:X1]); okX = (base >= 100) & (nX >= 5)
    # ---- entries ----
    res = {}; sl_need = set()
    for key, sp in specs.items():
        e = {"kind": sp["kind"], "members": sp["members"]}
        if sp["kind"] == "group": e.update({"testable": False, "reason": "group or institutional theory: no single posting identity"}); res[key] = e; continue
        fams = {}; tim_fam = {}                                                # family -> {"monthly", "idx"}; exact times per family (deduplicated across members and documents)
        for m in sp["members"]:
            fam = UNIT_FAM.get(m.split("|", 1)[0]); md = member_data.get(f"{fam}|{m.split('|', 1)[1]}") if fam else None
            if not md: continue
            f = fams.setdefault(fam, {"monthly": np.zeros(NMON, np.int64), "idx": []}); f["idx"].append(md["idx"]); tim_fam.setdefault(fam, []).append(md["times"])
            if fam == "slashdot": f["monthly"] += md["monthly"]; sl_need.add(str(SRC["slashdot"].names[md["idx"]]))
        for d in sp["dirs"]:
            for fam, t in doc_events(d): fams.setdefault(fam, {"monthly": np.zeros(NMON, np.int64), "idx": []}); tim_fam.setdefault(fam, []).append(np.array([t], np.int64))
        ftimes = {f: np.unique(np.concatenate(v) // 60 * 60) for f, v in tim_fam.items()}
        for f, t in ftimes.items():
            if f != "slashdot": fams[f]["monthly"] = monthly_of(t)                 # Slashdot months come from monthly.npz (all years); its exact times cover 2008-10 only
        times = np.unique(np.concatenate(list(ftimes.values()))) if ftimes else np.zeros(0, np.int64)
        if not fams: e.update({"testable": False, "reason": "no dated posts in a held source"}); res[key] = e; continue
        wmf = lambda f: SRC[f].wm if f in SRC else (W0, W1)
        nW = {f: int(v["monthly"][wmf(f)[0]:wmf(f)[1]].sum()) for f, v in fams.items()}
        tot = sum(v["monthly"] for v in fams.values()); cov0 = min(COV[f][0] for f in fams); cov1 = max(COV[f][1] for f in fams)
        e.update({"sources": nW, "monthly": {mlabel(k): int(tot[k]) for k in range(max(cov0, X0), min(cov1, X1)) if tot[k]}, "monthly_coverage": [mlabel(max(cov0, X0)), mlabel(min(cov1, X1) - 1)],
                  "years": {str(Y0 + y): int(tot[y * 12:(y + 1) * 12].sum()) for y in range(NMON // 12) if tot[y * 12:(y + 1) * 12].sum()},
                  "daily": daily_of(times, calendar.timegm((2008, 11, 1, 0, 0, 0)), calendar.timegm((2011, 1, 1, 0, 0, 0))), "calendar_note": "calendars: all held dated posts; r: the population source only"})
        popfams = [f for f in fams if f in SRC]
        if not popfams: e.update({"testable": False, "reason": "dated posts only in sources without a held population (" + ", ".join(f"{f} {nW[f]}" for f in nW) + " events in the window)"}); res[key] = e; continue
        popf = max(popfams, key=lambda f: (nW[f], f)); s = SRC[popf]; x = fams[popf]["monthly"][s.wm[0]:s.wm[1]].astype(float); n = int(x.sum())
        e.update({"dominant_source": max(nW, key=lambda f: nW[f]), "population_source": popf, "population_label": LABEL[popf], "window": [mlabel(s.wm[0]), mlabel(s.wm[1] - 1)], "n_window": n})
        if n < MIN_EV:
            other = ", ".join(f"{f} {nW[f]}" for f in nW if f != popf and nW[f])
            e.update({"testable": False, "reason": f"{n} events in the window in {LABEL[popf]} (< {MIN_EV}); silence is description only" + (f" (other held posts in the window, no population: {other})" if other else "")}); res[key] = e; continue
        excl = np.array(fams.get(popf, {}).get("idx", []), np.int64); ev = evaluate(s, x, S, excl); e.update(ev); e["testable"] = ev.get("p") is not None
        if not e["testable"]: e["reason"] = ev.get("note")
        e["lr_damped"] = {f"Q{q}": damp(ev["lr_raw"], q) for q in QS}; e["lr_undamped"] = max(1.0, ev["lr_raw"])
        tp = ftimes.get(popf, np.zeros(0, np.int64))
        if len(tp) >= MIN_EV:
            wk = weekly_of(tp); wv = (np.arange(NW) * WEEK + WSTART); wm_ = tmonths(wv); kk = (wm_ >= s.wm[0]) & (wm_ < s.wm[1])
            e["r_weekly_hp"] = float(corr(hp(wk[kk][None, :]), hp(Swk[kk][None, :])[0])[0]) if kk.sum() > 2 * HPH + 2 and wk[kk].sum() >= MIN_EV else None
        xp = fams[popf]["monthly"]
        if COV[popf][0] <= X0 and COV[popf][1] >= X1 and xp[X0:X1].sum() >= MIN_EV: e["r_extended"] = float(corr(xp[None, X0:X1].astype(float), S[X0:X1])[0])
        if "slashdot" in fams and len(fams["slashdot"]["idx"]) == 1:
            i = fams["slashdot"]["idx"][0]; rr = corr(sl_counts[i:i + 1, X0:X1].astype(float), Su[X0:X1])[0]
            e["deep_dive_protocol"] = {"r": float(rr), "p": float((rX[okX] <= rr + 1e-12).mean()), "population": int(okX.sum()), "base_2005_07": int(base[i]), "n_extended": int(nX[i]),
                                       "note": "qb_activity.py protocol: Aug 2008 - Apr 2011, Satoshi series incl. received mails, population >= 100 comments in 2005-07 and >= 5 in the window"}
        if popf == "btalk": e["topical_coupling"] = "posts in a Bitcoin venue follow Satoshi's activity for topical reasons (r > 0 expected); no support can come from them"
        res[key] = e
    ex = slashdot_extra(None, sorted(sl_need))
    for key, e in res.items():
        u = [m for m in e.get("members", []) if m.startswith("slashdot|")]
        if len(u) == 1: e["slashdot_extra"] = ex.get(u[0].split("|", 1)[1].split(":", 1)[0])
    # ---- write ----
    def clean(o):
        if isinstance(o, dict): return {k: clean(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)): return [clean(v) for v in o]
        if isinstance(o, (np.integer,)): return int(o)
        if isinstance(o, (np.floating,)): return float(o)
        if isinstance(o, float): return round(o, 6)
        return o
    sat = {"n_events": int(len(Sev)), "n_window": int(S[W0:W1].sum()), "n_extended": int(S[X0:X1].sum()), "monthly": {mlabel(k): int(S[k]) for k in range(X0, X1)},
           "daily": daily_of(Sev, calendar.timegm((2008, 8, 1, 0, 0, 0)), calendar.timegm((2011, 5, 1, 0, 0, 0))),
           "monthly_incl_received": {mlabel(k): int(Su[k]) for k in range(X0, X1)}, "definition": "events sent by Satoshi: forum posts, list e-mails, private e-mails he sent, SVN commits; one per minute"}
    tst = {f: sum(1 for e in res.values() if e.get("testable") and e.get("population_source") == f) for f in SRC}
    meta = {"generated": time.strftime("%Y-%m-%d"), "script": "analysis/scripts/241_activity.py", "window": [mlabel(W0), mlabel(W1 - 1)], "extended": [mlabel(X0), mlabel(X1 - 1)],
            "min_events": MIN_EV, "plant_k": PLANT_K, "plant_cap": PLANT_CAP, "p_bins": PB.tolist(), "alpha": ALPHA, "Q": QMAIN,
            "E0": E0, "E0_damped_main": E0["Q0.8"], "testable_entries_by_population_source": tst, "entries": len(res), "testable": sum(1 for e in res.values() if e.get("testable")),
            "runtime_s": round(time.time() - T0, 1)}
    json.dump(clean({"meta": meta, "sources": CAL}), open(OUT / "calibration.json", "w"), indent=1)
    json.dump(clean(sat), open(OUT / "satoshi.json", "w"))
    json.dump(clean({"meta": meta, "entries": res}), open(OUT / "entries.json", "w"))
    log(f"done: {meta['testable']} of {len(res)} entries testable {tst}; E0 (Q0.8) {E0['Q0.8']:.5f}; {time.time() - T0:.0f} s")


if __name__ == "__main__":
    main()
