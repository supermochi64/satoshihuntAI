"""Clock-change screens on Usenet Date headers 2005-2010 (no text used; one pass over nyuuzyou/nntp-text-387m as 184/185).
G  The white paper PDFs carry the offset of the machine that made them: -07:00 on 3 Oct 2008 and -06:00 on 24 Mar 2009.  Both dates are inside US/Canadian daylight
   time, so no single zone setting gives both: that machine's zone changed in between (a move, a trip, another machine, or the daylight-saving box ticked).
   Screen: posters at -0700 in Sep-Oct 2008 and at -0600 on 8-31 Mar 2009.  The winter in between tells the stories apart (-0800 then -0700: Pacific -> Mountain
   move; -0700 throughout: Mountain with the DST box off; -0600 throughout: a non-DST Central zone).
S  Clock switch: posters on a US offset until mid-2008 and on British time (+0100 summer, +0000 winter) afterwards, with the same UTC hour profile before and
   after - a person who moved his clock, not himself.  185 required British time in 80 % of ALL posts and cannot see this.
Per author a fixed count vector is kept, plus the raw (author, period, offset, count) rows for later questions.
usage: PYTHONPATH=<libs> python 186_clock_change.py scan [WORKERS<=3]  -> satoshis_ssd/timing_cache/clock_parts/<xx>.npz
       PYTHONPATH=<libs> python 186_clock_change.py rank               -> analysis/results/timing/clock_change.json"""
import calendar, importlib.util, json, multiprocessing as mp, os, re, sys, time
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent; ROOT = HERE.parents[1]
sp = importlib.util.spec_from_file_location("n184", HERE / "184_nntp_times.py"); T = importlib.util.module_from_spec(sp); sp.loader.exec_module(T); N = T.N
PARTS = T.CACHE / "clock_parts"; NB = 24; NF = NB + 48
# 0 n | 1 SepOct08 at -7, 2 SepOct08 all | 3 8-31Mar09 at -6, 4 all | 5-8 Nov08-Feb09 at -8,-7,-6,other | 9-11 Apr-Oct09 at -7,-6,other | 12-14 Mar-Aug08 at -7,-6,other
# 15 until Jun08 on a US offset (-4..-8 h), 16 all | 17 from Oct08 British (Apr-Sep +1, Nov-Feb 0), 18 counted | 19 until Jun08 British, 20 counted | 21 from Oct08 summer posts at +0100, 22 summer posts | 23 posts through Google Groups | 24 UTC hours until Jun08 | 24 UTC hours from Jul08
# Google Groups stamps its own Pacific offset (-0700/-0800) whatever the poster's clock: those posts count for hours and n, never for an offset counter
# (otherwise a Mountain-zone poster who used Google in autumn 2008 and his own client in March 2009 is a perfect false G hit).


