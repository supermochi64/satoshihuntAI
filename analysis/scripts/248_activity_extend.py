"""Activity family extensions (26 Nov 2026; user-approved coordinator task).  Description and new-lead screens only: the primary activity statistic of 241
(Nov 2008 - Dec 2010) is unchanged, so no likelihood ratio and no ranking position changes through this script.

late     Reddit and Hacker News 2005-2014 (publisher-verified dumps on the drive: reddit_2011_2014/, hacker_news_2011_2014/, plus the 2005-10 raw files) for
         every account of the 241 Reddit / HN caches: monthly comment counts (raw, one per comment; the files are monthly, so a C-speed grep of the author
         field per file is enough; Reddit 2011-14 is sampled one month per quarter after Jun 2011 because the shared USB drive allows about
         20 MB/s, see late_sampling in the output).  Per Reddit / HN entry of 241 (read at runtime from 241's entries.json; this file names nobody):
           - extended window Aug 2008 - Apr 2011: Pearson r with Satoshi's monthly series, p among accounts with 0.5-2x the events (description);
           - after Satoshi: monthly rate 2011-14 against 2006 - Oct 2008 and against W; return-after-exit flag (>= 3 comments in Jan-Jun 2011 and a
             Jan-Jun 2011 rate at least twice the 2010 rate); population percentiles among accounts with 0.5-2x the W events (upper tail = more activity
             after Satoshi left);
           - yearly and monthly counts 2005-14 for the calendars (private build; the public resolution rules of 240 are unchanged).
         The unverified cross-site candidates of late_handle_links/ are NOT used.
screen   NEW-LEAD activity screens on populations that are not in the universe: MetaFilter Infodump (comment and post time stamps of every user, no
         text; server clock taken as US Pacific with daylight saving), Server Fault and Super User (Stack Exchange data dump: post and comment creation
         dates, UTC).  Same statistic, size-matched null and planted calibration as 241; shortlist of the 25 most complementary accounts by user id only,
         with the 242 time-zone fit.  Stack Exchange sites start in 2009, so their window is shorter (from the first month with >= 10 % of the site's
         2010 mean volume to Dec 2010).  Nothing here enters the ranking.
OUTPUT   analysis/results/activity/late_reddit_hn.json (LOCAL: keyed by unit id), metafilter_screen.json, stackexchange_screen.json (user ids only)
USAGE    box: NPROC=3 FIRST=RC_2014-11.zst .venv/bin/python analysis/scripts/248_activity_extend.py late   (one sequential copier from the drive into
              /dev/shm/sat248 (<= 8 GB), NPROC workers zstd | rg; resumable: one part per month in satoshis_ssd/activity/late_parts)
              .venv/bin/python analysis/scripts/248_activity_extend.py screen mefi | sf | su
"""
import calendar, glob, importlib.util, json, math, os, re, subprocess, sys, time, zipfile
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sp = importlib.util.spec_from_file_location("a241", HERE / "241_activity.py"); A = importlib.util.module_from_spec(sp); sp.loader.exec_module(A)
OUT = A.OUT; USB = A.USB; TC = A.TC; mi = A.mi; mlabel = A.mlabel; NMON = A.NMON
ADE = USB / "algorithm_data_expansion"; GAP = USB / "gap_sources"
M0 = mi(2005, 12); M1 = mi(2014, 12) + 1
PRE = (mi(2006, 1), mi(2008, 11)); LATE = (mi(2011, 1), mi(2015, 1)); H1 = (mi(2011, 1), mi(2011, 7)); Y2010 = (mi(2010, 1), mi(2011, 1))
NPROC = int(os.environ.get("NPROC", "2"))


def log(*a): print(time.strftime("%H:%M:%S"), *a, flush=True)


# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
# late: Reddit / HN 2005-14 monthly counts for the cache accounts
# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
_IX = None
SHM = Path(os.environ.get("SHM_DIR", "/dev/shm/sat248")); PARTS = None
def _init(names_file, parts):
    global _IX, PARTS
    z = np.load(names_file, allow_pickle=True); _IX = {str(x): i for i, x in enumerate(z["names"])}; PARTS = Path(parts)


