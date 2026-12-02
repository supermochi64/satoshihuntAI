"""UK clock, American hours: Usenet posters 2002-2010 whose Date header follows British time (+0100 in summer, +0000 in winter) but who are silent when Britain is
awake at work (07-13 UTC) and busy in the British night (00-06 UTC).  That is the combination Satoshi shows: a machine on a UK-DST clock, activity 14-06 UTC.
No text is used.  Source: nyuuzyou/nntp-text-387m, columns author / date / newsgroups over HTTP range requests (as 184); per author only counts are kept.
usage: PYTHONPATH=<libs> python 185_ukclock_screen.py scan [WORKERS]  -> satoshis_ssd/timing_cache/ukclock_parts/<xx>.npz
       PYTHONPATH=<libs> python 185_ukclock_screen.py rank            -> analysis/results/timing/ukclock.json"""
import calendar, importlib.util, json, multiprocessing as mp, os, re, sys, time
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent; ROOT = HERE.parents[1]
sp = importlib.util.spec_from_file_location("n184", HERE / "184_nntp_times.py"); T = importlib.util.module_from_spec(sp); sp.loader.exec_module(T); N = T.N
PARTS = T.CACHE / "ukclock_parts"; NF = 5 + 24      # n, summer +0100, summer other, winter +0000, winter other, 24 UTC hours


def last_sunday(y, m):
    d = 31 if m == 3 else 31
    while calendar.weekday(y, m, d) != 6: d -= 1
    return calendar.timegm((y, m, d, 1, 0, 0))
BST = {y: (last_sunday(y, 3), last_sunday(y, 10)) for y in range(2002, 2011)}


