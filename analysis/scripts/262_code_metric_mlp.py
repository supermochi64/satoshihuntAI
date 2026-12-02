"""Code metric upgrade, step 3: a learned nonlinear metric (variant c of research_notes/Identification upgrade/code.md).

Input per program: for every robust family (P2 T2 S2 X V M) the Hellinger profile -> the F-ratio dims, standardisation and PCA of a linear 261 model
trained on the same training owners -> concatenated (6 x PCA dims).  An MLP (two hidden layers + linear skip, L2-normalised 256-d output) is trained
with symmetric InfoNCE: in-batch negatives plus hard negatives (each seed owner brings its nearest stranger owner under the linear metric into the batch).
Positives: two DISJOINT random file halves of one program, or two different programs of one owner (cross-program), or GCJ problem halves / two periods of
posted code.  Augmentation: every view is drawn from the plain or the obfuscated twin (150 obfuscate(): rename + random clang-format style) with p = 0.5,
and a fresh random file partition per epoch block (file dropout), so the learned metric is formatter- and rename-proof by construction.
Early stopping on validation owners (crc32 % 10 == 6); the final model is retrained on owners 0-6 for the selected number of epochs and evaluated once on
owners 7-9 with the full 261 benchmark set.

usage (box): PYTHONPATH=/mnt/usb/satoshis_data/claude_ml/libs MODE=val|test python analysis/scripts/262_code_metric_mlp.py '<json cfg>'
cfg keys: name, base (261 linear cfg dict used for the input projection), R (partitions per program), tau, hid, out, lr, wd, epochs, patience, bs, p_cross,
          use_gcj, use_mail, use_sf, fuse_linear (weight of the linear fused score added to the MLP score at test time; 0 = MLP only), norm, K, epochs_fixed."""
import importlib.util, json, math, os, sys, time, zlib
from collections import defaultdict
from pathlib import Path
import numpy as np, scipy.sparse as ss

ROOT = Path(__file__).resolve().parents[2]
sp = importlib.util.spec_from_file_location("b261", ROOT / "analysis/scripts/261_code_metric_bench.py"); B = importlib.util.module_from_spec(sp); sys.modules["b261"] = B; sp.loader.exec_module(B)
import torch, torch.nn as nn, torch.nn.functional as Fn
DEV = B.DEV
DEFM = {"name": "M1", "base": {}, "R": 4, "tau": 0.07, "hid": 1024, "out": 256, "lr": 1e-3, "wd": 1e-4, "epochs": 120, "patience": 15, "bs": 256, "p_cross": 0.5, "use_gcj": True, "use_mail": True,
        "use_sf": True, "fuse_linear": 0.0, "norm": "z", "K": 300, "drop": 0.1, "seed": 0}