def _reddit_month(f):
    """one monthly file already in RAM (/dev/shm): zstd | rg -o author field | Counter -> counts of the cache accounts; saved as a part (resumable)"""
    m = re.search(r"RC_(\d{4})-(\d\d)", f); k = mi(int(m[1]), int(m[2]))
    p1 = subprocess.Popen(["zstd", "-dc", "--long=31", f], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=1 << 22)
    p2 = subprocess.Popen(["rg", "-o", "--no-line-number", '"author":"[^"]*"'], stdin=p1.stdout, stdout=subprocess.PIPE, bufsize=1 << 22); p1.stdout.close()
    c = Counter(p2.stdout); p2.wait(); p1.wait(); out = np.zeros(len(_IX), np.int32); tot = 0
    for key, v in c.items():
        tot += v; i = _IX.get(key[10:-2].decode("utf-8", "replace"))
        if i is not None: out[i] += v
    np.save(PARTS / f"{mlabel(k)}.npy", out); json.dump({"total": tot}, open(PARTS / f"{mlabel(k)}.json", "w")); os.remove(f)
    return k, tot


def late_counts():
    f = A.WORK / "late_reddit_hn_counts.npz"
    if f.exists(): z = np.load(f); return z["R"], z["H"], z["Rsite"], z["Hsite"], z["Rheld"]
    parts = A.WORK / "late_parts"; parts.mkdir(parents=True, exist_ok=True); SHM.mkdir(parents=True, exist_ok=True)
    zr = np.load(TC / "reddit.npz", allow_pickle=True); nr = len(zr["names"]); del zr
    files = sorted(glob.glob(str(USB / "claude_ml/raw/reddit/RC_*.zst"))) + sorted(glob.glob(str(ADE / "reddit_2011_2014/RC_*.zst")))
    files = [x for x in files if "2005-12" <= re.search(r"RC_(\d{4}-\d\d)", x)[1] <= "2014-12"]
    lab = lambda x: re.search(r"RC_(\d{4}-\d\d)", x)[1]
    if os.environ.get("SAMPLE", "1") == "1":                          # I/O budget: every month to Jun 2011, then one month per quarter (Feb, May, Aug, Nov)
        files = [x for x in files if lab(x) <= "2011-06" or int(lab(x)[5:]) in (2, 5, 8, 11) or (parts / (lab(x) + ".npy")).exists()]
    first = [x for x in files if os.path.basename(x) in os.environ.get("FIRST", "").split(",")]        # files another job is reading right now: shared page cache
    todo = [x for x in first + [y for y in files if y not in first] if not (parts / (re.search(r"RC_(\d{4}-\d\d)", x)[1] + ".npy")).exists()]
    log(f"reddit: {len(files)} files, {len(files) - len(todo)} done before, {len(todo)} to do"); t0 = time.time(); nb = 0
    with Pool(NPROC, initializer=_init, initargs=(str(TC / "reddit.npz"), str(parts))) as pool:
        pend = []
        for x in todo:
            while len(pend) >= NPROC + 1 or sum(os.path.getsize(q) for q in SHM.glob("RC_*.zst")) > 8e9:        # at most 8 GB in RAM, one copy ahead
                pend = [r for r in pend if not r.ready()]; time.sleep(0.5)
            dst = SHM / os.path.basename(x)
            if not dst.exists():
                with open(x, "rb") as a, open(str(dst) + ".tmp", "wb") as b:
                    while True:
                        blk = a.read(64 << 20)
                        if not blk: break
                        b.write(blk)
                os.replace(str(dst) + ".tmp", dst)
            nb += os.path.getsize(x); log(f"  copied {os.path.basename(x)} ({nb / 1e9:.1f} GB, {nb / 1e6 / (time.time() - t0):.0f} MB/s)")
            pend.append(pool.apply_async(_reddit_month, (str(dst),)))
        for r in pend: r.get()
    R = np.zeros((nr, M1 - M0), np.int32); Rsite = np.zeros(M1 - M0, np.int64); Rheld = np.zeros(M1 - M0, bool)
    for x in files:
        lab_ = re.search(r"RC_(\d{4}-\d\d)", x)[1]; k = mi(int(lab_[:4]), int(lab_[5:])); R[:, k - M0] = np.load(parts / f"{lab_}.npy"); Rsite[k - M0] = json.load(open(parts / f"{lab_}.json"))["total"]; Rheld[k - M0] = True
    log(f"reddit done {time.time() - t0:.0f} s")
    import pyarrow.parquet as pq
    zh = np.load(TC / "hn.npz", allow_pickle=True); ih = {str(x): i for i, x in enumerate(zh["names"])}; H = np.zeros((len(ih), M1 - M0), np.int32); Hsite = np.zeros(M1 - M0, np.int64)
    for fh in sorted(glob.glob(str(USB / "claude_ml/raw/hn/*.parquet"))) + sorted(glob.glob(str(ADE / "hacker_news_2011_2014/*.parquet"))):
        import pyarrow as pa
        t = pq.read_table(fh, columns=["by", "time"]); by = t.column("by").to_pylist(); tm = t.column("time").combine_chunks()
        if pa.types.is_timestamp(tm.type):
            div = {"s": 1, "ms": 10 ** 3, "us": 10 ** 6, "ns": 10 ** 9}[tm.type.unit]; tm = np.array(tm.cast(pa.int64()).fill_null(0).to_numpy(zero_copy_only=False), np.int64) // div
        else: tm = np.array(tm.cast(pa.int64()).fill_null(0).to_numpy(zero_copy_only=False), np.int64)
        mm = A.tmonths(tm); ok = (mm >= M0) & (mm < M1); np.add.at(Hsite, mm[ok] - M0, 1)
        idx = np.array([ih.get(str(b), -1) if b is not None else -1 for b in by], np.int64); k2 = ok & (idx >= 0); np.add.at(H, (idx[k2], mm[k2] - M0), 1)
    np.savez(f, R=R, H=H, Rsite=Rsite, Hsite=Hsite, Rheld=Rheld); return R, H, Rsite, Hsite, Rheld


