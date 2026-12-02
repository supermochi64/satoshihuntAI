"""Lunch-dip time-zone test (chronotype-independent).
For each candidate zone (with its DST rules), convert Satoshi's weekday timestamps to local time and measure
dip = activity(12:00-13:59) / mean(activity 10:00-11:59, 14:00-15:59).  A real local-noon lunch break gives
dip < 1 in the true zone.  Bootstrap CIs.  Calibrated on known authors (their own true zone should show the dip)."""
import sys, json, numpy as np
from datetime import datetime, timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import *
US = {y: (a, b) for y, a, b in [(2004,'04-04','10-31'),(2005,'04-03','10-30'),(2006,'04-02','10-29'),(2007,'03-11','11-04'),(2008,'03-09','11-02'),(2009,'03-08','11-01'),(2010,'03-14','11-07'),(2011,'03-13','11-06'),(2012,'03-11','11-04'),(2013,'03-10','11-03')]}
EU = {y: (a, b) for y, a, b in [(2004,'03-28','10-31'),(2005,'03-27','10-30'),(2006,'03-26','10-29'),(2007,'03-25','10-28'),(2008,'03-30','10-26'),(2009,'03-29','10-25'),(2010,'03-28','10-31'),(2011,'03-27','10-30'),(2012,'03-25','10-28'),(2013,'03-31','10-27')]}
ZONES = {"US Pacific": (-8, US), "US Mountain": (-7, US), "US Central": (-6, US), "US Eastern": (-5, US),
         "UK/Ireland": (0, EU), "Central Europe": (1, EU), "Eastern Europe": (2, EU), "Japan": (9, None), "Australia East": (10, None)}
def to_local(ts, base, rule):
    out = []
    for t in ts:
        dst = 0
        if rule and t.year in rule:
            a, b = rule[t.year]; dst = int(a <= t.strftime('%m-%d') < b)
        out.append(t + timedelta(hours=base + dst))
    return out
def dip(hours):
    h = np.bincount(hours, minlength=24).astype(float)
    side = (h[10] + h[11] + h[14] + h[15]) / 4
    return (h[12] + h[13]) / 2 / side if side else np.nan
def analyse(ts, label, rng=np.random.default_rng(0)):
    res = {}
    for z, (b, r) in ZONES.items():
        loc = [x for x in to_local(ts, b, r) if x.weekday() < 5]
        hrs = np.array([x.hour for x in loc])
        d = dip(hrs)
        bs = [dip(rng.choice(hrs, len(hrs))) for _ in range(2000)]
        res[z] = (round(d, 3), np.round(np.nanpercentile(bs, [2.5, 97.5]), 3).tolist(), len(hrs))
    print(f"\n{label}")
    for z, v in res.items(): print(f"   {z:15s} dip={v[0]:.2f}  95%CI={v[1]}  n={v[2]}")
    return res
if __name__ == "__main__":
    sat = [datetime.fromisoformat(d["datetime_utc"].replace("Z", "+00:00")) for d in load_satoshi() if d.get("datetime_utc")]
    out = {"satoshi": analyse(sat, "SATOSHI (weekday messages)")}
    # calibration on known authors with known zones
    for slug, zone in [("hal_finney", "US Pacific"), ("gavin_andresen", "US Eastern"), ("adam_back", "UK/Ireland"), ("mike_hearn", "Central Europe"), ("wei_dai", "US Pacific"), ("peter_todd", "US Eastern")]:
        ts = []
        for d in load_candidate(slug):
            t = d.get("datetime_utc")
            if t and "2004" <= t[:4] <= "2013":
                try: ts.append(datetime.fromisoformat(t.replace("Z", "+00:00")))
                except Exception: pass
        if len(ts) >= 200:
            out[slug] = analyse(ts, f"CALIBRATION {slug} (true zone ~ {zone}), n={len(ts)}")
    json.dump(out, open(ROOT / "analysis/results/temporal/lunch_dip.json", "w"), indent=1)
