"""Style views v4: GPU-hashed n-grams over two spelling- and vocabulary-independent token streams, one vector per ~1,000-word chunk.
  S (syntax)  : the 500 most widely used words are kept (contractions included); every other word becomes a shape class (suffix family x length bucket,
                proper-noun capital, number; -ise/-ize are one class); punctuation kept.  n-grams 1..3.
  L (layout)  : words reduced to case shape (w, Wc, WW, N), every punctuation mark and whitespace class (single space, double space, newline, blank line) kept.
                n-grams 1..5.  Captures spacing, comma/quote/dash/parenthesis habits and list formatting; reported separately because it is the controllable view.
CPU (all cores): tokenise once, map tokens to packed ids (memoised).  GPU: n-gram hashing, per-chunk counting, Hellinger transform, feature selection + scaling,
random projection to 1,536 dims per view.  Output per venue on the external drive: chunk vectors (float16 memmap), chunk -> slot index, slot table.
usage: python 141_views.py vocab            (500 most widely used words, from a sample of every venue)
       python 141_views.py stats            (feature selection + scaling from a sample)
       python 141_views.py embed VENUE [...]"""
import glob, json, os, re, sys, time
from pathlib import Path
import multiprocessing as mp
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; USB = Path("/mnt/usb/satoshis_data/claude_ml"); STORE = USB / "store"; VIEWS = Path(os.environ.get("VIEWS_DIR", "/dev/shm/sat_views"))     # small slot-level outputs live in RAM (USB writes are slow); copy to USB to persist
CHUNK = 1000; MAXCH = 32; DS, DL = 1 << 15, 1 << 13; DOUT = 1536; NSEL_S, NSEL_L = 12000, 4000
TOKRX = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?|\d[\d.,:]*\d|\d|\n[ \t]*\n\s*|\n|  +| |[^\sA-Za-z\d]")
PUNCT = list(".,;:?!()\"'-*_%$&/=+<>[]#@")
SUF = [("ing", 4), ("ed", 3), ("ly", 3), ("tion", 5), ("sion", 5), ("ment", 5), ("ness", 5), ("ity", 4), ("ance", 5), ("ence", 5), ("er", 3), ("est", 4), ("al", 3), ("ic", 3), ("ive", 4),
       ("ous", 4), ("able", 5), ("ible", 5), ("ful", 4), ("less", 5), ("s", 3)]
IZE = re.compile(r"(?:is|iz)(?:e|es|ed|ing|ation|ations)$")
VOCF = VIEWS / "vocab500.json"
_voc = None


def vocab():
    global _voc
    if _voc is None: _voc = {w: i for i, w in enumerate(json.load(open(VOCF)))}
    return _voc
def s_classes():
    cl = ["Cap", "NUM", "IZE"] + [f"{s}{b}" for s, _ in SUF for b in "SML"] + [f"X{b}" for b in "SML"] + ["POSS"]
    return cl
L_SYM = ["w", "Wc", "WW", "N", "SP", "DSP", "NL", "PARA", "o"] + PUNCT


WRAP = re.compile(r"([^\n]{52,})\n(?=\S)")


def unwrap(t):
    """undo hard line wrapping (e-mail / Usenet text is wrapped near 72 columns, forum text is not): a newline after a line of >= 52 characters that is
    followed by more text becomes a space, so the layout view sees the same thing for the same writer on both kinds of venue.  Short lines (lists, code,
    signatures) keep their newline."""
    return WRAP.sub(r"\1 ", t) if "\n" in t else t



