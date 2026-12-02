"""Prose-verifier upgrade, part 2: LUAR author embeddings, re-implemented locally (no remote code), on four input variants.  (27 Nov 2026)
LUAR (Rivera-Soto et al., EMNLP 2021; models rrivera1849/LUAR-MUD and LUAR-CRUD, trained on Reddit).  The downloaded repositories are treated as untrusted:
their model.py was READ, not run.  What it does, re-implemented here with the stock transformers RobertaModel (built from the config dict, no auto_map):
   every document (= "comment") of an episode -> 6-layer RoBERTa -> mean over its tokens (attention mask) -> 768-d
   episode: parameter-free softmax self-attention across the documents (scores = c c' / sqrt(768)) -> max over documents -> Linear(768 -> 512)
Only model.safetensors is loaded (strict key check); the tokenizer is the repository's tokenizer.json read by the Rust `tokenizers` library (data only).
Profiles: every row of the production backend (backend_minch5.pt, 179,693 author-era slots), plus the 2,041 advx passages (EBG + Riddell-Juola).  From each
slot K documents are drawn (seeded by venue/author/era, identical for every variant), one window of up to W words per document (a second pass takes more
windows from long documents when there are fewer than K documents).  Input variants of the same windows:
   raw       hard line wraps undone (as 141 does), otherwise as written
   canon     spelling / whitespace canonicalised: UK/US variants -> one form (-ise/-yse/-our/-tre/-ogue/-ll-, defence, grey, whilst, learnt, e-mail ...),
             typographic quotes / dashes / ellipses -> ASCII, every whitespace run -> one space, lone i -> I
   canon_ne  canon + capitalised non-initial words, acronyms, numbers, URLs, addresses, code-like tokens -> <mask>   (names / topic entities removed)
   canon_cw  canon + every word outside the S view's 500 most widely used words -> <mask>                          (content words removed)
Output ($PU_DIR/luar/): {model}_{variant}.npy (float16, rows aligned with the backend), {model}_{variant}_advx.npy, keys.json, done mask (resumable).
usage (box; PYTHONPATH=<usb libs>):
  python 266_luar_embed.py selftest MODEL                  strict load, tokenizer check, one forward, throughput
  python 266_luar_embed.py embed MODEL VARIANTS [WHICH]    VARIANTS comma list; WHICH = advx | core | b3 | all (see subset(); runs are incremental)
  python 266_luar_embed.py show TEXT                       print the four variants of a text (sanity check of the transforms)"""
import glob, json, math, os, random, re, sys, time, zlib
from pathlib import Path
import multiprocessing as mp
import numpy as np
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
MODELS = Path("/mnt/usb/satoshis_data/claude_ml/untrusted_models"); STORE = Path("/mnt/usb/satoshis_data/claude_ml/store")
VIEWS = Path(os.environ.get("VIEWS_DIR", os.path.expanduser("~/satoshis_ssd/sat_views"))); PU = Path(os.environ.get("PU_DIR", os.path.expanduser("~/satoshis_ssd/prose_upgrade")))
OUTD = PU / "luar"; K = int(os.environ.get("LUAR_K", "32")); W = int(os.environ.get("LUAR_W", "40")); T = int(os.environ.get("LUAR_T", "64")); PAD = 1
ALL_VARIANTS = ["raw", "canon", "canon_ne", "canon_cw"]
WRAP = re.compile(r"([^\n]{52,})\n(?=\S)"); WORD = re.compile(r"\S+")


def unwrap(t): return WRAP.sub(r"\1 ", t) if "\n" in t else t


# ---------------------------------------------------------------- input transforms
QMAP = str.maketrans({"‘": "'", "’": "'", "‚": "'", "‛": "'", "“": '"', "”": '"', "„": '"', "–": "-", "—": "-", "−": "-",
                      "…": "...", " ": " ", " ": " ", "​": "", "`": "'", "´": "'"})
OUR = ("colour", "favour", "honour", "labour", "neighbour", "behaviour", "humour", "flavour", "rumour", "harbour", "vapour", "armour", "endeavour", "savour", "odour",
       "rigour", "vigour", "parlour", "splendour", "clamour", "candour", "saviour", "tumour", "valour", "fervour", "ardour")
