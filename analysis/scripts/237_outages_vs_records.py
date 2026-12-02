#!/usr/bin/env python3
"""237_outages_vs_records.py - do Satoshi's miner outages line up with dated public power-outage / storm records
of any region?  (Location channel that writing disguise cannot touch.  Most long gaps may simply be the machine
being switched off; the test is whether any region's records line up with the stops more than chance.)

Usage (box):  .venv/bin/python analysis/scripts/237_outages_vs_records.py ONC_DIR OUT_JSON
  ONC_DIR = ~/satoshis_ssd/onchain with
    ref/early_blocks_0_120000.csv, patoshi_heights.json, graph/ (from 233),
    records/noaa/StormEvents_details-ftp_v1.0_d{2009,2010}_c*.csv.gz   (NOAA NCEI Storm Events, bulk CSV)
    records/oe417/oe417_{2009,2010}.xls  (DOE OE-417 annual summaries, Table B.2, via Wayback; read with xlrd from pylibs/)
    records/ecad/ECA_blend_fx.zip         (ECA&D daily maximum wind gust, blended series)

1. Outages.  Patoshi set = Lopp 2022 list minus 2577, 24504, 49174 (other miners, see patoshi_list_corrections.json)
   plus 14450.  A gap between consecutive Patoshi blocks is an outage if >= 6 h (before 1 Oct 2009) or >= 12 h
   (from 1 Oct 2009: blocks were ~1 h apart then; patterns_log 22 Nov fault note).  Diary ends 10 Apr 2010.
   STOP is an interval, not a point: the miner was running at the last block t0; with local mean gap mu (his
   gaps < 3 h within +-3 days) the chance of no block for x more minutes while running is exp(-x/mu), so the
   stop lies in [t0, t0 + 3 mu] with 95 % probability (truncated at the restart block).  RESTART is estimated from
   the extranonce: it restarts near 0 and climbs at a measurable slope, so R = t1 - e1 / slope.
2. Records -> per-region event windows (UTC):
   SE_power  NOAA Storm Events whose event or episode narrative mentions power outages / lines down
   SE_wx     NOAA Storm Events of power-relevant types (wind, winter, ice, lightning, tornado, tropical, heavy rain ...)
   OE417     DOE OE-417 major disturbances (>= 50,000 customers or >= 300 MW typically), begin -> restoration
   ECAD      ECA&D: storm days = top 5 % days of the country's mean of its 3 highest station gusts (daily only)
   Regions: US states (California split CA-S = WFO LOX+SGX, CA-N = rest), NWS forecast offices (WFO) for Storm
   Events, countries for ECA&D.  Windows padded by 2 h (Storm Events, OE-417) or 6 h (ECA&D days).
3. Score: number of outages whose stop interval overlaps >= 1 event window of the region ("overlap"), and the
   number whose stop interval contains the START of an event (+-1 h, "onset").
4. Null 1: shift the whole outage list by whole weeks (weekday kept), circular over 104 weeks from 1 Jan 2009
   (103 shifts); season-preserving subset (+-1..6 weeks and 52+-0..6 weeks).  p = (1 + #null >= obs) / (1 + n).
   Family-wise: max z over regions (regions with >= 10 events) against the same max in every shift.
   Null 2: outage lists of other miners (non-Patoshi coinbases grouped by common-input clusters, joined through
   their sweep destinations), same rules and same per-region p; Patoshi's p is ranked among them.
CA-S is the one pre-registered region (Covad Los Angeles trace, 10 Jan 2009); everything else is exploratory.
"""
import csv, glob, gzip, io, json, math, os, re, sys, zipfile
from collections import defaultdict, Counter
from datetime import datetime, timedelta, timezone
import numpy as np

H6, H12 = 6 * 3600, 12 * 3600
T_OCT09 = datetime(2009, 10, 1, tzinfo=timezone.utc).timestamp()
T0 = datetime(2009, 1, 1, tzinfo=timezone.utc).timestamp()
PERIOD = 104 * 7 * 86400
DAY = 86400
iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d %H:%M")


# ---------------------------------------------------------------- outages
def load_blocks(p):
    rows = {}
    for r in csv.DictReader(open(p)):
        h = int(r["height"])
        if h > 60000:
            break
        rows[h] = (int(r["time_unix"]), int(r["nonce"]), int(r["extranonce"] or 0))
    return rows