class Packer(dict):
    """token -> packed int: bits 0-10 S id (not sentence-first), 11-21 S id (sentence-first), 22-27 L id, 28 is_word, 29 sentence end, 30 whitespace"""
    def __init__(self):
        V = vocab(); self.V = V; nv = len(V); cl = s_classes(); self.C = {c: nv + i for i, c in enumerate(cl)}; self.P = {p: nv + len(cl) + i for i, p in enumerate(PUNCT)}
        self.S_OTHER = nv + len(cl) + len(PUNCT); self.NS = self.S_OTHER + 1; self.L = {s: i for i, s in enumerate(L_SYM)}
    def shape(self, lo, first, cap):
        if cap and not first: return self.C["Cap"]
        if IZE.search(lo): return self.C["IZE"]
        b = "S" if len(lo) <= 4 else ("M" if len(lo) <= 7 else "L")
        for s, m in SUF:
            if len(lo) >= m and lo.endswith(s): return self.C[s + b]
        return self.C["X" + b]
    def __missing__(self, tok):
        c = tok[0]; L = self.L
        if c == " ": v = (L["DSP" if len(tok) > 1 else "SP"] << 22) | (1 << 30)
        elif c == "\n": v = (L["PARA" if len(tok) > 1 else "NL"] << 22) | (1 << 30)
        elif c.isdigit(): s = self.C["NUM"]; v = s | (s << 11) | (L["N"] << 22)
        elif c.isalpha():
            lo = tok.lower(); j = self.V.get(lo)
            if j is None and lo.endswith("'s"): s0 = s1 = self.C["POSS"]
            elif j is not None: s0 = s1 = j
            else: s0 = self.shape(lo, False, c.isupper()); s1 = self.shape(lo, True, c.isupper())
            l = L["WW"] if (len(tok) > 1 and tok.isupper()) else (L["Wc"] if c.isupper() else L["w"])
            v = s0 | (s1 << 11) | (l << 22) | (1 << 28)
        else:
            s = self.P.get(c, self.S_OTHER); v = s | (s << 11) | (L.get(c, L["o"]) << 22)
            if c in ".?!": v |= 1 << 29
        if len(self) < 250_000: self[tok] = v                    # small memo: frequent tokens are cached early; a 4M-entry dict cost ~1 GB per worker
        return v
_P = None; _TAB = (None, None)