TRE = {"centre": "center", "metre": "meter", "theatre": "theater", "fibre": "fiber", "litre": "liter", "calibre": "caliber", "sabre": "saber", "spectre": "specter", "meagre": "meager",
       "lustre": "luster", "manoeuvre": "maneuver", "sombre": "somber", "centred": "centered", "centres": "centers", "metres": "meters", "fibres": "fibers", "litres": "liters"}
EXACT = {"defence": "defense", "offence": "offense", "licence": "license", "licences": "licenses", "pretence": "pretense", "grey": "gray", "greys": "grays", "greyed": "grayed",
         "programme": "program", "programmes": "programs", "tyre": "tire", "tyres": "tires", "cheque": "check", "cheques": "checks", "aluminium": "aluminum", "plough": "plow",
         "draught": "draft", "mould": "mold", "sceptic": "skeptic", "sceptical": "skeptical", "scepticism": "skepticism", "whilst": "while", "amongst": "among", "learnt": "learned",
         "spelt": "spelled", "burnt": "burned", "dreamt": "dreamed", "spilt": "spilled", "ageing": "aging", "judgement": "judgment", "judgements": "judgments",
         "acknowledgement": "acknowledgment", "enrol": "enroll", "fulfil": "fulfill", "skilful": "skillful", "wilful": "willful", "jewellery": "jewelry", "storey": "story",
         "kerb": "curb", "pyjamas": "pajamas", "encyclopaedia": "encyclopedia", "mediaeval": "medieval", "catalogue": "catalog", "catalogues": "catalogs", "dialogue": "dialog",
         "dialogues": "dialogs", "analogue": "analog", "prologue": "prolog", "monologue": "monolog", "epilogue": "epilog", "e-mail": "email", "e-mails": "emails", "e-mailed": "emailed",
         "anymore": "any more", "towards": "toward", "afterwards": "afterward", "backwards": "backward", "forwards": "forward", "upwards": "upward", "downwards": "downward"}
ISE_EXC = {"adv", "advert", "exerc", "surpr", "prom", "prem", "expert", "comprom", "enterpr", "franch", "telev", "superv", "rev", "dev", "conc", "prec", "parad", "merchand", "desp",
           "disgu", "pra", "cru", "bru", "cha", "treat", "mort", "porpo", "torto", "improv", "inc", "exc", "circumc", "compr", "dem", "chast", "appr", "repr", "surm", "otherw",
           "likew", "clockw", "counterclockw", "anticlockw", "nonw", "streetw", "edgew", "lengthw", "crossw", "pa", "po", "no", "ra", "ch", "ma", "valise"}
LL = re.compile(r"^(travel|cancel|model|label|level|fuel|signal|channel|counsel|dial|equal|marvel|tunnel|quarrel|jewel|pedal|rival|shovel|total|dual|pencil|panel|parcel|refuel|revel|"
                r"enamel|funnel|gravel|initial|tunnel|libel|yodel|grovel|snorkel|kernel|barrel|bevel|chisel|duel|easel|label|spiral|unravel)l(ed|ing|er|ers|ation)$")
ISE = re.compile(r"^([a-z]{3,}?)is(e|es|ed|ing|ation|ations|er|ers|able|ational)$"); YSE = re.compile(r"^([a-z]{3,}?)ys(e|es|ed|ing|er|ers)$")
WTOK = re.compile(r"[A-Za-z]+(?:[-'][A-Za-z]+)*")


def us_form(w):
    lo = w.lower(); r = None
    if lo in EXACT: r = EXACT[lo]
    elif lo in TRE: r = TRE[lo]
    else:
        for o in OUR:
            if lo.startswith(o): r = o[:-2] + "r" + lo[len(o):]; break
        if r is None:
            m = LL.match(lo)
            if m: r = m.group(1) + m.group(2)
        if r is None:
            m = ISE.match(lo)
            if m and m.group(1) not in ISE_EXC: r = m.group(1) + "iz" + m.group(2)
        if r is None:
            m = YSE.match(lo)
            if m and m.group(1) not in ("ana", "ly"): r = m.group(1) + "yz" + m.group(2)
    if r is None or r == lo: return w
    if w.isupper() and len(w) > 1: return r.upper()
    return r[0].upper() + r[1:] if w[0].isupper() else r


