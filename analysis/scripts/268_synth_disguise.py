"""Prose-verifier upgrade, part 4: disguise-invariance learned from SYNTHETIC disguise, evaluated only on REAL human disguise (EBG / Riddell-Juola) and the
named cross-genre check.  (27 Nov 2026, pre-registered variant V9 of research_notes/Identification upgrade/prose.md)
Synthetic disguise at scale: 1,600 train-split store authors (Slashdot, Reddit, HN, Usenet, lists, BitcoinTalk; one slot each).  From each slot 64 windows of
<= 40 words (266's sampler) are split into two disjoint halves A and B.  B is disguised three ways, each author with his own randomly drawn disguise style:
   bt     back-translation English -> German -> English (Helsinki-NLP opus-mt-en-de / de-en, MarianMT, greedy, fp16 on the GPU; safetensors revisions only)
   pt     perturbation: UK<->US spelling, contractions expanded / contracted, function-word synonym swaps (maybe/perhaps, kind of/sort of, I guess/I suppose ...),
          comma dropping, comma -> semicolon / dash, lower-case sentence starts, single / double spacing, extra paragraph breaks, '.' -> '!', sentence merging,
          adjacent-word swaps
   btpt   back-translation, then perturbation
Slots orig_A, orig_B, bt, pt, btpt are written as store venue `synx` (embedded by the unchanged 141 for S/L, into $PU_DIR/views_syn) and embedded with LUAR.
Learned from the synthetic pairs (90 % of the synthetic authors; 10 % held out to choose hyper-parameters, never used as an evaluation):
   lnap   NAP in LUAR space: directions along which disguised B moves away from A beyond the ordinary A/B difference are projected out (229 with synthetic data)
   lhead  linear contrastive head over frozen LUAR embeddings (InfoNCE, anchors orig_A, positives orig_B / bt / pt / btpt, kept close to the identity)
   slnap  NAP over the S / L views (raw 1,536-dim space, as 229 learned from real disguise); 'backend' rebuilds the production LDA/PLDA with it (142 code)
usage (box; PYTHONPATH=<usb libs> VIEWS_DIR=<sat_views> PU_DIR=...):
  python 268_synth_disguise.py gen [N]          select authors, windows, back-translation, perturbation -> store/synx + $PU_DIR/syn/meta.json
  python 268_synth_disguise.py embed MODEL      LUAR embeddings of synx (raw, canon_ne) and S/L via 141 (VIEWS_DIR=$PU_DIR/views_syn)
  python 268_synth_disguise.py lnap MODEL VARIANT | lhead MODEL VARIANT | slnap [backend K] | realnap MODEL VARIANT | realnap_apply MODEL VARIANT [K]"""
import importlib.util, json, os, random, re, subprocess, sys, time, zlib
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
PU = Path(os.environ.get("PU_DIR", os.path.expanduser("~/satoshis_ssd/prose_upgrade"))); SYN = PU / "syn"; SYN.mkdir(parents=True, exist_ok=True)
STORE = Path("/mnt/usb/satoshis_data/claude_ml/store"); MODELS = Path("/mnt/usb/satoshis_data/claude_ml/untrusted_models")
KINDS = ["orig_A", "orig_B", "bt", "pt", "btpt"]; DIS = ["bt", "pt", "btpt"]


def mod(name, file):
    sp = importlib.util.spec_from_file_location(name, HERE / file); m = importlib.util.module_from_spec(sp); sys.modules[name] = m; sp.loader.exec_module(m); return m


# ---------------------------------------------------------------- perturbations
CONTR = {"don't": "do not", "doesn't": "does not", "didn't": "did not", "isn't": "is not", "aren't": "are not", "wasn't": "was not", "weren't": "were not", "can't": "cannot",
         "won't": "will not", "wouldn't": "would not", "couldn't": "could not", "shouldn't": "should not", "haven't": "have not", "hasn't": "has not", "it's": "it is",
         "that's": "that is", "there's": "there is", "i'm": "I am", "i've": "I have", "i'd": "I would", "i'll": "I will", "you're": "you are", "we're": "we are",
         "they're": "they are", "let's": "let us", "what's": "what is", "you've": "you have", "we've": "we have", "they've": "they have"}
