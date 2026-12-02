"""Which daylight-saving calendar did Satoshi live by?  Activity timestamps (forum posts, emails, SVN commits) are
converted to local clock time under candidate regimes (US rules, EU/UK rules, no DST); a person living by a local
clock has a sharper / more stable local-hour distribution under the right regime.  Only timestamps in the 'mismatch
windows' (US DST on, EU off: ~2nd Sun Mar -> last Sun Mar; ~last Sun Oct -> 1st Sun Nov) discriminate US vs EU.
Score: leave-one-out circular-KDE log-likelihood of local hour, evaluated on window points against a density fitted
on all non-window points (so the window points must 'fit' the person's normal local rhythm).  Vectorised numpy;
permutation null = random relabelling of which regime applies within the windows.
Positive controls: candidate corpora with known residence (US: Hal, Gavin; UK: Adam Back?, Mike Hearn pre-2009)."""
import sys, json
from pathlib import Path
from datetime import datetime, timezone, timedelta
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from common import *

def nth_sunday(y, m, n):            # n>=1, or -1 = last
    if n > 0:
        d = datetime(y, m, 1); d += timedelta(days=(6 - d.weekday()) % 7); return d + timedelta(weeks=n - 1)
    d = datetime(y, m + 1, 1) - timedelta(days=1); return d - timedelta(days=(d.weekday() - 6) % 7)

def us_dst(t):   # t naive UTC datetime; US rules 2007+: 2nd Sun Mar 2:00 local -> 1st Sun Nov; before: 1st Sun Apr -> last Sun Oct
    y = t.year
    a, b = (nth_sunday(y, 3, 2), nth_sunday(y, 11, 1)) if y >= 2007 else (nth_sunday(y, 4, 1), nth_sunday(y, 10, -1))
    return a + timedelta(hours=10) <= t < b + timedelta(hours=9)     # ~2am Pacific in UTC
def eu_dst(t):
    y = t.year
    return nth_sunday(y, 3, -1) + timedelta(hours=1) <= t < nth_sunday(y, 10, -1) + timedelta(hours=1)

def stamps(docs):
    out = []
    for x in docs:
        s = x.get("datetime_utc")
        if not s: continue
        try:
            t = datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc).replace(tzinfo=None)
        except Exception: continue
        out.append(t)
    return sorted(set(out))

def analyse(ts, label, nperm=2000, rng=np.random.default_rng(0)):
    ts = [t for t in ts if t.year >= 2003]
    h = np.array([t.hour + t.minute / 60 for t in ts])
    us = np.array([us_dst(t) for t in ts]); eu = np.array([eu_dst(t) for t in ts])
    win = us != eu                                      # mismatch windows
    if win.sum() < 5 or (~win).sum() < 50:
        return {"label": label, "n": len(ts), "n_window": int(win.sum()), "note": "too few"}
    # base: summer (both DST) and winter (neither) points; shift by the DST hour so all are in 'standard-time' frame
    base = h[~win] + np.where(us[~win], 1.0, 0.0)       # same for both regimes outside windows
    kappa = 2.0
    def ll(x):                                           # von Mises KDE log-lik of points x (hours) given base
        th_b = base / 24 * 2 * np.pi; th = x / 24 * 2 * np.pi
        k = np.exp(kappa * np.cos(th[:, None] - th_b[None, :])).mean(1) / (2 * np.pi * np.i0(kappa))
        return np.log(k + 1e-12)
    w = h[win]
    l_us = ll(w + us[win] * 1.0)                         # US regime: US DST on in window -> local shift +1
    l_eu = ll(w + eu[win] * 1.0)
    l_no = ll(w + 0.0)  # no DST: compare against base built w/o shift
    base_nodst = h[~win]
    th_b = base_nodst / 24 * 2 * np.pi; th = w / 24 * 2 * np.pi
    l_no = np.log(np.exp(kappa * np.cos(th[:, None] - th_b[None, :])).mean(1) / (2 * np.pi * np.i0(kappa)) + 1e-12)
    # also summer-vs-winter shift check (do they shift at all?): mean circular hour summer vs winter
    def cmean(x):
        a = x / 24 * 2 * np.pi; return (np.degrees(np.arctan2(np.sin(a).mean(), np.cos(a).mean())) / 15) % 24
    summer = h[~win & us]; winter = h[~win & ~us]
    d_us_eu = float(l_us.sum() - l_eu.sum())
    # permutation null: random sign flips of which window points get the shift
    diffs = l_us - l_eu
    perm = np.array([(diffs * rng.choice([-1, 1], len(diffs))).sum() for _ in range(nperm)])
    p = float((np.abs(perm) >= abs(d_us_eu)).mean())
    return {"label": label, "n": len(ts), "n_window": int(win.sum()), "spring_win": int(sum(1 for t, x in zip(ts, win) if x and t.month in (3, 4))),
            "autumn_win": int(sum(1 for t, x in zip(ts, win) if x and t.month in (10, 11))),
            "logLR_US_vs_EU": round(d_us_eu, 2), "perm_p": round(p, 4), "logLR_US_vs_noDST": round(float(l_us.sum() - l_no.sum()), 2),
            "logLR_EU_vs_noDST": round(float(l_eu.sum() - l_no.sum()), 2),
            "summer_mean_utc": round(float(cmean(summer)), 2), "winter_mean_utc": round(float(cmean(winter)), 2)}

if __name__ == "__main__":
    res = []
    sat = load_satoshi()
    ts = stamps(sat)
    try:
        for l in open(ROOT / "corpus/satoshi/supplementary/code/svn_revisions_all.jsonl"):
            d = json.loads(l)
            if d["author"] == "s_nakamoto": ts.append(datetime.fromisoformat(d["date_utc"].replace("Z", "+00:00")).replace(tzinfo=None))
    except Exception as e: print(e)
    try:
        for l in open(ROOT / "corpus/satoshi/supplementary/private_emails.jsonl"):
            d = json.loads(l)
            if (d.get("from") or "").lower().find("satoshi") >= 0 and d.get("datetime_utc"):
                ts.append(datetime.fromisoformat(d["datetime_utc"].replace("Z", "+00:00")).astimezone(timezone.utc).replace(tzinfo=None))
    except Exception as e: print(e)
    res.append(analyse(sorted(set(ts)), "SATOSHI (posts+emails+commits)"))
    for c, where in [("hal_finney", "US-Pacific"), ("gavin_andresen", "US-Eastern"), ("nick_szabo", "US"), ("wei_dai", "US-Pacific"),
                     ("jed_mccaleb", "US"), ("peter_todd", "Canada"), ("adam_back", "UK/EU"), ("mike_hearn", "CH/EU"), ("ian_grigg", "EU"),
                     ("len_sassaman", "US/BE"), ("craig_wright", "AU/UK"), ("james_a_donald", "AU")]:
        d = load_candidate(c)
        if d: r = analyse(stamps(d), f"{c} ({where})"); res.append(r)
    for a, d in list(load_distractors(2000).items())[:40]:
        r = analyse(stamps(d), "bt:" + a); res.append(r)
    for r in res:
        print(r)
    json.dump(res, open(ROOT / "analysis/results/temporal/dst_regime.json", "w"), indent=1)