def canon(t):
    t = t.translate(QMAP); t = re.sub(r"\s*--+\s*|\s+-\s+", " - ", t); t = re.sub(r"\.{3,}|(?<!\.)\.\.(?!\.)", "...", t); t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"(?<![\w.'])i(?=['\s,;:!?)]|$)", "I", t)
    return WTOK.sub(lambda m: us_form(m.group(0)), t)


MTOK = re.compile(r"https?://\S+|www\.\S+|[\w.+-]+@[\w-]+\.[\w.]+|[A-Za-z0-9_]+(?:['\-][A-Za-z0-9_]+)*")
_V500 = None


def v500():
    global _V500
    if _V500 is None: _V500 = set(json.load(open(VIEWS / "vocab500.json")))
    return _V500


def _initial(t, i):
    j = i - 1
    while j >= 0 and t[j] in " \"'([": j -= 1
    return j < 0 or t[j] in ".!?:"


def mask_ne(t):
    def f(m):
        w = m.group(0)
        if "://" in w or w.startswith("www.") or "@" in w or any(c.isdigit() for c in w) or "_" in w or re.search(r"[a-z][A-Z]", w): return "<mask>"
        if w[0].isupper() and not (w == "I" or w.startswith("I'")) and (not _initial(t, m.start()) or (len(w) > 1 and w.isupper())): return "<mask>"
        return w
    return MTOK.sub(f, t)


def mask_cw(t):
    V = v500()
    def f(m):
        w = m.group(0)
        if "://" in w or w.startswith("www.") or "@" in w or any(c.isdigit() for c in w) or "_" in w: return "<mask>"
        return w if w.lower() in V else "<mask>"
    return re.sub(r"https?://\S+|www\.\S+|[\w.+-]+@[\w-]+\.[\w.]+|[A-Za-z0-9_]+(?:'[A-Za-z]+)?", f, t)


def transform(seg, v):
    if v == "raw": return seg
    c = canon(seg)
    return c if v == "canon" else mask_ne(c) if v == "canon_ne" else mask_cw(c)


