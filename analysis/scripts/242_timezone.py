"""Timing profile and time-zone estimate for every entry of the publication ranking, compared with Satoshi.  DESCRIPTION ONLY.  (26 Nov 2026; spec
research_notes/Publication package/timezone_spec.md section 1)

OBFUSCATION RULE: posting hours, clock and time zone are controllable.  Nothing here enters a likelihood ratio, the posterior, a fit axis or a status, and a
zone that differs from Satoshi's is never a reason against anyone.  It is a description of where the posting hours point.

TEMPLATE  Usenet authors 2005-2010 with a stable Date-header zone, from the 186 clock-change cache (satoshis_ssd/timing_cache/clock_parts: per author the
          UTC hour counts and the Date-header offset of every post by half-month).  An author's zone s is the standard offset that explains the most posts
          (winter posts at s, summer and shoulder-month posts at s or s + 1 h, so daylight saving is allowed); stable = >= 90 % of all his posts explained,
          >= 200 posts, whole-hour offset, Google Groups posts (Google stamps its own Pacific offset) under 10 %, and not a bare +0000 all year (servers
          that stamp UTC whatever the poster's clock).  Local hour = UTC hour + s.  Template = mean of the normalised local-hour profiles of the
          training half (authors split by crc32 of the name), mixed with 2 % uniform.  Weekday and weekend are not separated (186 keeps hours only).
FIT       entry's 24-bin UTC hour histogram c; offsets k = -12 .. +14; log L(k) = sum_h c_h log T[(h + k) mod 24]; uniform prior over the 24 distinct
          shifts (the duplicate pairs -12/+12, -11/+13, -10/+14 are one hypothesis each, mass split evenly); the MAP names UTC-10, +12 and +13.
          Reported: MAP, 68 % interval (contiguous, around the MAP), label, region band (Americas -10..-3, Europe/Africa -2..+3, Asia-Pacific the rest),
          the top two modes (a night-owl or shift-work pattern shows as a second mode).  Slashdot: dump clock + 11 h (SLASH_OFFSET of 204 / 206) with
          +-1 h uncertainty (posterior smoothed 1/4, 1/2, 1/4 over neighbouring hours) when Slashdot holds most of the entry's events.
CALIBRATION  held-out (test-half) stable Usenet authors: share with MAP within +-1 h of the known zone by n (30-100, 100-300, >= 300), and for
          Satoshi-sized samples (954 events drawn from authors with more).  Below 30 events the estimate is shown as "too few events".
TEMPERATURE  one author's posts come in bursts, so they are not independent draws and the plain multinomial posterior is far too sharp; the log likelihood
          is multiplied by a temperature tau chosen on the held-out authors (minimum log loss of the true zone); the MAP does not depend on it.
COMPARISON with Satoshi (his 954 sent events): Pearson r of the 24-bin UTC profiles; share of events in his silent window 07-13 UTC; weekend share;
          circular difference of the MAP offsets; Bhattacharyya overlap of the two posteriors (over the 24 distinct shifts).
DECLARED CLOCK (description)  Date-header offsets of the entry's mail, Usenet and list-archive posts, next to Satoshi's known clock facts.
EVENTS    every dated event held for the entry, all years, UTC, one per minute, from the sources of 241 (Slashdot: one pass over the full dump for the
          entries' accounts; documents whose time stamp is flagged unreliable or date-only are left out).
OUTPUT    analysis/results/timezone/entries.json (LOCAL: keyed by unit id), calibration.json, satoshi.json
USAGE     box: cd ~/satoshis && .venv/bin/python analysis/scripts/242_timezone.py      (numpy; a few minutes; needs the 241 caches)
"""
import calendar, glob, gzip, importlib.util, json, math, os, re, subprocess, sys, time, zlib
from collections import Counter
from email.utils import parsedate_tz
from multiprocessing import Pool
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sp = importlib.util.spec_from_file_location("a241", HERE / "241_activity.py"); A = importlib.util.module_from_spec(sp); sp.loader.exec_module(A)
OUT = ROOT / "analysis/results/timezone"; WORK = A.WORK; TC = A.TC; PARTS = TC / "clock_parts"
SLASH_DUMP = Path(os.environ.get("SLASH_DUMP", "/mnt/usb/satoshis_data/public_dataset_cache/slashdot_35m.json.xz")); SLASH_OFFSET = 11 * 3600
KS = np.arange(-12, 15); NK = len(KS); MIN_N = 30; SILENT = (7, 13)
NOFF = 27; NSEAS = 3                                                    # offsets -12..+14 h; seasons winter (Nov-Feb), summer (Apr-Sep), shoulder (Mar, Oct)
LABEL = {-12: "Baker Island", -11: "Samoa", -10: "Hawaii", -9: "Alaska", -8: "US Pacific", -7: "US Mountain", -6: "US Central", -5: "US Eastern",
         -4: "Atlantic / Venezuela", -3: "Brazil / Argentina", -2: "Mid-Atlantic", -1: "Azores / Cape Verde", 0: "UK / West Africa", 1: "Central Europe",
         2: "Eastern Europe / South Africa", 3: "Moscow / East Africa", 4: "Gulf / Caucasus", 5: "Pakistan / West Asia", 6: "Central Asia / Bangladesh",
         7: "Indochina / West Indonesia", 8: "China / SE Asia", 9: "Japan / Korea", 10: "E Australia", 11: "Solomon Islands / E Australia DST", 12: "New Zealand / Fiji",
         13: "Tonga / NZ DST", 14: "Line Islands"}