def late():
    T0 = time.time(); S = A.monthly_of(A.satoshi_events()).astype(float)
    R, H, Rsite, Hsite, Rheld = late_counts(); log(f"counts ready ({time.time() - T0:.0f} s); Reddit months held {int(Rheld.sum())} of {len(Rheld)}")
    E = A.load(OUT / "entries.json")["entries"]; out = {"meta": {}, "accounts": {}, "population": {}}
    for fam, C, site, cache, held in (("reddit", R, Rsite, "reddit", Rheld), ("hn", H, Hsite, "hn", np.ones(M1 - M0, bool))):
        names = np.load(TC / f"{cache}.npz", allow_pickle=True)["names"]; ix = {str(x): i for i, x in enumerate(names)}
        col = lambda a, b: slice(a - M0, b - M0)
        nW = C[:, col(A.W0, A.W1)].sum(1); nX = C[:, col(A.X0, A.X1)].sum(1); pre = C[:, col(*PRE)].sum(1)
        hl = held[col(*LATE)]; lat = C[:, col(*LATE)][:, hl].sum(1); nlh = int(hl.sum())           # 2011-14: held (possibly sampled) months only
        rW = nW / (A.W1 - A.W0); rpre = pre / (PRE[1] - PRE[0]); rl = lat / max(nlh, 1)
        avw = (rl + 0.01) / (rW + 0.01); avp = np.where(pre >= 5, (rl + 0.01) / (rpre + 0.01), np.nan)
        h1 = C[:, col(*H1)].sum(1); y10 = C[:, col(*Y2010)].sum(1); flag = (h1 >= 3) & (h1 / 6 >= 2 * y10 / 12)
        poolX = np.flatnonzero(nX >= 3); rX = A.corr(C[poolX, col(A.X0, A.X1)], S[A.X0:A.X1]); oX = np.argsort(nX[poolX], kind="stable"); nXs = nX[poolX][oX]
        poolW = np.flatnonzero(nW >= 3); oW = np.argsort(nW[poolW], kind="stable"); nWs = nW[poolW][oW]
        out["population"][fam] = {"late_months_held": nlh, "late_months_sampled": bool(nlh < LATE[1] - LATE[0]), "accounts": int(len(names)), "pool_ext_ge3": int(len(poolX)), "pool_W_ge3": int(len(poolW)), "flag_rate_pool": float(flag[poolW].mean()),
                                  "site_monthly": {mlabel(M0 + j): int(v) for j, v in enumerate(site)},
                                  "after_vs_window_median": float(np.median(avw[poolW])), "after_vs_pre_median": float(np.nanmedian(avp[poolW]))}
        posX = -np.ones(len(names), np.int64); posX[poolX] = np.arange(len(poolX))
        keys = sorted({m.split("|", 1)[1] for e in E.values() for m in e.get("members", []) if m.startswith(fam + "|")})
        for k in keys:
            i = ix.get(k)
            if i is None: continue
            c = C[i]; d = {"n_window_raw": int(nW[i]), "n_extended": int(nX[i]), "n_2006_oct2008": int(pre[i]), "n_2011_14": int(lat[i]),
                           "monthly": {mlabel(M0 + j): int(v) for j, v in enumerate(c) if v and held[j]}, "months_held": [mlabel(M0 + j) for j in range(M1 - M0) if held[j]] if not held.all() else "all"}
            d["years"] = {}
            for y in range(2006, 2015):
                a_, b_ = mi(y, 1) - M0, mi(y + 1, 1) - M0; hm = held[a_:b_]
                if hm.sum() and c[a_:b_][hm].sum(): d["years"][str(y)] = int(c[a_:b_][hm].sum()) if hm.all() else int(round(c[a_:b_][hm].sum() / hm.sum() * 12))
            d["years_estimated"] = [str(y) for y in range(2006, 2015) if not held[mi(y, 1) - M0:mi(y + 1, 1) - M0].all()]
            if nX[i] >= A.MIN_EV:
                lo, hi = np.searchsorted(nXs, 0.5 * nX[i]), np.searchsorted(nXs, 2 * nX[i], side="right"); sel = poolX[oX[lo:hi]]; sel = sel[sel != i]; rp = np.sort(rX[posX[sel]])
                r = float(A.corr(c[None, A.X0 - M0:A.X1 - M0].astype(float), S[A.X0:A.X1])[0]); d["r_extended"] = r; d["p_extended"] = (int(np.searchsorted(rp, r + 1e-12, "right")) + 1) / (len(rp) + 1); d["pop_extended"] = int(len(rp))
            if nW[i] >= A.MIN_EV:
                lo, hi = np.searchsorted(nWs, 0.5 * nW[i]), np.searchsorted(nWs, 2 * nW[i], side="right"); sel = poolW[oW[lo:hi]]; sel = sel[sel != i]
                d.update({"after_vs_window": float(avw[i]), "after_vs_window_pctl_ge": float((avw[sel] >= avw[i]).mean()), "after_pop": int(len(sel)),
                          "return_flag": bool(flag[i]), "return_flag_rate_pop": float(flag[sel].mean())})
                if pre[i] >= 5: v = avp[sel]; v = v[~np.isnan(v)]; d.update({"after_vs_pre": float(avp[i]), "after_vs_pre_pctl_ge": float((v >= avp[i]).mean()) if len(v) else None, "after_vs_pre_pop": int(len(v))})
            out["accounts"][f"{fam}|{k}"] = d
        log(f"  {fam}: {len(keys)} entry accounts")
    out["meta"] = {"script": "analysis/scripts/248_activity_extend.py late", "generated": time.strftime("%Y-%m-%d"), "months": [mlabel(M0), mlabel(M1 - 1)], "runtime_s": round(time.time() - T0, 1),
                   "definitions": {"extended": "Aug 2008 - Apr 2011, raw monthly counts, p among accounts with 0.5-2x the extended-window events (lower tail)",
                                   "late_sampling": "Reddit: every month to Jun 2011, then one month per quarter (Feb, May, Aug, Nov) of Jul 2011 - Dec 2014 (I/O budget: shared USB drive); 2011-14 rates use the held months; years 2011-14 marked in years_estimated are scaled from them. HN: every month",
                                   "after_vs_window": "comments per month 2011-14 / per month Nov 2008 - Dec 2010 (+0.01 smoothing); percentile = share of accounts with 0.5-2x the W events with a ratio as high or higher",
                                   "after_vs_pre": "comments per month 2011-14 / per month Jan 2006 - Oct 2008 (only with >= 5 comments before)",
                                   "return_flag": ">= 3 comments in Jan-Jun 2011 and a Jan-Jun 2011 rate at least twice the 2010 rate"}}
    json.dump(out, open(OUT / "late_reddit_hn.json", "w")); log(f"done {time.time() - T0:.0f} s")


# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
# screens: MetaFilter, Server Fault, Super User
# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
MON3 = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}
MEFI = re.compile(rb"^\d+\t(?:\d+\t)?(\d+)\t(\w{3}) +(\d{1,2}) (\d{4}) +(\d{1,2}):(\d\d):(\d\d)(?::\d+)?([AP]M)", re.M)


def us_dst(y):
    """US daylight time [start, end) in local standard-time seconds (2007 rules from 2007, 1987 rules before)"""
    def nth_sun(m, n):
        d = [x for x in range(1, 32) if (x <= calendar.monthrange(y, m)[1]) and calendar.weekday(y, m, x) == 6]; return d[n] if n >= 0 else d[-1]
    if y >= 2007: a, b = calendar.timegm((y, 3, nth_sun(3, 1), 2, 0, 0)), calendar.timegm((y, 11, nth_sun(11, 0), 1, 0, 0))
    else: a, b = calendar.timegm((y, 4, nth_sun(4, 0), 2, 0, 0)), calendar.timegm((y, 10, nth_sun(10, -1), 1, 0, 0))
    return a, b


def _mefi_file(f):
    U, T = [], []; DST = {y: us_dst(y) for y in range(1999, 2026)}
    with zipfile.ZipFile(f) as z:
        for nm in z.namelist():
            data = z.read(nm)
            for m in MEFI.finditer(data):
                y = int(m[4]); hh = int(m[5]) % 12 + (12 if m[8] == b"PM" else 0)
                try: t = calendar.timegm((y, MON3[m[2].decode()], int(m[3]), hh, int(m[6]), int(m[7])))
                except Exception: continue
                a, b = DST.get(y, (0, 0)); t += 7 * 3600 if a <= t < b else 8 * 3600            # US Pacific server clock -> UTC
                U.append(int(m[1])); T.append(t)
    return np.array(U, np.int64), np.array(T, np.int64)


