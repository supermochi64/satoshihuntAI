"""Leave-one-marker-out sensitivity of the 228 variety panel (24 Nov 2026).  Box: reads the 228 cache satoshis_ssd/variant/variety_rows.pkl.  usage: python3 228b_variety_sensitivity.py"""
import importlib.util, json, math, pickle, os, sys
import numpy as np
sys.argv = ["x"]
sp = importlib.util.spec_from_file_location("v", __import__('os').path.expanduser('~') + "/satoshis/analysis/scripts/228_variety_panel.py"); V = importlib.util.module_from_spec(sp); sp.loader.exec_module(V)
rows = pickle.load(open(os.path.expanduser("~/satoshis_ssd/variant/variety_rows.pkl"), "rb"))
lab = [(x[3], 1 if x[3]["uk"] / (x[3]["uk"] + x[3]["us"]) >= 0.8 else 0) for x in rows if x[3]["uk"] / (x[3]["uk"] + x[3]["us"]) >= 0.8 or x[3]["uk"] / (x[3]["uk"] + x[3]["us"]) <= 0.2]
sp = importlib.util.spec_from_file_location("l219", __import__('os').path.expanduser('~') + "/satoshis/analysis/scripts/219_layer_split.py"); L = importlib.util.module_from_spec(sp); sp.loader.exec_module(L)
Md = L.media(); sat = V.counts("\n".join(t for m in ("forum", "list_email", "private_email") for _, t, _ in Md[m]))
rate = {}
for k in V.KEYS:
    r = {}
    for y in (0, 1):
        A = sum(c[k][0] for c, l in lab if l == y); B = sum(c[k][1] for c, l in lab if l == y); r[y] = (A + 1) / (A + B + 2)
    rate[k] = r
def score(c, keys):
    s = 0.0
    for k in keys:
        a, b = c[k]; n = a + b
        if not n: continue
        w = min(1.0, 10 / n); pu, pa = rate[k][1], rate[k][0]; s += w * (a * math.log(pu / pa) + b * math.log((1 - pu) / (1 - pa)))
    return s
def evalset(keys, tag):
    sc = np.array([score(c, keys) for c, l in lab]); y = np.array([l for c, l in lab]); used = np.array([sum(sum(c[k]) for k in keys) for c, l in lab]) >= 5
    uk, us = sc[(y == 1) & used], sc[(y == 0) & used]; s0 = score(sat, keys); h = lambda a: (np.abs(a - s0) <= 0.5).mean() + 1e-4
    contrib = {k: round(score(sat, [k]), 2) for k in keys if sum(sat[k])}
    print(f"{tag:34s} Satoshi {s0:6.2f} | pct UK {(uk < s0).mean():.2f} US {(us < s0).mean():.2f} | LR British {h(uk) / h(us):6.2f} | per-marker log-LR {contrib}")
G = [k for k in V.M if V.M[k][3] == "grammar"]
evalset(G, "grammar")
for k in G:
    if sum(sat[k]): evalset([g for g in G if g != k], f"grammar without {k}")
evalset(G + ["quote"], "grammar+quote")
evalset([g for g in G if g != "date"] + ["quote"], "grammar+quote without date")