class Net(nn.Module):
    def __init__(s, din, hid, out, drop):
        super().__init__(); s.f = nn.Sequential(nn.Linear(din, hid), nn.GELU(), nn.Dropout(drop), nn.Linear(hid, hid // 2), nn.GELU(), nn.Dropout(drop), nn.Linear(hid // 2, out)); s.skip = nn.Linear(din, out, bias=False)
    def forward(s, x): return Fn.normalize(s.f(x) + s.skip(x), dim=1)


class Wrap:
    """B.embed_all-compatible: emb(dict of family CSR) -> MLP embedding"""
    def __init__(s, lin, net, scale): s.lin = lin; s.net = net; s.scale = scale
    def inp(s, Xd, bs=4096):
        n = Xd[B.FAMS6[0]].shape[0]; out = []
        for i in range(0, n, bs): out.append(torch.cat([s.lin[f].std(Xd[f][i:i + bs]) @ s.lin[f].Pm for f in B.FAMS6], 1) * s.scale)
        return torch.cat(out)
    @torch.no_grad()
    def emb(s, Xd):
        s.net.eval(); x = s.inp(Xd); return torch.cat([s.net(x[i:i + 8192]) for i in range(0, len(x), 8192)])


def view_bank(pop, P, lin, splits, R, minhalf, rng, scale):
    """file-dropout views of every training program: R random disjoint partitions into two halves, each half plain or obfuscated (p = 0.5); plus the
    full program, plain and obfuscated.  Returns input vectors and (owner, program, partition, side) labels."""
    meta, arr, F0 = B.files(pop, 0); _, _, F1 = B.files(pop, 1); n = len(arr["proj"]); lines = arr["lines"]
    progs = [k for k, o in enumerate(P.owner) if B.split_of(o) in splits]; groups = []; lab = []; var = []
    for k in progs:
        g = P.groups[k]
        groups.append(g); lab.append((k, -1, 0)); var.append(0); groups.append(g); lab.append((k, -1, 1)); var.append(1)
        if len(g) < 2: continue
        for r in range(R):
            o = rng.permutation(g); A = []; Bb = []; la = lb = 0
            for i in o:
                if la <= lb: A.append(i); la += lines[i]
                else: Bb.append(i); lb += lines[i]
            if min(la, lb) < minhalf: continue
            for side, h in ((0, A), (1, Bb)): groups.append(np.array(h)); lab.append((k, r, side)); var.append(int(rng.rand() < 0.5))
    var = np.array(var); out = np.zeros((len(groups), len(B.FAMS6) * lin[B.FAMS6[0]].Pm.shape[1]), np.float32)
    for v, Fv in ((0, F0), (1, F1)):
        sel = np.flatnonzero(var == v)
        for i in range(0, len(sel), 4000):
            ch = sel[i:i + 4000]; Xd = {f: B.hell(x) for f, x in B.agg(Fv, [groups[j] for j in ch], n).items()}
            out[ch] = torch.cat([lin[f].std(Xd[f]) @ lin[f].Pm for f in B.FAMS6], 1).mul(scale).cpu().numpy()
    del F0, F1
    print(f"  view bank {pop}: {len(progs)} training programs -> {len(groups)} views", flush=True)
    return out, lab


def main(cfg, mode):
    t0 = time.time(); torch.manual_seed(cfg["seed"]); rng = np.random.RandomState(cfg["seed"])
    base = dict(B.DEF); base.update(cfg["base"]); splits_tr = set(range(6)) if mode == "val" else set(range(7))
    data = B.load_data(base); lin = B.train(base, data, splits_tr)
    probe = torch.cat([lin[f].std(data["gh"].X[f][:2000]) @ lin[f].Pm for f in B.FAMS6], 1); scale = float(1.0 / probe.std()); del probe
    wrap0 = Wrap(lin, None, scale)
    # ---------------- training items: per owner a list of positive-pair generators over the bank
    bankX = []; owners = []; items = defaultdict(list); off = 0
    pops = [("gh", data["gh"])] + ([("sf", data["sf"])] if cfg["use_sf"] and "sf" in data else [])
    for pop, P in pops:
        Xv, lab = view_bank(pop, P, lin, splits_tr, cfg["R"], base["minhalf"], rng, scale); bankX.append(Xv)
        byprog = defaultdict(lambda: {"full": [], "half": defaultdict(dict)})
        for i, (k, r, side) in enumerate(lab):
            if r < 0: byprog[k]["full"].append(off + i)
            else: byprog[k]["half"][r][side] = off + i
        for k, d in byprog.items():
            o = P.owner[k]; items[o].append({"full": d["full"], "halves": [(h[0], h[1]) for h in d["half"].values() if 0 in h and 1 in h]})
        off += len(lab)
    fixed = defaultdict(list)                                         # owners with fixed pairs (gcj, mail)
    if cfg["use_gcj"]:
        auth, G = data["gcj"]; sel = [i for i, a in enumerate(auth) if B.split_of(a) in splits_tr]
        xa = wrap0.inp({f: G["a0"][f][sel] for f in B.FAMS6}).cpu().numpy(); xb = wrap0.inp({f: G["b0"][f][sel] for f in B.FAMS6}).cpu().numpy(); bankX += [xa, xb]
        for j, i in enumerate(sel): fixed["gcj|" + auth[i]].append((off + j, off + len(sel) + j))
        off += 2 * len(sel)
    if cfg["use_mail"]:
        auth, era, nl, MX = data["mail"]; by = defaultdict(list)
        for i, a in enumerate(auth): by[a].append(i)
        pr = [(max(r, key=lambda i: era[i]), min(r, key=lambda i: era[i])) for a, r in by.items() if len(r) >= 2 and B.split_of(a) in splits_tr]
        xa = wrap0.inp({f: MX[f][[p for p, _ in pr]] for f in B.FAMS6}).cpu().numpy(); xb = wrap0.inp({f: MX[f][[q for _, q in pr]] for f in B.FAMS6}).cpu().numpy(); bankX += [xa, xb]
        for j, (p, _) in enumerate(pr): fixed["mail|" + auth[p]].append((off + j, off + len(pr) + j))
        off += 2 * len(pr)
    bank = torch.tensor(np.concatenate(bankX), device=DEV); del bankX
    own_list = sorted(items) + sorted(fixed); print(f"bank {tuple(bank.shape)} on {DEV}, owners {len(own_list)} ({len(items)} program owners, {len(fixed)} fixed-pair owners) | {time.time() - t0:.0f}s", flush=True)
    # hard negatives: nearest stranger owner under the linear metric (full plain program views)
    rep = {}
    for o in sorted(items): rep[o] = items[o][0]["full"][0]
    for o in sorted(fixed): rep[o] = fixed[o][0][0]
    ro = list(rep); rv = Fn.normalize(bank[[rep[o] for o in ro]], dim=1); nn_idx = []
    for i in range(0, len(ro), 2048):
        S = rv[i:i + 2048] @ rv.T; S[torch.arange(S.shape[0]), torch.arange(i, i + S.shape[0])] = -9; nn_idx.append(torch.topk(S, 10, dim=1).indices.cpu())
    nn_idx = torch.cat(nn_idx).numpy(); oi = {o: i for i, o in enumerate(ro)}
    def pair_of(o):
        if o in fixed: a, b = fixed[o][rng.randint(len(fixed[o]))]; return a, b
        L = items[o]
        if len(L) >= 2 and rng.rand() < cfg["p_cross"]:
            i, j = rng.choice(len(L), 2, replace=False); pick = lambda d: (d["full"][rng.randint(len(d["full"]))] if not d["halves"] or rng.rand() < 0.5 else d["halves"][rng.randint(len(d["halves"]))][rng.randint(2)])
            return pick(L[i]), pick(L[j])
        d = L[rng.randint(len(L))]
        if d["halves"]: return d["halves"][rng.randint(len(d["halves"]))]
        return d["full"][0], d["full"][-1]                            # plain vs obfuscated twin of a program that cannot be halved
    net = Net(bank.shape[1], cfg["hid"], cfg["out"], cfg["drop"]).to(DEV); opt = torch.optim.AdamW(net.parameters(), lr=cfg["lr"], weight_decay=cfg["wd"])
    gh = data["gh"]; splits_ev = {6} if mode == "val" else {7, 8, 9}; tp = gh.testpairs({6}); vq = np.array([a for a, _, c in tp if c]); vt = np.array([b for _, b, c in tp if c])
    ghin = wrap0.inp(gh.X); best = (-1, 0); hist = []; wrap = Wrap(lin, net, scale); epochs = cfg.get("epochs_fixed") or cfg["epochs"]
    def val_metric():
        net.eval()
        with torch.no_grad():
            E = torch.cat([net(ghin[i:i + 8192]) for i in range(0, len(ghin), 8192)]); S = E[vq] @ E.T; S = (S - S.mean(1, keepdim=True)) / S.std(1, keepdim=True); S[torch.arange(len(vq)), torch.tensor(vq, device=DEV)] = -1e9
            own = S[torch.arange(len(vq)), torch.tensor(vt, device=DEV)]; r = ((S > own[:, None]).sum(1) + 1).cpu().numpy()
            same = torch.tensor(gh.owner[vq][:, None] == gh.owner[None, :], device=DEV); st = S[~same]; st = st[st > -1e8]; p99 = torch.quantile(st[torch.randperm(len(st), device=DEV)[:1_000_000]], 0.99)
            t1p = float((r <= len(gh.owner) // 100).mean()); a99 = float((own >= p99).float().mean()); return 0.5 * (t1p + a99), t1p, a99, float((r <= 1).mean())
    for ep in range(epochs):
        net.train(); perm = rng.permutation(len(ro)); seeds = perm[: (len(perm) // (cfg["bs"] // 2)) * (cfg["bs"] // 2)].reshape(-1, cfg["bs"] // 2); tl = 0
        for sd in seeds:
            batch = list(dict.fromkeys([ro[i] for i in sd] + [ro[nn_idx[i, rng.randint(10)]] for i in sd]))
            pa, pb = zip(*[pair_of(o) for o in batch]); xa = bank[list(pa)]; xb = bank[list(pb)]
            za, zb = net(xa), net(xb); L = za @ zb.T / cfg["tau"]; y = torch.arange(len(batch), device=DEV); loss = 0.5 * (Fn.cross_entropy(L, y) + Fn.cross_entropy(L.T, y))
            opt.zero_grad(); loss.backward(); opt.step(); tl += float(loss)
        if mode == "val" or ep == epochs - 1:
            m = val_metric() if mode == "val" else (0, 0, 0, 0); hist.append((ep, round(tl / len(seeds), 4)) + tuple(round(x, 4) for x in m))
            if ep % 5 == 0 or ep == epochs - 1: print(f"  epoch {ep}: loss {tl / len(seeds):.3f} val score {m[0]:.4f} (top-1% {m[1]:.3f}, >=p99 {m[2]:.3f}, top-1 {m[3]:.3f}) | {time.time() - t0:.0f}s", flush=True)
            if mode == "val":
                if m[0] > best[0]: best = (m[0], ep); torch.save(net.state_dict(), B.CM / f"mlp_{cfg['name']}_val.pt")
                elif ep - best[1] >= cfg["patience"]: break
    if mode == "val": net.load_state_dict(torch.load(B.CM / f"mlp_{cfg['name']}_val.pt")); print(f"  best epoch {best[1]} val score {best[0]:.4f}", flush=True)
    else: torch.save(net.state_dict(), B.CM / f"mlp_{cfg['name']}_test.pt")
    models = {"MLP": wrap}; fams = {"MLP": 1.0}
    if cfg["fuse_linear"] > 0:
        for f, w in base["fams"].items(): models[f] = lin[f]; fams[f] = w * cfg["fuse_linear"] / sum(base["fams"].values())
    bcfg = dict(base); bcfg.update({"name": cfg["name"], "fams": fams, "norm": cfg["norm"], "K": cfg["K"]})
    res, _ = B.run_bench(bcfg, data, mode, models=models); res["mlp_cfg"] = cfg; res["history"] = hist; res["best_epoch"] = best[1]
    json.dump(res, open(B.RES / f"{cfg['name']}_{mode}.json", "w"), indent=1); print("wrote", B.RES / f"{cfg['name']}_{mode}.json", f"{time.time() - t0:.0f}s", flush=True)
    return res, models, data


if __name__ == "__main__":
    arg = sys.argv[1]; cfgs = json.load(open(arg)) if os.path.exists(arg) else json.loads(arg); cfgs = cfgs if isinstance(cfgs, list) else [cfgs]; mode = os.environ.get("MODE", "val")
    for c in cfgs:
        cfg = dict(DEFM); cfg.update(c)
        if (B.RES / f"{cfg['name']}_{mode}.json").exists() and not os.environ.get("FORCE"): print("exists:", cfg["name"]); continue
        main(cfg, mode); torch.cuda.empty_cache()
