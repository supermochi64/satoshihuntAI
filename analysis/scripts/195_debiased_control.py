"""De-biased planted test of the habit channel: what is left of the recall of 188 when the hidden account has ANOTHER address and/or lies years earlier?
188's mail pairs keep one address (so one mail program, one signature, mostly the same years); Satoshi's case is a different address and text 5-15 years older.
Here the people are Usenet posters whose address has the form first.last@domain (or first_last@), name part >= 11 letters:
   same person  = same name part; for the different-address cuts the name must occur with 2 or 3 addresses in all, in different domains (namesakes would only
                  lower the measured recall, so the result is conservative)
   early        = posts up to Dec EARLY_TO (2003)      late = posts from Jan LATE_FROM (2006)
Cuts, reported separately (model built from side A exactly as for Satoshi, side B hidden among ALL collected profiles of its era, tail share within the size band):
   T   same address,      late -> early     (time only)
   A   different address, same era          (address / mail program only)
   TA  different address, late -> early     (both: the case that matters)
Fixed in advance: F50 of TA <= 1 % keeps the reading depth of 188; > 5 % withdraws it (habits then only work inside one address family).
usage: PYTHONPATH=<libs> python 195_debiased_control.py collect [VENUE ...]   -> satoshis_ssd/debias_parts/<venue>.npz   (CPU, shards of usenet3 / usenet)
       PYTHONPATH=<libs> python 195_debiased_control.py test                  -> analysis/results/small_screen/debiased_control.json   (GPU)"""
import glob, gzip, importlib.util, json, multiprocessing as mp, os, re, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
sp = importlib.util.spec_from_file_location("p188", Path(__file__).parent / "188_planted_rank.py"); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P); S = P.S
PARTS = Path(__import__('os').path.expanduser('~') + "/satoshis_ssd/debias_parts"); EARLY_TO = int(os.environ.get("EARLY_TO", "200312")); LATE_FROM = int(os.environ.get("LATE_FROM", "200601")); A_MIN = int(os.environ.get("A_MIN", "8000"))
NAME = re.compile(r"^([a-z]{2,}[._][a-z]{3,})@([a-z0-9.\-]+\.[a-z]{2,})$")


def shard(f):
    A = defaultdict(lambda: [[], []])
    try:
        with gzip.open(f, "rt", encoding="utf-8", errors="replace") as fh:
            for l in fh:
                if '@' not in l[:120]: continue
                try: a, ym, t = json.loads(l)[:3]
                except Exception: continue
                m = NAME.match(str(a))
                if not m or len(m.group(1)) < 12 or re.search(r"no.?spam|invalid|remove", a): continue
                if ym <= EARLY_TO: A[a][0].append(t)
                elif ym >= LATE_FROM: A[a][1].append(t)
    except EOFError: pass
    keys = []; rows = []
    for a, eras in A.items():
        for e, ts in enumerate(eras):
            if not ts: continue
            seen = set(); u = [t for t in ts if not (t[:200] in seen or seen.add(t[:200]))]; c = S.count("\n\n".join(u)[:600_000])
            if c[0] >= 800: keys.append((a, e)); rows.append(c)
    return keys, np.array(rows, np.int32).reshape(-1, S.K)


def dom(a): return ".".join(a.split("@")[1].split(".")[-2:])