UNCONTR = {v.lower(): k for k, v in CONTR.items()}
SYNP = [("maybe", "perhaps"), ("think", "believe"), ("really", "very"), ("a lot of", "many"), ("kind of", "sort of"), ("I guess", "I suppose"), ("big", "large"), ("get", "obtain"),
        ("use", "utilize"), ("about", "around"), ("anyway", "anyhow"), ("OK", "okay"), ("probably", "likely"), ("actually", "in fact"), ("just", "simply"), ("pretty", "quite"),
        ("though", "although"), ("start", "begin"), ("show", "demonstrate"), ("need", "require"), ("help", "assist"), ("enough", "sufficient"), ("buy", "purchase"), ("whole", "entire"),
        ("often", "frequently"), ("seems", "appears"), ("right now", "at the moment"), ("figure out", "work out"), ("toward", "towards"), ("e.g.", "for example"), ("i.e.", "that is"),
        ("but", "however"), ("so", "therefore"), ("because", "since"), ("anyone", "anybody"), ("someone", "somebody"), ("everyone", "everybody"), ("while", "whilst"),
        ("among", "amongst"), ("got", "gotten"), ("a little", "a bit"), ("I mean", "that is to say"), ("stuff", "things"), ("lots of", "plenty of")]
UKW = {"color": "colour", "favor": "favour", "honor": "honour", "labor": "labour", "neighbor": "neighbour", "behavior": "behaviour", "humor": "humour", "flavor": "flavour",
       "center": "centre", "gray": "grey", "catalog": "catalogue", "dialog": "dialogue", "defense": "defence", "license": "licence", "offense": "offence", "traveled": "travelled",
       "canceled": "cancelled", "modeling": "modelling", "labeled": "labelled", "program": "programme", "analyze": "analyse", "toward": "towards", "aging": "ageing", "judgment": "judgement"}
IZE = re.compile(r"\b([A-Za-z]{3,}?)iz(e|es|ed|ing|ation|ations|er|ers)\b"); NOT_IZE = {"pr", "se", "caps", "ma", "s", "bapt", "cit"}


def to_uk(t):
    t = IZE.sub(lambda m: m.group(0) if m.group(1).lower() in NOT_IZE else m.group(1) + "is" + m.group(2), t)
    return re.sub(r"\b(" + "|".join(UKW) + r")\b", lambda m: UKW[m.group(1)], t)


def sub_words(t, mp, rng, p):
    keys = sorted(mp, key=len, reverse=True); rx = re.compile(r"(?<![\w'])(" + "|".join(re.escape(k) for k in keys) + r")(?![\w'])", re.I)
    def f(m):
        w = m.group(0); r = mp.get(w.lower(), mp.get(w))
        if r is None or rng.random() > p: return w
        return (r[0].upper() + r[1:]) if w[0].isupper() else r
    return rx.sub(f, t)


def draw_style(rng):
    """one author's disguise habits (each switched on with some probability)"""
    P = {"spell": rng.choice(["us", "uk", None]), "contr": rng.choice(["expand", "contract", None]), "syn_p": rng.uniform(0.3, 1.0), "comma_drop": rng.choice([0, 0, rng.uniform(0.1, 0.6)]),
         "semi": rng.choice([0, 0, rng.uniform(0.1, 0.4)]), "dash": rng.choice([0, 0, rng.uniform(0.1, 0.3)]), "lower": rng.choice([0, 0, 0, rng.uniform(0.3, 1.0)]),
         "dspace": rng.choice([None, True, False]), "para": rng.choice([0, 0, rng.uniform(0.1, 0.5)]), "excl": rng.choice([0, 0, 0, rng.uniform(0.05, 0.3)]),
         "merge": rng.choice([0, rng.uniform(0.1, 0.4)]), "swap": rng.choice([0, 0, rng.uniform(0.01, 0.04)])}
    pairs = [(a, b) if rng.random() < 0.5 else (b, a) for a, b in SYNP if rng.random() < 0.6]; P["syn"] = {a.lower(): b for a, b in pairs}
    return P


def perturb(t, P, rng):
    m = sys.modules.get("l266") or mod("l266", "266_luar_embed.py")
    if P["spell"] == "us": t = m.WTOK.sub(lambda x: m.us_form(x.group(0)), t)
    elif P["spell"] == "uk": t = to_uk(t)
    if P["contr"] == "expand": t = sub_words(t, CONTR, rng, 0.9)
    elif P["contr"] == "contract": t = sub_words(t, UNCONTR, rng, 0.9)
    t = sub_words(t, P["syn"], rng, P["syn_p"])
    if P["comma_drop"]: t = re.sub(r",(?=\s)", lambda x: "" if rng.random() < P["comma_drop"] else ",", t)
    if P["semi"]: t = re.sub(r",(?=\s)", lambda x: ";" if rng.random() < P["semi"] else ",", t)
    if P["dash"]: t = re.sub(r",\s", lambda x: " - " if rng.random() < P["dash"] else x.group(0), t)
    if P["merge"]: t = re.sub(r"\.\s+([A-Z])(?=[a-z])", lambda x: (", and " + x.group(1).lower()) if rng.random() < P["merge"] else x.group(0), t)
    if P["excl"]: t = re.sub(r"\.(?=\s|$)", lambda x: "!" if rng.random() < P["excl"] else ".", t)
    if P["swap"]:
        w = t.split(" ")
        for i in range(len(w) - 1):
            if rng.random() < P["swap"] and w[i].isalpha() and w[i + 1].isalpha(): w[i], w[i + 1] = w[i + 1], w[i]
        t = " ".join(w)
    if P["lower"]: t = re.sub(r"(^|[.!?]\s+)([A-Z])(?=[a-z])", lambda x: x.group(1) + (x.group(2).lower() if rng.random() < P["lower"] else x.group(2)), t)
    if P["dspace"] is not None: t = re.sub(r"([.!?])[ \t]+(?=\S)", r"\1  " if P["dspace"] else r"\1 ", t)
    if P["para"]: t = re.sub(r"([.!?])[ \t]+(?=[A-Z])", lambda x: (x.group(1) + "\n\n") if rng.random() < P["para"] else x.group(0), t)
    return t