def local_mu(times, gaps, win=3 * DAY, cap=3 * 3600):
    """mean of short gaps (< cap) whose start lies within +-win of each gap start"""
    g = np.where(gaps < cap, gaps, 0.0); c = (gaps < cap).astype(float)
    cg = np.concatenate([[0], np.cumsum(g)]); cc = np.concatenate([[0], np.cumsum(c)])
    st = times[:-1]
    lo = np.searchsorted(st, st - win); hi = np.searchsorted(st, st + win, side="right")
    n = cc[hi] - cc[lo]
    return np.where(n > 0, (cg[hi] - cg[lo]) / np.maximum(n, 1), np.nan)


def outages(heights, rows, end_h=None, thr_fn=None, maxgap=None, extranonce=True, mu_cap=3 * 3600, mu_win=3 * DAY, mu_factor=None):
    hs = sorted(h for h in heights if h in rows and (end_h is None or h <= end_h))
    t = np.array([rows[h][0] for h in hs], float)
    o = np.argsort(t, kind="stable"); hs = [hs[i] for i in o]; t = t[o]
    gaps = np.diff(t)
    mu = local_mu(t, gaps, win=mu_win, cap=mu_cap)
    out = []
    for i, gp in enumerate(gaps):
        thr = thr_fn(t[i]) if thr_fn else (H6 if t[i] < T_OCT09 else H12)
        m = mu[i] if not np.isnan(mu[i]) else (1200.0 if mu_factor is None else float("inf"))
        if mu_factor is not None:
            thr = max(thr, mu_factor * m)
        if gp < thr or (maxgap and gp > maxgap):
            continue
        t0, t1 = t[i], t[i + 1]
        stop_hi = min(t1, t0 + 3 * m)
        r = {"h_stop": hs[i], "h_restart": hs[i + 1], "t0": t0, "t1": t1, "hours": round(gp / 3600, 2),
             "mu_min": round(m / 60, 1), "stop_lo": t0, "stop_hi": stop_hi, "stop_median": t0 + m * math.log(2),
             "p_chance": math.exp(-gp / m)}
        if extranonce:
            e0 = rows[hs[i]][2]
            back = [(t0, e0)]
            for j in range(i - 1, max(i - 60, -1), -1):
                tj, ej = rows[hs[j]][0], rows[hs[j]][2]
                if t0 - tj > 2 * DAY or ej > back[-1][1]:
                    break
                back.append((tj, ej))
            sb = None
            if len(back) >= 4 and back[0][0] > back[-1][0]:
                sb = (back[0][1] - back[-1][1]) / (back[0][0] - back[-1][0])
            e1 = rows[hs[i + 1]][2]
            adv = (sb or 0) * gp
            if e1 < 0.5 * e0 and e1 < 300:
                cls = "RESET"            # miner process restarted (reboot, power loss, app restart)
            elif e1 >= e0 and (e1 - e0) < max(30, 0.2 * adv):
                cls = "PAUSED"           # state kept, no hashing: no peers (network down) or machine asleep
            elif sb and abs(e1 - (e0 + adv)) < max(60, 0.25 * adv):
                cls = "CONTINUOUS"       # kept hashing, blocks did not reach the chain
            else:
                cls = "OTHER"
            r.update({"class": cls, "extranonce_before": e0, "slope_before_per_h": round((sb or 0) * 3600, 2)})
            # slope from the following blocks of the same run (extranonce rising), within 48 h
            pts = [(t1, e1)]
            for j in range(i + 2, min(i + 200, len(hs))):
                tj, ej = rows[hs[j]][0], rows[hs[j]][2]
                if tj - t1 > 2 * DAY or ej < pts[-1][1]:
                    break
                pts.append((tj, ej))
            slope = None
            if len(pts) >= 4:
                tt = np.array([p[0] for p in pts]); ee = np.array([p[1] for p in pts], float)
                slope = float(np.polyfit(tt - tt[0], ee, 1)[0])
            if slope and slope > 0:
                R = t1 - e1 / slope
                r["restart_est"] = float(min(max(R, t0), t1))
                r["extranonce_restart"] = e1; r["slope_per_h"] = round(slope * 3600, 2)
        out.append(r)
    return out, hs, t


