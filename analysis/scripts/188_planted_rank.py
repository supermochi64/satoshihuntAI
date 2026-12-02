"""Where would a planted true account rank?  Cross-venue known-answer test of the habit screen (163), and the ranking it justifies.
Every earlier calibration of 163 was within one venue (176: early vs late text of the same key) or on Satoshi's own samples.  The working question is different:
"his other account sits in another venue under another name - at what rank does it come out?"  Here that is measured on people for whom the answer is known:
the same distinctive handle (rule of 142) on two comment sites, or the same e-mail address in a mailing-list archive and on Usenet.  For each such person
   venue A (most words, >= LATE_MIN) plays "Satoshi": the marker model WS is built from A's counts exactly as 163 builds it from his text;
   venue B's profile is the hidden account: every author of venue B (>= 800 words) is scored with that model and the rank of the true profile is recorded.
The statistic is the one `apply` ranks by: the tail share within the size band (share of same-sized authors of B's venue that score at least as high); F50, the
median tail share of the hidden profiles, converts to "read the best F50 x pool" in `apply`.  Results are printed per venue pair: comment-to-comment pairs are the
easy case, list-to-Usenet the one closest to his (and Reddit runs to 2012 while the others stop in Oct 2008, so the time gap is mixed).
Nothing of B enters the model, the population prior comes from all venues, so the test is not circular.  (Bias: people who reuse a handle hide less than he did -
read the result as an upper bound.)  Marker sets compared, because part of his marker profile is under conscious control and was used as a veto before:
   all        the 163 score as used so far
   nospell    without -our/-or, grey/gray, maths/math
   capped     nospell, and markers a persona can set (double space, e-mail, date order, quote-stop order, Mr/Dr stop) enter as log(0.5 LR + 0.5): they help, cannot veto
   neutral    only the either/or habits with no dialect meaning (can't/cannot, it's/it is, which/that, though/although, list comma, ...)
   variety    only the British/American variety pairs of 162
usage: PYTHONPATH=<libs> python 188_planted_rank.py control [N]      -> analysis/results/small_screen/planted_rank.json      (GPU, minutes)
       PYTHONPATH=<libs> python 188_planted_rank.py apply   [TOP]    -> analysis/results/small_screen/variant_rank.json      Satoshi's model, every variant, all venues"""
import glob, importlib.util, json, os, re, sys
from pathlib import Path
import numpy as np
sp = importlib.util.spec_from_file_location("s163", Path(__file__).parent / "163_small_screen.py"); S = importlib.util.module_from_spec(sp); sp.loader.exec_module(S)
NP = S.NP; NAMES = [n for n, *_ in S.PAIRS]; NV = len(S.V.PAIRS); G = len(S.GRID); LATE_MIN = int(os.environ.get("LATE_MIN", "15000")); COMMENT = ("slashdot", "hn", "reddit", "reddit2", "so", "hn2")
SPELL = [i for i, n in enumerate(NAMES) if n in ("-our : -or", "grey : gray", "maths : math")]
SOFT = [i for i, n in enumerate(NAMES) if n in ("double space after a sentence : single", "e-mail : email", "3 January : January 3", "quote then stop (logical) : stop then quote", "Mr / Dr / vs without full stop : with")]
assert len(SPELL) == 3 and len(SOFT) == 5, (SPELL, SOFT)
BANDS = ((800, 1500), (1500, 3000), (3000, 6000), (6000, 15000), (15000, 10 ** 9)); VARS = ("all", "nospell", "capped", "neutral", "variety")
FAM = {"usenet": "U", "usenet2": "U", "usenet3": "U", "lists": "L", "lists2": "L", "crypto": "L", "reddit": "R", "reddit2": "R", "hn": "H", "hn2": "H", "slashdot": "S"}   # same archive / same site: never a cross-venue pair (183)


def handle_ok(h): return len(h) >= 6 and (len(h) >= 9 or bool(re.search(r"[\d_\-]", h))) and not re.match(r"^(anonymous|unknown|deleted|nobody)", h)


def variants(L):
    """L (N, NP) per-marker log LR  ->  dict of totals"""
    keep = np.ones(NP, bool); keep[SPELL] = False; Lc = L.astype(np.float64).copy(); Lc[:, SOFT] = np.log(0.5 * np.exp(np.minimum(Lc[:, SOFT], 50)) + 0.5); neu = np.zeros(NP, bool); neu[NV:] = True; neu[SPELL] = False; neu[SOFT] = False; var = np.zeros(NP, bool); var[:NV] = True; var[SPELL] = False
    return {"all": L.sum(1, dtype=np.float64), "nospell": L[:, keep].sum(1, dtype=np.float64), "capped": Lc[:, keep].sum(1), "neutral": L[:, neu].sum(1, dtype=np.float64), "variety": L[:, var].sum(1, dtype=np.float64)}