# ---------------------------------------------------------------- generation
def translate(texts, d, dev, bs=48):
    import torch
    from transformers import MarianMTModel, MarianTokenizer
    tok = MarianTokenizer.from_pretrained(str(d)); m = MarianMTModel.from_pretrained(str(d), use_safetensors=True).half().to(dev).eval(); order = np.argsort([len(t) for t in texts]); out = [None] * len(texts)
    with torch.inference_mode():
        for s in range(0, len(texts), bs):
            idx = order[s:s + bs]; enc = tok([texts[i] for i in idx], return_tensors="pt", padding=True, truncation=True, max_length=128).to(dev)
            g = m.generate(**enc, num_beams=1, do_sample=False, max_new_tokens=int(enc["input_ids"].shape[1] * 1.6) + 8)
            for i, t in zip(idx, tok.batch_decode(g, skip_special_tokens=True)): out[i] = t
    del m; torch.cuda.empty_cache(); return out


def gen(nauth=1600):
    import torch, pyarrow as pa, pyarrow.parquet as pq, glob
    L = mod("l266", "266_luar_embed.py"); L.K = 64
    Z = torch.load(L.VIEWS / "backend_minch5.pt", weights_only=False); V = np.asarray(Z["venue"]); E = np.asarray(Z["era"]); sp = np.asarray(Z["split"]); n = np.asarray(Z["n"]); ident = np.asarray(Z["ident"]); A = list(Z["author"])
    quota = {"slashdot": 300, "reddit": 300, "hn": 150, "usenet": 300, "lists": 150, "usenet2": 100, "lists2": 100, "btalk": 200}; rng = np.random.default_rng(5); pick = []
    for v, q in quota.items():
        rows = np.flatnonzero((V == v) & (sp == 0) & (n >= 5)); best = {}
        for r in rows:
            if int(ident[r]) not in best or n[r] > n[best[int(ident[r])]]: best[int(ident[r])] = r
        c = np.array(sorted(best.values())); pick += [int(x) for x in rng.choice(c, min(q, len(c)), replace=False)]
    want = {}
    for r in pick: want.setdefault(str(V[r]), {})[(A[r], int(E[r]))] = r
    texts = {}
    for v, wm in want.items():
        for f in sorted(glob.glob(str(STORE / v / "*.parquet"))):
            t = pq.read_table(f, columns=["author", "era"]).to_pydict(); rows = [(i, wm[(a, int(e))]) for i, (a, e) in enumerate(zip(t["author"], t["era"])) if (a, int(e)) in wm]
            if not rows: continue
            docs = pq.read_table(f, columns=["docs"]).take([i for i, _ in rows]).column("docs").to_pylist()
            for (_, r), d in zip(rows, docs):
                w = L.windows(d, f"{v}|{A[r]}|{int(E[r])}|syn")
                if len(w) >= 40: texts[r] = (w[0::2][:32], w[1::2][:32])
    print(f"authors with >= 40 windows: {len(texts)} of {len(pick)}", flush=True)
    sys.path.insert(0, str(HERE)); import gpu_pick
    dev = gpu_pick.pick(2500); keys = sorted(texts); flatB = [s for r in keys for s in texts[r][1]]; t0 = time.time()
    de = translate(flatB, MODELS / "opus-mt-en-de", dev); print(f"en->de {len(flatB)} windows in {time.time() - t0:.0f}s | e.g. {flatB[0][:120]!r} -> {de[0][:120]!r}", flush=True)
    bt = translate(de, MODELS / "opus-mt-de-en", dev); print(f"de->en done in {time.time() - t0:.0f}s | e.g. -> {bt[0][:160]!r}", flush=True)
    rows = {"author": [], "era": [], "n_words": [], "n_docs": [], "ym_min": [], "ym_max": [], "docs": []}; meta = []; j = 0
    for r in keys:
        a_, b_ = texts[r]; k = len(b_); btw = bt[j:j + k]; j += k; prng = random.Random(zlib.crc32(A[r].encode("utf-8", "replace"))); P = draw_style(prng)
        slots = {"orig_A": a_, "orig_B": b_, "bt": btw, "pt": [perturb(x, P, prng) for x in b_], "btpt": [perturb(x, P, prng) for x in btw]}
        for kind in KINDS:
            d = slots[kind]; rows["author"].append(f"syn:{V[r]}:{A[r]}|{kind}"); rows["era"].append(3); rows["n_words"].append(sum(len(x.split()) for x in d)); rows["n_docs"].append(len(d)); rows["ym_min"].append(0); rows["ym_max"].append(0); rows["docs"].append(d)
        meta.append({"row": r, "venue": str(V[r]), "author": A[r], "style": {k: (v if not isinstance(v, dict) else len(v)) for k, v in P.items()}})
    od = STORE / "synx"; od.mkdir(exist_ok=True); pq.write_table(pa.table(rows), od / "part-00.parquet"); json.dump(meta, open(SYN / "meta.json", "w"))
    ex = rows["docs"][3][0], rows["docs"][4][0]; print("example pt:", ex[0][:200], "\nexample btpt:", ex[1][:200], flush=True)
    print(f"synx: {len(rows['author'])} slots for {len(keys)} authors -> {od}", flush=True)