BAD_TIME_SRC = {"archive_delivery_time_only", "list_date_unreliable", "date_header_tz_unknown", "lesswrong_api_ob_import_tz_uncertain", "date_header_pacific_possibly_rewritten"}
SAT_CLOCK_FACTS = ["white-paper PDF of 3 Oct 2008 written on a machine at UTC-07:00, the PDF of 24 Mar 2009 at UTC-06:00 (both inside US daylight time: the zone setting changed in between)",
                   "a machine on a UK daylight-saving clock (+0100 in summer, +0000 in winter) in his e-mail headers (185)"]
rng = np.random.default_rng(242)
TAU = [1.0]                                                             # likelihood temperature, fitted on the held-out authors (bursty posts are not independent)


def log(*a): print(time.strftime("%H:%M:%S"), *a, flush=True)
def lab(k): return f"UTC{'+' if k > 0 else ('−' if k < 0 else '±')}{abs(k)}" + f" · {LABEL[k]}"
def band(k): return "Americas" if -10 <= k <= -3 else ("Europe/Africa" if -2 <= k <= 3 else "Asia-Pacific")
def cdist(a, b): d = abs(a - b) % 24; return min(d, 24 - d)


# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
# template from the 186 clock cache
# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
def _part(f):
    z = np.load(f, allow_pickle=True); names = z["names"]; C = z["C"]; R = z["rows"]; n = len(names)
    H = (C[:, 24:48] + C[:, 48:72]).astype(np.int32)
    a, pp, o, v = R[:, 0], R[:, 1], R[:, 2], R[:, 3]; mon = (pp // 2) % 100
    seas = np.where((mon >= 4) & (mon <= 9), 1, np.where((mon == 3) | (mon == 10), 2, 0))
    ok = (o != 9999) & (o % 60 == 0) & (o // 60 >= -12) & (o // 60 <= 14)
    col = np.where(ok, (o // 60 + 12) * NSEAS + seas, np.where(o == 9999, NOFF * NSEAS, NOFF * NSEAS + 1))
    O = np.zeros((n, NOFF * NSEAS + 2), np.int32); np.add.at(O, (a, col), v)
    return names, H, O


def clock_table():
    f = WORK / "tz_clock_table.npz"
    if f.exists(): z = np.load(f, allow_pickle=True); return z["names"], z["H"], z["O"]
    ids = {}; cap = 1 << 20; H = np.zeros((cap, 24), np.int32); O = np.zeros((cap, NOFF * NSEAS + 2), np.int32)
    with Pool(6) as pool:
        for names, h, o in pool.imap_unordered(_part, sorted(PARTS.glob("*.npz"))):
            g = np.array([ids.setdefault(x, len(ids)) for x in names], np.int64)
            if len(ids) > cap:
                cap = int(len(ids) * 1.5); H = np.concatenate([H, np.zeros((cap - len(H), 24), np.int32)]); O = np.concatenate([O, np.zeros((cap - len(O), O.shape[1]), np.int32)])
            H[g] += h; O[g] += o                                              # names are unique within a part
    N = len(ids); H, O = H[:N], O[:N]
    names = np.array(list(ids), dtype=object); np.savez(f, names=names, H=H, O=O); return names, H, O


def stable_zones(H, O):
    """standard zone s and the share of posts it explains (winter at s; summer / shoulder at s or s+1)"""
    W = O[:, :NOFF * NSEAS].reshape(-1, NOFF, NSEAS).astype(np.int64); tot = O.sum(1).astype(np.int64)
    win, summ, sh = W[:, :, 0], W[:, :, 1], W[:, :, 2]
    nxt = lambda X: np.concatenate([X[:, 1:], np.zeros((len(X), 1), X.dtype)], 1)
    expl = win + summ + nxt(summ) + sh + nxt(sh); s = expl.argmax(1); share = expl.max(1) / np.maximum(tot, 1)
    utc_only = (s == 12) & (summ[:, 13] == 0) & (summ[:, 12] > 0)          # +0000 all year: a UTC-stamping server or client, location unknown
    goog = O[:, NOFF * NSEAS] / np.maximum(tot, 1)
    return s - 12, share, utc_only, goog, tot


def make_template(names, H, O):
    s, share, utc_only, goog, tot = stable_zones(H, O); n = H.sum(1)
    stable = (share >= 0.9) & ~utc_only & (goog < 0.1)
    half = np.array([zlib.crc32(str(x).encode("utf-8", "replace")) % 2 for x in names])
    train = stable & (n >= 200) & (half == 0); test = stable & (n >= MIN_N) & (half == 1)
    L = np.stack([np.roll(H[i], s[i]) for i in np.flatnonzero(train)]).astype(float)     # local hour h = UTC hour + s  ->  roll right by s
    T = (L / L.sum(1, keepdims=True)).mean(0); T = 0.98 * T + 0.02 / 24
    return T, s, train, test, n


# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
# fit
# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
def logT_shift(T):
    """row j: log of the UTC-hour distribution of a person at offset KS[j]: p(utc h) = T[(h + k) mod 24]"""
    return np.stack([np.log(T[(np.arange(24) + k) % 24]) for k in KS])


D24 = np.array([int(np.flatnonzero(KS % 24 == d)[0]) for d in range(24)])     # one row of LT per distinct shift


def posterior(c, LT, smear=False):
    """uniform prior over the 24 distinct shifts (a duplicate pair such as UTC-10 / UTC+14 is one hypothesis, its mass split evenly in the 27-offset output)"""
    ll = TAU[0] * (LT[D24] @ np.asarray(c, float)); q = np.exp(ll - ll.max()); q /= q.sum()
    if smear: q = 0.5 * q + 0.25 * np.roll(q, 1) + 0.25 * np.roll(q, -1)
    return from24(q)


def d24(p27):
    """collapse the 27 offsets to 24 distinct shifts indexed by (k mod 24)"""
    q = np.zeros(24); np.add.at(q, KS % 24, p27); return q


def from24(q):
    mult = np.bincount(KS % 24, minlength=24); return q[KS % 24] / mult[KS % 24]


def kof(d):
    """offset label for a distinct shift d = k mod 24 (ties: -10, +12, +13)"""
    k = d if d <= 11 else d - 24                                         # -12..11 -> choose the TIE preference
    if k == -12: return 12
    if k == -11: return 13
    return k


def summarise(p27):
    q = d24(p27); dm = int(q.argmax()); kmap = kof(dm)
    lo = hi = 0; mass = q[dm]
    while mass < 0.68 and hi - lo < 23:
        a, b = q[(dm + lo - 1) % 24], q[(dm + hi + 1) % 24]
        if a >= b: lo -= 1; mass += a
        else: hi += 1; mass += b
    loc = [d for d in range(24) if q[d] >= q[(d - 1) % 24] and q[d] >= q[(d + 1) % 24] and q[d] > 0]
    modes = sorted(loc, key=lambda d: -(q[d] + q[(d - 1) % 24] + q[(d + 1) % 24]))[:2]
    bm = {"Americas": 0.0, "Europe/Africa": 0.0, "Asia-Pacific": 0.0}
    for k, v in zip(KS, p27): bm[band(int(k))] += float(v)
    return {"map_offset": kmap, "map_label": lab(kmap), "map_posterior": float(q[dm]), "interval68": [kof((dm + lo) % 24), kof((dm + hi) % 24)], "interval68_width_h": hi - lo + 1,
            "interval68_mass": float(mass),
            "region_band": band(kmap), "band_mass": bm,
            "modes": [{"offset": kof(d), "label": lab(kof(d)), "mass_pm1h": float(q[d] + q[(d - 1) % 24] + q[(d + 1) % 24])} for d in modes],
            "posterior": {int(k): round(float(v), 5) for k, v in zip(KS, p27)}}


def profile_stats(t):
    t = np.asarray(t, np.int64); h = (t % 86400) // 3600; day = t // 86400; wd = (day + 3) % 7
    H = np.bincount(h, minlength=24).astype(int); WH = np.zeros((7, 24), int); np.add.at(WH, (wd, h), 1)
    return H, WH, float(((h >= SILENT[0]) & (h < SILENT[1])).mean()) if len(t) else None, float((wd >= 5).mean()) if len(t) else None


def signed_err(dm, truth):
    e = (np.asarray(dm) - np.asarray(truth)) % 24; return np.where(e > 12, e - 24, e)


def check_lists(LT, ma, mt, mo):
    """second check on mailing-list authors with a stable declared zone (Date-header offsets of the list corpora; same zone rule as for Usenet)"""
    k = (mo > -99999) & (mo % 60 == 0) & (np.abs(mo) <= 14 * 60); a, t, o = ma[k], mt[k], mo[k] // 60
    mon = t.astype("datetime64[s]").astype("datetime64[M]").astype(int) % 12 + 1; seas = np.where((mon >= 4) & (mon <= 9), 1, np.where((mon == 3) | (mon == 10), 2, 0))
    n_a = int(a.max()) + 1 if len(a) else 0; O = np.zeros((n_a, NOFF * NSEAS + 2), np.int64); np.add.at(O, (a, (o + 12) * NSEAS + seas), 1)
    H = np.zeros((n_a, 24), np.int64); np.add.at(H, (a, (t % 86400) // 3600), 1)
    s, share, utc_only, goog, tot = stable_zones(H, O); ok = (share >= 0.9) & ~utc_only & (H.sum(1) >= MIN_N); idx = np.flatnonzero(ok)
    ll = TAU[0] * (H[idx].astype(float) @ LT[D24].T); dm = ll.argmax(1); e = signed_err(dm, s[idx] % 24); nn = H[idx].sum(1)
    out = {"source": "mailing-list authors with a stable Date-header zone (crypto, P2P, digital-cash, toolchain, gmane lists)", "authors": int(len(idx)), "bins": [],
           "median_signed_error_h": float(np.median(e)) if len(e) else None, "mean_signed_error_h": float(e.mean()) if len(e) else None}
    for lo, hi, lbl in ((30, 100, "30-100"), (100, 300, "100-300"), (300, 10 ** 9, ">=300")):
        m = (nn >= lo) & (nn < hi); out["bins"].append({"n": lbl, "authors": int(m.sum()), "map_within_1h": float((np.abs(e[m]) <= 1).mean()) if m.any() else None})
    return out


def calibrate(T, H, s, test, n):
    LT = logT_shift(T); idx = np.flatnonzero(test); C = H[idx].astype(float); ll0 = C @ LT[D24].T; truth = s[idx] % 24; nn = n[idx]; fit = {}
    def post24(tau):
        ll = tau * ll0; Q = np.exp(ll - ll.max(1, keepdims=True)); return Q / Q.sum(1, keepdims=True)
    for tau in (1.0, 0.5, 0.3, 0.2, 0.1, 0.07, 0.05, 0.03, 0.02, 0.01, 0.007, 0.005, 0.003, 0.002):
        Q = post24(tau); fit[tau] = float(-np.log(np.maximum(Q[np.arange(len(idx)), truth], 1e-12)).mean())
    TAU[0] = min(fit, key=fit.get); Q = post24(TAU[0]); dm = Q.argmax(1); d = np.abs(dm - truth) % 24; d = np.minimum(d, 24 - d)
    cov = []
    for j in range(len(idx)):
        q = Q[j]; m = int(dm[j]); lo = hi = 0; mass = q[m]
        while mass < 0.68 and hi - lo < 23:
            a, b = q[(m + lo - 1) % 24], q[(m + hi + 1) % 24]
            if a >= b: lo -= 1; mass += a
            else: hi += 1; mass += b
        cov.append(lo <= ((truth[j] - m + 12) % 24) - 12 <= hi)
    cov = np.array(cov)
    out = {"template_source": "Usenet authors 2005-2010 with a stable Date-header zone (186 clock cache, nntp-text-387m)", "test_authors": int(len(idx)), "bins": [],
           "likelihood_temperature": TAU[0], "temperature_logloss": {str(k): round(v, 4) for k, v in fit.items()}}
    for a, b, lbl in ((30, 100, "30-100"), (100, 300, "100-300"), (300, 10 ** 9, ">=300")):
        m = (nn >= a) & (nn < b)
        out["bins"].append({"n": lbl, "authors": int(m.sum()), "map_within_1h": float((d[m] <= 1).mean()) if m.any() else None, "map_exact": float((d[m] == 0).mean()) if m.any() else None,
                            "band_correct": None, "interval68_coverage": float(cov[m].mean()) if m.any() else None})
    # band accuracy and Satoshi-sized samples
    kk = np.array([kof(int(x)) for x in dm]); tk = s[idx]; bc = np.array([band(int(a)) == band(int(b)) for a, b in zip(kk, tk)])
    for bi, (a, b) in enumerate(((30, 100), (100, 300), (300, 10 ** 9))):
        m = (nn >= a) & (nn < b); out["bins"][bi]["band_correct"] = float(bc[m].mean()) if m.any() else None
    big = np.flatnonzero(nn >= 954); hits = []
    for j in big[:20000]:
        x = rng.multivariate_hypergeometric(C[j].astype(np.int64), 954); p = posterior(x, LT); hits.append(cdist(kof(int(d24(p).argmax())), int(tk[j])) <= 1)
    out["satoshi_sized"] = {"n": 954, "authors": int(len(hits)), "map_within_1h": float(np.mean(hits)) if hits else None}
    se = signed_err(dm, truth); out["median_signed_error_h"] = float(np.median(se)); out["mean_signed_error_h"] = float(se.mean())
    out["min_events"] = MIN_N; out["zone_mix_of_test_authors"] = {lab(int(k)): int(v) for k, v in Counter(tk.tolist()).most_common(12)}
    return out


# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
# events of the entries
# ----------------------------------------------------------------------------------------------------------------------------------------------------------------
OFFR = re.compile(r"([+-])(\d{2})(\d{2})\s*$")


def off_of(raw):
    p = parsedate_tz(raw or "")
    return None if not p or p[9] is None else int(p[9] // 60)


def _mail_tz(f):
    keys, ts, offs = [], [], []
    if f.endswith(".txt.gz"):
        raw = gzip.open(f, "rt", errors="replace").read()
        for m in A.PIPER.split(raw)[1:]:
            sep = m.find("\n\n"); h = dict(re.findall(r"(?m)^(From|Date): *(.*)$", m[:sep if sep > 0 else 3000])); fr = re.match(r"(\S+) at (\S+)", h.get("From", "")); t = A.rfc_ts(h.get("Date", ""))
            if fr and t: keys.append((fr[1] + "@" + fr[2]).lower()); ts.append(t); o = off_of(h.get("Date", "")); offs.append(-99999 if o is None else o)
        return keys, ts, offs
    for l in open(f, errors="replace"):
        try: d = json.loads(l)
        except Exception: continue
        who = ""
        for k in ("author_email", "addr", "author_name", "name"):
            v = d.get(k)
            if v and v != "None": who = str(v).strip().lower(); break
        if not who: continue
        t = None; v = d.get("datetime_utc"); raw = d.get("date_raw") or d.get("date") or ""
        if v and v != "None": t = A.iso_ts(v)
        if t is None and raw and raw != "None": t = A.rfc_ts(raw)
        if not t: continue
        o = None; do = d.get("date_offset")
        if do and do != "None":
            m = OFFR.search(str(do))
            if m: o = (1 if m[1] == "+" else -1) * (int(m[2]) * 60 + int(m[3]))
        if o is None and raw and raw != "None": o = off_of(raw)
        keys.append(who[:100]); ts.append(t); offs.append(-99999 if o is None else o)
    return keys, ts, offs


def mail_tz():
    f = WORK / "mail_tz_events.npz"
    if f.exists(): z = np.load(f, allow_pickle=True); return z["names"], z["A"], z["T"], z["O"]
    ids = {}; Aa, Tt, Oo = [], [], []
    with Pool(8) as pool:
        for k, t, o in pool.imap_unordered(_mail_tz, A.mail_files()):
            if k: Aa.append(np.array([ids.setdefault(x, len(ids)) for x in k], np.int32)); Tt.append(np.array(t, np.int64)); Oo.append(np.array(o, np.int32))
    names = np.array(list(ids), dtype=object); Aa, Tt, Oo = np.concatenate(Aa), np.concatenate(Tt), np.concatenate(Oo); np.savez(f, names=names, A=Aa, T=Tt, O=Oo); return names, Aa, Tt, Oo


SLA = re.compile(rb'"author": \["(?:[^"\\]|\\.)*", "(\d+)"\]'); SLT = re.compile(rb'"time": "\w+ (\w+) (\d{1,2}) (\d{4}) (\d{1,2}):(\d\d)(AM|PM)"')
MON = {m.encode(): i + 1 for i, m in enumerate("January February March April May June July August September October November December".split())}


def slashdot_times(uids):
    """one pass over the full Slashdot dump: UTC times (site clock + 11 h) of the needed accounts, all years"""
    key = zlib.crc32(",".join(sorted(uids)).encode()); f = WORK / f"tz_slashdot_{key:08x}.json"
    if f.exists(): return {k: np.array(v, np.int64) for k, v in json.load(open(f)).items()}
    need = {u.encode() for u in uids}; out = {u: [] for u in uids}; p = subprocess.Popen(["xz", "-T4", "-dc", str(SLASH_DUMP)], stdout=subprocess.PIPE, bufsize=1 << 22); n = 0
    for l in p.stdout:
        n += 1; m = SLA.search(l)
        if not m or m.group(1) not in need: continue
        t = SLT.search(l)
        if not t: continue
        hh = int(t[4]) % 12 + (12 if t[6] == b"PM" else 0)
        try: ts = calendar.timegm((int(t[3]), MON[t[1]], int(t[2]), hh, int(t[5]), 0)) + SLASH_OFFSET
        except Exception: continue
        out[m.group(1).decode()].append(ts)
    p.wait(); json.dump(out, open(f, "w")); log(f"slashdot dump: {n:,} lines, {sum(len(v) for v in out.values()):,} events of {len(uids)} accounts")
    return {k: np.array(v, np.int64) for k, v in out.items()}


def doc_times(d):
    """reliable UTC times and declared offsets of the documents in a candidate folder"""
    ts, offs = [], []
    for f in sorted(glob.glob(str(d / "*.jsonl")) + glob.glob(str(d / "*.json_lines"))):
        if "probable" in f or Path(f).name == "texts.jsonl": continue
        for l in open(f, errors="replace"):
            try: x = json.loads(l)
            except Exception: continue
            if not isinstance(x, dict) or str(x.get("genre") or "").lower() in A.DOC_SKIP_GENRE: continue
            if x.get("datetime_source") in BAD_TIME_SRC or x.get("time_local_unknown_tz"): continue
            v = next((x[k] for k in ("datetime_utc", "time_utc", "date_utc") if x.get(k) not in (None, "None", "")), None)
            if not v or len(str(v)) < 16 or str(v)[11:19] == "00:00:00": continue
            t = A.iso_ts(v)
            if t is None: continue
            ts.append(t)
            o = x.get("tz_offset_minutes")
            if o not in (None, "None", ""):
                try: offs.append(int(float(o)))
                except Exception: pass
            elif x.get("date_header") and x.get("datetime_source") == "date_header":
                oo = off_of(x["date_header"])
                if oo is not None: offs.append(oo)
    return ts, offs


def fmt_off(m): return f"{'+' if m >= 0 else '-'}{abs(m) // 60:02d}{abs(m) % 60:02d}"


def main():
    T0 = time.time(); OUT.mkdir(parents=True, exist_ok=True)
    names_c, Hc, Oc = clock_table(); log(f"clock table: {len(names_c):,} Usenet authors")
    T, s, train, test, n = make_template(names_c, Hc, Oc); LT = logT_shift(T); log(f"template from {int(train.sum()):,} authors; test {int(test.sum()):,}")
    cal = calibrate(T, Hc, s, test, n); cal["template"] = [round(float(x), 5) for x in T]; cal["template_authors"] = int(train.sum())
    cal["template_zone_mix"] = {lab(int(k)): int(v) for k, v in Counter(s[train].tolist()).most_common(12)}
    log("calibration: " + "; ".join(f"n {b['n']}: {b['authors']} authors, MAP within 1 h {b['map_within_1h']:.3f}" for b in cal["bins"]) + f"; Satoshi-sized {cal['satoshi_sized']}")
    cidx = {str(x): i for i, x in enumerate(names_c)}
    # Satoshi
    Sev = A.satoshi_events(); SH, SWH, Ssil, Swe = profile_stats(Sev); Sp = posterior(SH, LT); Ssum = summarise(Sp)
    soffs = Counter()
    for l in open(ROOT / "corpus/satoshi/supplementary/private_emails.jsonl"):
        x = json.loads(l)
        if "satoshi" in str(x.get("from", "")).lower() and x.get("date_raw") not in (None, "None", ""):
            o = off_of(x["date_raw"])
            if o is not None: soffs[fmt_off(o)] += 1
    sat = {"n_events": int(len(Sev)), "hours_utc": SH.tolist(), "weekday_hour_utc": SWH.tolist(), "silent_share": Ssil, "weekend_share": Swe, **Ssum,
           "declared_clock": {"offsets": dict(soffs.most_common()), "source": "Date headers of the private e-mails he sent", "facts": SAT_CLOCK_FACTS}}
    log(f"Satoshi: MAP {Ssum['map_label']} ({Ssum['map_posterior']:.3f}), 68 % {Ssum['interval68']}, modes {[(m['label'], round(m['mass_pm1h'], 3)) for m in Ssum['modes']]}")
    # entries
    specs, _ = A.entry_specs(); need = {}
    for key, sp_ in specs.items():
        for m in sp_["members"]:
            fam = A.UNIT_FAM.get(m.split("|", 1)[0])
            if fam: need.setdefault(fam, set()).add(m.split("|", 1)[1])
    ev = {}; decl = {}
    for fam in ("reddit", "hn", "soall", "nntp", "wiki"):
        z = np.load(TC / f"{fam}.npz", allow_pickle=True); nm = z["names"]; ix = {str(x): i for i, x in enumerate(nm)}
        want = {k: ix.get(k[3:] if fam == "soall" and k.startswith("so:") else k, -1) for k in need.get(fam, [])}; wi = np.array([i for i in want.values() if i >= 0], np.int64)
        mk = np.isin(z["A"], wi); a_, t_ = z["A"][mk], z["T"][mk].astype(np.int64)
        for k, i in want.items(): ev[f"{fam}|{k}"] = t_[a_ == i] if i >= 0 else None
        del z, nm, ix; log(f"  {fam}: {sum(1 for v in want.values() if v >= 0)} of {len(want)} member accounts found")
    for k in need.get("nntp", []):
        i = cidx.get(k)
        if i is not None:
            row = Oc[i, :NOFF * NSEAS].reshape(NOFF, NSEAS).sum(1); decl[f"nntp|{k}"] = {fmt_off(int(kk) * 60): int(v) for kk, v in zip(KS, row) if v}
    mn, ma, mt, mo = mail_tz(); mix = {str(x).lower(): i for i, x in enumerate(mn)}
    cal["list_check"] = check_lists(LT, ma, mt, mo); log(f"list check: {cal['list_check']}")
    want = {k: mix.get(str(k).lower(), -1) for k in need.get("mail", [])}; wi = np.array([i for i in want.values() if i >= 0], np.int64); mk = np.isin(ma, wi)
    a_, t_, o_ = ma[mk], mt[mk], mo[mk]
    for k, i in want.items():
        if i < 0: ev[f"mail|{k}"] = None; continue
        sel = a_ == i; ev[f"mail|{k}"] = t_[sel]; oo = o_[sel]; oo = oo[oo > -99999]
        if len(oo): decl[f"mail|{k}"] = {fmt_off(int(x)): int(c) for x, c in Counter(oo.tolist()).most_common()}
    for fam, fn, fs, np_ in (("btalk", A._btalk_file, sorted(glob.glob(str(A.USB / "bitcointalk_bulk/early_posts/posts_20*.jsonl.gz"))), 4), ("osr", A._osr_file, None, 4)):
        if fam == "btalk": nm, a0, t0 = A.build_cache("btalk", fs, fn, np_); ix = {str(x): i for i, x in enumerate(nm)}
        else: nm, a0, t0 = A.build_cache("osr", [], fn, np_); ix = {str(x).lower(): i for i, x in enumerate(nm)}
        for k in need.get(fam, []):
            i = ix.get(k if fam == "btalk" else k.lower(), -1); ev[f"{fam}|{k}"] = t0[a0 == i] if i >= 0 else None
    sl = sorted(k.split(":", 1)[0] for k in need.get("slashdot", [])); st = slashdot_times(sl) if sl else {}
    for k in need.get("slashdot", []): v = st.get(k.split(":", 1)[0]); ev[f"slashdot|{k}"] = v if v is not None and len(v) else None
    res = {}
    for key, sp_ in specs.items():
        e = {"kind": sp_["kind"]}
        if sp_["kind"] == "group": e.update({"status": "not applicable", "reason": "group or institutional theory: no single posting identity"}); res[key] = e; continue
        parts, srcn, dc = [], Counter(), Counter()
        for m in sp_["members"]:
            fam = A.UNIT_FAM.get(m.split("|", 1)[0]); k2 = f"{fam}|{m.split('|', 1)[1]}" if fam else None
            if k2 and ev.get(k2) is not None and len(ev[k2]): parts.append(ev[k2]); srcn[fam] += len(ev[k2])
            if k2 and k2 in decl: dc.update(decl[k2])
        for d in sp_["dirs"]:
            ts, offs = doc_times(d)
            if ts: parts.append(np.array(ts, np.int64)); srcn["documents"] += len(ts)
            dc.update(Counter(fmt_off(o) for o in offs))
        t = np.unique(np.concatenate(parts) // 60 * 60) if parts else np.zeros(0, np.int64)
        e["n_events"] = int(len(t)); e["sources"] = dict(srcn)
        if dc: e["declared_clock"] = dict(dc.most_common())
        if not len(t): e.update({"status": "no data", "reason": "no dated posts with a reliable time held"}); res[key] = e; continue
        H, WH, sil, we = profile_stats(t); yrs = (t.astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970)
        e.update({"hours_utc": H.tolist(), "weekday_hour_utc": WH.tolist(), "silent_share": sil, "weekend_share": we, "years": [int(yrs.min()), int(yrs.max())],
                  "r_profile_satoshi": float(np.corrcoef(H, SH)[0, 1]) if H.std() > 0 else None})
        if len(t) < MIN_N: e.update({"status": "too few events", "reason": f"{len(t)} events (< {MIN_N})"}); res[key] = e; continue
        smear = srcn.get("slashdot", 0) > 0.5 * sum(srcn.values()); p = posterior(H, LT, smear); su = summarise(p)
        e.update({"status": "estimated", "slashdot_clock_uncertainty": smear, **su, "zone_difference_h": cdist(su["map_offset"], Ssum["map_offset"]),
                  "overlap_bhattacharyya": float(np.sqrt(d24(p) * d24(Sp)).sum())})
        res[key] = e
    def clean(o):
        if isinstance(o, dict): return {str(k): clean(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)): return [clean(v) for v in o]
        if isinstance(o, np.integer): return int(o)
        if isinstance(o, (float, np.floating)): return round(float(o), 5)
        return o
    meta = {"generated": time.strftime("%Y-%m-%d"), "script": "analysis/scripts/242_timezone.py", "min_events": MIN_N, "silent_window_utc": list(SILENT),
            "entries": len(res), "estimated": sum(1 for e in res.values() if e.get("status") == "estimated"), "runtime_s": round(time.time() - T0, 1)}
    json.dump(clean({"meta": meta, **cal}), open(OUT / "calibration.json", "w"), indent=1); json.dump(clean(sat), open(OUT / "satoshi.json", "w"), indent=1)
    json.dump(clean({"meta": meta, "entries": res}), open(OUT / "entries.json", "w"))
    log(f"done: {meta['estimated']} of {len(res)} entries estimated; {time.time() - T0:.0f} s")


if __name__ == "__main__":
    main()
