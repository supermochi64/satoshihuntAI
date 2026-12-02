"""Who was the 2010 coin buyer 1PYYjU95... that received 500 BTC from Satoshi on 17 May 2010?  (24 Nov 2026, holistic pass follow-up, LEADS V62)
Builds a wallet-level (H1 common-input cluster) flow graph from the partner's chain graph (233) for heights <= HMAX and walks out from the
buyer's wallet up to DEPTH hops in both directions, never passing through hubs (>= 300 addresses or >= 3,000 receives).  Every wallet that
holds an address a BitcoinTalk member posted as his own (234 table, own == 1) or a named public anchor (Satoshi's coins, Malmi's 2009
mining wallet, New Liberty Standard's 2009 wallets, the pizza transaction's two sides) is labelled; every labelled wallet reached is
reported with its path, BTC on each edge and dates.  A null: the same walk from 300 random non-hub wallets active in 2010 with a similar
number of counterparties, counting how often a labelled wallet is reached within 1 / 2 / 3 hops.
Public data only; a link through a trade is not identity (exchangers and buyers touch many people).
usage: python3 231b_buyer_trace.py GRAPH_DIR PATOSHI_JSON MENTIONS_JSONL_GZ [ADDRESS]      (box)"""
import collections, gzip, importlib.util, json, os, random, sys, time
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent; ROOT = HERE.parents[1]
spec = importlib.util.spec_from_file_location("q236", HERE / "236_onchain_query.py"); Q = importlib.util.module_from_spec(spec); spec.loader.exec_module(Q)
HMAX = int(os.environ.get("HMAX", "140000")); DEPTH = int(os.environ.get("DEPTH", "3")); random.seed(7)
ANCHOR_TX = {"Malmi (sirius-m) 2009 mining wallet: inputs of the 5,050 BTC trade to NLS": ("7dff938918f07619abd38e4510890396b1cef4fbeca154fb7aafba8843295ea2", "in"),
             "New Liberty Standard: receiver of the 5,050 BTC trade": ("7dff938918f07619abd38e4510890396b1cef4fbeca154fb7aafba8843295ea2", "out"),
             "Laszlo: payer of the pizza transaction (22 May 2010)": ("a1075db55d416d3ca199f55b6084e2115b9345e16c5cf302fc80e9d5fbf5d48d", "in"),
             "jercos: payee of the pizza transaction": ("a1075db55d416d3ca199f55b6084e2115b9345e16c5cf302fc80e9d5fbf5d48d", "out")}