def embed(model):
    import torch, pyarrow.parquet as pq
    L = mod("l266", "266_luar_embed.py"); sys.path.insert(0, str(HERE)); import gpu_pick
    t = pq.read_table(STORE / "synx" / "part-00.parquet", columns=["author", "docs"]).to_pydict(); dev = gpu_pick.pick(2500); m = L.load_model(model, dev); out = {}
    with torch.inference_mode():
        for v in ("raw", "canon_ne"):
            embs = []
            for s in range(0, len(t["docs"]), 24):
                enc = L.encode(model, [[L.unwrap(x) for x in d[:L.K]] for d in t["docs"][s:s + 24]], [v])[v]; ids = torch.from_numpy(enc.astype(np.int64)).to(dev); msk = (ids != L.PAD).long()
                with torch.autocast("cuda", dtype=torch.float16): embs.append(m(ids, msk).float().cpu().numpy())
            out[v] = np.concatenate(embs); np.save(SYN / f"{model}_{v}.npy", out[v])
    json.dump(t["author"], open(SYN / "slots.json", "w")); print("LUAR synx embedded", {k: v.shape for k, v in out.items()}, flush=True)
    vs = PU / "views_syn"; vs.mkdir(exist_ok=True)
    for f in ("stats.npz", "vocab500.json"):
        if not (vs / f).exists(): os.symlink(L.VIEWS / f, vs / f)
    env = dict(os.environ, VIEWS_DIR=str(vs), NWORK="4"); r = subprocess.run([sys.executable, str(HERE / "141_views.py"), "embed", "synx"], env=env); print("141 embed synx exit", r.returncode, flush=True)


# ---------------------------------------------------------------- synthetic data access
def syn_luar(model, variant):
    X = np.load(SYN / f"{model}_{variant}.npy").astype(np.float64); names = json.load(open(SYN / "slots.json")); return X, names


def syn_index(names):
    by = {}
    for i, a in enumerate(names): who, kind = a.rsplit("|", 1); by.setdefault(who, {})[kind] = i
    who = sorted(w for w, d in by.items() if all(k in d for k in KINDS)); held = {w for w in who if zlib.crc32(w.encode("utf-8", "replace")) % 10 == 0}
    return by, [w for w in who if w not in held], sorted(held)


def nuisance(X, by, authors):
    D = [X[by[w][k]] - X[by[w]["orig_A"]] for w in authors for k in DIS]; O = [X[by[w]["orig_B"]] - X[by[w]["orig_A"]] for w in authors]
    D, O = np.array(D), np.array(O); return D.T @ D / len(D) - O.T @ O / len(O)


def syn_val(Xp, by, held):
    """validation on held-out synthetic authors: disguised B ranked among their orig_A (cosine)"""
    A_ = np.array([Xp[by[w]["orig_A"]] for w in held]); A_ = A_ / np.linalg.norm(A_, axis=1, keepdims=True); r = {}
    for k in DIS + ["orig_B"]:
        Q = np.array([Xp[by[w][k]] for w in held]); Q = Q / np.linalg.norm(Q, axis=1, keepdims=True); S = Q @ A_.T; r[k] = float(np.mean(S.argmax(1) == np.arange(len(held))))
    return r


