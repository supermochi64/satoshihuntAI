"""Wide screen that works on SMALL samples: every author of any size (from ~150 words), not only the >= 800-word authors of the text store.

Why: the verifier needs ~5,000 words and the store drops authors under 800; a person who wrote little in public was never in any pool.  The fixed small choices
(double space after a full stop, e-mail, -our, no list comma, the hybrid British/American marker set of 162) are countable in a few hundred words.

  feats VENUE...  : per author, text before Nov 2008 (all years for 'so'), from the ingest shards (every document, no word minimum): counts of both sides of each
                    either/or marker + topic counters (time-stamping, proof-of-work, digital cash, cryptography, P2P, Windows C++, money, poker)   -> cache/small/<venue>.npz
  score           : per marker j  LR_j = [0.9 * Binom(a | a+b, p_satoshi_j) + 0.1 * H0] / H0,   H0 = population mixture over three author types (A-side 0.95, mixed 0.5,
                    B-side 0.05) with shares estimated from authors with >= 6 uses.  Sum of log LR over markers = habit score; it grows only with observed evidence, so
                    a 300-word author is not penalised for silence.  Calibration: Satoshi's own text cut into samples of 300 / 1,000 / 3,000 words (true-match scores)
                    against the population in the same size band (stranger scores).  Output: ranked lists per size band, with topic counters.
usage: python 163_small_screen.py feats slashdot hn lists lists2 usenet2 crypto so   |   python 163_small_screen.py score"""
import glob, gzip, importlib.util, json, math, os, re, sys, time
from collections import defaultdict
from pathlib import Path
import multiprocessing as mp
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "analysis/cache/small"; RES = ROOT / "analysis/results/small_screen"
SH = {"misc": __import__('os').path.expanduser('~') + "/satoshis_ssd/store_tmp", "usenet3": __import__('os').path.expanduser('~') + "/satoshis_ssd/store_tmp", "nntp": __import__('os').path.expanduser('~') + "/satoshis_ssd/store_tmp", "slashdot": "/mnt/usb/satoshis_data/claude_ml/store_tmp", "hn": "/mnt/usb/satoshis_data/claude_ml/store_tmp", "lists": "/mnt/usb/satoshis_data/claude_ml/store_tmp", "so": __import__('os').path.expanduser('~') + "/satoshis_ssd/store_tmp",
      "crypto": __import__('os').path.expanduser('~') + "/satoshis_ssd/store_tmp", "lists2": "/dev/shm/store_tmp", "usenet2": "/dev/shm/store_tmp", "reddit2": "/dev/shm/store_tmp", "usenet": __import__('os').path.expanduser('~') + "/satoshis_ssd/store_tmp", "reddit": __import__('os').path.expanduser('~') + "/satoshis_ssd/store_tmp"}
sp = importlib.util.spec_from_file_location("v162", Path(__file__).parent / "162_variety_markers.py"); V = importlib.util.module_from_spec(sp); sys.modules["v162"] = V; sp.loader.exec_module(V)
OUR = "colou?r|favou?r|behaviou?r|honou?r|neighbou?r|labou?r|flavou?r|humou?r|rumou?r|harbou?r|endeavou?r"
EXTRA = [("double space after a sentence : single", r"[a-z][.?!]  (?=[A-Z])", r"[a-z][.?!] (?=[A-Z])", 0), ("e-mail : email", r"\be-mails?\b", r"\bemails?\b", re.I),
         ("-our : -or", r"\b(?:colour|favour|behaviour|honour|neighbour|labour|flavour|humour|rumour|harbour|endeavour)\w*", r"\b(?:color|favor|behavior|honor|neighbor|labor|flavor|humor|rumor|harbor|endeavor)\w*", re.I),
         ("grey : gray", r"\bgrey\b", r"\bgray\b", re.I), ("no list comma : list comma", r"\b\w+, \w+ (?:and|or) \w+", r"\b\w+, \w+, (?:and|or) \w+", re.I), ("' -- ' : ' - '", r" -- ", r" - ", 0), ("e.g. : eg", r"\be\.g\.", r"\beg\b[,:]? ", re.I),
         ("OK : Ok / ok / okay", r"\bOK\b", r"\b(?:Ok|ok|okay|Okay)\b", 0), ("anyway : anyways", r"\banyway\b", r"\banyways\b", re.I), ("But, sentence-initial : However,", r"(?:^|[.?!]\s+)But\b", r"(?:^|[.?!]\s+)However\b", re.M),
         ("can't : cannot", r"\bcan't\b", r"\bcannot\b", re.I), ("it's : it is", r"\bit's\b", r"\bit is\b", re.I), ("I'm : I am", r"\bI'm\b", r"\bI am\b", 0), ("which : that (after comma-less noun)", r"\b\w+ which\b", r"\b\w+ that\b", re.I),
         ("percent sign : percent", r"\d ?%", r"\d (?:percent|per cent)\b", re.I), ("a lot : lots", r"\ba lot\b", r"\blots\b", re.I), ("though : although", r"\bthough\b", r"\balthough\b", re.I), ("since : because", r"\bsince\b", r"\bbecause\b", re.I),
         ("need to : have to", r"\bneed to\b", r"\bhave to\b", re.I), ("so that : in order to", r"\bso that\b", r"\bin order to\b", re.I), ("ie / i.e. : that is", r"\bi\.e\.|\bie\b", r"\bthat is,", re.I)]