# ---------------------------------------------------------------- records
STATES = ["ALABAMA", "ALASKA", "ARIZONA", "ARKANSAS", "CALIFORNIA", "COLORADO", "CONNECTICUT", "DELAWARE",
          "DISTRICT OF COLUMBIA", "FLORIDA", "GEORGIA", "HAWAII", "IDAHO", "ILLINOIS", "INDIANA", "IOWA", "KANSAS",
          "KENTUCKY", "LOUISIANA", "MAINE", "MARYLAND", "MASSACHUSETTS", "MICHIGAN", "MINNESOTA", "MISSISSIPPI",
          "MISSOURI", "MONTANA", "NEBRASKA", "NEVADA", "NEW HAMPSHIRE", "NEW JERSEY", "NEW MEXICO", "NEW YORK",
          "NORTH CAROLINA", "NORTH DAKOTA", "OHIO", "OKLAHOMA", "OREGON", "PENNSYLVANIA", "RHODE ISLAND",
          "SOUTH CAROLINA", "SOUTH DAKOTA", "TENNESSEE", "TEXAS", "UTAH", "VERMONT", "VIRGINIA", "WASHINGTON",
          "WEST VIRGINIA", "WISCONSIN", "WYOMING", "PUERTO RICO"]
CA_S_WFO = {"LOX", "SGX"}
MON = {m: i for i, m in enumerate(["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"], 1)}
POWER = re.compile(r"power (outage|failure|was (knocked )?out|went out|lines? (were |was )?(down|downed|damaged|blown)|poles?)|"
                   r"without (electric|power)|lost power|loss of power|knock(ed|ing) (out )?(the )?power|"
                   r"(electric(al)?|power) (service )?(was )?(interrupted|disrupted)|power to (\d|thousands|hundreds)|outages", re.I)
WXTYPES = {"Thunderstorm Wind", "High Wind", "Strong Wind", "Winter Storm", "Ice Storm", "Blizzard", "Heavy Snow", "Lightning",
           "Tornado", "Tropical Storm", "Hurricane (Typhoon)", "Heavy Rain", "Lake-Effect Snow", "Wildfire", "Debris Flow",
           "Dust Storm", "Tropical Depression", "Flash Flood"}


def se_time(s, tz):
    d, tm = s.split()
    dd, mon, yy = d.split("-"); hh, mi, _ = tm.split(":")
    off = int(re.search(r"(-?\d+)\s*$", tz).group(1))
    loc = datetime(2000 + int(yy), MON[mon.upper()], int(dd), int(hh), int(mi), tzinfo=timezone.utc)
    return loc.timestamp() - off * 3600


def load_storm_events(files):
    ev = {"SE_power": defaultdict(list), "SE_wx": defaultdict(list)}
    wfo_ev = {"SE_power": defaultdict(list), "SE_wx": defaultdict(list)}
    n = Counter()
    for f in files:
        with gzip.open(f, "rt", encoding="latin-1") as fh:
            for d in csv.DictReader(fh):
                st = d["STATE"].strip().upper()
                if st not in STATES or d["CZ_TYPE"] == "M":
                    continue
                try:
                    b = se_time(d["BEGIN_DATE_TIME"], d["CZ_TIMEZONE"]); e = se_time(d["END_DATE_TIME"], d["CZ_TIMEZONE"])
                except Exception:
                    n["bad_time"] += 1; continue
                e = max(e, b)
                reg = ("CA-S" if d["WFO"] in CA_S_WFO else "CA-N") if st == "CALIFORNIA" else st
                w = (b - 2 * 3600, e + 2 * 3600, b)
                txt = (d.get("EVENT_NARRATIVE") or "") + " " + (d.get("EPISODE_NARRATIVE") or "")
                if POWER.search(txt):
                    ev["SE_power"][reg].append(w); wfo_ev["SE_power"]["WFO:" + d["WFO"]].append(w); n["power"] += 1
                if d["EVENT_TYPE"] in WXTYPES:
                    ev["SE_wx"][reg].append(w); wfo_ev["SE_wx"]["WFO:" + d["WFO"]].append(w); n["wx"] += 1
                n["rows"] += 1
    return ev, wfo_ev, dict(n)


# OE-417: free-text areas -> regions
TZ_STATE = {}
for s in ["CA-S", "CA-N", "WASHINGTON", "OREGON", "NEVADA"]: TZ_STATE[s] = -8
for s in ["COLORADO", "UTAH", "WYOMING", "MONTANA", "NEW MEXICO", "ARIZONA", "IDAHO"]: TZ_STATE[s] = -7
for s in ["TEXAS", "OKLAHOMA", "KANSAS", "NEBRASKA", "SOUTH DAKOTA", "NORTH DAKOTA", "MINNESOTA", "IOWA", "MISSOURI",
          "ARKANSAS", "LOUISIANA", "MISSISSIPPI", "ALABAMA", "TENNESSEE", "ILLINOIS", "WISCONSIN"]: TZ_STATE[s] = -6
