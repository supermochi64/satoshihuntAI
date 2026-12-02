"""One-typist / co-activity test for the Hal Finney hypothesis.
Uses only UNMODERATED, exact-timestamp sources (Satoshi: forum posts, bitcoin-list, p2p-research, GMX/Trammell
private mail with offsets; Hal: his own posts with datetime_utc, excluding the moderated cryptography list).
Statistics: (1) near-coincidences within W minutes vs a null from circularly shifting Hal's series by whole
days (keeps daily rhythm, breaks the alignment); (2) Satoshi's multi-day silences vs Hal's activity in them."""
import json, sys, random
from datetime import datetime, timedelta
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from common import *
lo, hi = datetime.fromisoformat("2008-10-01T00:00:00+00:00"), datetime.fromisoformat("2011-04-30T00:00:00+00:00")
sat = []
for d in load_satoshi():
    if d.get("datetime_utc") and d.get("src") != "emails.jsonl":
        t = datetime.fromisoformat(d["datetime_utc"].replace("Z", "+00:00"))
        if lo <= t <= hi: sat.append(t)
for l in open(ROOT / "corpus/satoshi/emails.jsonl"):
    r = json.loads(l)
    if r["source"] != "cryptography":
        t = datetime.fromisoformat(r["date"].replace("Z", "+00:00"))
        if lo <= t <= hi: sat.append(t)
sat = np.array(sorted(set(sat)), dtype="datetime64[s]").astype("int64")
hal = []
for l in open(ROOT / "corpus/candidates/hal_finney/docs.jsonl"):
    r = json.loads(l)
    t = r.get("datetime_utc"); u = r.get("source_url") or ""
    if t and "metzdowd" not in u:
        x = datetime.fromisoformat(t.replace("Z", "+00:00"))
        if lo <= x <= hi: hal.append((x, u.split("/")[2] if "//" in u else u))
from collections import Counter
print("Satoshi timestamps:", len(sat), " Hal timestamps:", len(hal), Counter(v for _, v in hal).most_common(6))
H = np.array(sorted(int(x.timestamp()) for x, _ in hal))
def near(H, W):
    idx = np.searchsorted(sat, H)
    d = np.minimum(np.abs(H - sat[np.clip(idx, 0, len(sat) - 1)]), np.abs(H - sat[np.clip(idx - 1, 0, len(sat) - 1)]))
    return int((d <= W * 60).sum())
rng = np.random.default_rng(0)
for W in [5, 15, 60]:
    obs = near(H, W)
    null = np.array([near(H + 86400 * rng.integers(-60, 61), W) for _ in range(5000)])   # shift +-60 days
    null = null[null >= 0]
    print(f"within {W:3d} min: observed {obs}, null mean {null.mean():.2f}, P(null<=obs)={np.mean(null <= obs):.3f}, P(null>=obs)={np.mean(null >= obs):.3f}")
# Satoshi silences >= 7 days and Hal activity inside them
gaps = [(sat[i], sat[i + 1]) for i in range(len(sat) - 1) if sat[i + 1] - sat[i] >= 7 * 86400]
print("\nSatoshi silences >= 7 days:", len(gaps))
for a, b in gaps:
    n = int(((H > a) & (H < b)).sum())
    print(f"  {datetime.utcfromtimestamp(a):%Y-%m-%d} -> {datetime.utcfromtimestamp(b):%Y-%m-%d} ({(b-a)/86400:5.1f} d): Hal posts inside = {n}")

# --- base-rate check: Hal's posting RATE inside vs outside Satoshi silences, 2009-01..2010-12 (before Hal's BitcoinTalk burst)
a0, a1 = int(datetime.fromisoformat("2009-01-09T00:00:00+00:00").timestamp()), int(datetime.fromisoformat("2010-12-13T00:00:00+00:00").timestamp())
Hp = H[(H >= a0) & (H < a1)]
inside = np.zeros(len(Hp), bool); dur_in = 0
for a, b in gaps:
    a_, b_ = max(a, a0), min(b, a1)
    if b_ > a_:
        dur_in += b_ - a_; inside |= (Hp > a_) & (Hp < b_)
dur_out = (a1 - a0) - dur_in
r_in, r_out = inside.sum() / (dur_in / 86400), (~inside).sum() / (dur_out / 86400)
print(f"\nHal posts/day 2009-01..2010-12: inside Satoshi silences {r_in:.3f} ({inside.sum()} posts / {dur_in/86400:.0f} d), outside {r_out:.3f} ({(~inside).sum()} / {dur_out/86400:.0f} d), ratio {r_in/max(r_out,1e-9):.2f}")
# permutation: random placement of the same silence lengths
lens = [min(b, a1) - max(a, a0) for a, b in gaps if min(b, a1) > max(a, a0)]
sims = []
for _ in range(5000):
    m = np.zeros(len(Hp), bool)
    for L in lens:
        s = rng.integers(a0, a1 - L); m |= (Hp > s) & (Hp < s + L)
    sims.append(m.sum())
print(f"posts inside silences: observed {inside.sum()}, null mean {np.mean(sims):.1f}, P(null<=obs)={np.mean(np.array(sims) <= inside.sum()):.3f}")
# what are the 8 near-coincidences (<=15 min)?
print("\nnear-coincidences <=15 min:")
for x, src in sorted(hal):
    t = int(x.timestamp()); i = np.searchsorted(sat, t)
    for j in (i - 1, i):
        if 0 <= j < len(sat) and abs(sat[j] - t) <= 900:
            print(f"  Hal {x:%Y-%m-%d %H:%M} [{src}]  Satoshi {datetime.utcfromtimestamp(sat[j]):%H:%M}"); break
