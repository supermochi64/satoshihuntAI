"""The miner's outage diary: when was Satoshi's own mining machine switched off, and what does that say about where he was?
Nothing here uses writing or code style, so the obfuscation rule does not touch it.  His miner (Patoshi pattern) ran unattended, so the HOUR of a block is
uninformative; but the machine stopping and being started again is a human act, and a long stop means he was away from it (or the site lost power).
Two kinds of restart have to be separated, which the earlier analysis (patterns_log 448) did not do:
  automatic : the 32-bit extranonce counter reaches its ceiling for that session and the miner rolls over.  These happen at every hour of the day, the gap is
              about an hour, and the previous extranonce is near its session maximum (about 2600, 3270 or 6540 depending on the period).
  real      : the extranonce drops back to a small value AND the previous value is far below the session ceiling, or the gap is long.  A gap of >= GAPH hours
              is counted as an outage whatever the counter did.
For every outage: length, the local wall-clock time of the stop and of the restart in a set of candidate zones, and Satoshi's own messages and commits around it
(from the e-mail / forum / commit files), so that "he came back and immediately wrote" can be seen.  Output feeds two tests:
  location  - the stop dates can be matched against public power-outage and weather records for a region (done by hand, outside this script);
  absence   - the dated absences can be matched against any person's public whereabouts.
A null model is printed: the same number of gaps drawn from the observed inter-block distribution, so it is clear which outages are longer than luck.
usage: python 199_miner_outages.py [GAPH=6]   -> analysis/results/timing/miner_outages.json   (CPU, seconds; needs no numpy)"""
import csv, json, os, statistics, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; B = ROOT / "corpus/satoshi/supplementary/blockchain"; OUT = ROOT / "analysis/results/timing"
GAPH = float(os.environ.get("GAPH", sys.argv[1] if len(sys.argv) > 1 else 6)); ZONES = {"UTC": 0, "US Pacific": -8, "US Mountain": -7, "US Central": -6, "US Eastern": -5, "UK": 0, "CET": 1, "Japan": 9, "AEST": 10}
DST = {"US Pacific": (-7, "us"), "US Mountain": (-6, "us"), "US Central": (-5, "us"), "US Eastern": (-4, "us"), "UK": (1, "eu"), "CET": (2, "eu")}


def dst_on(d, rule):
    """2009-2010 daylight saving: US 8 Mar - 1 Nov 2009 / 14 Mar - 7 Nov 2010; EU 29 Mar - 25 Oct 2009 / 28 Mar - 31 Oct 2010 (2009 only for Jan-Feb of that year)"""
    y = d.year
    if rule == "us": a, b = (datetime(2009, 3, 8), datetime(2009, 11, 1)) if y == 2009 else (datetime(2010, 3, 14), datetime(2010, 11, 7))
    else: a, b = (datetime(2009, 3, 29), datetime(2009, 10, 25)) if y == 2009 else (datetime(2010, 3, 28), datetime(2010, 10, 31))
    return a <= d.replace(tzinfo=None) < b


def local(dt, zone):
    off = ZONES[zone]
    if zone in DST and dst_on(dt, DST[zone][1]): off = DST[zone][0]
    return (dt + timedelta(hours=off)).strftime("%a %H:%M")


def satoshi_events():
    ev = []
    def add(t, k):
        try: ev.append((datetime.fromisoformat(str(t).replace("Z", "+00:00")).astimezone(timezone.utc).replace(tzinfo=None), k))
        except Exception: pass
    for f, key, tag in (("corpus/satoshi/forum_posts.jsonl", "date", "forum"), ("corpus/satoshi/emails.jsonl", "date", "list")):
        for l in open(ROOT / f): add(json.loads(l).get(key), tag)
    for l in open(ROOT / "corpus/satoshi/supplementary/private_emails.jsonl"):
        x = json.loads(l)
        if x.get("to_or_from") == "from_satoshi": add(x.get("date_utc"), "mail")
    for l in open(ROOT / "corpus/satoshi/supplementary/commits.jsonl"):
        x = json.loads(l)
        if x.get("author") == "s_nakamoto": add(x.get("date_utc"), "commit")
    return sorted(set(ev))


