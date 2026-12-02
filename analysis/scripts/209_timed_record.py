"""Timing battery for any external record with real (server-side) timestamps: Wikipedia edits, forum posts, archive posts, tweets.  (deep-dive pass, 22 Nov 2026)
Same tests as 204/206 but stdlib only, so it runs on the laptop for small records (up to some 10^4 events).
  input   JSONL with `time_utc` (ISO 8601); one event per minute kept
  window  Satoshi's span 2008-11-01 .. 2011-04-30 (WIN=battery uses 204's 2008-11-01 .. 2010-12-13)
  tests   events within 5 / 30 / 60 / 180 min of a Satoshi event; share of active UTC days that are Satoshi days;
          events inside his miner's real outages (>= 12 h) and within 60 min of a stop or restart;
          Satoshi events falling strictly inside a dense run of the record (two record events <= 20 min apart around it);
          activity rate inside Satoshi's long silences (>= 7 days) against his active weeks.
  nulls   weekly: each UTC day of the record moved by +-1..4 whole weeks (weekday and hour kept); local: +-1..3 days;
          outages also by moving all outage windows together by k weeks (k = -30..30), which keeps a bursty record's own clumping.
usage: python3 209_timed_record.py RECORD.jsonl [LABEL]      (NULL=2000)"""
import bisect, json, os, random, sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import importlib.util
HERE = Path(__file__).parent; ROOT = HERE.parents[1]
sp = importlib.util.spec_from_file_location("b203", HERE / "203_build_times.py"); B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
U = lambda s: datetime.fromisoformat(str(s).replace("Z", "+00:00")).astimezone(timezone.utc).timestamp() if "+" in str(s) or str(s).endswith("Z") else datetime.fromisoformat(str(s)).replace(tzinfo=timezone.utc).timestamp()
D = lambda t: datetime.fromtimestamp(t, timezone.utc)
NULL = int(os.environ.get("NULL", "2000")); random.seed(11)
W0, W1 = (U("2008-11-01T00:00:00Z"), U("2010-12-13T00:00:00Z")) if os.environ.get("WIN") == "battery" else (U("2008-11-01T00:00:00Z"), U("2011-04-30T00:00:00Z"))
WK = [k * 604800 for k in range(-4, 5) if k]; LOC = [k * 86400 for k in (-3, -2, -1, 1, 2, 3)]; M = (5, 30, 60, 180)


def nearest(L, t):
    i = bisect.bisect_left(L, t); best = 1e18
    if i < len(L): best = L[i] - t
    if i > 0: best = min(best, t - L[i - 1])
    return best