RULES = [(r"Southern California|Los Angeles|San Diego|Orange Count|Elsinore|Hemet|Moreno|Perris|Edmonston", ["CA-S"]),
         (r"Northern California|Northern and Central Californi|San Francisco|Bay Area|Sacramento|Fresno|Central Valley|Bakersfield|San Joaquin|Pittsburg|Central California|Central and Southern California", ["CA-N"]),
         (r"Central and Southern California", ["CA-S"]),
         (r"Houston|Galveston|San Antonio|ERCOT|Dallas|Fort Worth|El Paso|Texas|\bTX\b", ["TEXAS"]),
         (r"Chicago|ComEd|Illinois|\bIL\b", ["ILLINOIS"]), (r"Detroit|Michigan|\bMI\b", ["MICHIGAN"]),
         (r"Denver|Colorado", ["COLORADO"]), (r"Puget Sound|Redmond|Skagit|Washington(?!, DC)(?! DC)", ["WASHINGTON"]),
         (r"Salt Lake|Utah", ["UTAH"]), (r"Chattanooga|TVA|Tennessee", ["TENNESSEE"]),
         (r"Philadelphia|Pittsburgh|Pennsylvania", ["PENNSYLVANIA"]),
         (r"Long Island|New York|Westchester", ["NEW YORK"]), (r"Delmarva|Delaware|Newark, DE", ["DELAWARE"]),
         (r"District of Columbia|Washington, DC", ["DISTRICT OF COLUMBIA"]), (r"Maryland|\bMD\b|Delmarva", ["MARYLAND"]),
         (r"West Virginia|W\. Virginia|\bWV\b", ["WEST VIRGINIA"]), (r"(?<!West )(?<!W\. )Virginia|Delmarva", ["VIRGINIA"]),
         (r"Duke Energy Carolinas|North and South Carolina|^Carolina$", ["NORTH CAROLINA", "SOUTH CAROLINA"]),
         (r"North Carolina|\bNC\b", ["NORTH CAROLINA"]), (r"South Carolina", ["SOUTH CAROLINA"]),
         (r"Southern Balancing Area", ["ALABAMA", "GEORGIA"]), (r"AEP SWEPCO", ["LOUISIANA", "ARKANSAS", "TEXAS"]),
         (r"CSWS-AEP West", ["OKLAHOMA", "TEXAS"]), (r"Kent\w*ky", ["KENTUCKY"]), (r"Lou\w*ana|\bLA\b", ["LOUISIANA"]),
         (r"Indiana", ["INDIANA"]), (r"Ohio|\bOH\b", ["OHIO"]), (r"Missouri", ["MISSOURI"]), (r"Arkansas", ["ARKANSAS"]),
         (r"Florida", ["FLORIDA"]), (r"Georgia", ["GEORGIA"]), (r"Alabama", ["ALABAMA"]), (r"Mississippi", ["MISSISSIPPI"]),
         (r"\bMaine\b", ["MAINE"]), (r"New Hampshire", ["NEW HAMPSHIRE"]), (r"Connecticut", ["CONNECTICUT"]),
         (r"New Jersey|\bNJ\b", ["NEW JERSEY"]), (r"Minnesota", ["MINNESOTA"]), (r"Wisconsin", ["WISCONSIN"]),
         (r"Nebraska", ["NEBRASKA"]), (r"Montana", ["MONTANA"]), (r"South Dakota", ["SOUTH DAKOTA"]), (r"Wyoming", ["WYOMING"]),
         (r"Oklahoma", ["OKLAHOMA"]), (r"Arizona", ["ARIZONA"]), (r"New Mexico", ["NEW MEXICO"])]
WEATHER = re.compile(r"storm|wind|ice|snow|thunder|weather|tropical|tornado|rain|hurricane|winter|wildfire|flood", re.I)


def us_dst(t):
    y = datetime.fromtimestamp(t, timezone.utc).year
    a, b = {2009: ((3, 8), (11, 1)), 2010: ((3, 14), (11, 7))}.get(y, ((3, 14), (11, 7)))
    lo = datetime(y, *a, 10, tzinfo=timezone.utc).timestamp(); hi = datetime(y, *b, 9, tzinfo=timezone.utc).timestamp()
    return lo <= t < hi