def one(x):
    import fsspec, pyarrow.parquet as pq
    out = PARTS / f"{x:02x}.npz"
    if out.exists(): return x, -1
    err = ""
    for attempt in range(4):
        try:
            if attempt: time.sleep(120 * attempt)                                    # the host answers 404 for a while when asked too fast; wait, do not hammer
            fs = fsspec.filesystem("http", headers={"User-Agent": "satoshi-research/1.0"}); p = pq.ParquetFile(fs.open(N.URL % x, block_size=1 << 22)); A = {}; n = 0
            for g in range(p.metadata.num_row_groups):
                d = p.read_row_group(g, columns=["newsgroups", "author", "date"]).to_pydict()
                for ng, au, dt in zip(d["newsgroups"], d["author"], d["date"]):
                    if not dt or not au or not ng: continue
                    m = T.DR.search(dt)
                    if not m or N.FOREIGN.match(ng): continue
                    y = int(m.group(3)); y += 2000 if y < 50 else (1900 if y < 100 else 0); mo = N.MON.get(m.group(2).lower())
                    if not mo or y < 2002 or y > 2010: continue
                    if m.group(7): off = (1 if m.group(7) == "+" else -1) * (int(m.group(8)) * 3600 + int(m.group(9)) * 60)
                    elif (m.group(10) or "") in T.ZN: off = T.ZN[m.group(10)] * 3600
                    else: continue
                    try: t = calendar.timegm((y, mo, int(m.group(1)), int(m.group(4)), int(m.group(5)), int(m.group(6) or 0))) - off
                    except Exception: continue
                    b = BST.get(y)
                    if not b: continue
                    summer = b[0] <= t < b[1]; a = re.sub(r"<[^>]*>|\[email\]|[\"'()]", " ", au); a = re.sub(r"\s+", " ", a).strip().lower()
                    if len(a) < 2: continue
                    c = A.get(a)
                    if c is None: c = A[a] = [0] * NF
                    c[0] += 1; c[(1 if off == 3600 else 2) if summer else (3 if off == 0 else 4)] += 1; c[5 + (t % 86400) // 3600] += 1; n += 1
            np.savez(out, names=np.array(list(A), dtype=object), C=np.array(list(A.values()), np.int32).reshape(-1, NF)); return x, n
        except Exception as e: err = repr(e)[:200]
    return x, err


if __name__ == "__main__":
    if sys.argv[1] == "scan":
        PARTS.mkdir(parents=True, exist_ok=True); n = 0
        with mp.Pool(int(sys.argv[2]) if len(sys.argv) > 2 else 5) as pool:
            for x, r in pool.imap_unordered(one, range(256)):
                n += 1; print(f"file {x:02x}: {r} ({n}/256)", flush=True)
        sys.exit()
    ids = {}; rows = []
    for f in sorted(PARTS.glob("*.npz")):
        z = np.load(f, allow_pickle=True); m = np.array([ids.setdefault(a, len(ids)) for a in z["names"]], np.int64); rows.append((m, z["C"]))
    C = np.zeros((len(ids), NF), np.int64)
    for m, c in rows: np.add.at(C, m, c)
    names = np.array(list(ids), dtype=object); n = C[:, 0]; H = C[:, 5:]; silent = H[:, 7:13].sum(1) / np.maximum(n, 1); night = H[:, 0:6].sum(1) / np.maximum(n, 1); su = C[:, 1] + C[:, 2]; wi = C[:, 3] + C[:, 4]
    MINP = int(os.environ.get("MIN_POSTS", "60")); big = n >= MINP; uk = big & (su >= 15) & (wi >= 15) & (C[:, 1] >= 0.8 * su) & (C[:, 3] >= 0.8 * wi)
    print(f"parts {len(rows)} | authors {len(names)} | posts {int(n.sum())} | authors with >= {MINP} posts {int(big.sum())} | of these on a UK clock (>= 80 % +0100 in summer and +0000 in winter) {int(uk.sum())}", flush=True)
    for nm, sel in (("all authors >= MINP", big), ("UK-clock authors", uk)):
        s = silent[sel]; print(f"   {nm}: share of posts in 07-13 UTC: median {np.median(s):.3f} | <= 5 %: {np.mean(s <= .05) * 100:.2f} % | <= 5 % and >= 20 % in 00-06 UTC: {np.mean((s <= .05) & (night[sel] >= .2)) * 100:.2f} % ({int(((s <= .05) & (night[sel] >= .2)).sum())})", flush=True)
    sp2 = importlib.util.spec_from_file_location("t180", HERE / "180_timing_screen.py"); T180 = importlib.util.module_from_spec(sp2); sp2.loader.exec_module(T180)
    sh = np.bincount(T180.satoshi() % 86400 // 3600, minlength=24).astype(float); P = H / np.maximum(n, 1)[:, None]; ps = sh / sh.sum()
    corr = ((P - P.mean(1, keepdims=True)) * (ps - ps.mean())).sum(1) / np.maximum(np.sqrt(((P - P.mean(1, keepdims=True)) ** 2).sum(1) * ((ps - ps.mean()) ** 2).sum()), 1e-12)   # likeness of the 24-hour profile to his
    print(f"   likeness of the hour profile to Satoshi's (correlation over 24 UTC hours): all authors median {np.median(corr[big]):.2f}, 99 % {np.quantile(corr[big], .99):.2f} | UK-clock authors median {np.median(corr[uk]):.2f}, 99 % {np.quantile(corr[uk], .99):.2f}, >= 0.8: {int((corr[uk] >= .8).sum())}")
    hit = np.flatnonzero(uk & (silent <= 0.05) & (night >= 0.2)); hit = hit[np.argsort(-corr[hit])]; out = []
    print(f"\nUK clock, silent 07-13 UTC (<= 5 %), >= 20 % of posts 00-06 UTC: {len(hit)}   (Satoshi: 0.6 % and about 30 %)")
    for i in hit:
        h = H[i]; out.append({"author": str(names[i]), "posts": int(n[i]), "summer_+0100": [int(C[i, 1]), int(su[i])], "winter_+0000": [int(C[i, 3]), int(wi[i])], "silent_07_13": round(float(silent[i]), 3), "night_00_06": round(float(night[i]), 3), "hour_profile_corr": round(float(corr[i]), 3), "hours_utc": [int(v) for v in h]})
    for r in out[:int(os.environ.get("TOP", "80"))]: print(f"   {r['author'][:36]:36s} posts {r['posts']:6d} | summer +0100 {r['summer_+0100'][0]}/{r['summer_+0100'][1]} winter +0000 {r['winter_+0000'][0]}/{r['winter_+0000'][1]} | 07-13 {r['silent_07_13'] * 100:4.1f} % | 00-06 {r['night_00_06'] * 100:4.1f} % | profile {r['hour_profile_corr']:.2f} | 14-23 by 2h {[int(sum(r['hours_utc'][k:k + 2])) for k in range(14, 24, 2)]}", flush=True)
    o = ROOT / "analysis/results/timing"; o.mkdir(parents=True, exist_ok=True); json.dump(out, open(o / "ukclock.json", "w"))
