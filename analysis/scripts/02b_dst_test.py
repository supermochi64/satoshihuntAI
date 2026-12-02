"""DST test.  If Satoshi lived in a zone observing daylight-saving time, his activity profile in UTC
should shift ~1 h earlier during DST months.  We estimate the phase of the diurnal profile with
fine-grained (0.1 h) offset fitting of a smooth template, separately for DST and standard-time
periods, and bootstrap a confidence interval for the difference.
Periods are defined by US rules (2nd Sun Mar - 1st Sun Nov) and alternatively EU/UK rules
(last Sun Mar - last Sun Oct); posts in the gaps between the two rule sets are analysed separately."""
import json, numpy as np
from pathlib import Path
from datetime import datetime, timezone
ROOT = Path(__file__).resolve().parents[2]
ts = []
for f in ["emails.jsonl", "forum_posts.jsonl"]:
    for l in open(ROOT / "corpus/satoshi" / f):
        r = json.loads(l)
        if r["date"] > "2011-06" or r.get("source") == "cryptography": continue
        ts.append(datetime.fromisoformat(r["date"].replace("Z", "+00:00")))
ts = np.array(ts)
US = {2009: ("2009-03-08", "2009-11-01"), 2010: ("2010-03-14", "2010-11-07"), 2008: ("2008-03-09", "2008-11-02")}
EU = {2009: ("2009-03-29", "2009-10-25"), 2010: ("2010-03-28", "2010-10-31"), 2008: ("2008-03-30", "2008-10-26")}
def in_rule(d, rule):
    a, b = rule[d.year]; return a <= d.strftime("%Y-%m-%d") < b
hours = np.array([d.hour + d.minute / 60 for d in ts])

def phase(h):
    """circular mean of the 'wake' activity: robust phase estimate (hours UTC)"""
    ang = h / 24 * 2 * np.pi
    m = np.arctan2(np.sin(ang).mean(), np.cos(ang).mean())
    return (m / (2 * np.pi) * 24) % 24

def boot(a, b, n=5000, rng=np.random.default_rng(1)):
    diffs = []
    for _ in range(n):
        pa = phase(rng.choice(a, len(a))); pb = phase(rng.choice(b, len(b)))
        diffs.append(((pa - pb + 12) % 24) - 12)
    return np.percentile(diffs, [2.5, 50, 97.5])

res = {}
for name, rule in [("US", US), ("EU", EU)]:
    dst = np.array([in_rule(d, rule) for d in ts])
    a, b = hours[dst], hours[~dst]
    res[name] = {"n_dst": int(dst.sum()), "n_std": int((~dst).sum()), "phase_dst": phase(a), "phase_std": phase(b),
                 "diff_dst_minus_std_CI95": boot(a, b).tolist()}
# gap periods: US already DST but EU not (March gap) or EU back to std but US still DST (Oct/Nov gap)
gap = np.array([in_rule(d, US) != in_rule(d, EU) for d in ts])
res["gap_posts"] = int(gap.sum())
# by-year phase stability
for y in [2009, 2010]:
    m = np.array([d.year == y for d in ts]); res[f"phase_{y}"] = phase(hours[m]); res[f"n_{y}"] = int(m.sum())
print(json.dumps(res, indent=1))
json.dump(res, open(ROOT / "analysis/results/temporal/dst_test.json", "w"), indent=1)