def parse_clock(s):
    m = re.match(r"\s*(\d{1,2}):(\d{2})\s*([ap])\.?m\.?", s or "", re.I)
    if not m:
        return None
    h = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "p" else 0)
    return h, int(m.group(2))


def load_oe417(files, pylibs):
    sys.path.insert(0, pylibs)
    import xlrd
    out = {"OE417": defaultdict(list), "OE417_wx": defaultdict(list)}
    rows_used, unmapped = 0, []
    months = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                          "september", "october", "november", "december"], 1)}
    for f in files:
        b = xlrd.open_workbook(f, logfile=open(os.devnull, "w"))
        sh = b.sheet_by_index(0)
        for r in range(sh.nrows):
            v = [c.value for c in sh.row(r)]
            if not isinstance(v[0], float):
                continue
            y, mo, d = xlrd.xldate_as_tuple(v[0], b.datemode)[:3]
            area, typ, rest = str(v[3]).strip(), str(v[4]).strip(), str(v[7]).strip()
            regs = []
            for pat, rr in RULES:
                if re.search(pat, area, re.I if not re.search(r"\\b[A-Z]{2}\\b", pat) else 0):
                    regs += rr
            if re.search(r"\bCalifornia\b", area) and not any(x.startswith("CA-") for x in regs):
                regs += ["CA-S", "CA-N"]
            regs = sorted(set(regs))
            if not regs:
                unmapped.append(area); continue
            ck = parse_clock(str(v[2])) or (12, 0)
            rm = re.match(r"\s*(\d{1,2}:\d{2}\s*[ap]\.?m\.?)\s+([A-Za-z]+)\s+(\d{1,2})", rest)
            for reg in regs:
                off = TZ_STATE.get(reg, -5)
                loc = datetime(y, mo, d, ck[0], ck[1], tzinfo=timezone.utc).timestamp()
                bu = loc - off * 3600
                if reg != "ARIZONA" and us_dst(bu):
                    bu -= 3600
                eu = bu + DAY
                if rm and rm.group(2).lower() in months:
                    c2 = parse_clock(rm.group(1)); m2 = months[rm.group(2).lower()]; y2 = y + (1 if m2 < mo else 0)
                    e_loc = datetime(y2, m2, int(rm.group(3)), c2[0], c2[1], tzinfo=timezone.utc).timestamp() - off * 3600
                    if reg != "ARIZONA" and us_dst(e_loc):
                        e_loc -= 3600
                    if e_loc >= bu:
                        eu = e_loc
                w = (bu - 2 * 3600, eu + 2 * 3600, bu)
                out["OE417"][reg].append(w)
                if WEATHER.search(typ):
                    out["OE417_wx"][reg].append(w)
            rows_used += 1
    return out, rows_used, sorted(set(unmapped))


def load_ecad(zpath, countries, t_lo, t_hi):
    z = zipfile.ZipFile(zpath)
    st = z.read("stations.txt").decode("latin-1").splitlines()
    cn = {}
    for l in st:
        p = l.split(",")
        if len(p) >= 3 and p[0].strip().isdigit():
            cn[int(p[0])] = p[2].strip()
    days = {}; nst = Counter()
    d0 = datetime.fromtimestamp(t_lo, timezone.utc).strftime("%Y%m%d"); d1 = datetime.fromtimestamp(t_hi, timezone.utc).strftime("%Y%m%d")
    for sid, c in cn.items():
        if c not in countries:
            continue
        name = "FX_STAID%06d.txt" % sid
        try:
            txt = z.read(name).decode("latin-1").splitlines()
        except KeyError:
            continue
        nst[c] += 1
        for l in txt:
            p = l.split(",")
            if len(p) < 5 or not p[2].strip().isdigit():
                continue
            ds = p[2].strip()
            if ds < d0 or ds > d1 or p[4].strip() != "0":
                continue
            days.setdefault(c, defaultdict(list))[ds].append(int(p[3]) / 10.0)
    ev, info = {}, {}
    for c, dd in days.items():
        idx = {d: float(np.mean(sorted(v)[-3:])) for d, v in dd.items() if len(v) >= 3}
        if len(idx) < 300:
            continue
        thr = float(np.percentile(list(idx.values()), 95))
        wins = []
        for d, x in idx.items():
            if x >= thr:
                t = datetime.strptime(d, "%Y%m%d").replace(tzinfo=timezone.utc).timestamp()
                wins.append((t - 6 * 3600, t + DAY + 6 * 3600, t))
        ev["ECAD:" + c] = wins
        info[c] = {"stations_with_files": nst[c], "days": len(idx), "storm_threshold_ms": round(thr, 1), "storm_days": len(wins)}
    return ev, info