PAIRS = [(n, a, b) for n, a, b in V.PAIRS] + [(n, a, b) for n, a, b, _ in EXTRA]; RX = list(V.RX) + [(re.compile(a, f), re.compile(b, f)) for _, a, b, f in EXTRA]; NP = len(PAIRS)
TOPICS = [("time-stamping", r"time-?stamp(?:ing|ed|s)?\b.{0,40}(?:server|service|authorit|document|hash|notar)|hash chain|linked time|merkle|stornetta|\bnotariz|\bnotaris"), ("proof-of-work", r"proof.of.work|hashcash|client puzzle|partial hash collision|hash collision"),
          ("digital cash", r"e-?cash\b|digital (?:cash|money|currenc)|e-?gold\b|micropayment|double.spen|chaum|b-money|bit ?gold|electronic (?:cash|money|currenc)"), ("cryptography", r"SHA-?(?:1|256)\b|ECDSA|elliptic curve|public.key|digital signature|private key|\bRSA\b|\bPGP\b|\bGPG\b"),
          ("p2p", r"peer.to.peer|\bP2P\b|gnutella|bittorrent|freenet|\bDHT\b|napster|emule|kademlia"), ("windows c++", r"MSVC|Visual C\+\+|VC\+\+|\bVC6\b|\bMFC\b|Win32|wxWidgets|wxWindows|MinGW|WinAPI|\bDLL\b|std::|\bSTL\b|\bboost::|Visual Studio"),
          ("money", r"inflation|gold standard|\bfiat\b|central bank|money supply|federal reserve|fractional reserve|debas"), ("poker", r"\bpoker\b|texas hold")]
TX = [re.compile(t, re.I) for _, t in TOPICS]; K = 1 + 2 * NP + len(TOPICS)


def count(text):
    return [len(text.split())] + [x for a, b in RX for x in (len(a.findall(text)), len(b.findall(text)))] + [len(r.findall(text)) for r in TX]


def shard(args):
    venue, f = args; A = defaultdict(list); lim = 201212 if venue in ("so", "reddit", "reddit2") else 200810
    with gzip.open(f, "rt", encoding="utf-8", errors="replace") as fh:
        for l in fh:
            try: a, ym, t = json.loads(l)[:3]
            except Exception: continue
            if ym <= lim: A[a].append(t)
    keys = []; rows = []
    for a, ts in A.items():
        seen = set(); u = [t for t in ts if not (t[:200] in seen or seen.add(t[:200]))]; text = "\n\n".join(u)[:600_000]; c = count(text)
        if c[0] >= 120: keys.append(a); rows.append(c)
    return venue, keys, np.array(rows, np.int32).reshape(-1, K)


def satoshi_text():
    t = []
    for f, k in (("corpus/satoshi/emails.jsonl", "clean"), ("corpus/satoshi/forum_posts.jsonl", "clean")):
        for l in open(ROOT / f): t.append(json.loads(l).get(k) or "")
    return t


def lgam(x):
    from scipy.special import gammaln
    return gammaln(x)


GRID = np.arange(0.025, 1.0, 0.05)                                                  # 20 possible "true rates" of an author for one marker