def windows(docs, key):
    """K windows of <= W words: one per document in a seeded random order, then further windows from long documents"""
    rng = random.Random(zlib.crc32(key.encode("utf-8", "replace"))); docs = [unwrap(d) for d in docs if d and d.strip()]; order = list(range(len(docs))); rng.shuffle(order); out = []; spans = {}
    for j in order:
        if len(out) >= K: break
        sp = [m.span() for m in WORD.finditer(docs[j])]
        if not sp: continue
        spans[j] = sp; s = rng.randrange(0, max(1, len(sp) - W + 1)); e = min(len(sp), s + W); out.append(docs[j][sp[s][0]:sp[e - 1][1]]); spans[j] = (sp, s, e)
    if len(out) < K:
        for j in order:
            if j not in spans: continue
            sp, s0, e0 = spans[j]
            for s in list(range(e0, len(sp) - W // 2, W)) + list(range(0, max(0, s0 - W // 2), W)):
                if len(out) >= K: break
                out.append(docs[j][sp[s][0]:sp[min(len(sp), s + W) - 1][1]])
            if len(out) >= K: break
    return out


# ---------------------------------------------------------------- model
def load_model(name, dev):
    import torch, torch.nn as nn
    from transformers import RobertaConfig, RobertaModel
    from safetensors.torch import load_file
    d = MODELS / name; cfg = json.load(open(d / "config.json")); bb = {k: v for k, v in cfg["backbone_config"].items() if k not in ("_name_or_path", "architectures", "transformers_version", "gradient_checkpointing", "output_hidden_states")}
    assert bb["model_type"] == "roberta" and cfg["embedding_size"] == 512 and not cfg.get("use_memory_efficient_attention")
    bb.pop("model_type"); rc = RobertaConfig(**bb)

    class LUAR(nn.Module):
        def __init__(self):
            super().__init__(); self.transformer = RobertaModel(rc, add_pooling_layer=True); self.linear = nn.Linear(rc.hidden_size, cfg["embedding_size"])

        def comments(self, ids, mask):
            out = self.transformer(input_ids=ids, attention_mask=mask, return_dict=True).last_hidden_state; m = mask[..., None].to(out.dtype)
            return ((out * m).sum(1) / m.sum(1).clamp(min=1e-9)).float()

        def episode(self, c, valid):
            """c (B, E, 768) document embeddings, valid (B, E) bool: softmax self-attention over valid documents, max over valid documents, linear"""
            sc = c @ c.transpose(1, 2) / math.sqrt(c.shape[-1]); sc = sc.masked_fill(~valid[:, None, :], float("-inf")); a = torch.softmax(sc, -1) @ c
            a = a.masked_fill(~valid[:, :, None], float("-inf")); return self.linear(a.max(1).values)

        def forward(self, ids, mask):
            Bz, E, L = ids.shape; valid = mask[:, :, 0].bool(); flat = valid.reshape(-1); c = torch.zeros(Bz * E, rc.hidden_size, device=ids.device)
            c[flat] = self.comments(ids.reshape(-1, L)[flat], mask.reshape(-1, L)[flat]); return self.episode(c.view(Bz, E, -1), valid)

    m = LUAR(); sd = load_file(str(d / "model.safetensors")); res = m.load_state_dict(sd, strict=False)
    bad_unexp = [k for k in res.unexpected_keys if not k.endswith("position_ids")]
    assert not res.missing_keys and not bad_unexp, f"state dict mismatch: missing {res.missing_keys[:5]} unexpected {bad_unexp[:5]}"
    print(f"{name}: loaded {len(sd)} tensors (strict; ignored buffers: {[k for k in res.unexpected_keys]})", flush=True)
    return m.to(dev).eval()


_TOK = None


def tokenizer(name):
    global _TOK
    if _TOK is None:
        from tokenizers import Tokenizer
        _TOK = Tokenizer.from_file(str(MODELS / name / "tokenizer.json")); _TOK.enable_truncation(T); _TOK.enable_padding(length=T, pad_id=PAD, pad_token="<pad>")
    return _TOK


def encode(name, segs_by_slot, variants):
    """-> {variant: uint16 (n_slots, K, T)} ; empty slots stay PAD (invalid documents)"""
    tok = tokenizer(name); out = {}
    for v in variants:
        flat = []; where = []
        for si, segs in enumerate(segs_by_slot):
            for di, s in enumerate(segs): flat.append(transform(s, v)); where.append((si, di))
        A = np.full((len(segs_by_slot), K, T), PAD, np.uint16)
        if flat:
            enc = tok.encode_batch(flat); ids = np.array([e.ids for e in enc], np.uint16); w = np.array(where); A[w[:, 0], w[:, 1]] = ids
        out[v] = A
    return out


# ---------------------------------------------------------------- jobs
_TAB = (None, None)


def job(args):
    global _TAB
    name, f, rows, outi, keys, variants = args
    if _TAB[0] != f:
        import pyarrow as pa, pyarrow.parquet as pq
        _TAB = (None, None); pa.default_memory_pool().release_unused(); _TAB = (f, pq.read_table(f, columns=["docs"]))
    docs = _TAB[1].take(rows).column("docs").to_pylist(); segs = [windows(d, k) for d, k in zip(docs, keys)]
    return outi, encode(name, segs, variants), [len(s) for s in segs]


def profile_table():
    """backend rows (order of backend_minch5.pt) + advx passages: (venue, author, era) and output index"""
    import torch
    Z = torch.load(VIEWS / "backend_minch5.pt", weights_only=False); prof = [(str(v), a, int(e)) for v, a, e in zip(Z["venue"], Z["author"], Z["era"])]
    adv = [("advx", a, int(e)) for a, e, _ in json.load(open(VIEWS / "advx" / "slots.json"))]
    return prof, adv, Z


def subset(Z, which):
    """rows to embed.  advx: none of the backend (advx passages only) | core: named, pre-2008 comment + mail pools, crypto lists, era-3 cohort sample
    (6,000 per family, also the null queries) | b3: core + btalk, reddit2, hn2 and era-3 dev/test-split profiles of every comment / mail venue (venue tests,
    fusion training) | all: every backend row (needed for training projections on train-split identities)"""
    V = np.asarray(Z["venue"]); E = np.asarray(Z["era"]); S = np.asarray(Z["split"]); N = len(V)
    if which == "all": return np.ones(N, bool)
    if which == "advx": return np.zeros(N, bool)
    rng = np.random.default_rng(7); keep = (V == "named") | ((E <= 2) & np.isin(V, ["slashdot", "reddit", "hn", "usenet", "lists", "usenet2", "lists2"])) | (V == "crypto")
    for fam in (["slashdot", "reddit", "hn"], ["usenet", "lists", "usenet2", "lists2"]):
        c = np.flatnonzero(np.isin(V, fam) & (E == 3)); keep[rng.choice(c, min(6000, len(c)), replace=False)] = True
    if which == "b3": keep |= np.isin(V, ["btalk", "reddit2", "hn2"]) | ((E == 3) & (S >= 1) & np.isin(V, ["slashdot", "reddit", "hn", "usenet", "lists", "usenet2", "lists2"]))
    return keep


def embed(name, variants, which):
    import torch
    prof, adv, Z = profile_table(); OUTD.mkdir(parents=True, exist_ok=True); N = len(prof); want = {}
    keep = subset(Z, which)
    for i, (v, a, e) in enumerate(prof):
        if keep[i]: want.setdefault(v, {})[(a, e)] = i
    for j, (v, a, e) in enumerate(adv): want.setdefault("advx", {})[(a, e)] = N + j
    tot = N + len(adv); arrs = {}; donef = OUTD / f"{name}_done.npy"; done = np.load(donef) if donef.exists() else np.zeros((len(ALL_VARIANTS), tot), bool)
    for v in variants:
        f = OUTD / f"{name}_{v}.full.npy"; arrs[v] = np.load(f) if f.exists() else np.zeros((tot, 512), np.float16)
    vi = [ALL_VARIANTS.index(v) for v in variants]; jobs = []
    import pyarrow.parquet as pq
    for ven, wm in want.items():
        for f in sorted(glob.glob(str(STORE / ven / "*.parquet"))):
            t = pq.read_table(f, columns=["author", "era"]).to_pydict(); rows = []; outi = []
            for r, (a, e) in enumerate(zip(t["author"], t["era"])):
                o = wm.get((a, int(e)))
                if o is not None and not done[vi, o].all(): rows.append(r); outi.append(o)
            for s in range(0, len(rows), 160): jobs.append((name, f, rows[s:s + 160], outi[s:s + 160], [f"{ven}|{prof[o][1] if o < N else adv[o - N][1]}|{prof[o][2] if o < N else adv[o - N][2]}" for o in outi[s:s + 160]], variants))
    nwant = sum(len(j[3]) for j in jobs); print(f"{name}: {nwant} profiles to embed x {len(variants)} variants ({which}); K={K} W={W} T={T}", flush=True)
    found = sum(len(w) for w in want.values()); print(f"   wanted {found}, located in the store {nwant + int(done[vi].all(0).sum())}", flush=True)
    ctx = mp.get_context("fork"); pool = ctx.Pool(int(os.environ.get("NWORK", "6")), maxtasksperchild=200)
    sys.path.insert(0, str(Path(__file__).parent)); import gpu_pick
    dev = gpu_pick.pick(2500); model = load_model(name, dev); t0 = time.time(); tlast = t0; nd = 0; BP = int(os.environ.get("LUAR_BP", "24")); nseg = []
    with torch.inference_mode():
        for outi, enc, ns in pool.imap_unordered(job, jobs, chunksize=2):
            nseg += ns
            for v in variants:
                A = torch.from_numpy(enc[v].astype(np.int64))
                for s in range(0, len(A), BP):
                    ids = A[s:s + BP].to(dev); msk = (ids != PAD).long(); L = int(msk.sum(-1).max()); ids = ids[..., :max(L, 2)]; msk = msk[..., :max(L, 2)]
                    with torch.autocast("cuda", dtype=torch.float16, enabled=(dev == "cuda")): e = model(ids, msk)
                    arrs[v][outi[s:s + BP]] = e.float().cpu().numpy().astype(np.float16)
                done[ALL_VARIANTS.index(v), outi] = True
            nd += len(outi)
            if time.time() - tlast > 600 or nd == nwant:
                for v in variants: np.save(OUTD / f"{name}_{v}.full.npy", arrs[v])
                np.save(donef, done); tlast = time.time(); el = time.time() - t0
                print(f"   {nd}/{nwant} profiles | {nd / el:.1f}/s | median documents per profile {int(np.median(nseg))} | eta {(nwant - nd) / max(nd / el, 1e-9) / 60:.0f} min", flush=True)
    pool.close()
    for v in variants:
        np.save(OUTD / f"{name}_{v}.full.npy", arrs[v]); np.save(OUTD / f"{name}_{v}.npy", arrs[v][:N]); np.save(OUTD / f"{name}_{v}_advx.npy", arrs[v][N:])
    np.save(donef, done); json.dump({"backend_rows": N, "advx_rows": len(adv), "K": K, "W": W, "T": T}, open(OUTD / "keys.json", "w"))
    print(f"embed done in {time.time() - t0:.0f}s", flush=True)


def selftest(name):
    import torch
    sys.path.insert(0, str(Path(__file__).parent)); import gpu_pick
    dev = gpu_pick.pick(2500); m = load_model(name, dev); tok = tokenizer(name); e = tok.encode("Hello world, this is <mask> test."); print("tokens", e.tokens, e.ids[:12], flush=True)
    rng = random.Random(0); words = "the of to and a in is it you that he was for on are with as I his they be at one have this from or had by".split()
    segs = [[" ".join(rng.choice(words) for _ in range(W)) for _ in range(K)] for _ in range(96)]; A = torch.from_numpy(encode(name, segs, ["raw"])["raw"].astype(np.int64))
    with torch.inference_mode():
        for bp in (8, 24, 48):
            torch.cuda.synchronize(); t0 = time.time()
            for s in range(0, len(A), bp):
                ids = A[s:s + bp].to(dev); msk = (ids != PAD).long()
                with torch.autocast("cuda", dtype=torch.float16): out = m(ids, msk)
            torch.cuda.synchronize(); print(f"batch {bp} profiles: {len(A) / (time.time() - t0):.1f} profiles/s ({K} x {T} tokens) | peak GPU {torch.cuda.max_memory_allocated() / 1e9:.2f} GB | out {tuple(out.shape)} norm {float(out.float().norm(dim=1).mean()):.2f}", flush=True)
        # consistency: masked (missing) documents must not change the embedding of the valid ones
        ids = A[:2].to(dev); msk = (ids != PAD).long(); e1 = m(ids, msk); ids2 = ids.clone(); ids2[:, K // 2:] = PAD; e2 = m(ids2, (ids2 != PAD).long()); e3 = m(ids[:, :K // 2], msk[:, :K // 2])
        print("half-episode via padding vs truncation: max diff", float((e2 - e3).abs().max()), "| full vs half cosine", float(torch.nn.functional.cosine_similarity(e1, e3).mean()), flush=True)


if __name__ == "__main__":
    md = sys.argv[1]
    if md == "selftest": selftest(sys.argv[2])
    elif md == "embed": embed(sys.argv[2], sys.argv[3].split(","), sys.argv[4] if len(sys.argv) > 4 else "all")
    elif md == "show":
        for v in ALL_VARIANTS: print(f"--- {v}\n{transform(unwrap(sys.argv[2]), v)}")