def eval_luar_transform(model, variant, fn, tag):
    """apply fn (numpy rows -> rows, raw LUAR space) to advx and backend rows; B1, B2, B4 through the 265 harness (267 centring)"""
    import torch
    E7 = sys.modules.get("e267") or mod("e267", "267_luar_eval.py"); H = E7.H; out = {}
    ctx = H.Ctx(); recs, vd = H.advx_backend_views(ctx); _, _, Aadv, _ = E7.load(model, variant); reg = [i for c, w, k, i in recs if k == "reg"]; Aa = fn(Aadv); Aa = Aa - Aa[reg].mean(0)
    vd["U"] = (torch.from_numpy(Aa).float().to(H.DEV), "cos", None, vd["S"][3]); out["B1"] = {c: H.disguise_summary(x) for c, x in H.disguise_eval(recs, vd, E7.combos()).items()}
    X, d, _, _ = E7.load(model, variant); ctx.set_avail(d); Xc = E7.centre(ctx, fn(X).astype(np.float32), d); ctx.add_view("U", Xc)
    nc = H.named_check(ctx, ["S", "L", "U"], E7.combos()); out["B2"] = {c: H.named_summary(x) for c, x in nc["as200"].items()}
    nl = H.null_cal(ctx, ["S", "L", "U"], E7.combos()); out["B4"] = {c: {lab: {k: y for k, y in z.items() if k != "best"} for lab, z in x.items()} for c, x in nl["as200"].items()}
    for c in out["B2"]: print(tag, c, "B1 primary", out["B1"][c]["primary_top1"], "all177", out["B1"][c]["all177_top1"], "| B2", json.dumps(out["B2"][c]["diff_genre"]), "| control", [(x["rank"], x["score"]) for x in out["B2"][c]["satoshi_control"]], "| null q99", [z["best_q50_90_95_99_max"][3] for z in out["B4"][c].values()], flush=True)
    return out


def lnap(model, variant):
    X, names = syn_luar(model, variant); by, tr, held = syn_index(names); mu = np.mean([X[by[w]["orig_A"]] for w in tr], 0); C = nuisance(X - mu, by, tr); w_, V_ = np.linalg.eigh(C); V_ = V_[:, np.argsort(-w_)]
    grid = {}; E7 = mod("e267", "267_luar_eval.py"); H = E7.H; import torch
    ctx = H.Ctx(); recs, vd = H.advx_backend_views(ctx); _, _, Aadv, _ = E7.load(model, variant); reg = [i for c, w, k, i in recs if k == "reg"]
    for k in (0, 2, 5, 10, 20, 40, 80):
        U = V_[:, :k]; f = (lambda U: (lambda Z: Z - ((Z - mu) @ U) @ U.T))(U); grid[k] = {"syn_val": syn_val(f(X), by, held)}
        Aa = f(Aadv.astype(np.float64)); Aa = Aa - Aa[reg].mean(0); vd2 = dict(vd, U=(torch.from_numpy(Aa).float().to(H.DEV), "cos", None, vd["S"][3]))
        s = H.disguise_summary(H.disguise_eval(recs, vd2, {"U": H.lin({"U": 1})})["U"]); grid[k]["B1_U"] = {x: s[x] for x in ("primary_top1", "all177_top1", "backtrans_top1", "ordinary_top1")}
        print("lnap k", k, "synthetic held-out", grid[k]["syn_val"], "| B1 (U alone)", grid[k]["B1_U"], flush=True)
    kbest = max(grid, key=lambda k: np.mean([grid[k]["syn_val"][x] for x in DIS]) - 0.5 * max(0, grid[0]["syn_val"]["orig_B"] - grid[k]["syn_val"]["orig_B"]))
    print("k chosen on synthetic held-out authors:", kbest, flush=True); U = V_[:, :kbest]
    out = {"grid": grid, "k": int(kbest), "eval": eval_luar_transform(model, variant, lambda Z: Z - ((Z - mu) @ U) @ U.T, f"lnap{kbest}")}
    np.savez(PU / f"lnap_{model}_{variant}.npz", mu=mu, U=U); json.dump(out, open(H.RES / f"lnap_{model}_{variant}.json", "w"), indent=1)


