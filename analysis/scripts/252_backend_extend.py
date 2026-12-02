#!/usr/bin/env python3
"""Production verifier backend (142, unchanged) plus extra venues that are projected but take no part in training.

Why: adding a venue to 142's VENUES would change the training set (PCA, total covariance, whitening venues) and so the production model.  Here the backend is
trained exactly as `NO_NEURAL=1 142_backend.py eval 5` trains it (same Data, normalise, lda_plda, project calls), and each extra venue is
  normalised with its own per-venue mean / std (as 142 does for every venue), projected with the same matrices P, appended with split = test and its own
  identities (key = author string, as for Stack Overflow).  Benchmarks and fusion fitting are skipped (143 uses fixed weights from WL).
Writes VIEWS_DIR/backend_minch<k><TAG>.pt (same layout as 142's file, plus 'P', 'extra_stats', 'extra_venues') and reports how far the retrained production
rows are from the production backend file (sanity: the code path is identical, GPU arithmetic may differ in the last digits).

usage: VIEWS_DIR=<dir with symlinks to every production venue + extra venues> NO_NEURAL=1 EXTRA=sf,su TAG=_sfsu python 252_backend_extend.py [MINCH]
       REF=<production backend .pt> to compare (default: ~/satoshis_ssd/sat_views/backend_minch5.pt)
"""
import importlib.util, json, os, sys, time
from pathlib import Path
import numpy as np, torch

HERE = Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location("b142", HERE / "142_backend.py"); B = importlib.util.module_from_spec(sp); sys.modules["b142"] = B
_argv = sys.argv; sys.argv = [_argv[0], "eval"]; sp.loader.exec_module(B); sys.argv = _argv
DEV = B.DEV; minch = int(sys.argv[1]) if len(sys.argv) > 1 else 5; TAG = os.environ.get("TAG", "_ext"); EXTRA = [v for v in os.environ.get("EXTRA", "").split(",") if v]
assert not os.environ.get("NAP"), "run without NAP"; t0 = time.time()

D = B.Data(minch); D.normalise()
print("profiles", D.N, {v: int((D.venue == v).sum()) for v in B.VENUES}, flush=True)
Y, models, P = {}, {}, {}
for k in D.views:
    Pk, psi, s, e, nid, nsl = B.lda_plda(D, k, dim=min(300, D.X[k].shape[1] - 4), pca=min(500, D.X[k].shape[1])); Y[k] = B.project(D, k, Pk); models[k] = (psi, s, e); P[k] = Pk
    print(k, "LDA on", nid, "identities /", nsl, "slots | dims", len(psi), flush=True)

venue, author, era, n = list(D.venue), list(D.author), list(D.era), list(D.n); nv = {k: list(D.nv[k]) for k in D.views}; ident = list(D.ident); split = list(D.split)
nid0 = int(D.ident.max()) + 1; ext_stats = {}; Yx = {k: [] for k in D.views}
for v in EXTRA:
    d = B.VIEWS / v; meta = json.load(open(d / "slots.json")); nc = np.load(d / "n_chunks.npy"); keep = nc >= int(os.environ.get("MINCH_" + v.upper(), minch)); ext_stats[v] = {}
    for k in D.views:
        X = torch.from_numpy(np.load(d / f"{k}_slot.npy")[keep].astype(np.float32)).to(DEV); mu, sd = X.mean(0), X.std(0) + 1e-5; Z = (X - mu) / sd
        Yx[k].append((Z @ P[k]).cpu()); ext_stats[v][k] = (mu.cpu(), sd.cpu())
    rows = [m for m, kp in zip(meta, keep) if kp]
    for (a, e, _), c in zip(rows, nc[keep]):
        venue.append(v); author.append(a); era.append(e); n.append(float(c)); ident.append(nid0); nid0 += 1; split.append(2)
        for k in D.views: nv[k].append(float(c))
    print(v, "extra profiles", len(rows), "of", len(meta), "slots (>=", minch, "chunks)", flush=True)
Yall = {k: torch.cat([Y[k].cpu()] + Yx[k]) for k in D.views}

ref = Path(os.environ.get("REF", os.path.expanduser("~/satoshis_ssd/sat_views/backend_minch5.pt")))
if ref.exists():
    R = torch.load(ref, weights_only=False)
    if len(R["venue"]) == D.N and list(R["author"]) == list(D.author):
        for k in D.views:
            a, b = Y[k].cpu().float(), R["Y"][k].float(); cs = torch.nn.functional.cosine_similarity(a, b, dim=1)
            print(f"check vs production backend, view {k}: per-row cosine min {float(cs.min()):.5f} median {float(cs.median()):.5f}", flush=True)
    else: print("production backend has a different row set:", len(R["venue"]), "vs", D.N, flush=True)
    del R

torch.save({"Y": {k: v.half() for k, v in Yall.items()}, "models": {k: [t.cpu() for t in m] for k, m in models.items()}, "venue": np.array(venue), "author": author, "era": np.array(era),
            "n": np.array(n, np.float32), "nv": {k: np.array(x, np.float32) for k, x in nv.items()}, "ident": np.array(ident), "split": np.array(split), "fuse": None,
            "P": {k: v.cpu() for k, v in P.items()}, "extra_stats": ext_stats, "extra_venues": EXTRA}, B.VIEWS / f"backend_minch{minch}{TAG}.pt")
print(f"written {B.VIEWS / f'backend_minch{minch}{TAG}.pt'} in {time.time() - t0:.0f}s", flush=True)
