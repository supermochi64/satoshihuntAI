"""Top-20 deep dive v86, group C (30 Nov 2026), step 3: where the group-C units sit in 295's pre-registered S1 sensitivity (ordering restricted to units of
>= 4,640 words, the smallest calibrated true unit) and in the live refit ordering, per channel.  295 is imported read-only; its S1_refit computation is
repeated exactly (refit G-verified table from refit.json, inner tables from 295.tables()).  Prose is a controllable channel: description / shortlist only.
usage (box): UNITS_FILE=... python 296c_s1.py  -> satoshis_ssd/dd296c/s1.private.json, analysis/results/deep_dive_v86c/prose_s1.json (codenames only)"""
import importlib.util, json, os, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; W = Path(os.path.expanduser("~/satoshis_ssd/dd296c"))
sp = importlib.util.spec_from_file_location("p295", HERE / "295_prose_full.py"); P = importlib.util.module_from_spec(sp); sys.modules["p295"] = P; sp.loader.exec_module(P)
UNITS = json.load(open(os.environ.get("UNITS_FILE", str(W / "units.private.json"))))

inner, cv = P.tables(); tab = json.load(open(P.WD / "refit.json"))["tables"]["G_verified"]
Z = np.load(P.WD / "satoshi_orderings_full.npz"); R = np.load(P.WD / "satoshi_orderings_refit.npz"); nn = json.load(open(P.WD / "names_full.json")); sat = Z["sat"]
z = np.load(P.FUSION / "units.npz", allow_pickle=True); wmap = dict(zip(z["names"].tolist(), z["words"].tolist())); w = np.array([wmap.get(x, 10 ** 9) for x in nn])
s1 = sat | (w < 4640); K1 = P.ksum2(Z["ch_up"], Z["ch_idio"], s1, inner, "quantile", P.KROUND); L1, N1 = P.outer_lr(K1, tab, s1, "quantile")
K0 = np.round(R["K_sum2"], 9); ix = {n: i for i, n in enumerate(nn)}; priv = {}; pub = {}


def block(K, mask, k):
    a = K[~mask]; return [int((a > k).sum()) + 1, int((a >= k).sum())]


for slug, d in UNITS.items():
    for u in d["units"]:
        i = ix.get(u)
        if i is None: continue
        k1 = round(float(K1[i]), 9) if not s1[i] else None
        row = {"words_fusion": int(w[i]), "live_K_sum2": float(K0[i]), "live_block": block(K0, sat, K0[i]), "live_LR": float(R["LR"][i]),
               "up_inner_LR": float(Z["ch_up"][i]), "up_block": block(np.round(Z["ch_up"], 9), sat, round(float(Z["ch_up"][i]), 9)),
               "idio_inner_LR": float(Z["ch_idio"][i]), "idio_block": block(np.round(Z["ch_idio"], 9), sat, round(float(Z["ch_idio"][i]), 9)),
               "S1_N": int(N1), "S1_block": block(np.round(K1, 9), s1, k1) if k1 is not None else None, "S1_LR": float(L1[i]) if k1 is not None else None}
        priv[u] = {**row, "code": d["code"]}; pub[f"{d['code']} member {d['units'].index(u) + 1}"] = row; print(d["code"], u, row, flush=True)
json.dump(priv, open(W / "s1.private.json", "w"), indent=1); out = ROOT / "analysis/results/deep_dive_v86c"; out.mkdir(parents=True, exist_ok=True)
json.dump(pub, open(out / "prose_s1.json", "w"), indent=1)