# ---------------------------------------------------------------- scoring
class Region:
    def __init__(self, wins):
        w = sorted(wins)
        self.s = np.array([x[0] for x in w]); self.e = np.array([x[1] for x in w])
        self.pmax = np.maximum.accumulate(self.e) if len(w) else self.e
        self.b = np.sort(np.array([x[2] for x in w]))
        self.n = len(w)

    def overlap(self, lo, hi):
        i = np.searchsorted(self.s, hi, side="right")
        return int(np.sum((i > 0) & (self.pmax[np.maximum(i - 1, 0)] >= lo)))

    def onset(self, lo, hi):
        a = np.searchsorted(self.b, lo - 3600); b = np.searchsorted(self.b, hi + 3600, side="right")
        return int(np.sum(b > a))


def shifted(lo, hi, k):
    s = k * 7 * DAY
    lo2 = (lo - T0 + s) % PERIOD + T0
    hi2 = lo2 + (hi - lo)
    return lo2, hi2


ALL_K = list(range(1, 104))
SEASON_K = sorted({k % 104 for k in list(range(1, 7)) + list(range(-6, 0)) + list(range(46, 59))} - {0})


def score_all(regions, lo, hi, mode="overlap"):
    f = (lambda R: R.overlap(lo, hi)) if mode == "overlap" else (lambda R: R.onset(lo, hi))
    obs = {r: f(R) for r, R in regions.items()}
    null = {r: [] for r in regions}
    for k in ALL_K:
        l2, h2 = shifted(lo, hi, k)
        for r, R in regions.items():
            null[r].append((R.overlap(l2, h2) if mode == "overlap" else R.onset(l2, h2)))
    res = {}
    for r in regions:
        a = np.array(null[r], float)
        sea = np.array([null[r][ALL_K.index(k)] for k in SEASON_K], float)
        mu, sd = a.mean(), a.std() if a.std() > 0 else 1.0
        res[r] = {"n_events": regions[r].n, "obs": obs[r], "null_mean": round(mu, 2), "null_sd": round(float(a.std()), 2),
                  "z": round((obs[r] - mu) / sd, 2),
                  "p_shift": round((1 + int((a >= obs[r]).sum())) / (1 + len(a)), 4),
                  "p_season": round((1 + int((sea >= obs[r]).sum())) / (1 + len(sea)), 4),
                  "_null": a}
    # family-wise: max z over regions with >= 10 events
    keep = [r for r in regions if regions[r].n >= 10]
    if keep:
        zobs = max(res[r]["z"] for r in keep)
        zs = []
        for j in range(len(ALL_K)):
            zs.append(max((res[r]["_null"][j] - res[r]["null_mean"]) / (res[r]["null_sd"] or 1.0) for r in keep))
        fw = {"max_z_obs": zobs, "region": max(keep, key=lambda r: res[r]["z"]),
              "p_familywise": round((1 + sum(z >= zobs for z in zs)) / (1 + len(zs)), 4), "n_regions": len(keep)}
    else:
        fw = None
    for r in res:
        res[r].pop("_null")
    return res, fw