if __name__ == "__main__":
    if sys.argv[1] == "collect":
        PARTS.mkdir(parents=True, exist_ok=True)
        for v in sys.argv[2:] or ["usenet3", "usenet"]:
            fs = sorted(glob.glob(f"{S.SH[v]}/{v}/shard-*.jsonl.gz")); K = []; R = []
            with mp.Pool(int(os.environ.get("NPROC", "6"))) as pool:
                for k, r in pool.imap_unordered(shard, fs): K += k; R.append(r)
            C = np.concatenate(R) if R else np.zeros((0, S.K), np.int32); np.savez_compressed(PARTS / f"{v}.npz", addr=np.array([k[0] for k in K], dtype=object), era=np.array([k[1] for k in K], np.int8), C=C); print(f"{v}: {len(K)} era-profiles of first.last addresses with >= 800 words", flush=True)
        sys.exit()
    pif = S.RES / "PI.npy"                                                             # population prior, cached: loading all caches at once (P.load) was killed twice for memory on the shared box
    if pif.exists(): PI = np.load(pif)
    else:
        hist = np.zeros((P.NP, P.G))
        for f in sorted(glob.glob(str(S.OUT / "*.npz"))):
            Cv = np.load(f, allow_pickle=True)["C"]; a_ = Cv[:, 1:1 + 2 * P.NP:2]; t_ = a_ + Cv[:, 2:2 + 2 * P.NP:2]; fr = a_ / np.maximum(t_, 1)
            for j in range(P.NP): hist[j] += np.histogram(fr[t_[:, j] >= 10, j], np.linspace(0, 1, P.G + 1))[0]
            del Cv, a_, t_, fr
        PI = hist + 2.0; PI = PI / PI.sum(1, keepdims=True); np.save(pif, PI)
    print("prior ready", flush=True); addr = []; era = []; C = []; seen = set()
    for f in sorted(PARTS.glob("*.npz")):                                              # usenet3 first; the same address+era from an overlapping archive is skipped
        z = np.load(f, allow_pickle=True); za, ze, zc = z["addr"], z["era"], z["C"]        # read each array ONCE: z["C"][i] inside the loop re-reads the whole array and every row kept a view of it (the earlier runs were killed for memory)
        for i, (a, e) in enumerate(zip(za, ze)):
            if (a, int(e)) in seen: continue
            seen.add((a, int(e))); addr.append(str(a)); era.append(int(e)); C.append(zc[i].copy())
    addr = np.array(addr, dtype=object); era = np.array(era); C = np.array(C, np.int32); W = C[:, 0]; print(f"era-profiles: {len(addr)} (early {int((era == 0).sum())}, late {int((era == 1).sum())})", flush=True)
    byname = defaultdict(set); idx = {}
    for i, a in enumerate(addr): byname[a.split("@")[0].replace("_", ".")].add(a); idx[(a, era[i])] = i
    pairs = {"T": [], "A": [], "TA": []}
    for a in set(addr):
        if (a, 1) in idx and (a, 0) in idx and W[idx[(a, 1)]] >= A_MIN: pairs["T"].append((idx[(a, 1)], idx[(a, 0)]))
    for nm, ads in byname.items():
        ads = sorted(ads)
        if not 2 <= len(ads) <= 3 or len({dom(a) for a in ads}) != len(ads): continue
        for a in ads:
            for b in ads:
                if a == b: continue
                for ea, eb, cut in ((1, 1, "A"), (0, 0, "A"), (1, 0, "TA")):
                    if (a, ea) in idx and (b, eb) in idx and W[idx[(a, ea)]] >= A_MIN and (cut != "A" or a < b or W[idx[(b, eb)]] < A_MIN): pairs[cut].append((idx[(a, ea)], idx[(b, eb)]))
    rng = np.random.default_rng(0); out = {}; pool = {e: np.flatnonzero(era == e) for e in (0, 1)}
    for cut, pp in pairs.items():
        pp = [pp[i] for i in rng.permutation(len(pp))[:int(os.environ.get("N", "500"))]]; rows = []
        for ia, ib in pp:
            WS, nm = P.model(C[ia], PI); ix = pool[int(era[ib])]; ix = ix[ix != ia]; L, _ = S.loglr(C[ix], WS, PI); T = P.variants(L); me = int(np.flatnonzero(ix == ib)[0]); r = {"B_words": int(W[ib]), "A_words": int(W[ia]), "pool": int(len(ix))}
            for k in ("all", "capped", "neutral"): r[k + "_tail"] = P.tail(T[k], W[ix], me); r[k] = int((T[k] > T[k][me]).sum()) + 1
            rows.append(r)
        out[cut] = rows; print(f"\n{cut}: {len(rows)} pairs | pool {sorted({r['pool'] for r in rows})[:1]}... | hidden words median {int(np.median([r['B_words'] for r in rows])) if rows else 0}", flush=True)
        for k in ("all", "capped", "neutral"):
            for lo, hi in ((800, 10 ** 9), (800, 3000), (3000, 10000), (10000, 10 ** 9)):
                m = [r for r in rows if lo <= r["B_words"] < hi]
                if len(m) < 12: continue
                f = np.array([r[k + "_tail"] for r in m]); x = np.array([r[k] for r in m]); print(f"   {k:8s} hidden {lo}-{hi} ({len(m):3d}): F50 {np.median(f):.4f} | best 0.23 %: {np.mean(f <= .0023) * 100:4.1f} % | best 1 %: {np.mean(f <= .01) * 100:4.1f} % | best 10 %: {np.mean(f <= .1) * 100:4.1f} % | rank 1 in the pool: {np.mean(x == 1) * 100:4.1f} %", flush=True)
    json.dump(out, open(S.RES / "debiased_control.json", "w"))