def model(cnt, PI):
    sa = cnt[1:1 + 2 * NP:2].astype(float); sb = cnt[2:2 + 2 * NP:2].astype(float); use = (sa + sb) >= 4; lw = sa[:, None] * np.log(S.GRID) + sb[:, None] * np.log(1 - S.GRID); WS = np.exp(lw - lw.max(1, keepdims=True)); WS = WS / WS.sum(1, keepdims=True) * 0.9 + 0.1 / G
    return np.where(use[:, None], WS, PI), int(use.sum())


def load():
    """all caches, venue by venue; population prior PI accumulated as histograms (no 5 GB concatenation)"""
    V = {}; hist = np.zeros((NP, G))
    for f in sorted(glob.glob(str(S.OUT / "*.npz"))):
        z = np.load(f, allow_pickle=True); C = z["C"]; V[Path(f).stem] = (z["keys"], C); a = C[:, 1:1 + 2 * NP:2]; b = C[:, 2:2 + 2 * NP:2]; t = a + b; fr = a / np.maximum(t, 1)
        for j in range(NP): hist[j] += np.histogram(fr[t[:, j] >= 10, j], np.linspace(0, 1, G + 1))[0]
    PI = hist + 2.0; return V, PI / PI.sum(1, keepdims=True)


def satoshi_counts():
    """his reference text as 163 uses it, with three corrections: the migrated SourceForge posts of other users (ids 16, 18, 27) and quoted lines are left out,
    and the forum's non-breaking spaces are turned into spaces (otherwise double spacing and ' - ' are not countable in the forum posts)"""
    cl = lambda t: "\n".join(l for l in (t or "").replace("\xa0", " ").split("\n") if not l.lstrip().startswith(">")); docs = []
    for l in open(S.ROOT / "corpus/satoshi/emails.jsonl"): docs.append(cl(json.loads(l).get("clean")))
    for l in open(S.ROOT / "corpus/satoshi/forum_posts.jsonl"):
        x = json.loads(l)
        if str(x.get("id")) not in ("16", "18", "27"): docs.append(cl(x.get("clean")))
    return np.array(S.count("\n\n".join(docs)))


def tail(t, words, me=None):
    """tail share within the size band for every row (or for row `me` only)"""
    if me is not None:
        lo, hi = next(b for b in BANDS if b[0] <= words[me] < b[1]); m = (words >= lo) & (words < hi); return (int((t[m] > t[me]).sum()) + 1) / max(int(m.sum()), 1)
    p = np.ones(len(t))
    for lo, hi in BANDS:
        m = np.flatnonzero((words >= lo) & (words < hi)); p[m[np.argsort(-t[m])]] = (np.arange(len(m)) + 1) / max(len(m), 1)
    return p