# ---------------------------------------------------------------- other miners (null 2)
def other_miners(onc, pat_set, rows, h_max=54354, min_blocks=60):
    g = os.path.join(onc, "graph")
    L = lambda k: np.load(os.path.join(g, k + ".npy"), mmap_mode="r")
    t_cb = np.asarray(L("t_cb")); out_start = np.asarray(L("out_start")); o_addr = np.asarray(L("o_addr"))
    cl1 = np.asarray(L("cl1")); t_nin = np.asarray(L("t_nin")); in_start = np.asarray(L("in_start"))
    i_g = np.asarray(L("i_g")); o_tx = np.asarray(L("o_tx")); t_nout = np.asarray(L("t_nout")); t_h = np.asarray(L("t_h"))
    cbt = np.nonzero(t_cb)[0]
    h_cl = {}
    for h in range(1, h_max + 1):
        if h in pat_set:
            continue
        h_cl[h] = int(cl1[o_addr[out_start[cbt[h]]]])
    # union-find over clusters: sweep tx (>= 3 coinbase inputs, <= 2 outputs) joins input cluster and output clusters
    par = {}
    def f(x):
        while par.get(x, x) != x:
            par[x] = par.get(par[x], par[x]); x = par[x]
        return x
    def u(a, b):
        a, b = f(a), f(b)
        if a != b:
            par[a] = b
    cb_gidx = set(int(out_start[cbt[h]]) for h in h_cl)
    # candidate txs: spending a coinbase of our set
    gi = np.fromiter(cb_gidx, dtype=np.int64)
    sp = np.load(os.path.join(g, "o_spent.npy"), mmap_mode="r")
    txs = np.unique(np.asarray(sp)[gi]); txs = txs[txs >= 0]
    i_addr = np.asarray(L("i_addr")); nrecv = np.asarray(L("addr_nrecv")); sz = np.bincount(cl1)
    for t in txs:
        ins = range(in_start[t], in_start[t + 1])
        ncb = sum(1 for j in ins if t_cb[o_tx[i_g[j]]])
        c_in = int(cl1[i_addr[in_start[t]]])
        if ncb >= 3 and t_nout[t] <= 2:
            for gg in range(out_start[t], out_start[t + 1]):
                a = int(o_addr[gg])
                if nrecv[a] <= 3 and sz[cl1[a]] <= 50:      # fresh, non-hub sweep destination only
                    u(c_in, int(cl1[a]))
    groups = defaultdict(list)
    for h, c in h_cl.items():
        groups[f(c)].append(h)
    return {k: v for k, v in groups.items() if min_blocks <= len(v) <= 3000}