SEP = re.compile(rb'<row [^>]*?(?<![A-Za-z])(?:OwnerUserId|UserId)="(\d+)"'); SED = re.compile(rb'CreationDate="(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)')


def _se_part(args):
    site, part = args; U, T = [], []
    p = subprocess.Popen(["7z", "x", "-so", str(GAP / f"stackexchange/{site}.com.7z"), part], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=1 << 22)
    for l in p.stdout:
        u = SEP.search(l)
        if not u: continue
        d = SED.search(l)
        if d: U.append(int(u[1])); T.append(calendar.timegm(tuple(int(x) for x in d.groups())))
    p.wait(); return np.array(U, np.int64), np.array(T, np.int64)


def screen(which):
    T0 = time.time(); S = A.monthly_of(A.satoshi_events()).astype(float)
    if which == "mefi":
        fs = sorted(glob.glob(str(GAP / "metafilter_infodump/commentdata_*.txt.zip")) + glob.glob(str(GAP / "metafilter_infodump/postdata_*.txt.zip")))
        with Pool(3) as pool: parts = pool.map(_mefi_file, fs)
        name, label, outf = "mefi", "MetaFilter (comments and posts, Infodump; server clock taken as US Pacific)", "metafilter_screen.json"
        sites = {"mefi": parts}
    else:
        site = {"sf": "serverfault", "su": "superuser"}[which]
        with Pool(2) as pool: parts = pool.map(_se_part, [(site, "Posts.xml"), (site, "Comments.xml")])
        name, label, outf = which, {"sf": "Server Fault", "su": "Super User"}[which] + " (posts and comments, Stack Exchange data dump, UTC)", "stackexchange_screen.json"
    U = np.concatenate([p[0] for p in parts]); Tt = np.concatenate([p[1] for p in parts]); log(f"{which}: {len(U):,} events, {len(np.unique(U)):,} users ({time.time() - T0:.0f} s)")
    uid, inv = np.unique(U, return_inverse=True); Ad, Td = A.dedup(inv.astype(np.int32), Tt)
    site_m = A.monthly_of(Td)
    if which == "mefi": c0 = A.W0
    else:
        base = site_m[mi(2010, 1):mi(2011, 1)].mean(); c0 = int(np.flatnonzero(site_m >= 0.1 * base)[0]); c0 = max(c0, A.W0)
    A.COV[name] = (c0, NMON); A.LABEL[name] = label
    s = A.Src(name, np.array([str(x) for x in uid], dtype=object), Ad, Td); A.pool_of(s, S); A.plant(s, S); cal = A.bands(s)
    log(f"  pool {len(s.pidx):,}, testable {cal['testable_accounts']:,}, planted recovery {cal['planted_recovery_p05']:.3f} ({time.time() - T0:.0f} s)")
    # shortlist: the 400 lowest banded p re-evaluated against their exact 0.5-2x population
    t = s.pn >= A.MIN_EV; cand = np.flatnonzero(t)[np.argsort(s.p_acc[t], kind="stable")[:400]]; rows = []
    tz = A.load(ROOT / "analysis/results/timezone/calibration.json"); sp2 = importlib.util.spec_from_file_location("tz242", HERE / "242_timezone.py"); B = importlib.util.module_from_spec(sp2); sp2.loader.exec_module(B)
    B.TAU[0] = float(tz["likelihood_temperature"]); LT = B.logT_shift(np.array(tz["template"])); _, _, Ssil, Swe = B.profile_stats(A.satoshi_events()); SH = B.profile_stats(A.satoshi_events())[0]
    Sp = B.posterior(SH, LT)
    for j in cand:
        x = s.pX[j].astype(float); ev = A.evaluate(s, x, S, np.array([s.pidx[j]])); rows.append((ev.get("p") or 1, j, ev))
    rows.sort(key=lambda r: (r[0], r[2]["r"])); short = []
    for p, j, ev in rows[:25]:
        i = s.pidx[j]; tt = Td[Ad == i]; Hh, _, sil, we = B.profile_stats(tt); post = B.posterior(Hh, LT); su = B.summarise(post)
        short.append({"user_id": str(uid[i]), "n_window": int(s.pn[j]), "r": round(ev["r"], 4), "p": round(ev["p"], 6), "pop_n": ev["pop_n"], "lr_raw": round(ev["lr_raw"], 4),
                      "lr_damped": round(A.damp(ev["lr_raw"], 0.8), 4), "n_events_all_years": int(len(tt)), "years": [int(tt.min() // 31556952 + 1970), int(tt.max() // 31556952 + 1970)],
                      "tz_map": su["map_label"], "tz_band": su["region_band"], "tz_interval68": su["interval68"], "hour_profile_r_satoshi": round(float(np.corrcoef(Hh, SH)[0, 1]), 3) if Hh.std() > 0 else None,
                      "silent_share": round(sil, 3), "overlap": round(float(np.sqrt(B.d24(post) * B.d24(Sp)).sum()), 3)})
    best = short[0]["p"] if short else None
    res = {"meta": {"script": f"analysis/scripts/248_activity_extend.py screen {which}", "generated": time.strftime("%Y-%m-%d"), "source": label, "window": [mlabel(s.wm[0]), mlabel(s.wm[1] - 1)],
                    "window_note": "full W" if which == "mefi" else "shorter window: the site starts in 2009 (first month with >= 10 % of its 2010 mean volume)",
                    "status": "NEW-LEAD screen: not in the universe, not in the ranking; user ids only", "events": int(len(Td)), "users": int(len(uid)),
                    "best_p": best, "expected_at_best_p": round(best * cal["testable_accounts"], 2) if best else None,
                    "note": "p is per account; with this many testable accounts the best p is expected by chance (expected_at_best_p = testable accounts x best p). Activity and hours are controllable: description and lead generation only.",
                    "runtime_s": round(time.time() - T0, 1)},
           "calibration": {k: v for k, v in cal.items() if k != "bands"}, "shortlist": short}
    f = OUT / outf; old = A.load(f) if (f.exists() and which != "mefi") else {}
    if which != "mefi": old[which] = res; res = old
    json.dump(res, open(f, "w"), indent=1); log(f"done {which}: best p {best}, {time.time() - T0:.0f} s")


if __name__ == "__main__":
    if sys.argv[1] == "late": late()
    elif sys.argv[1] == "screen": screen(sys.argv[2])