if __name__ == "__main__":
    V, PI = load(); print("venues:", {v: len(k) for v, (k, _) in V.items()}, flush=True)
    if sys.argv[1] == "control":
        N = int(sys.argv[2]) if len(sys.argv) > 2 else 600; H = {}
        for v in V:
            fam = FAM.get(v)
            if not fam: continue
            for i, a in enumerate(V[v][0]):
                a = str(a)
                if fam in "UL":
                    if "@" not in a or S.re.search(r"no.?spam|invalid|remove|example\.", a, S.re.I): continue
                    h = "e:" + a.lower()
                else:
                    h = (a.split(":", 1)[1] if v == "slashdot" and ":" in a else a).lower()
                    if not handle_ok(h): continue
                    h = "h:" + h
                H.setdefault(h, {}).setdefault(fam, []).append((v, i, int(V[v][1][i, 0])))
        P = []
        for h, fams in H.items():
            if len(fams) < 2: continue
            o = sorted(((f, sorted(x, key=lambda r: -r[2])) for f, x in fams.items()), key=lambda fx: -fx[1][0][2])     # families by their largest row
            (fa, xa), (fb, xb) = o[0], o[1]; wa = sum(r[2] for r in xa) if fa in "RH" else xa[0][2]                      # reddit+reddit2 / hn+hn2 are disjoint periods: add; archive families overlap: largest only
            if wa >= LATE_MIN and xb[0][2] >= 800: P.append((h, fa, xa if fa in "RH" else xa[:1], xb[0]))
        P.sort(key=lambda r: r[0]); rng = np.random.default_rng(0); by = {}
        for r in P: by.setdefault(("mail" if r[0][0] == "e" else "handle"), []).append(r)
        P = [x[i] for x in by.values() for i in rng.permutation(len(x))[:N]]; print(f"known pairs with >= {LATE_MIN} words on side A and >= 800 on side B: " + ", ".join(f"{k} {len(x)}" for k, x in by.items()) + f" | used {len(P)}", flush=True)
        rows = []; pool = {v: np.flatnonzero(V[v][1][:, 0] >= 800) for v in V}
        for h, fa, xa, (vb, ib, wb) in P:
            cnt = np.sum([V[v][1][i] for v, i, _ in xa], axis=0); WS, nm = model(cnt, PI); idx = pool[vb]; L, _ = S.loglr(V[vb][1][idx], WS, PI); T = variants(L); me = int(np.flatnonzero(idx == ib)[0]); wd = V[vb][1][idx, 0]
            r = {"id": h[:2] + str(len(rows)), "A": xa[0][0], "A_words": int(cnt[0]), "B": vb, "B_words": wb, "markers": nm, "pool": int(len(idx))}
            lo_, hi_ = next(b for b in BANDS if b[0] <= wd[me] < b[1]); bm = (wd >= lo_) & (wd < hi_); bm[me] = False
            for k, t in T.items():
                r[k] = int((t > t[me]).sum()) + 1; r[k + "_tail"] = tail(t, wd, me); s2 = np.sort(t[bm])[-2:] if bm.sum() >= 2 else np.array([np.nan, np.nan]); r[k + "_me"] = float(t[me]); r[k + "_s1"] = float(s2[1]); r[k + "_s2"] = float(s2[0])   # true score, best and second-best stranger of the same band
            rows.append(r)
            if len(rows) % 50 == 0: print(f"   {len(rows)} stand-ins scored", flush=True)
        groups = {}
        for r in rows: groups.setdefault(f"{FAM[r['A']]}->{r['B']}", []).append(r); groups.setdefault("ALL mail pairs" if r["id"][0] == "e" else "ALL handle pairs", []).append(r)
        summ = {}
        for gname, m in sorted(groups.items(), key=lambda kv: (not kv[0].startswith("ALL"), -len(kv[1]))):
            if len(m) < 15: continue
            print(f"\n{gname}: {len(m)} hidden profiles | pool sizes {sorted({r['pool'] for r in m})} | hidden-profile words median {int(np.median([r['B_words'] for r in m]))}"); summ[gname] = {"n": len(m)}
            for k in VARS:
                x = np.array([r[k] for r in m]); f = np.array([r[k + "_tail"] for r in m]); summ[gname][k] = {"F50": float(np.median(f)), "top0.1%": float(np.mean(f <= .001)), "top1%": float(np.mean(f <= .01)), "top10%": float(np.mean(f <= .1))}
                print(f"     {k:8s} F50 (median tail share in the size band) {np.median(f):.4f} | in the best 0.1 %: {np.mean(f <= .001) * 100:4.1f} % | best 1 %: {np.mean(f <= .01) * 100:4.1f} % | best 10 %: {np.mean(f <= .1) * 100:4.1f} % | raw rank in its venue: median {int(np.median(x))}, rank 1 {np.mean(x == 1) * 100:4.1f} %, top 100 {np.mean(x <= 100) * 100:4.1f} %", flush=True)
            for lo, hi in ((800, 3000), (3000, 10000), (10000, 10 ** 9)):
                mm = [r for r in m if lo <= r["B_words"] < hi]
                if len(mm) >= 15: print(f"        hidden profile {lo}-{hi} words ({len(mm)}): F50 " + " | ".join(f"{k} {np.median([r[k + '_tail'] for r in mm]):.4f}" for k in VARS))
        # outlier test: when the true account is there, how far does it stand above the best stranger of its band - and how far apart are the two best strangers when it is not?
        print("\noutlier test (mail pairs): lead = score of the top account of the band minus the runner-up")
        for k in ("all", "capped", "neutral"):
            for lo, hi in ((800, 3000), (3000, 6000), (6000, 15000), (15000, 10 ** 9)):
                m = [r for r in rows if r["id"][0] == "e" and lo <= r["B_words"] < hi and r[k + "_s1"] == r[k + "_s1"]]
                if len(m) < 15: continue
                me = np.array([r[k + "_me"] for r in m]); s1 = np.array([r[k + "_s1"] for r in m]); s2 = np.array([r[k + "_s2"] for r in m]); null = s1 - s2; lead = me - s1; q = np.quantile(null, [.5, .9, .99])
                print(f"   {k:8s} hidden {lo}-{hi} words ({len(m)}): true account on top of its band {np.mean(lead > 0) * 100:4.1f} % | lead of strangers over runner-up (true account absent): median {q[0]:.2f}, 90 % {q[1]:.2f}, 99 % {q[2]:.2f} | true account leads by more than that 90 % point: {np.mean(lead > q[1]) * 100:4.1f} %, 99 % point: {np.mean(lead > q[2]) * 100:4.1f} % | median true score {np.median(me):.1f} vs best stranger {np.median(s1):.1f}", flush=True)
                summ.setdefault("outlier", {})[f"{k}:{lo}"] = {"n": len(m), "null_q50": float(q[0]), "null_q90": float(q[1]), "null_q99": float(q[2]), "power_q90": float(np.mean(lead > q[1])), "power_q99": float(np.mean(lead > q[2]))}
        S.RES.mkdir(parents=True, exist_ok=True); json.dump({"summary": summ, "rows": rows}, open(S.RES / "planted_rank.json", "w")); sys.exit()
    # apply: Satoshi's model, every variant, every venue; one row per key and archive family (the largest), his own keys left out
    TOP = int(sys.argv[2]) if len(sys.argv) > 2 else 60; WS, nm = model(satoshi_counts(), PI); print("markers with >= 4 observations in his text:", nm, flush=True); best = {}
    for v, (k, C) in V.items():
        if v in ("btalk", "named"): continue
        for i in np.flatnonzero(C[:, 0] >= 800):
            a = str(k[i])
            if a.lower().startswith("satoshi"): continue
            kk = (FAM.get(v, v) if FAM.get(v) in ("U", "L") else v, a)
            if kk not in best or C[i, 0] > best[kk][2]: best[kk] = (v, int(i), int(C[i, 0]))
    sel = {}
    for (_, a), (v, i, w) in best.items(): sel.setdefault(v, []).append(i)
    keys = []; ven = []; words = []; T = {}
    for v, ii in sel.items():
        m = np.array(sorted(ii)); k, C = V[v]; L, _ = S.loglr(C[m], WS, PI); t = variants(L); keys += [str(x) for x in k[m]]; ven += [v] * len(m); words.append(C[m, 0])
        for kk, x in t.items(): T.setdefault(kk, []).append(x)
    words = np.concatenate(words); T = {k: np.concatenate(x) for k, x in T.items()}; out = {}; Pv = {k: tail(t, words) for k, t in T.items()}; F = {}
    try: F = json.load(open(S.RES / "planted_rank.json"))["summary"]
    except Exception: pass
    print(f"authors ranked (>= 800 words, one row per key and archive family): {len(words)}")
    for k in VARS:
        o = np.argsort(Pv[k])[:TOP]; out[k] = [{"venue": ven[i], "author": keys[i], "words": int(words[i]), "tail": float(Pv[k][i]), **{kk: round(float(T[kk][i]), 2) for kk in T}} for i in o]
        print(f"\n{k}: best {TOP} by tail share within the size band" + "".join(f" | reading depth for half of the planted {g}: {int((Pv[k] <= d[k]['F50']).sum())} authors" for g, d in F.items() if g.startswith("ALL")))
        for r in out[k]: print(f"   {r['tail']:.2e} {r['venue']:8s} {r['author'][:40]:40s} words {r['words']:7d} | all {r['all']:6.2f} nospell {r['nospell']:6.2f} capped {r['capped']:6.2f} neutral {r['neutral']:6.2f} variety {r['variety']:6.2f}", flush=True)
    O = F.get("outlier", {}); va = np.array(ven); fam = np.array([FAM.get(x, x) for x in ven]); print("\noutlier test on his ranking: lead of the top account over the runner-up, per archive family and size band (compare with the 90 % / 99 % points of the planted test)")
    for k in ("all", "capped", "neutral"):
        for fm in ("U", "L", "nntp"):
            for lo, hi in ((800, 3000), (3000, 6000), (6000, 15000), (15000, 10 ** 9)):
                m = np.flatnonzero((fam == fm) & (words >= lo) & (words < hi))
                if len(m) < 50: continue
                o = m[np.argsort(-T[k][m])[:2]]; lead = float(T[k][o[0]] - T[k][o[1]]); q = O.get(f"{k}:{lo}", {})
                print(f"   {k:8s} {fm:4s} {lo}-{hi}: {len(m):7d} authors | top {keys[o[0]][:34]:34s} {T[k][o[0]]:6.2f} | runner-up {T[k][o[1]]:6.2f} | lead {lead:5.2f} | planted-test 90 % {q.get('null_q90', float('nan')):.2f}, 99 % {q.get('null_q99', float('nan')):.2f}, power at 90 % {q.get('power_q90', float('nan')) * 100:.0f} %{'  <-- OUTLIER' if q and lead > q['null_q90'] else ''}", flush=True)
    S.RES.mkdir(parents=True, exist_ok=True); json.dump(out, open(S.RES / "variant_rank.json", "w")); np.savez_compressed(S.RES / "variant_scores.npz", keys=np.array(keys, dtype=object), venue=np.array(ven, dtype=object), words=words, **T)