if __name__ == "__main__":
    H = set(json.load(open(B / "patoshi_heights.json"))["heights"])                   # Lopp 2022 list (21,953 blocks to height 49,973)
    src = "early_blocks_0_120000.csv" if (B / "early_blocks_0_120000.csv").exists() else "early_blocks_0_49999.csv"
    rows = [r for r in csv.DictReader(open(B / src))]
    P = [(int(r["height"]), int(r["time_unix"]), int(r["extranonce"] or 0)) for r in rows if int(r["height"]) in H or r.get("patoshi_lopp2022") == "1"]
    gaps = [P[i + 1][1] - P[i][1] for i in range(len(P) - 1)]; med = statistics.median(gaps)
    print(f"{src}: {len(rows)} blocks, {len(P)} Patoshi blocks {datetime.utcfromtimestamp(P[0][1]):%Y-%m-%d} .. {datetime.utcfromtimestamp(P[-1][1]):%Y-%m-%d} | median gap between his blocks {med / 60:.1f} min | gaps >= {GAPH} h: {sum(g >= GAPH * 3600 for g in gaps)}")
    ceil = {}                                                                        # session ceiling per month: the largest extranonce seen, to tell a rollover from a real stop
    for h, t, e in P: ceil[datetime.utcfromtimestamp(t).strftime("%Y-%m")] = max(ceil.get(datetime.utcfromtimestamp(t).strftime("%Y-%m"), 0), e)
    ev = satoshi_events(); out = []
    for i in range(len(P) - 1):
        (h0, t0, e0), (h1, t1, e1) = P[i], P[i + 1]; dt = t1 - t0
        if dt < GAPH * 3600: continue
        a = datetime.utcfromtimestamp(t0); b = datetime.utcfromtimestamp(t1); cap = ceil.get(a.strftime("%Y-%m"), 0)
        kind = "rollover" if (e1 < e0 and e0 >= 0.9 * cap and dt < 3 * 3600) else "outage"
        before = [e for e in ev if e[0] <= a][-3:]; inside = [e for e in ev if a < e[0] < b]; after = [e for e in ev if e[0] >= b][:3]
        r = {"height_stop": h0, "height_restart": h1, "stop_utc": a.isoformat(), "restart_utc": b.isoformat(), "hours": round(dt / 3600, 1), "extranonce_before": e0, "extranonce_after": e1, "month_ceiling": cap, "kind": kind,
             "stop_local": {z: local(a, z) for z in ZONES}, "restart_local": {z: local(b, z) for z in ZONES},
             "events_inside": [[x[0].isoformat(), x[1]] for x in inside], "last_event_before_h": round((a - before[-1][0]).total_seconds() / 3600, 1) if before else None,
             "first_event_after_h": round((after[0][0] - b).total_seconds() / 3600, 1) if after else None, "first_event_after": after[0][0].isoformat() if after else None}
        out.append(r)
    real = [r for r in out if r["kind"] == "outage"]
    print(f"\ngaps >= {GAPH} h: {len(out)} ({len(real)} outages, {len(out) - len(real)} counter rollovers)")
    print(f"{'stop (UTC)':17s} {'hours':>6s} {'extranonce':>12s} {'stop Pacific':>14s} {'restart Pacific':>16s} {'his events inside':>18s} {'silent before':>14s} {'wrote after':>12s}")
    for r in real:
        print(f"{r['stop_utc'][:16]:17s} {r['hours']:6.1f} {str(r['extranonce_before']) + '/' + str(r['month_ceiling']):>12s} {r['stop_local']['US Pacific']:>14s} {r['restart_local']['US Pacific']:>16s} {len(r['events_inside']):18d} {str(r['last_event_before_h']) + ' h':>14s} {str(r['first_event_after_h']) + ' h':>12s}")
    near = [r for r in real if not r["events_inside"] and r["first_event_after_h"] is not None and r["first_event_after_h"] <= 3 and r["last_event_before_h"] and r["last_event_before_h"] >= 24]
    print(f"\noutages with NO message of his inside, and his first message within 3 h of the restart after >= 24 h of silence: {len(near)}")
    for r in near: print(f"   down {r['stop_utc'][:16]} -> {r['restart_utc'][:16]} ({r['hours']:.0f} h) | restart {r['restart_local']['US Pacific']} Pacific, {r['restart_local']['UK']} UK | first message {r['first_event_after']} (+{r['first_event_after_h']:.1f} h) | silent {r['last_event_before_h']:.0f} h before")
    # null model: how often does a gap this long happen by chance, given the observed gap distribution?
    short = sorted(g for g in gaps if g < GAPH * 3600); p_long = sum(g >= GAPH * 3600 for g in gaps) / len(gaps)
    print(f"\nbackground: {p_long * 100:.2f} % of his {len(gaps)} inter-block gaps are >= {GAPH} h; longest {max(gaps) / 3600:.1f} h; 99.9th percentile {short[int(len(short) * 0.999)] / 3600:.2f} h")
    OUT.mkdir(parents=True, exist_ok=True); json.dump({"source": src, "gap_hours": GAPH, "median_gap_min": med / 60, "outages": out}, open(OUT / "miner_outages.json", "w"), indent=1)
    print(f"\nwritten {OUT / 'miner_outages.json'}")
