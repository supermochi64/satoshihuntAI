"""Exact post times of all text Usenet Nov 2008 - Dec 2010 for the timing screen (180), without downloading the 204 GB again.
The parquet files of nyuuzyou/nntp-text-387m are read over HTTP range requests, columns author / date / newsgroups only (about 3 % of the bytes).
Author key = the same display-name key as 168 (so names line up with the `nntp` shards); times are converted to UTC with the offset of the Date header.
usage: PYTHONPATH=<libs> python 184_nntp_times.py [WORKERS]   -> satoshis_ssd/timing_cache/nntp.npz (A, T, names) ; parts in timing_cache/nntp_parts (resumable)"""
import calendar, importlib.util, multiprocessing as mp, re, sys
from pathlib import Path
import numpy as np
sp = importlib.util.spec_from_file_location("n168", Path(__file__).parent / "168_nntp_ingest.py"); N = importlib.util.module_from_spec(sp); sp.loader.exec_module(N)
CACHE = Path(__import__('os').path.expanduser('~') + "/satoshis_ssd/timing_cache"); PARTS = CACHE / "nntp_parts"
DR = re.compile(r"(\d{1,2})\s+([A-Za-z]{3})[a-z]*\s+(\d{2,4})\s+(\d{1,2}):(\d{2})(?::(\d{2}))?\s*(?:([+-])(\d{2})(\d{2})|([A-Z]{2,4}))?"); ZN = {"GMT": 0, "UT": 0, "UTC": 0, "EST": -5, "EDT": -4, "CST": -6, "CDT": -5, "MST": -7, "MDT": -6, "PST": -8, "PDT": -7, "BST": 1, "CET": 1, "CEST": 2}
T0, T1 = calendar.timegm((2008, 11, 1, 0, 0, 0)), calendar.timegm((2011, 1, 1, 0, 0, 0))


def one(x):
    import fsspec, pyarrow.parquet as pq
    out = PARTS / f"{x:02x}.npz"
    if out.exists(): return x, -1
    for attempt in range(4):
        try:
            fs = fsspec.filesystem("http", headers={"User-Agent": "satoshi-research/1.0"}); p = pq.ParquetFile(fs.open(N.URL % x, block_size=1 << 22)); names, times = [], []
            for g in range(p.metadata.num_row_groups):
                d = p.read_row_group(g, columns=["newsgroups", "author", "date"]).to_pydict()
                for ng, au, dt in zip(d["newsgroups"], d["author"], d["date"]):
                    if not dt or not au or not ng or ("2009" not in dt and "2010" not in dt and "2008" not in dt and " 09 " not in dt and " 10 " not in dt and " 08 " not in dt): continue
                    m = DR.search(dt)
                    if not m or N.FOREIGN.match(ng): continue
                    y = int(m.group(3)); y += 2000 if y < 50 else (1900 if y < 100 else 0); mo = N.MON.get(m.group(2).lower())
                    if not mo or y < 2008 or y > 2010: continue
                    off = (1 if m.group(7) == "+" else -1) * (int(m.group(8)) * 3600 + int(m.group(9)) * 60) if m.group(7) else ZN.get(m.group(10) or "GMT", 0) * 3600
                    try: t = calendar.timegm((y, mo, int(m.group(1)), int(m.group(4)), int(m.group(5)), int(m.group(6) or 0))) - off
                    except Exception: continue
                    if not T0 <= t < T1: continue
                    a = re.sub(r"<[^>]*>|\[email\]|[\"'()]", " ", au); a = re.sub(r"\s+", " ", a).strip().lower()
                    if len(a) >= 2: names.append(a); times.append(t)
            u, inv = np.unique(np.array(names, dtype=object), return_inverse=True); np.savez(out, A=inv.astype(np.int32), T=np.array(times, np.int64), names=u); return x, len(times)
        except Exception as e: err = repr(e)[:200]
    return x, err


if __name__ == "__main__":
    PARTS.mkdir(parents=True, exist_ok=True); n = 0
    with mp.Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 6) as pool:
        for x, r in pool.imap_unordered(one, range(256)):
            n += 1; print(f"file {x:02x}: {r} ({n}/256)", flush=True)
    ids = {}; A, T = [], []
    for f in sorted(PARTS.glob("*.npz")):
        z = np.load(f, allow_pickle=True); m = np.array([ids.setdefault(x, len(ids)) for x in z["names"]], np.int32); A.append(m[z["A"]]); T.append(z["T"])
    A = np.concatenate(A); T = np.concatenate(T); np.savez(CACHE / "nntp.npz", A=A, T=T, names=np.array(list(ids), dtype=object)); print(f"nntp events {len(T)} | names {len(ids)} | parts {len(A) and len(list(PARTS.glob('*.npz')))}", flush=True)
