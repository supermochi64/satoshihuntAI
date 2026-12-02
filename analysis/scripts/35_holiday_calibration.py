"""Cultural-calendar test, calibrated on Usenet authors 2004-2010.
For every post, the poster's LOCAL date is taken from his own Date header (offset applied by his machine).
Per author we count posts on US-only holidays (Thanksgiving, Black Friday, July 4, Labor Day, Memorial Day) and
on UK-only holidays (Boxing Day, Early-May / Spring / Summer bank holidays, Easter Monday), plus posts in the
+-10-day windows around them (holiday excluded) -> ratio = obs / (window/20).
Zone of each author comes from 34's DST-correct clock assignment (analysis/cache/zone_author_hists.pkl).
Memory-safe per-file pickles.  Output analysis/results/temporal/holiday_calibration.json"""
import gzip, json, os, pickle, re, sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import date, timedelta, datetime
from email.utils import parsedate_tz, parseaddr
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
TMP = ROOT / "analysis/cache/hol_pkl"; TMP.mkdir(parents=True, exist_ok=True)
GATE = re.compile(rb"googlegroups|google\.com|discussions\.microsoft|webcom|mailing\.list|gmane|newsfeed\.forums", re.I)


def nth(y, m, wd, n): d = date(y, m, 1); d += timedelta(days=(wd - d.weekday()) % 7); return d + timedelta(weeks=n - 1)
def lastwd(y, m, wd): d = (date(y, m + 1, 1) if m < 12 else date(y + 1, 1, 1)) - timedelta(days=1); return d - timedelta(days=(d.weekday() - wd) % 7)
def easter(y):
    a = y % 19; b, c = divmod(y, 100); d, e = divmod(b, 4); f = (b + 8) // 25; g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30; i, k = divmod(c, 4); l = (32 + 2 * e + 2 * i - h - k) % 7; m = (a + 11 * h + 22 * l) // 451
    mo = (h + l - 7 * m + 114) // 31; da = (h + l - 7 * m + 114) % 31 + 1; return date(y, mo, da)


US, UK = set(), set()
for y in range(2004, 2011):
    US |= {nth(y, 11, 3, 4), nth(y, 11, 3, 4) + timedelta(1), date(y, 7, 4), nth(y, 9, 0, 1)}
    UK |= {date(y, 12, 26), nth(y, 5, 0, 1), lastwd(y, 8, 0), easter(y) + timedelta(1)}
    # Memorial Day == UK Spring bank holiday (last Mon May): shared, excluded from both
NEAR_US = {h + timedelta(k): h for h in US for k in range(-10, 11)}
NEAR_UK = {h + timedelta(k): h for h in UK for k in range(-10, 11)}


def scan(path):
    acc = {}; hdr = {}; inh = False
    def flush():
        d, f = hdr.get(b"date"), hdr.get(b"from")
        if not d or not f or GATE.search(hdr.get(b"gate", b"")): return
        t = parsedate_tz(d.decode("latin-1", "replace"))
        if not t or t[9] is None or not 2004 <= t[0] <= 2010: return
        try: ld = date(t[0], t[1], t[2])             # poster's local date
        except ValueError: return
        a = (parseaddr(f.decode("latin-1", "replace"))[1] or "").lower()
        if not a: return
        e = acc.setdefault(a, [0, 0, 0, 0, 0, 0])      # us_obs, us_win, uk_obs, uk_win, weekend, weekday
        if ld in NEAR_US:
            if ld in US: e[0] += 1
            elif ld not in UK: e[1] += 1
        if ld in NEAR_UK:
            if ld in UK: e[2] += 1
            elif ld not in US: e[3] += 1
        e[4 if ld.weekday() >= 5 else 5] += 1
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


if __name__ == "__main__":
    tot = {}
    with ProcessPoolExecutor(4, max_tasks_per_child=16) as ex:
        for fu in as_completed([ex.submit(scan, p) for p in sys.argv[1:]]):
            pp = fu.result(); acc = pickle.load(open(pp, "rb")); os.remove(pp)
            for a, e in acc.items():
                t = tot.setdefault(a, [0] * 6)
                for i in range(6): t[i] += e[i]
    Z = pickle.load(open(ROOT / "analysis/cache/zone_author_hists.pkl", "rb"))
    ZN = ["US_Pacific", "US_Mountain", "US_Central", "US_Eastern", "UK", "CET", "EET"]
    res = {}
    for grp, zs in (("US", ZN[:4]), ("UK", ["UK"])):
        rows = []
        for a, z in Z.items():
            n = z[0].sum()
            if n < 40: continue
            i = max(range(7), key=lambda j: z[1][j])
            if ZN[i] not in zs or z[1][i] < 0.8 * n or z[2][i] < 10: continue
            t = tot.get(a)
            if not t or t[1] < 20: continue
            us_r = t[0] / (t[1] / 20 * len(US) / len(US)) if t[1] else None   # obs per holiday-day vs window per day
            rows.append({"a": a, "us_obs": t[0], "us_exp": t[1] / 20, "uk_obs": t[2], "uk_exp": t[3] / 20, "we_wd": (t[4] / 2) / (t[5] / 5) if t[5] else None})
        R = lambda o, e: (sum(o) / sum(e)) if sum(e) else None
        us_ratio = np.array([r["us_obs"] / r["us_exp"] for r in rows if r["us_exp"] > 0])
        uk_ratio = np.array([r["uk_obs"] / r["uk_exp"] for r in rows if r["uk_exp"] > 0])
        we = np.array([r["we_wd"] for r in rows if r["we_wd"]])
        res[grp] = {"n_authors": len(rows), "pooled_us_holiday_ratio": R([r["us_obs"] for r in rows], [r["us_exp"] for r in rows]),
                    "pooled_uk_holiday_ratio": R([r["uk_obs"] for r in rows], [r["uk_exp"] for r in rows]),
                    "share_us_ratio_ge_1.8": float((us_ratio >= 1.8).mean()), "share_uk_ratio_eq_0_with_exp_ge_2": float(np.mean([r["uk_obs"] == 0 for r in rows if r["uk_exp"] >= 2])),
                    "median_weekend_weekday": float(np.median(we)), "share_we_wd_ge_0.9": float((we >= 0.9).mean())}
    json.dump(res, open(ROOT / "analysis/results/temporal/holiday_calibration.json", "w"), indent=1)
    print(json.dumps(res, indent=1))