def tokenise_part(args):
    """one Parquet part -> packed token arrays for all its slots, chunk boundaries, slot table"""
    global _P
    f, venue, keep_mod, r0, nr = args
    if _P is None: _P = Packer()
    global _TAB
    if _TAB[0] != f:                                              # one Arrow table per worker at a time; jobs of a part arrive consecutively (chunksize)
        import pyarrow as pa, pyarrow.parquet as pq
        _TAB = (None, None); pa.default_memory_pool().release_unused(); _TAB = (f, pq.read_table(f, columns=["author", "era", "n_words", "docs"]))
    t = _TAB[1].slice(r0, nr).to_pydict(); toks = []; slot_len = []; meta = []
    fa = TOKRX.findall
    for a, e, nw, docs in zip(t["author"], t["era"], t["n_words"], t["docs"]):
        if keep_mod and (hash(a) % keep_mod): continue
        n0 = len(toks)
        for d in docs: toks.extend(fa(unwrap(d))); toks.append("\n\n")
        slot_len.append(len(toks) - n0); meta.append((a, e, nw))
    if not toks: return venue, [], None, None, None, None
    P = np.fromiter(map(_P.__getitem__, toks), np.int64, len(toks)); del toks
    slot = np.repeat(np.arange(len(slot_len)), slot_len)
    isw = (P >> 28) & 1; cw = np.cumsum(isw); start = np.concatenate([[0], np.cumsum(slot_len)[:-1]]); base = np.concatenate([[0], cw])[start]
    wslot = cw - base[slot]                                         # running word count inside the slot
    tot = np.bincount(slot, weights=isw, minlength=len(slot_len)).astype(np.int64); nfull = np.maximum(tot // CHUNK, 1)
    ch_in = np.minimum((wslot - isw) // CHUNK, nfull[slot] - 1)       # chunk index inside slot; the tail joins the last full chunk
    ok = ch_in < MAXCH                                              # at most MAXCH chunks per slot
    P, slot, ch_in = P[ok], slot[ok], ch_in[ok]
    off = np.concatenate([[0], np.cumsum(np.minimum(nfull, MAXCH))[:-1]]); chunk = (off[slot] + ch_in).astype(np.int32)
    ws = ((P >> 30) & 1).astype(bool); send = ((P >> 29) & 1).astype(bool)
    prev_send = np.empty(len(P), bool); prev_send[0] = True; prev_send[1:] = send[:-1] | ((P[:-1] >> 22) & 63 == 7)   # after . ? ! or a blank line
    lid = ((P >> 22) & 63).astype(np.int16)
    nz = ~ws; Pn = P[nz]; ps = np.empty(len(Pn), bool);
    # sentence-first for the S stream: previous non-whitespace token ended a sentence, or a blank line precedes
    idx = np.flatnonzero(nz); prevtok_send = np.empty(len(P), bool); prevtok_send[0] = True
    last_send = np.maximum.accumulate(np.where(send | ((lid == 7)), np.arange(len(P)), -1)); last_nz = np.maximum.accumulate(np.where(nz, np.arange(len(P)), -1))
    prev_nz = np.empty(len(P), np.int64); prev_nz[0] = -1; prev_nz[1:] = last_nz[:-1]; prev_s = np.empty(len(P), np.int64); prev_s[0] = 0; prev_s[1:] = last_send[:-1]
    first = (prev_s >= prev_nz)[idx]
    sid = np.where(first, (Pn >> 11) & 2047, Pn & 2047).astype(np.int16)
    nch = int(np.minimum(nfull, MAXCH).sum()); words_per_chunk = np.bincount(chunk, weights=((P >> 28) & 1), minlength=nch).astype(np.int32)
    slot_of_chunk = np.repeat(np.arange(len(slot_len)), np.minimum(nfull, MAXCH)).astype(np.int32)
    return venue, meta, (sid, chunk[idx]), (lid, chunk), words_per_chunk, slot_of_chunk


TS, TL, MINCH_TOK = 6000, 9000, 5


def tokens_part(args):
    """token-id matrices for the neural encoder: first TS S-tokens and TL L-tokens of every slot with >= MINCH_TOK chunks (padded)"""
    r = tokenise_part(args); venue, meta = r[0], r[1]
    if not meta: return venue, [], None, None
    (sid, sch), (lid, lch), wpc, soc = r[2], r[3], r[4], r[5]
    ns = len(meta); nch = np.bincount(soc, minlength=ns); keep = np.flatnonzero(nch >= MINCH_TOK)
    if not len(keep): return venue, [], None, None
    out = []
    for ids, ch, T, pad, dt in ((sid, sch, TS, _P.NS, np.int16), (lid, lch, TL, len(L_SYM), np.int8)):
        sl = soc[ch]; start = np.searchsorted(sl, np.arange(ns)); pos = np.arange(len(sl)) - start[sl]
        M = np.full((ns, T), pad, dt); ok = pos < T; M[sl[ok], pos[ok]] = ids[ok]; out.append(M[keep])
    return venue, [meta[i] for i in keep], out[0], out[1]


# ---------------- GPU side ----------------
def gpu_counts(ids, chunk, nch, D, nmax, alpha, dev):
    """hashed n-gram counts per chunk: (nch, D) float32.  Unigrams are exact (first `alpha` columns), longer n-grams hashed into the rest."""
    import torch
    a = torch.from_numpy(ids.astype(np.int64)).to(dev); c = torch.from_numpy(chunk.astype(np.int64)).to(dev)
    out = torch.zeros(nch * D, dtype=torch.float32, device=dev); one = torch.ones(1, device=dev)
    out.index_add_(0, c * D + a, one.expand(len(a)))
    k = a.clone(); span = D - alpha
    for n in range(2, nmax + 1):
        k = k[:-1] * 1_000_003 + a[n - 1:] + n * 7919
        same = c[: len(k)] == c[n - 1:]
        h = ((k * -7046029254386353131) >> 20) % span
        idx = (c[: len(k)] * D + alpha + h)[same]
        out.index_add_(0, idx, one.expand(len(idx)))
    return out.view(nch, D)


def feature_batch(res, dev, NSid):
    import torch
    venue, meta, (sid, sch), (lid, lch), wpc, soc = res; nch = len(wpc); outs = []
    B = 768
    for b0 in range(0, nch, B):
        b1 = min(b0 + B, nch); m = (sch >= b0) & (sch < b1); S = gpu_counts(sid[m], sch[m] - b0, b1 - b0, DS, 3, NSid, dev)
        m = (lch >= b0) & (lch < b1); L = gpu_counts(lid[m], lch[m] - b0, b1 - b0, DL, 5, len(L_SYM), dev)
        outs.append((torch.sqrt(S / S.sum(1, keepdim=True).clamp(min=1)), torch.sqrt(L / L.sum(1, keepdim=True).clamp(min=1))))   # Hellinger
    return outs


SLOTS_PER_JOB = 80; NWORK = int(os.environ.get("NWORK", "10"))


def parts(venues, keep_mod=0):
    import pyarrow.parquet as pq
    jobs = []
    for v in venues:
        for f in sorted(glob.glob(str(STORE / v / "*.parquet"))):
            n = pq.ParquetFile(f).metadata.num_rows
            jobs += [(f, v, keep_mod, r0, SLOTS_PER_JOB) for r0 in range(0, n, SLOTS_PER_JOB)]
    return jobs


if __name__ == "__main__":
    mode = sys.argv[1]; VIEWS.mkdir(parents=True, exist_ok=True); t0 = time.time()
    if mode == "vocab":
        import pyarrow.parquet as pq
        from collections import Counter
        df = Counter(); n = 0
        for v in sorted(os.listdir(STORE)):
            for f in sorted(glob.glob(str(STORE / v / "*.parquet")))[:3]:
                for docs in pq.read_table(f, columns=["docs"]).to_pydict()["docs"][:400]:
                    df.update(set(re.findall(r"[a-z]+(?:'[a-z]+)?", " ".join(docs)[:60000].lower()))); n += 1
        words = [w for w, c in df.most_common(500)]; json.dump(words, open(VOCF, "w"))
        print("slots sampled", n, "| kept 500 most widely used words; least common of them:", words[-12:], "| contractions:", [w for w in words if "'" in w][:20])
    elif mode == "tokens":
        for v in (sys.argv[2:] or sorted(os.listdir(STORE))):
            tv = time.time(); meta = []; SM = []; LM = []
            with mp.Pool(NWORK, maxtasksperchild=400) as pool:
                for _, m, S, L in pool.imap_unordered(tokens_part, parts([v]), chunksize=12):
                    if m: meta += m; SM.append(S); LM.append(L)
            od = VIEWS / v; od.mkdir(exist_ok=True); np.save(od / "tok_S.npy", np.concatenate(SM)); np.save(od / "tok_L.npy", np.concatenate(LM)); json.dump(meta, open(od / "tok_slots.json", "w"))
            print(f"{v}: token matrices for {len(meta)} slots in {time.time() - tv:.0f}s", flush=True)
    elif mode in ("stats", "embed"):
        import torch
        sys.path.insert(0, str(Path(__file__).parent)); import gpu_pick
        dev = gpu_pick.pick(2500); venues = sys.argv[2:] or sorted(os.listdir(STORE)); NSid = Packer().NS
        assert NSid <= 2047 and NSid < DS
        if mode == "stats":
            # sample ~ every 12th author: per-feature mean/variance and author F-ratio -> selected columns + scaling
            sums = {k: [torch.zeros(D, device=dev, dtype=torch.float64) for _ in range(4)] for k, D in (("S", DS), ("L", DL))}; nchunks = nslots = 0
            with mp.Pool(NWORK, maxtasksperchild=400) as pool:
                for res in pool.imap_unordered(tokenise_part, parts(venues, 12), chunksize=12):
                    if not res[1]: continue
                    soc = torch.from_numpy(res[5].astype(np.int64)).to(dev); ns = len(res[1]); b0 = 0
                    for S, L in feature_batch(res, dev, NSid):
                        sb = soc[b0:b0 + len(S)]; b0 += len(S)
                        for k, X in (("S", S), ("L", L)):
                            X = X.double(); sums[k][0] += X.sum(0); sums[k][1] += (X * X).sum(0)
                            M = torch.zeros(ns, X.shape[1], device=dev, dtype=torch.float64).index_add_(0, sb, X); cnt = torch.bincount(sb, minlength=ns).double().clamp(min=1)
                            sums[k][2] += (M * M / cnt[:, None]).sum(0)                                   # sum over slots of n * mean^2 (slots split across batches: slight underestimate)
                        nchunks += len(S)
                    nslots += ns
            st = {}
            for k, nsel in (("S", NSEL_S), ("L", NSEL_L)):
                s1, s2, sb2, _ = sums[k]; mu = s1 / nchunks; tot = s2 / nchunks - mu * mu; between = sb2 / nchunks - mu * mu; within = (tot - between).clamp(min=1e-12)
                F = (between / within) * (mu > 2e-4)                                                       # ignore columns that are almost always empty
                sel = torch.argsort(-F)[:nsel]; sd = torch.sqrt(within[sel])
                st[k] = {"sel": sel.cpu().numpy(), "mu": mu[sel].float().cpu().numpy(), "scale": (1.0 / (sd + sd.median())).float().cpu().numpy(), "F": F[sel].float().cpu().numpy()}
                print(k, "chunks", nchunks, "slots", nslots, "| F-ratio of selected: max %.2f median %.3f min %.4f" % (float(F[sel][0]), float(F[sel].median()), float(F[sel][-1])), flush=True)
            g = torch.Generator(device="cpu").manual_seed(1)
            np.savez(VIEWS / "stats.npz", S_sel=st["S"]["sel"], S_mu=st["S"]["mu"], S_scale=st["S"]["scale"], L_sel=st["L"]["sel"], L_mu=st["L"]["mu"], L_scale=st["L"]["scale"],
                     S_R=(torch.randn(NSEL_S, DOUT, generator=g) / DOUT ** 0.5).numpy().astype(np.float16), L_R=(torch.randn(NSEL_L, DOUT, generator=g) / DOUT ** 0.5).numpy().astype(np.float16))
        else:
            z = np.load(VIEWS / "stats.npz"); T = {k: {n: torch.from_numpy(z[f"{k}_{n}"]).to(dev) for n in ("sel", "mu", "scale")} for k in "SL"}
            R = {k: torch.from_numpy(z[f"{k}_R"].astype(np.float32)).to(dev) for k in "SL"}
            for v in venues:
                # no chunk vectors are stored (the USB drive is slow): slot sums and the chunk-noise scatter are accumulated on the GPU
                tv = time.time(); od = VIEWS / v; od.mkdir(exist_ok=True); meta = []; nch_all = []; nslots = 0; nchunks = 0
                SS = {k: [] for k in "SL"}; XX = {k: torch.zeros(DOUT, DOUT, device=dev, dtype=torch.float64) for k in "SL"}
                with mp.Pool(NWORK, maxtasksperchild=400) as pool:
                    for res in pool.imap_unordered(tokenise_part, parts([v]), chunksize=12):
                        if not res[1]: continue
                        ns = len(res[1]); soc = torch.from_numpy(res[5].astype(np.int64)).to(dev); acc = {k: torch.zeros(ns, DOUT, device=dev) for k in "SL"}; b0 = 0
                        for S, L in feature_batch(res, dev, NSid):
                            sb = soc[b0:b0 + len(S)]; b0 += len(S)
                            for k, X in (("S", S), ("L", L)):
                                Y = ((X[:, T[k]["sel"]] - T[k]["mu"]) * T[k]["scale"]) @ R[k]; acc[k].index_add_(0, sb, Y); XX[k] += (Y.T @ Y).double()
                        cnt = torch.bincount(soc, minlength=ns).float()
                        for k in "SL": SS[k].append((acc[k] / cnt[:, None]).cpu())
                        meta += res[1]; nch_all.append(cnt.cpu().numpy().astype(np.int32)); nslots += ns; nchunks += len(soc)
                n = np.concatenate(nch_all); nt = torch.from_numpy(n).to(dev).double()
                for k in "SL":
                    M = torch.cat(SS[k]); Md = M.to(dev).double(); E = (XX[k] - (Md * nt[:, None]).T @ Md) / max(nchunks - nslots, 1)      # chunk scatter around slot means
                    np.save(od / f"{k}_slot.npy", M.numpy().astype(np.float16)); np.save(od / f"{k}_E.npy", E.float().cpu().numpy()); del Md
                np.save(od / "n_chunks.npy", n); json.dump(meta, open(od / "slots.json", "w"))
                print(f"{v}: slots {nslots} chunks {nchunks} in {time.time() - tv:.0f}s", flush=True)
    print(f"{mode} done in {time.time() - t0:.0f}s", flush=True)