def lhead(model, variant, steps=400, tau=0.05, lam=1.0):
    import torch
    X, names = syn_luar(model, variant); by, tr, held = syn_index(names); mu = np.mean([X[by[w]["orig_A"]] for w in tr], 0); dev = "cuda" if torch.cuda.is_available() else "cpu"
    Xt = torch.from_numpy(X - mu).float().to(dev); W = torch.nn.Parameter(torch.eye(X.shape[1], device=dev)); opt = torch.optim.Adam([W], lr=1e-3); g = torch.Generator().manual_seed(3)
    idx = {k: torch.tensor([by[w][k] for w in tr], device=dev) for k in KINDS}; log = []
    for it in range(steps):
        b = torch.randperm(len(tr), generator=g)[:256].to(dev); a = torch.nn.functional.normalize(Xt[idx["orig_A"][b]] @ W, dim=1); loss = 0
        for k in ["orig_B"] + DIS:
            p = torch.nn.functional.normalize(Xt[idx[k][b]] @ W, dim=1); S = p @ a.T / tau; loss = loss + torch.nn.functional.cross_entropy(S, torch.arange(len(b), device=dev))
        loss = loss / 4 + lam * ((W - torch.eye(len(W), device=dev)) ** 2).sum(); opt.zero_grad(); loss.backward(); opt.step()
        if it % 100 == 0 or it == steps - 1:
            Wn = W.detach().cpu().numpy(); v = syn_val((X - mu) @ Wn, by, held); log.append((it, float(loss), v)); print("lhead step", it, round(float(loss), 4), "held-out synthetic", v, flush=True)
    Wn = W.detach().cpu().numpy().astype(np.float64); np.savez(PU / f"lhead_{model}_{variant}.npz", mu=mu, W=Wn)
    E7 = mod("e267", "267_luar_eval.py"); out = {"log": log, "eval": eval_luar_transform(model, variant, lambda Z: (Z - mu) @ Wn, "lhead")}; json.dump(out, open(E7.H.RES / f"lhead_{model}_{variant}.json", "w"), indent=1)


def realnap(model, variant):
    """reference: NAP in LUAR space learned from REAL disguise (advx, 229's author folds) - what real disguise data would buy; B1 only, fold cross-validated"""
    import torch
    E7 = mod("e267", "267_luar_eval.py"); H = E7.H; ctx = H.Ctx(); recs, vd = H.advx_backend_views(ctx); _, _, A0, _ = E7.load(model, variant); A0 = A0.astype(np.float64)
    authors = sorted({w for c, w, k, i in recs}); fold = {a: zlib.crc32(a.encode()) % 5 for a in authors}; res = {}
    for k in (0, 2, 5, 10, 20):
        acc = {}
        for f in range(5):
            tr = [a for a in authors if fold[a] != f]; te = {a for a in authors if fold[a] == f}; reg = [i for c, w, kk, i in recs if w in tr and kk == "reg"]; mu = A0[reg].mean(0); Z = A0 - mu; D = []; O = []
            for a in tr:
                rr = [i for c, w, kk, i in recs if w == a and kk == "reg"]; at = [i for c, w, kk, i in recs if w == a and kk in ("obfuscation", "imitation", "control")]
                if len(rr) < 3: continue
                m_ = Z[rr].mean(0); D += [Z[i] - m_ for i in at]; O += [Z[j] - np.delete(Z[rr], jj, 0).mean(0) for jj, j in enumerate(rr)]
            D, O = np.array(D), np.array(O); C = D.T @ D / len(D) - O.T @ O / len(O); w_, V_ = np.linalg.eigh(C); U = V_[:, np.argsort(-w_)[:k]]; Zp = Z - (Z @ U) @ U.T
            vd2 = dict(vd, U=(torch.from_numpy(Zp).float().to(H.DEV), "cos", None, vd["S"][3])); d = H.disguise_eval(recs, vd2, E7.combos(), test_authors=te)
            for c, x in d.items():
                for key, (rk, nG) in x.items(): a_ = acc.setdefault(c, {}).setdefault(key, [[], nG]); a_[0] += rk
        res[k] = {c: H.disguise_summary(x) for c, x in acc.items()}; print("realnap k", k, {c: (s["primary_top1"], s["all177_top1"], s["ordinary_top1"]) for c, s in res[k].items()}, flush=True)
    json.dump(res, open(H.RES / f"realnap_{model}_{variant}.json", "w"), indent=1)