def main(gdir, patfile, mentions, target):
    t0 = time.time(); g = Q.G(gdir, patfile)
    t_h = np.asarray(g.t_h); ntx = int(np.searchsorted(t_h, HMAX, side="right"))
    in_start, out_start = np.asarray(g.in_start), np.asarray(g.out_start); cl1 = np.asarray(g.cl1); t_cb = np.asarray(g.t_cb[:ntx]).astype(bool)
    nout = int(out_start[ntx]); o_addr = np.asarray(g.o_addr[:nout]); o_tx = np.asarray(g.o_tx[:nout]); o_val = np.asarray(g.o_val[:nout]); t_time = np.asarray(g.t_time)
    i_addr = np.asarray(g.i_addr[:int(in_start[ntx])])
    src_tx = np.full(ntx, -1, np.int64); nc = ~t_cb; src_tx[nc] = cl1[i_addr[in_start[:ntx][nc]]]
    src = src_tx[o_tx]; dst = cl1[o_addr]; m = (src >= 0) & (src != dst)
    E = collections.defaultdict(lambda: [0, 10 ** 12, 0])                     # (src, dst) -> [satoshi, first time, n outputs]
    for s, d, v, t in zip(src[m].tolist(), dst[m].tolist(), o_val[m].tolist(), t_time[o_tx[m]].tolist()):
        e = E[(s, d)]; e[0] += v; e[1] = min(e[1], t); e[2] += 1
    OUT, IN = collections.defaultdict(list), collections.defaultdict(list)
    for (s, d) in E: OUT[s].append(d); IN[d].append(s)
    size = np.bincount(cl1); recv = np.bincount(cl1, weights=np.asarray(g.addr_nrecv), minlength=len(size))
    hub = lambda c: size[c] >= 300 or recv[c] >= 3000
    print(f"wallet graph to height {HMAX}: {len(E)} edges, {time.time() - t0:.0f}s", flush=True)
    # ---- labels
    lab = collections.defaultdict(set)
    for l in gzip.open(mentions, "rt"):
        x = json.loads(l)
        if x.get("own") != 1: continue
        a = g.addr_id(x["addr"])
        if a >= 0: lab[int(cl1[a])].add(f"forum:{x['handle']}")
    pat = set(json.load(open(patfile))["heights"]); cbs = np.nonzero(t_cb)[0]
    for t in cbs[np.isin(t_h[cbs], list(pat))]:
        for o in range(out_start[t], out_start[t + 1]): lab[int(cl1[o_addr[o]])].add("SATOSHI (Patoshi coinbase)")
    for name, (txid, side) in ANCHOR_TX.items():
        t = g.txidx(txid)
        if t < 0 or t >= ntx: print("anchor tx missing:", name); continue
        if side == "in": lab[int(cl1[g.i_addr[in_start[t]]])].add(name)
        else:
            for o in range(out_start[t], out_start[t + 1]): lab[int(cl1[o_addr[o]])].add(name)
    def walk(c0, depth=DEPTH):
        seen = {c0: (0, None, None)}; frontier = [c0]; found = []
        for dpt in range(1, depth + 1):
            nxt = []
            for c in frontier:
                for d, direction in [(x, "->") for x in OUT[c]] + [(x, "<-") for x in IN[c]]:
                    if d in seen: continue
                    seen[d] = (dpt, c, direction)
                    if lab.get(d) and d != c0: found.append((dpt, d))
                    if not hub(d): nxt.append(d)
            frontier = nxt
        return seen, found
    def path(seen, d):
        p = []
        while seen[d][1] is not None:
            dpt, c, direction = seen[d]; e = E[(c, d)] if direction == "->" else E[(d, c)]
            p.append({"from": int(c), "dir": direction, "to": int(d), "btc": round(e[0] / 1e8, 2), "first": time.strftime("%Y-%m-%d", time.gmtime(e[1])),
                      "to_size": int(size[d]), "to_hub": bool(hub(d)), "to_labels": sorted(lab.get(d, []))[:6]}); d = c
        return p[::-1]
    a0 = g.addr_id(target); c0 = int(cl1[a0]); seen, found = walk(c0)
    res = {"target": target, "cluster": c0, "hmax": HMAX, "depth": DEPTH, "labelled_reached": []}
    for dpt, d in sorted(found):
        res["labelled_reached"].append({"hops": dpt, "cluster": int(d), "labels": sorted(lab[d]), "size": int(size[d]), "hub": bool(hub(d)), "path": path(seen, d)})
    direct = []
    for d in OUT[c0] + IN[c0]:
        e = E.get((c0, d)) or E.get((d, c0)); dirn = "->" if (c0, d) in E else "<-"
        direct.append({"dir": dirn, "cluster": int(d), "btc": round(e[0] / 1e8, 2), "first": time.strftime("%Y-%m-%d", time.gmtime(e[1])), "size": int(size[d]), "hub": bool(hub(d)),
                       "labels": sorted(lab.get(d, []))[:6], "their_degree": len(OUT[d]) + len(IN[d])})
    res["direct"] = sorted(direct, key=lambda r: -r["btc"])
    # ---- null: random non-hub wallets active in 2010 with a similar degree
    deg0 = len(OUT[c0]) + len(IN[c0])
    cand = [c for c in set(OUT) | set(IN) if not hub(c) and 0.5 * deg0 <= len(OUT[c]) + len(IN[c]) <= 2 * deg0 and c != c0]
    random.shuffle(cand); hits = collections.Counter(); n = 0; anyh = collections.Counter()
    for c in cand[:300]:
        _, f = walk(c); n += 1; ds = {d for _, d in f}
        for k in (1, 2, 3):
            if any(dp <= k for dp, _ in f): anyh[k] += 1
        for _, d in f:
            for L in lab[d]: hits[L.split(":")[0] if L.startswith("forum:") else L] += 1
    res["null"] = {"wallets": n, "degree_range": [0.5 * deg0, 2 * deg0], "share_reaching_any_label_within": {k: round(anyh[k] / max(n, 1), 3) for k in (1, 2, 3)},
                   "mean_labelled_reached": round(sum(hits.values()) / max(n, 1), 2),
                   "named_anchor_share": {k: round(v / max(n, 1), 3) for k, v in hits.items() if not k.startswith("forum")}}
    o = ROOT / "analysis/results/onchain/buyer_trace_1PYY.json"; json.dump(res, open(o, "w"), indent=1)
    print(f"target wallet {c0} (size {size[c0]}), direct counterparties {deg0}; labelled wallets reached within {DEPTH} hops: {len(found)}", flush=True)
    for r in res["labelled_reached"][:40]:
        print(f"  hops {r['hops']} {r['labels'][:4]} size {r['size']}{' HUB' if r['hub'] else ''} | " + " ; ".join(f"{p['dir']}{p['to']}({p['btc']} BTC {p['first']}{' HUB' if p['to_hub'] else ''})" for p in r["path"]), flush=True)
    print("null:", json.dumps(res["null"]), flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "1PYYjU95wUM9XDz8mhkuC1ZcYrn4tB3vXe")
