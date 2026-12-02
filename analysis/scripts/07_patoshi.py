"""Blockchain-forensics lens: Patoshi mining timing.
Patoshi blocks (Lerner pattern; list = Lopp 2022, cross-checked against two other lists) are
attributed to Satoshi's own miner(s).  Mining software runs unattended, so the absolute hour of a
block is uninformative; but (a) the hours at which the Patoshi miner was STARTED after a pause
(a human action) and (b) Patoshi's share of all blocks by UTC hour (machines switched off at
night?) carry human timing.  Block timestamps are miner-clock UTC (+/- clock error)."""
import csv, json, numpy as np
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter
ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "corpus/satoshi/supplementary/blockchain"
pat = set(json.load(open(B / "patoshi_heights.json"))["heights"])
rows = list(csv.DictReader(open(B / "early_blocks_0_49999.csv")))
T = [(int(r["height"]), int(r["time_unix"])) for r in rows]
ph = [(h, t) for h, t in T if h in pat]
res = {"n_patoshi": len(ph), "last_patoshi_height": max(h for h, _ in ph),
       "last_patoshi_time": datetime.fromtimestamp(max(t for h, t in ph if h == max(pat)), timezone.utc).isoformat()}
# (a) restarts: patoshi block preceded by >= GAP seconds without patoshi block
starts, stops = [], []
for gap_h in [3, 6, 12]:
    s = [t2 for (h1, t1), (h2, t2) in zip(ph, ph[1:]) if t2 - t1 >= gap_h * 3600]
    e = [t1 for (h1, t1), (h2, t2) in zip(ph, ph[1:]) if t2 - t1 >= gap_h * 3600]
    hs = Counter(datetime.fromtimestamp(t, timezone.utc).hour for t in s)
    he = Counter(datetime.fromtimestamp(t, timezone.utc).hour for t in e)
    res[f"restarts_gap{gap_h}h_n"] = len(s)
    res[f"restarts_gap{gap_h}h_by_utc_hour"] = [hs.get(i, 0) for i in range(24)]
    res[f"stops_gap{gap_h}h_by_utc_hour"] = [he.get(i, 0) for i in range(24)]
# (b) patoshi share of blocks by UTC hour, for blocks mined while others also mined (h > 5000)
share = []
for hr in range(24):
    tot = [h for h, t in T if 5000 < h < 36289 and datetime.fromtimestamp(t, timezone.utc).hour == hr]
    p = [h for h in tot if h in pat]
    share.append(round(len(p) / max(len(tot), 1), 3))
res["patoshi_share_by_utc_hour_h5000_36288"] = share
# weekday share
wd = Counter(datetime.fromtimestamp(t, timezone.utc).strftime("%a") for h, t in ph)
res["patoshi_blocks_by_weekday"] = dict(wd)
json.dump(res, open(ROOT / "analysis/results/temporal/patoshi.json", "w"), indent=1)
for k, v in res.items(): print(k, v)
