"""Screen: 'London clock + Pacific rhythm' (hypothesis A: Briton in LA keeping UK time on his PC).
Input: Gmane XOVER dumps (31_gmane_toolchain.py over).  Per author (2004-2010 posts):
  uk = share of Date offsets that equal the correct UK offset for that date (+0000 GMT / +0100 BST)
  r  = Pearson correlation of UTC-hour histogram with Satoshi's; dead = share of posts 07-12 UTC (Satoshi: 1.5%)
Vectorised with numpy over all authors at once."""
import json, re, sys
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_tz
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "analysis/results/toolchain"
SAT = np.array(json.load(open(ROOT / "analysis/results/temporal/temporal_results.json"))["utc_hour_hist"], float)


def bst(dt):  # UK summer time: last Sun Mar 01:00 UTC .. last Sun Oct 01:00 UTC
    y = dt.year
    def lastsun(m):
        d = datetime(y, m, 31, 1, tzinfo=timezone.utc)
        return d - timedelta(days=(d.weekday() + 1) % 7)
    return lastsun(3) <= dt < lastsun(10)


def main(files):
    A = {}
    for f in files:
        for r in json.load(open(f)):
            t = parsedate_tz(r["date"])
            if not t or t[9] is None: continue
            try: dt = datetime(*t[:6], tzinfo=timezone(timedelta(seconds=t[9]))).astimezone(timezone.utc)
            except Exception: continue
            if not 2004 <= dt.year <= 2010: continue
            a = re.sub(r"\s+", " ", r["from"]).strip().lower()
            e = A.setdefault(a, {"h": np.zeros(24), "uk": 0, "n": 0, "offs": {}, "lists": set()})
            e["h"][dt.hour] += 1; e["n"] += 1
            o = t[9] // 60; e["offs"][o] = e["offs"].get(o, 0) + 1
            e["uk"] += (o == (60 if bst(dt) else 0)); e["lists"].add(Path(f).stem.replace("over_gmane.comp.", ""))
    names = [a for a, e in A.items() if e["n"] >= 30]
    H = np.stack([A[a]["h"] for a in names]); n = H.sum(1)
    Hc = H - H.mean(1, keepdims=True); S = SAT - SAT.mean()
    r = (Hc @ S) / (np.linalg.norm(Hc, axis=1) * np.linalg.norm(S) + 1e-9)
    dead = H[:, 7:12].sum(1) / n
    uk = np.array([A[a]["uk"] for a in names]) / n
    out = sorted(({"author": a, "n": int(n[i]), "uk_clock": round(float(uk[i]), 2), "r": round(float(r[i]), 3), "dead07_12": round(float(dead[i]), 3),
                   "offs": dict(sorted(A[a]["offs"].items(), key=lambda x: -x[1])[:3]), "lists": sorted(A[a]["lists"])}
                  for i, a in enumerate(names)), key=lambda x: -x["r"])
    json.dump(out, open(RES / "ukclock_pacific.json", "w"), indent=1)
    hit = [o for o in out if o["uk_clock"] >= 0.8]
    print(f"authors>=30 msgs: {len(out)}  UK-clock (>=80%): {len(hit)}  of those r>=0.6: {sum(o['r']>=0.6 for o in hit)}  dead<=5%: {sum(o['dead07_12']<=0.05 for o in hit)}")
    print("\nUK-clock authors ranked by rhythm match with Satoshi:")
    for o in hit[:25]: print(o)
    print("\nAll authors, top rhythm match (any clock):")
    for o in out[:10]: print(o)


if __name__ == "__main__":
    main(sys.argv[1:] or sorted(str(p) for p in RES.glob("over_*.json")))