def one(x):
    import fsspec, pyarrow.parquet as pq
    out = PARTS / f"{x:02x}.npz"
    if out.exists(): return x, -1
    err = ""
    for attempt in range(4):
        try:
            if attempt: time.sleep(120 * attempt)                                    # the host answers 404 for a while when asked too fast; wait, do not hammer
            fs = fsspec.filesystem("http", headers={"User-Agent": "satoshi-research/1.0"}); p = pq.ParquetFile(fs.open(N.URL % x, block_size=1 << 22)); A = {}; R = {}; n = 0
            for g in range(p.metadata.num_row_groups):
                d = p.read_row_group(g, columns=["newsgroups", "author", "date", "message_id"]).to_pydict()
                for ng, au, dt, mid in zip(d["newsgroups"], d["author"], d["date"], d["message_id"]):
                    if not dt or not au or not ng: continue
                    m = T.DR.search(dt)
                    if not m or N.FOREIGN.match(ng): continue
                    y = int(m.group(3)); y += 2000 if y < 50 else (1900 if y < 100 else 0); mo = N.MON.get(m.group(2).lower())
                    if not mo or y < 2005 or y > 2010: continue
                    if m.group(7): off = (1 if m.group(7) == "+" else -1) * (int(m.group(8)) * 60 + int(m.group(9)))
                    elif (m.group(10) or "") in T.ZN: off = T.ZN[m.group(10)] * 60
                    else: continue
                    day = int(m.group(1))
                    try: t = calendar.timegm((y, mo, day, int(m.group(4)), int(m.group(5)), int(m.group(6) or 0))) - off * 60
                    except Exception: continue
                    a = re.sub(r"<[^>]*>|\[email\]|[\"'()]", " ", au); a = re.sub(r"\s+", " ", a).strip().lower()
                    if len(a) < 2: continue
                    c = A.get(a)
                    if c is None: c = A[a] = [0] * NF
                    ym = y * 100 + mo; c[0] += 1; n += 1; gg = bool(mid) and "googlegroups" in mid; k = (a, ym * 2 + (day >= 8), 9999 if gg else off); R[k] = R.get(k, 0) + 1
                    if gg: c[23] += 1; c[NB + (0 if ym <= 200806 else 24) + (t % 86400) // 3600] += 1; continue
                    if ym in (200809, 200810): c[2] += 1; c[1] += off == -420
                    elif ym == 200903 and day >= 8: c[4] += 1; c[3] += off == -360
                    if 200811 <= ym <= 200902: c[5 + {-480: 0, -420: 1, -360: 2}.get(off, 3)] += 1
                    elif 200904 <= ym <= 200910: c[9 + {-420: 0, -360: 1}.get(off, 2)] += 1
                    elif 200803 <= ym <= 200808: c[12 + {-420: 0, -360: 1}.get(off, 2)] += 1
                    brit = 1 if 4 <= mo <= 9 else (0 if mo in (11, 12, 1, 2) else None)
                    if ym <= 200806:
                        c[16] += 1; c[15] += -480 <= off <= -240; c[NB + (t % 86400) // 3600] += 1
                        if brit is not None: c[20] += 1; c[19] += off == brit * 60
                    else:
                        c[NB + 24 + (t % 86400) // 3600] += 1
                        if ym >= 200810 and brit is not None:
                            c[18] += 1; c[17] += off == brit * 60
                            if brit: c[22] += 1; c[21] += off == 60
            names = list(A); ix = {a: i for i, a in enumerate(names)}
            np.savez(out, names=np.array(names, dtype=object), C=np.array(list(A.values()), np.int32).reshape(-1, NF), rows=np.array([(ix[a], pp, o, v) for (a, pp, o), v in R.items()], np.int32).reshape(-1, 4)); return x, n
        except Exception as e: err = repr(e)[:200]
    return x, err


def corr(P, Q):
    P = P / np.maximum(P.sum(1, keepdims=True), 1); Q = Q / np.maximum(Q.sum(1, keepdims=True), 1); P = P - P.mean(1, keepdims=True); Q = Q - Q.mean(1, keepdims=True)
    return (P * Q).sum(1) / np.maximum(np.sqrt((P ** 2).sum(1) * (Q ** 2).sum(1)), 1e-12)


if __name__ == "__main__":
    if sys.argv[1] == "scan":
        PARTS.mkdir(parents=True, exist_ok=True); n = 0
        with mp.Pool(min(int(sys.argv[2]) if len(sys.argv) > 2 else 3, 3)) as pool:
            for x, r in pool.imap_unordered(one, range(256)):
                n += 1; print(f"file {x:02x}: {r} ({n}/256)", flush=True)
        sys.exit()
    ids = {}; rows = []; have = {f.stem for f in PARTS.glob("*.npz")}; miss = [f"{x:02x}" for x in range(256) if f"{x:02x}" not in have]
    if miss and not os.environ.get("PARTIAL"): sys.exit(f"{len(miss)} of 256 parts missing ({' '.join(miss[:20])} ...): finish the scan, or set PARTIAL=1 for a provisional list")
    for f in sorted(PARTS.glob("*.npz")):
        z = np.load(f, allow_pickle=True); rows.append((np.array([ids.setdefault(a, len(ids)) for a in z["names"]], np.int64), z["C"]))
    C = np.zeros((len(ids), NF), np.int64)
    for m, c in rows: np.add.at(C, m, c)
    names = np.array(list(ids), dtype=object); n = C[:, 0]; H0 = C[:, NB:NB + 24]; H1 = C[:, NB + 24:]; H = H0 + H1; silent = H[:, 7:13].sum(1) / np.maximum(n, 1); night = H[:, 0:6].sum(1) / np.maximum(n, 1)
    full = np.array([len(re.findall(r"[a-z]", a)) >= 9 and len(a.split()) >= 2 for a in names])      # a display name of two words and nine letters (183); "dave" is many people, and two Daves in two zones make a false hit
    GATE = re.compile(r"google|yahoo|web ?tv|gateway|mailing list|forum|bot\b|digest", re.I)
    print(f"parts {len(rows)}{' (PARTIAL)' if miss else ''} | authors {len(names)} | dated posts 2005-2010 {int(n.sum())} | through Google Groups {int(C[:, 23].sum())} (no offset used)", flush=True); out = {}
    # G: -0700 in Sep-Oct 2008, -0600 on 8-31 Mar 2009
    base7 = (C[:, 2] >= 3) & (C[:, 1] >= 0.8 * C[:, 2]); both = base7 & (C[:, 4] >= 2); g = both & (C[:, 3] >= 0.8 * C[:, 4]) & (C[:, 3] >= 2)
    print(f"\nG  posters at -0700 in Sep-Oct 2008 (>= 3 posts, >= 80 %): {int(base7.sum())} | of these also posting 8-31 Mar 2009 (>= 2): {int(both.sum())} | of these at -0600 then: {int(g.sum())}  | with a full two-word name: {int((g & full).sum())}  (expected for people who stay put: 0; the rest is the base rate of movers)")
    gi = np.flatnonzero(g); gi = gi[np.lexsort((silent[gi], ~full[gi]))]; out["G"] = []
    for i in gi:
        w = C[i, 5:9]; story = "Pacific -> Mountain" if w[0] and w[1] and not w[2] else ("-0700 all winter (Mountain, DST box off?)" if w[1] >= 0.8 * max(w.sum(), 1) and w.sum() else ("-0600 all winter" if w[2] >= 0.8 * max(w.sum(), 1) and w.sum() else "mixed / no winter posts"))
        r = {"author": str(names[i]), "posts": int(n[i]), "sep_oct08_-7": [int(C[i, 1]), int(C[i, 2])], "mar09_-6": [int(C[i, 3]), int(C[i, 4])], "winter_-8_-7_-6_other": [int(v) for v in w], "apr_oct09_-7_-6_other": [int(v) for v in C[i, 9:12]], "mar_aug08_-7_-6_other": [int(v) for v in C[i, 12:15]],
             "silent_07_13": round(float(silent[i]), 3), "night_00_06": round(float(night[i]), 3), "story": story, "full_name": bool(full[i]), "google_posts": int(C[i, 23]), "gateway_name": bool(GATE.search(str(names[i]))), "hours_utc": [int(v) for v in H[i]]}; out["G"].append(r)
    for r in out["G"][:int(os.environ.get("TOP", "120"))]: print(f"   {r['author'][:36]:36s} posts {r['posts']:6d} | SepOct08 -7 {r['sep_oct08_-7']} Mar09 -6 {r['mar09_-6']} | winter -8/-7/-6/other {r['winter_-8_-7_-6_other']} | AprOct09 -7/-6/other {r['apr_oct09_-7_-6_other']} | MarAug08 {r['mar_aug08_-7_-6_other']} | 07-13 {r['silent_07_13'] * 100:4.1f} % 00-06 {r['night_00_06'] * 100:4.1f} % | {r['story']}{' | GATEWAY?' if r['gateway_name'] else ''}{'' if r['full_name'] else ' | short name'}", flush=True)
    # S: US offset until Jun 2008, British time from Oct 2008, same UTC hours
    pre = (C[:, 16] >= 30) & (C[:, 15] >= 0.8 * C[:, 16]) & (C[:, 19] <= 0.1 * np.maximum(C[:, 20], 1)); s = pre & (C[:, 18] >= 15) & (C[:, 17] >= 0.8 * C[:, 18]) & (C[:, 21] >= 5) & (C[:, 21] >= 0.8 * C[:, 22]); cc = corr(H0.astype(float), H1.astype(float))
    ctl = pre & (C[:, 18] >= 15); print(f"\nS  posters on a US offset until Jun 2008 (>= 30 posts, >= 80 %): {int(pre.sum())} | still posting Oct 2008-2010 in countable months (>= 15): {int(ctl.sum())} | of these on British time then (incl. >= 5 summer posts at +0100, so not just a UTC client): {int(s.sum())} | with a full two-word name: {int((s & full).sum())} | same hour profile (r >= 0.7): {int((s & (cc >= 0.7)).sum())}  [hour-profile r of those who did not switch: median {np.median(cc[ctl & ~s]) if (ctl & ~s).any() else float('nan'):.2f}]")
    si = np.flatnonzero(s); si = si[np.lexsort((-cc[si], ~full[si]))]; out["S"] = []
    for i in si:
        r = {"author": str(names[i]), "posts": int(n[i]), "us_until_jun08": [int(C[i, 15]), int(C[i, 16])], "british_from_oct08": [int(C[i, 17]), int(C[i, 18])], "summer_+0100": [int(C[i, 21]), int(C[i, 22])], "full_name": bool(full[i]), "hour_corr_before_after": round(float(cc[i]), 3), "silent_07_13_after": round(float(H1[i, 7:13].sum() / max(H1[i].sum(), 1)), 3), "gateway_name": bool(GATE.search(str(names[i]))), "hours_before": [int(v) for v in H0[i]], "hours_after": [int(v) for v in H1[i]]}; out["S"].append(r)
    for r in out["S"][:int(os.environ.get("TOP", "120"))]: print(f"   {r['author'][:36]:36s} posts {r['posts']:6d} | US until Jun08 {r['us_until_jun08']} | British from Oct08 {r['british_from_oct08']} | hours before/after r {r['hour_corr_before_after']:.2f} | 07-13 after {r['silent_07_13_after'] * 100:4.1f} %{' | GATEWAY?' if r['gateway_name'] else ''}{'' if r['full_name'] else ' | short name'}", flush=True)
    o = ROOT / "analysis/results/timing"; o.mkdir(parents=True, exist_ok=True); json.dump(out, open(o / "clock_change.json", "w"))