# ---------------------------------------------------------------- main
def main():
    onc, outp = sys.argv[1], sys.argv[2]
    rows = load_blocks(os.path.join(onc, "ref/early_blocks_0_120000.csv"))
    lopp = set(json.load(open(os.path.join(onc, "patoshi_heights.json")))["heights"])
    corr = (lopp - {2577, 24504, 49174}) | {14450}
    R = {"inputs": {}, "method": __doc__}
    o_new, hs, tt = outages(corr, rows, end_h=49973)
    o_old, _, _ = outages(lopp, rows, end_h=49973)
    key = lambda o: (o["h_stop"], o["h_restart"])
    R["outages_corrected"] = [{**{k: (iso(v) if k in ("t0", "t1", "stop_lo", "stop_hi", "stop_median", "restart_est") else v)
                                  for k, v in o.items()}} for o in o_new]
    R["correction_effect"] = {"n_lopp": len(o_old), "n_corrected": len(o_new),
                              "only_in_lopp": [o["h_stop"] for o in o_old if key(o) not in {key(x) for x in o_new}],
                              "only_in_corrected": [o["h_stop"] for o in o_new if key(o) not in {key(x) for x in o_old}]}
    lo = np.array([o["stop_lo"] for o in o_new]); hi = np.array([o["stop_hi"] for o in o_new])
    R["stop_interval_width_h"] = {"median": round(float(np.median(hi - lo)) / 3600, 2), "max": round(float(np.max(hi - lo)) / 3600, 2)}
    print("outages", len(o_new), "lopp", len(o_old), R["correction_effect"], R["stop_interval_width_h"], flush=True)

    se_files = sorted(glob.glob(os.path.join(onc, "records/noaa/StormEvents_details-ftp_v1.0_d20*_c*.csv.gz")))
    se_files = [f for f in se_files if "c20261119" in f]
    se, se_wfo, se_n = load_storm_events(se_files)
    oe, oe_rows, oe_unmapped = load_oe417(sorted(glob.glob(os.path.join(onc, "records/oe417/oe417_20*.xls"))), os.path.join(onc, "pylibs"))
    ecad, ecad_info = load_ecad(os.path.join(onc, "records/ecad/ECA_blend_fx.zip"),
                                {"IE", "NL", "DE", "DK", "NO", "AT", "CZ", "ES", "IT", "HU", "EE", "IS"}, T0, T0 + 2 * 365 * DAY)
    R["inputs"] = {"storm_events_files": [os.path.basename(f) for f in se_files], "storm_events_counts": se_n,
                   "oe417_rows_mapped": oe_rows, "oe417_unmapped_areas": oe_unmapped, "ecad_countries": ecad_info}
    print("records", se_n, oe_rows, len(oe_unmapped), list(ecad_info), flush=True)

    layers = {"SE_power": se["SE_power"], "SE_wx": se["SE_wx"], "OE417": oe["OE417"], "OE417_wx": oe["OE417_wx"],
              "WFO_power": se_wfo["SE_power"], "WFO_wx": se_wfo["SE_wx"], "ECAD": ecad}
    cls = np.array([o.get("class", "OTHER") for o in o_new])
    R["class_counts"] = dict(Counter(cls.tolist()))
    res = {}
    for name, d in layers.items():
        regions = {r: Region(w) for r, w in d.items() if len(w) > 0}
        res[name] = {}
        subsets = [("ALL", np.ones(len(cls), bool))]
        if not name.startswith("WFO"):
            subsets += [("RESET", cls == "RESET"), ("PAUSED", cls == "PAUSED")]
        for sub, m in subsets:
          for mode in ("overlap", "onset"):
            sc, fw = score_all(regions, lo[m], hi[m], mode)
            mode_key = mode if sub == "ALL" else sub + "_" + mode
            top = sorted(sc.items(), key=lambda kv: (kv[1]["p_shift"], -kv[1]["z"]))[:12]
            res[name][mode_key] = {"n_outages": int(m.sum()), "familywise": fw, "top": [{"region": k, **v} for k, v in top],
                               "CA-S": sc.get("CA-S"), "all": sc if name in ("SE_power", "SE_wx", "OE417", "OE417_wx", "ECAD") else None}
        print(name, "overlap fw", res[name]["overlap"]["familywise"], "CA-S", res[name]["overlap"]["CA-S"], flush=True)
    R["results"] = res

    # per-outage detail for CA-S and the top SE_power region
    det = []
    caS = {k: Region(v) for k, v in [("SE_power", se["SE_power"].get("CA-S", [])), ("SE_wx", se["SE_wx"].get("CA-S", [])),
                                     ("OE417", oe["OE417"].get("CA-S", []))] if v}
    for o, l, h in zip(o_new, lo, hi):
        det.append({"stop": iso(l), "stop_hi": iso(h), "hours": o["hours"],
                    **{"CA-S_" + k: Rg.overlap(np.array([l]), np.array([h])) for k, Rg in caS.items()}})
    R["per_outage_CA-S"] = det

    # null 2: other miners
    groups = other_miners(onc, corr, rows)
    om = []
    for gid, hl in groups.items():
        oo, _, _ = outages(set(hl), rows, end_h=49973, thr_fn=lambda t: H12, maxgap=10 * DAY, extranonce=False,
                           mu_cap=24 * 3600, mu_win=7 * DAY, mu_factor=8)
        oo = [x for x in oo if x["mu_min"] < 6 * 60]
        if len(oo) < 5:
            continue
        l2 = np.array([x["stop_lo"] for x in oo]); h2 = np.array([x["stop_hi"] for x in oo])
        rec = {"group": int(gid), "blocks": len(hl), "outages": len(oo), "median_width_h": round(float(np.median(h2 - l2)) / 3600, 1)}
        for name in ("SE_power", "SE_wx", "OE417"):
            regions = {r: Region(w) for r, w in layers[name].items() if len(w) > 0}
            sc, fw = score_all(regions, l2, h2, "overlap")
            rec[name] = {"fw_p": fw["p_familywise"] if fw else None, "fw_region": fw["region"] if fw else None,
                         "fw_maxz": fw["max_z_obs"] if fw else None, "CA-S_p": sc.get("CA-S", {}).get("p_shift")}
        om.append(rec)
    R["other_miners"] = om
    pat_cmp = {}
    for name in ("SE_power", "SE_wx", "OE417"):
        pf = res[name]["overlap"]["familywise"]; pc = (res[name]["overlap"]["CA-S"] or {}).get("p_shift")
        ofw = [x[name]["fw_p"] for x in om if x[name]["fw_p"] is not None]
        oca = [x[name]["CA-S_p"] for x in om if x[name]["CA-S_p"] is not None]
        pat_cmp[name] = {"patoshi_fw_p": pf["p_familywise"] if pf else None, "patoshi_CA-S_p": pc,
                         "other_miners_n": len(ofw),
                         "share_other_fw_p_le_patoshi": (round(sum(p <= pf["p_familywise"] for p in ofw) / len(ofw), 3) if ofw and pf else None),
                         "share_other_CA-S_p_le_patoshi": (round(sum(p <= pc for p in oca) / len(oca), 3) if oca and pc else None)}
    R["patoshi_vs_other_miners"] = pat_cmp
    print("other miners", len(om), pat_cmp, flush=True)
    json.dump(R, open(outp, "w"), indent=1, default=float)
    print("written", outp)


if __name__ == "__main__":
    main()