def main(path, label):
    E = sorted(e.timestamp() for e in B.satoshi_events()); Eday = set(int(t // 86400) for t in E)
    outs = json.load(open(ROOT / "analysis/results/timing/miner_outages.json"))["outages"]
    OW = [(U(r["stop_utc"]), U(r["restart_utc"])) for r in outs if r["hours"] >= 12]; TR = sorted([a for a, b in OW] + [b for a, b in OW])
    raw = []
    for l in open(path):
        x = json.loads(l)
        if x.get("time_utc"):
            try: raw.append(U(x["time_utc"]))
            except Exception: pass
    allm = sorted(set(int(t // 60) * 60 for t in raw)); T = [t for t in allm if W0 <= t < W1]
    R = {"label": label, "record": str(path), "events_all": len(allm), "events_window": len(T), "window": [D(W0).date().isoformat(), D(W1).date().isoformat()]}
    if len(T) < 5: print(json.dumps(R)); return R
    byday = defaultdict(list)
    for t in T: byday[int(t // 86400)].append(t)
    days = sorted(byday)
    # per day and shift: counts within each window, Satoshi-day flag, outage counts
    def daytab(shifts):
        tab = {}
        for d in days:
            row = []
            for s in [0] + shifts:
                ts = [t + s for t in byday[d]]; nn = [nearest(E, x) for x in ts]
                row.append(([sum(v <= m * 60 for v in nn) for m in M], int(((d * 86400 + s) // 86400) in Eday), sum(any(a < x < b for a, b in OW) for x in ts), sum(nearest(TR, x) <= 3600 for x in ts)))
            tab[d] = row
        return tab
    out = {}
    for name, shifts in (("weekly", WK), ("local", LOC)):
        tab = daytab(shifts); obs = [sum(tab[d][0][0][j] for d in days) for j in range(len(M))]
        obs_day = sum(tab[d][0][1] for d in days); obs_out = sum(tab[d][0][2] for d in days); obs_tr = sum(tab[d][0][3] for d in days)
        N = [[] for _ in M]; Nd = []; No = []; Nt = []
        for _ in range(NULL):
            ch = [tab[d][1 + random.randrange(len(shifts))] for d in days]
            for j in range(len(M)): N[j].append(sum(c[0][j] for c in ch))
            Nd.append(sum(c[1] for c in ch)); No.append(sum(c[2] for c in ch)); Nt.append(sum(c[3] for c in ch))
        mean = lambda v: sum(v) / len(v)
        sd = lambda v: (sum((x - mean(v)) ** 2 for x in v) / len(v)) ** 0.5
        f = lambda o, v: {"obs": o, "null_mean": round(mean(v), 2), "p_more": round(sum(x >= o for x in v) / len(v), 4), "p_fewer": round(sum(x <= o for x in v) / len(v), 4), "z": round((o - mean(v)) / (sd(v) + 1e-9), 2)}
        out[name] = {**{f"within_{m}min": f(obs[j], N[j]) for j, m in enumerate(M)}, "satoshi_days": f(obs_day, Nd), "in_outages_dayshift": f(obs_out, No), "near_stop_restart_60": f(obs_tr, Nt)}
    R["nulls"] = out; R["active_days"] = len(days); R["share_days_with_satoshi"] = round(out["weekly"]["satoshi_days"]["obs"] / len(days), 3)
    # outage windows moved together
    inside = lambda sh: sum(1 for t in T if any(a + sh < t < b + sh for a, b in OW))
    o0 = inside(0); sh = [inside(k * 604800) for k in range(-30, 31) if k]
    R["in_outages_windowshift"] = {"obs": o0, "null_median": sorted(sh)[len(sh) // 2], "null_range": [min(sh), max(sh)], "percentile_fewer": round(sum(x <= o0 for x in sh) / len(sh), 3),
                                    "outage_hours_in_window": round(sum(min(b, W1) - max(a, W0) for a, b in OW if b > W0 and a < W1) / 3600, 1)}
    # Satoshi events inside a dense run of the record
    def inside_runs(Tl, Ev):
        c = 0
        for e in Ev:
            i = bisect.bisect_left(Tl, e)
            if 0 < i < len(Tl) and Tl[i] - Tl[i - 1] <= 1200: c += 1
        return c
    Ew = [e for e in E if W0 <= e < W1]; ir = inside_runs(T, Ew); nul = []
    for _ in range(min(NULL, 500)):
        mv = {d: random.choice(WK) for d in days}; Ts = sorted(t + mv[int(t // 86400)] for t in T); nul.append(inside_runs(Ts, Ew))
    R["satoshi_events_inside_record_runs_20min"] = {"obs": ir, "null_mean": round(sum(nul) / len(nul), 2), "p_more": round(sum(x >= ir for x in nul) / len(nul), 4), "p_fewer": round(sum(x <= ir for x in nul) / len(nul), 4)}
    R["inside_run_examples"] = [D(e).isoformat() for e in Ew if 0 < bisect.bisect_left(T, e) < len(T) and T[bisect.bisect_left(T, e)] - T[bisect.bisect_left(T, e) - 1] <= 1200][:12]
    # Satoshi's long silences
    sil = [(E[i], E[i + 1]) for i in range(len(E) - 1) if E[i + 1] - E[i] >= 7 * 86400 and E[i] >= W0 and E[i + 1] <= W1]
    in_sil = sum(1 for t in T if any(a < t < b for a, b in sil)); sil_days = sum(b - a for a, b in sil) / 86400; win_days = (W1 - W0) / 86400
    R["satoshi_silences_7d"] = {"n": len(sil), "days": round(sil_days, 1), "record_rate_in_silences_per_day": round(in_sil / sil_days, 3) if sil_days else None,
                                "record_rate_elsewhere_per_day": round((len(T) - in_sil) / (win_days - sil_days), 3), "list": [[D(a).date().isoformat(), D(b).date().isoformat(), int(sum(1 for t in T if a < t < b))] for a, b in sil]}
    # closest approaches and months
    R["closest"] = sorted([(round(nearest(E, t) / 60, 1), D(t).isoformat()) for t in T])[:15]
    R["months"] = dict(sorted(Counter(D(t).strftime("%Y-%m") for t in allm if U("2008-01-01T00:00:00Z") <= t < U("2012-07-01T00:00:00Z")).items()))
    hs = Counter(D(t).hour for t in T); R["utc_hours_share"] = [round(hs[h] / len(T), 3) for h in range(24)]
    print(json.dumps(R, indent=1)); return R


if __name__ == "__main__":
    lab = sys.argv[2] if len(sys.argv) > 2 else Path(sys.argv[1]).stem; r = main(sys.argv[1], lab)
    p = ROOT / "analysis/results/hypothesis/timed_records.json"; old = json.load(open(p)) if p.exists() else {}; old[lab + (":battery" if os.environ.get("WIN") == "battery" else "")] = r; json.dump(old, open(p, "w"), indent=1)