def slnap(stage="grid", kfix=None):
    """NAP over S/L from synthetic pairs in the raw 1,536-dim space.  grid: B1 in 229's raw space for k (chosen on synthetic held-out);
    backend K: rebuild the production LDA/PLDA with the S projection (142's own NAP hook, injected in memory; nothing in sat_views is written) and run B1-B4"""
    import torch
    H = mod("h265", "265_prose_bench.py"); vs = PU / "views_syn" / "synx"; meta = json.load(open(vs / "slots.json")); names = [a for a, e, w in meta]; by, tr, held = syn_index(names)
    Xs = {k: np.load(vs / f"{k}_slot.npy").astype(np.float64) for k in "SL"}; out = {}; exp = {}
    for view in "SL":
        X = Xs[view]; ref = [by[w]["orig_A"] for w in tr] + [by[w]["orig_B"] for w in tr]; mu = X[ref].mean(0); sd = X[ref].std(0) + 1e-6; Z = (X - mu) / sd
        C = nuisance(Z, by, tr); w_, V_ = np.linalg.eigh(C); V_ = V_[:, np.argsort(-w_)]; exp[view] = (mu, sd, V_)
        if stage != "grid": continue
        recs, vd = H.advx_raw_views(); grid = {}; Xraw = np.load(H.VIEWS / "advx" / f"{view}_slot.npy").astype(np.float64); rg = [i for c, w, k_, i in recs if k_ == "reg"]
        for k in (0, 2, 5, 10, 20, 40, 80):
            U = V_[:, :k]; Zp = Z - (Z @ U) @ U.T
            Xa = Xraw - (sd[None, :] * (((Xraw - mu) / sd) @ U @ U.T)); Xa = (Xa - Xa[rg].mean(0)) / (Xa[rg].std(0) + 1e-6)      # raw-space affine NAP (as 229 export), then advx's own z-scoring
            vd2 = {view: (torch.from_numpy(Xa).float().to(H.DEV), "cos", None, vd[view][3])}; s = H.disguise_summary(H.disguise_eval(recs, vd2, {view: H.lin({view: 1})})[view])
            grid[k] = {"syn_val": syn_val(Zp, by, held), "B1_raw": {x: s[x] for x in ("primary_top1", "all177_top1", "backtrans_top1", "ordinary_top1")}}; print("slnap", view, "k", k, grid[k], flush=True)
        out[view] = grid
    if stage == "grid": json.dump(out, open(H.RES / "slnap_grid.json", "w"), indent=1); return
    # backend rebuild with the S projection (k = kfix), same affine form as 229 export
    k = int(kfix); mu, sd, V_ = exp["S"]; U = V_[:, :k]; A_ = np.eye(len(mu)) - (sd[:, None] * U) @ (U.T / sd[None, :]); b_ = (sd[:, None] * U) @ (U.T @ (mu / sd))
    B = H.B; B.NAPD = {"S": {"A": A_.astype(np.float32), "b": b_.astype(np.float32), "k": k, "mu": mu, "sd": sd, "U": U}}
    D = B.Data(5); D.normalise(); Y = {}; models = {}
    for v in "SL":
        P, psi, s, e, nid, nsl = B.lda_plda(D, v, dim=min(300, D.X[v].shape[1] - 4), pca=min(500, D.X[v].shape[1])); Y[v] = B.project(D, v, P); models[v] = (psi, s, e)
        if v == "S": P_S = P.cpu()
    D.Z = None; torch.cuda.empty_cache(); tag = f"synnapS{k}"
    torch.save({"Y": {v: y.half().cpu() for v, y in Y.items()}, "models": {v: [t.cpu() for t in m] for v, m in models.items()}, "venue": D.venue, "author": D.author, "era": D.era, "n": D.n, "nv": D.nv, "ident": D.ident, "split": D.split, "fuse": {}}, PU / f"backend_{tag}.pt")
    ctx = H.Ctx(backend=str(PU / f"backend_{tag}.pt")); res = {}
    # B1 backend space: advx raw S -> same NAP -> z with advx ordinary stats -> P
    bp = torch.load(PU / "base_proj.pt", weights_only=False); recs = H.advx_records(bp["advx_meta"]); reg = np.array([k_ == "reg" for _, _, k_, _ in recs]); n = torch.from_numpy(np.asarray(bp["advx_n"], np.float32)).to(H.DEV)
    Xa = np.load(H.VIEWS / "advx" / "S_slot.npy").astype(np.float32) @ A_.T.astype(np.float32) + b_.astype(np.float32); Xa = (Xa - Xa[reg].mean(0)) / (Xa[reg].std(0) + 1e-5)
    vd = {"S": (torch.from_numpy(Xa).to(H.DEV) @ P_S.to(H.DEV), "plda", ctx.views["S"]["model"], n), "L": (bp["advx_Y"]["L"].float().to(H.DEV), "plda", ctx.views["L"]["model"], n)}
    res["B1_backend"] = {c: H.disguise_summary(x) for c, x in H.disguise_eval(recs, vd, {"wL0.3": H.lin(H.V0), "S": H.lin({"S": 1})}).items()}
    nc = H.named_check(ctx, ["S", "L"], {"wL0.3": H.lin(H.V0)}); res["B2"] = H.named_summary(nc["as200"]["wL0.3"])
    vb = H.venue_bench(ctx, ["S", "L"], {"wL0.3": H.lin(H.V0)}, ("as200",), split=2); res["B3_split2"] = H.bench_summary(vb["as200"]["wL0.3"])
    nl = H.null_cal(ctx, ["S", "L"], {"wL0.3": H.lin(H.V0)}); res["B4"] = {lab: {k_: y for k_, y in z.items() if k_ != "best"} for lab, z in nl["as200"]["wL0.3"].items()}
    print(tag, "B1", {c: (v["primary_top1"], v["all177_top1"]) for c, v in res["B1_backend"].items()}, "| B2", res["B2"]["diff_genre"], res["B2"]["satoshi_control"], "| B3 cross", res["B3_split2"]["POOLED CROSS"], "| null q99", [z["best_q50_90_95_99_max"][3] for z in res["B4"].values()], flush=True)
    json.dump(res, open(H.RES / f"slnap_backend_{tag}.json", "w"), indent=1)


