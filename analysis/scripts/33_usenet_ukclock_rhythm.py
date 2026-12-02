"""'London clock + Pacific rhythm' screen over all Usenet dumps (headers only -> fast).
Per author 2004-2010, posts whose Date was set by the poster's own machine (Google Groups / MS web-forum
gateways excluded): UTC-hour histogram, # posts with DST-correct UK offset, # +0000-in-summer (UTC clocks).
Memory-safe: workers pickle per-file results to analysis/cache/ukr_pkl and return the path (see memory notes).
Usage: 33_usenet_ukclock_rhythm.py <mbox.gz ...>   -> analysis/results/usenet/ukclock_rhythm.json"""
import gzip, json, os, pickle, re, sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_tz, parseaddr
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
TMP = ROOT / "analysis/cache/ukr_pkl"; TMP.mkdir(parents=True, exist_ok=True)
SAT = np.array(json.load(open(ROOT / "analysis/results/temporal/temporal_results.json"))["utc_hour_hist"], float)
GATE = re.compile(rb"googlegroups|google\.com|discussions\.microsoft|webcom|mailing\.list|gmane|newsfeed\.forums", re.I)


def lastsun(y, m):
    d = datetime(y, m, 31, 1, tzinfo=timezone.utc); return d - timedelta(days=(d.weekday() + 1) % 7)
BST = {y: (lastsun(y, 3), lastsun(y, 10)) for y in range(2003, 2012)}


def scan(path):
    acc = {}
    hdr = {}; inh = False
    def flush():
        d, f = hdr.get(b"date"), hdr.get(b"from")
        if not d or not f or GATE.search(hdr.get(b"gate", b"")): return
        t = parsedate_tz(d.decode("latin-1", "replace"))
        if not t or t[9] is None: return
        try: dt = datetime(*t[:6], tzinfo=timezone(timedelta(seconds=t[9]))).astimezone(timezone.utc)
        except Exception: return
        if not 2004 <= dt.year <= 2010: return
        a = (parseaddr(f.decode("latin-1", "replace"))[1] or "").lower()
        if not a: return
        e = acc.get(a)
        if e is None: e = acc[a] = [np.zeros(24, np.int32), 0, 0, 0, f.decode("latin-1", "replace")[:60], 0]
        o = t[9] // 60; s, w = BST[dt.year]; summer = s <= dt < w
        e[0][dt.hour] += 1; e[1] += 1
        e[2] += (o == (60 if summer else 0))      # DST-correct London clock
        e[3] += (o == 0 and summer)               # UTC-set clock (no DST)
        e[5] += (o == 60 and summer)              # proof of BST switching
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
                t = tot.get(a)
                if t is None: tot[a] = e
                else: t[0] += e[0]; t[1] += e[1]; t[2] += e[2]; t[3] += e[3]; t[5] += e[5]
    names = [a for a, e in tot.items() if e[1] >= 40]
    H = np.stack([tot[a][0] for a in names]).astype(float); n = H.sum(1)
    Hc = H - H.mean(1, keepdims=True); S = SAT - SAT.mean()
    r = (Hc @ S) / (np.linalg.norm(Hc, axis=1) * np.linalg.norm(S) + 1e-9)
    dead = H[:, 7:12].sum(1) / n
    uk = np.array([tot[a][2] for a in names]) / n; utc = np.array([tot[a][3] for a in names]) / n
    rows = sorted(({"author": a, "name": tot[a][4], "n": int(n[i]), "uk_clock": round(float(uk[i]), 2), "utc_summer": round(float(utc[i]), 2),
                    "r": round(float(r[i]), 3), "dead07_12": round(float(dead[i]), 3), "bst_posts": int(tot[a][5])} for i, a in enumerate(names)), key=lambda x: -x["r"])
    json.dump(rows, open(ROOT / "analysis/results/usenet/ukclock_rhythm.json", "w"), indent=1)
    hit = [x for x in rows if x["uk_clock"] >= 0.7 and x["bst_posts"] >= 10]
    print(f"authors>=40: {len(rows)}  London-clock(>=70% DST-correct): {len(hit)}  with r>=0.6: {sum(x['r']>=0.6 for x in hit)}  dead<=5%: {sum(x['dead07_12']<=0.05 for x in hit)}")
    for x in hit[:30]: print(x)