def loglr(C, WS, PI):
    """C (N, K) counts; WS (NP, 20) Satoshi's rate as a distribution over GRID (Beta posterior of his own counts); PI (NP, 20) distribution of author rates in the
    population.  LR_j = sum_k WS_jk Binom(a | r_k) / sum_k PI_jk Binom(a | r_k): bounded by max_k WS/PI however many observations the author has, and 1 when he has none."""
    import torch
    dev = "cuda" if torch.cuda.is_available() else "cpu"; g = torch.tensor(GRID, dtype=torch.float64, device=dev); lg, l1 = g.log(), (1 - g).log(); ws = torch.tensor(WS, dtype=torch.float64, device=dev); pi = torch.tensor(PI, dtype=torch.float64, device=dev); out = []
    for s in range(0, len(C), 100_000):                                              # blocks on the GPU: the full (N, NP, 20) array is 13 GB for 1.6 M authors
        c = torch.tensor(np.ascontiguousarray(C[s:s + 100_000, 1:1 + 2 * NP]), dtype=torch.float64, device=dev); lk = c[:, 0::2, None] * lg + c[:, 1::2, None] * l1; e = (lk - lk.max(2, keepdim=True).values).exp()
        out.append(((e * ws).sum(2).log() - (e * pi).sum(2).log()).float().cpu().numpy())
    L = np.concatenate(out) if out else np.zeros((0, NP), np.float32); return L, L.sum(1, dtype=np.float64)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True); RES.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "feats":
        for v in sys.argv[2:]:
            t0 = time.time(); fs = sorted(glob.glob(f"{SH[v]}/{v}/shard-*.jsonl.gz")); keys = []; rows = []
            with mp.Pool(int(os.environ.get("NPROC", "10"))) as pool:
                for _, k, r in pool.imap_unordered(shard, [(v, f) for f in fs]): keys += k; rows.append(r)
            C = np.concatenate(rows) if rows else np.zeros((0, K), np.int32); np.savez_compressed(OUT / f"{v}.npz", keys=np.array(keys, dtype=object), C=C); print(f"{v}: {len(keys)} authors with >= 120 words ({int((C[:, 0] < 800).sum())} under 800) in {time.time() - t0:.0f}s", flush=True)
        sys.exit()
    # ---------------- score  (Satoshi's sentence spacing is taken from his e-mails only: the forum copies have collapsed spaces)
    rng = np.random.default_rng(0); docs = satoshi_text(); S = np.array(count("\n\n".join(docs))); sa = S[1:1 + 2 * NP:2].copy(); sb = S[2:2 + 2 * NP:2].copy(); jd = [n for n, *_ in PAIRS].index("double space after a sentence : single"); Se = np.array(count("\n\n".join(json.loads(l).get("clean") or "" for l in open(ROOT / "corpus/satoshi/emails.jsonl")))); sa[jd] = Se[1 + 2 * jd]; sb[jd] = Se[2 + 2 * jd]; p = (sa + 0.5) / (sa + sb + 1.0); use = (sa + sb) >= 4
    keys = []; ven = []; Cs = []
    for f in sorted(glob.glob(str(OUT / "*.npz"))):
        z = np.load(f, allow_pickle=True); keys += list(z["keys"]); ven += [Path(f).stem] * len(z["keys"]); Cs.append(z["C"])
    C = np.concatenate(Cs); ven = np.array(ven); keys = np.array(keys, dtype=object); a = C[:, 1:1 + 2 * NP:2]; b = C[:, 2:2 + 2 * NP:2]; t = a + b; fr = a / np.maximum(t, 1); PI = np.zeros((NP, len(GRID))); WS = np.zeros((NP, len(GRID))); PI3 = np.zeros((NP, 3))
    for j in range(NP):
        m = t[:, j] >= 10; x = fr[m, j]; PI[j] = np.histogram(x, np.linspace(0, 1, len(GRID) + 1))[0] + 2.0; PI3[j] = [(x > 0.75).mean(), ((x >= 0.25) & (x <= 0.75)).mean(), (x < 0.25).mean()]
        WS[j] = np.exp(sa[j] * np.log(GRID) + sb[j] * np.log(1 - GRID)); WS[j] = WS[j] / WS[j].sum() * 0.9 + 0.1 / len(GRID)
    PI /= PI.sum(1, keepdims=True); WS = np.where(use[:, None], WS, PI); p_ = p; PIu = PI; p = WS                                                    # unused markers: same distribution on both sides -> log LR 0
    L, tot = loglr(C, WS, PI); PI = PI3; p = p_; print(f"authors {len(keys)} | markers used {int(use.sum())} of {NP} | by venue {dict(zip(*np.unique(ven, return_counts=True)))}", flush=True)
    print("\nSatoshi's own rates and how common his side is among authors (share of A-side / mixed / B-side authors):")
    for j in np.argsort(-np.abs(np.log(p / (1 - p)))):
        if use[j]: print(f"   {PAIRS[j][0][:48]:48s} {int(sa[j]):4d} : {int(sb[j]):<4d} p {p[j]:.2f} | population {PI[j][0]:.2f} / {PI[j][1]:.2f} / {PI[j][2]:.2f}")
    # calibration: Satoshi's own text in samples of n words (documents shuffled), and people with >= 30,000 words as references for a general check is left to the verifier
    order = rng.permutation(len(docs)); words = " \n\n ".join(docs[i] for i in order).split(" "); bands = [(150, 400, 300), (400, 1500, 1000), (1500, 5000, 3000), (5000, 10 ** 9, 8000)]; cal = {}
    for lo, hi, n in bands:
        samp = np.array([count(" ".join(words[s:s + n])) for s in range(0, len(words) - n, max(n // 2, 150))][:300]); _, ts = loglr(samp, WS, PIu); m = (C[:, 0] >= lo) & (C[:, 0] < hi); h0 = tot[m]
        thr = float(np.quantile(ts, 0.25)); cal[(lo, hi)] = (ts, thr); print(f"\nsize band {lo}-{hi} words: {int(m.sum())} authors | stranger score median {np.median(h0):.2f}, 99th pct {np.quantile(h0, .99):.2f}, 99.9th {np.quantile(h0, .999):.2f}, max {h0.max():.2f} | Satoshi's own {n}-word samples: q10 {np.quantile(ts, .1):.2f}, q25 {thr:.2f}, median {np.median(ts):.2f} | strangers at or above his q25: {int((h0 >= thr).sum())} ({(h0 >= thr).mean() * 100:.3f} %), above his median: {int((h0 >= np.median(ts)).sum())}", flush=True)
    if os.environ.get("EXTRA_DOCS"):                                 # EXTRA_DOCS=file.json {name: text or [texts]}: score extra samples (e.g. all addresses of one lead merged) with the same model
        for name, tx in json.load(open(os.environ["EXTRA_DOCS"])).items():
            c = np.array(count(tx if isinstance(tx, str) else "\n\n".join(tx)))[None]; Lx, tx_ = loglr(c, WS, PIu); band = next((lo, hi, n) for lo, hi, n in bands if lo <= c[0, 0] < hi); ts, thr = cal[band[:2]]; m = (C[:, 0] >= band[0]) & (C[:, 0] < band[1])
            print(f"\nEXTRA {name}: words {int(c[0, 0])} | habit score {tx_[0]:.2f} | strangers of this size at or above: {int((tot[m] >= tx_[0]).sum())} of {int(m.sum())} | above {float((ts <= tx_[0]).mean()) * 100:.0f} % of Satoshi's own samples of {band[2]} words (his q10 {np.quantile(ts, .1):.2f}, median {np.median(ts):.2f})")
            for j in np.argsort(-np.abs(Lx[0])):
                if abs(Lx[0, j]) >= 0.15: print(f"      {PAIRS[j][0][:46]:46s} lead {int(c[0, 1 + 2 * j]):3d} : {int(c[0, 2 + 2 * j]):<3d} | Satoshi {int(sa[j]):3d} : {int(sb[j]):<3d} | log LR {Lx[0, j]:+.2f}")
    T0 = 1 + 2 * NP; out = []
    for lo, hi, n in bands:
        ts, thr = cal[(lo, hi)]; m = np.flatnonzero((C[:, 0] >= lo) & (C[:, 0] < hi)); o = m[np.argsort(-tot[m])][:400]
        for i in o: out.append({"band": f"{lo}-{hi}", "venue": str(ven[i]), "author": str(keys[i]), "words": int(C[i, 0]), "habit_loglr": round(float(tot[i]), 2), "pct_of_satoshi_samples_below": round(float((ts <= tot[i]).mean()), 3), "topics": {TOPICS[k][0]: int(C[i, T0 + k]) for k in range(len(TOPICS)) if C[i, T0 + k]},
                                "top_markers": [(PAIRS[j][0], int(a[i, j]), int(b[i, j]), round(float(L[i, j]), 2)) for j in np.argsort(-L[i])[:5]], "against": [(PAIRS[j][0], int(a[i, j]), int(b[i, j]), round(float(L[i, j]), 2)) for j in np.argsort(L[i])[:3] if L[i, j] < -0.3]})
    json.dump(out, open(RES / "ranking.json", "w"), indent=1); np.savez_compressed(RES / "scores.npz", keys=keys, venue=ven, words=C[:, 0], score=tot.astype(np.float32), topics=C[:, T0:])
    know = C[:, T0] + C[:, T0 + 1] + C[:, T0 + 2]; print("\nauthors who mention time-stamping / proof-of-work / digital cash at least twice AND reach Satoshi's lower-quartile habit score for their size:")
    for lo, hi, n in bands:
        ts, thr = cal[(lo, hi)]; m = np.flatnonzero((C[:, 0] >= lo) & (C[:, 0] < hi) & (know >= 2) & (tot >= thr))
        for i in m[np.argsort(-tot[m])][:25]: print(f"   [{lo}-{hi}] {ven[i]:8s} {str(keys[i])[:44]:44s} words {int(C[i, 0]):6d} score {tot[i]:6.2f} | " + ", ".join(f"{TOPICS[k][0]} {int(C[i, T0 + k])}" for k in range(len(TOPICS)) if C[i, T0 + k]), flush=True)