def realnap_apply(model, variant, k=10):
    """NAP in LUAR space learned from REAL disguise on all 128 advx authors (k fixed to 229's choice, 10), applied to every backend LUAR vector; B2 / B3 / B4
    through the harness.  B1 for this variant is ONLY the author-fold number of `realnap` (here it would be in-sample)."""
    import torch
    E7 = sys.modules.get("e267") or mod("e267", "267_luar_eval.py"); H = E7.H; recs = H.advx_records(json.load(open(H.VIEWS / "advx" / "slots.json"))); _, _, A0, _ = E7.load(model, variant); A0 = A0.astype(np.float64)
    reg = [i for c, w, kk, i in recs if kk == "reg"]; mu = A0[reg].mean(0); Z = A0 - mu; D = []; O = []
    for a in sorted({w for c, w, kk, i in recs}):
        rr = [i for c, w, kk, i in recs if w == a and kk == "reg"]; at = [i for c, w, kk, i in recs if w == a and kk in ("obfuscation", "imitation", "control")]
        if len(rr) < 3: continue
        m_ = Z[rr].mean(0); D += [Z[i] - m_ for i in at]; O += [Z[j] - np.delete(Z[rr], jj, 0).mean(0) for jj, j in enumerate(rr)]
    D, O = np.array(D), np.array(O); C = D.T @ D / len(D) - O.T @ O / len(O); w_, V_ = np.linalg.eigh(C); U = V_[:, np.argsort(-w_)[:k]]; np.savez(PU / f"realnap_{model}_{variant}_k{k}.npz", mu=mu, U=U)
    print(f"real-disguise NAP: {len(D)} attack deviations, {len(O)} ordinary deviations, k {k}", flush=True)
    fn = lambda X: X - ((X - mu) @ U) @ U.T; ctx = H.Ctx(); X, d, _, _ = E7.load(model, variant); ctx.set_avail(d); ctx.add_view("U", E7.centre(ctx, fn(X.astype(np.float64)).astype(np.float32), d)); out = {}
    cmb = E7.combos(); nc = H.named_check(ctx, ["S", "L", "U"], cmb); out["B2"] = {c: H.named_summary(x) for c, x in nc["as200"].items()}
    nl = H.null_cal(ctx, ["S", "L", "U"], cmb); out["B4"] = {c: {lab: {kk: y for kk, y in z.items() if kk != "best"} for lab, z in x.items()} for c, x in nl["as200"].items()}
    for sp in (1, 2): r = H.venue_bench(ctx, ["S", "L", "U"], cmb, ("as200",), split=sp); out[f"B3_split{sp}"] = {c: H.bench_summary(x) for c, x in r["as200"].items()}
    for c in cmb:
        b3d = out["B3_split1"][c]; hits = sum(x["top1"] * x["q"] for kk, x in b3d.items() if kk != "POOLED CROSS")
        print("realnap_apply", c, "B2", json.dumps(out["B2"][c]["diff_genre"]), "| control", [(x["rank"], x["score"], x["best_other"]) for x in out["B2"][c]["satoshi_control"]], "| dev hits", round(hits), "dev cross", b3d["POOLED CROSS"]["top1"], "| test cross", out["B3_split2"][c]["POOLED CROSS"], "| null q99", [z["best_q50_90_95_99_max"][3] for z in out["B4"][c].values()], flush=True)
    json.dump(out, open(H.RES / f"realnap_apply_{model}_{variant}_k{k}.json", "w"), indent=1)


if __name__ == "__main__":
    md = sys.argv[1]
    if md == "gen": gen(int(sys.argv[2]) if len(sys.argv) > 2 else 1600)
    elif md == "embed": embed(sys.argv[2])
    elif md == "lnap": lnap(sys.argv[2], sys.argv[3])
    elif md == "lhead": lhead(sys.argv[2], sys.argv[3])
    elif md == "realnap": realnap(sys.argv[2], sys.argv[3])
    elif md == "realnap_apply": realnap_apply(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 10)
    elif md == "slnap": slnap(*(sys.argv[2:4] if len(sys.argv) > 2 else ["grid"]))
