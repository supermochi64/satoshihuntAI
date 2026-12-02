"""Empirical P(Satoshi's hour histogram | home time zone), from real Usenet authors 2004-2010.
1. Headers-only pass over all dumps (memory-safe pickles): per author UTC-hour histogram + for each candidate zone
   the number of posts whose Date offset is DST-correct for that zone (US rules changed in 2007; EU rules).
2. An author is assigned to zone Z if >=80% of posts are DST-correct for Z and >=10 of them are summer-time posts
   (proves the clock switches with that zone's rules, not a fixed-UTC clock).
3. L_emp(Z) = mean over Z-authors of exp( sum_h n_h * log p_author(h) ), Satoshi's histogram tempered to N=30
   observations (same tempering as 06_bayes).  Bootstrap over authors for CIs.  Vectorised numpy.
Output: analysis/results/temporal/zone_rhythm_calibration.json"""
import gzip, json, os, pickle, re, sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_tz, parseaddr
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
TMP = ROOT / "analysis/cache/zone_pkl"; TMP.mkdir(parents=True, exist_ok=True)
GATE = re.compile(rb"googlegroups|google\.com|discussions\.microsoft|webcom|mailing\.list|gmane|newsfeed\.forums", re.I)
# zone: (standard offset minutes, rules)
ZONES = {"US_Pacific": (-480, "us"), "US_Mountain": (-420, "us"), "US_Central": (-360, "us"), "US_Eastern": (-300, "us"),
         "UK": (0, "eu"), "CET": (60, "eu"), "EET": (120, "eu")}
ZN = list(ZONES)


def nth_sun(y, m, n):
    d = datetime(y, m, 1); d += timedelta(days=(6 - d.weekday()) % 7); return d + timedelta(weeks=n - 1)
def last_sun(y, m):
    d = datetime(y, m, 31) if m in (3, 10) else None; return d - timedelta(days=(d.weekday() + 1) % 7)


def summer(dt_utc, std, rules):
    y = dt_utc.year
    if rules == "eu":
        s = last_sun(y, 3).replace(hour=1); e = last_sun(y, 10).replace(hour=1); t = dt_utc.replace(tzinfo=None)
        return s <= t < e
    loc = (dt_utc + timedelta(minutes=std)).replace(tzinfo=None)
    if y >= 2007: s, e = nth_sun(y, 3, 2), nth_sun(y, 11, 1)
    else: s, e = nth_sun(y, 4, 1), last_sun(y, 10)
    return s.replace(hour=2) <= loc < e.replace(hour=2)


def scan(path):
    acc = {}; hdr = {}; inh = False
    def flush():
        d, f = hdr.get(b"date"), hdr.get(b"from")
        if not d or not f or GATE.search(hdr.get(b"gate", b"")): return
        t = parsedate_tz(d.decode("latin-1", "replace"))
        if not t or t[9] is None: return
        try: dt = datetime(*t[:6], tzinfo=timezone(timedelta(seconds=t[9]))).astimezone(timezone.utc)
        except Exception: return
        if not 2004 <= dt.year <= 2010: return
        a = (parseaddr(f.decode("latin-1", "replace"))[1] or "").lower()
        if not a: return
        e = acc.get(a)
        if e is None: e = acc[a] = [np.zeros(24, np.int32), np.zeros(len(ZN), np.int32), np.zeros(len(ZN), np.int32)]
        o = t[9] // 60; e[0][dt.hour] += 1
        for i, z in enumerate(ZN):
            std, rules = ZONES[z]; s = summer(dt, std, rules)
            if o == std + (60 if s else 0):
                e[1][i] += 1; e[2][i] += s
    try:
        with gzip.open(path, "rb") as fh:
            for line in fh:
                if line.startswith(b"From ") and not inh:
                    flush(); hdr = {}; inh = True; continue
                if inh:
                    if line in (b"\n", b"\r\n"): inh = False; continue
                    k, _, v = line.partition(b":"); kl = k.lower()
                    if kl in (b"date", b"from"): hdr[kl] = v.strip()
                    elif kl in (b"message-id", b"nntp-posting-host", b"x-trace", b"injection-info", b"x-complaints-to"): hdr[b"gate"] = hdr.get(b"gate", b"") + v
            flush()
    except (OSError, EOFError): pass
    out = TMP / (Path(path).name + ".pkl")
    with open(out, "wb") as f: pickle.dump(acc, f)
    return str(out)


def calibrate(tot, sat_hist, N=30.0, B=2000, seed=0):
    hn = sat_hist / sat_hist.sum() * N
    res = {}; rng = np.random.default_rng(seed)
    for i, z in enumerate(ZN):
        H = np.stack([e[0] for e in tot.values() if e[0].sum() >= 40 and e[1][i] >= 0.8 * e[0].sum() and e[2][i] >= 10]).astype(float) if tot else None
        if H is None or len(H) < 20: res[z] = {"n": 0 if H is None else len(H)}; continue
        P = (H + 0.5) / (H + 0.5).sum(1, keepdims=True)
        ll = (np.log(P) * hn).sum(1)                     # per-author log-likelihood of Satoshi's (tempered) histogram
        m = ll.max(); w = np.exp(ll - m)
        L = np.log(w.mean()) + m
        bs = [np.log(w[rng.integers(0, len(w), len(w))].mean()) + m for _ in range(B)]
        res[z] = {"n": int(len(H)), "logL": float(L), "ci90": [float(np.percentile(bs, 5)), float(np.percentile(bs, 95))],
                  "top_share": float(np.sort(w)[::-1][:max(1, len(w) // 20)].sum() / w.sum())}
    ref = res["UK"]["logL"]
    for z in res:
        if "logL" in res[z]:
            res[z]["LR_vs_UK"] = round(float(np.exp(res[z]["logL"] - ref)), 3)
            res[z]["LR_vs_UK_ci90"] = [round(float(np.exp(c - ref)), 3) for c in res[z]["ci90"]]
    return res


if __name__ == "__main__":
    tot = {}
    with ProcessPoolExecutor(4, max_tasks_per_child=16) as ex:
        for fu in as_completed([ex.submit(scan, p) for p in sys.argv[1:]]):
            pp = fu.result(); acc = pickle.load(open(pp, "rb")); os.remove(pp)
            for a, e in acc.items():
                t = tot.get(a)
                if t is None: tot[a] = e
                else: t[0] += e[0]; t[1] += e[1]; t[2] += e[2]
    pickle.dump(tot, open(ROOT / "analysis/cache/zone_author_hists.pkl", "wb"))
    sat = np.array(json.load(open(ROOT / "analysis/results/temporal/temporal_results.json"))["utc_hour_hist"], float)
    out = {"tempered_N": calibrate(tot, sat, 30.0), "tempered_N60": calibrate(tot, sat, 60.0), "tempered_N15": calibrate(tot, sat, 15.0)}
    json.dump(out, open(ROOT / "analysis/results/temporal/zone_rhythm_calibration.json", "w"), indent=1)
    for k, v in out.items():
        print(k); [print(f"  {z:12s} n={r['n']:5d}  LR vs UK={r.get('LR_vs_UK')}  90%CI={r.get('LR_vs_UK_ci90')}  top5%share={round(r.get('top_share',0),2)}") for z, r in v.items()]
