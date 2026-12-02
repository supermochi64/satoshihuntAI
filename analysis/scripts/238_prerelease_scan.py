#!/usr/bin/env python3
"""238_prerelease_scan.py - transactions and coinbases that show a client mechanic BEFORE the public release that
shipped it (so they were made by an SVN/development build: Satoshi or one of the few trunk builders).

Usage (box): .venv/bin/python analysis/scripts/238_prerelease_scan.py ONC_DIR OUT_JSON

Dated mechanics (from the v0.1.0/0.1.3/0.1.5 sources and the SVN history in the git mirror):
  M0  <= 0.1.5 (Jan - Oct 2009): change at vout[1], paid back to the P2PK key of the first selected coin (an input key)
  M1  SVN 99cef996c 2009-10-21 (Satoshi's first SVN commit), public in 0.2.0 2009-12-16 22:45 UTC:
      change to a NEW key, P2PK, position random (vout[0] or vout[1])
  M2  SVN 75199de53 2010-02-20 (SVN 0.2.4/0.2.5; 0.2.x were SVN-only), public in 0.3.0 2010-07-06:
      change uses the payment's script type -> an address payment gives TWO P2PKH outputs
  C1  SVN 103849419 2010-10-09 (rev 163, "0.3.13.3") to 5cbf75324 2010-10-19: coinbase scriptSig WITHOUT nBits push
  C2  SVN 5cbf75324 2010-10-19, public 0.3.14 2010-10-21: nBits + CBigNum(nExtraNonce) with nExtraNonce < 0x7f
  F1  SVN 107d9e288 2009-12-06, public 0.2.0 2009-12-16: free if < 60,000 bytes (was < 10,000)
Two-output transactions only (the stock client could not pay two payees before sendmany, Dec 2010).
For every pre-release hit: input provenance (source coinbase heights, Patoshi or not, H1 cluster), outputs and
their later spends, and flags for Satoshi's coins and for 1PYYjU95 / its counterparties.
"""
import csv, json, os, sys, time
from collections import Counter, defaultdict
from datetime import datetime, timezone
import numpy as np

D = lambda s: datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc).timestamp()
T_M1, T_020 = D("2009-10-21 00:00"), D("2009-12-16 22:45")
T_M2, T_030 = D("2010-02-20 00:00"), D("2010-07-06 00:00")
T_C1, T_C1e, T_0314 = D("2010-10-09 00:00"), D("2010-10-19 23:59"), D("2010-10-21 16:39")
T_F1 = D("2009-12-06 00:00")
B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def b58enc(key):
    import hashlib
    if key[0] == 0xff:
        return "nonstd:" + key[1:9].hex()
    raw = key + hashlib.sha256(hashlib.sha256(key).digest()).digest()[:4]
    n = int.from_bytes(raw, "big"); s = ""
    while n:
        n, r = divmod(n, 58); s = B58[r] + s
    return "1" * (len(raw) - len(raw.lstrip(b"\x00"))) + s


def b58dec(s):
    n = 0
    for c in s:
        n = n * 58 + B58.index(c)
    return n.to_bytes(25, "big")[:21]


def main():
    onc, outp = sys.argv[1], sys.argv[2]
    g = os.path.join(onc, "graph")
    L = lambda k: np.load(os.path.join(g, k + ".npy"), mmap_mode="r")
    t_h = np.asarray(L("t_h")); t_time = np.asarray(L("t_time")); t_cb = np.asarray(L("t_cb"))
    t_nin = np.asarray(L("t_nin")); t_nout = np.asarray(L("t_nout")); t_size = np.asarray(L("t_size")); fee = np.asarray(L("fee"))
    t_id = L("t_id"); in_start = np.asarray(L("in_start")); out_start = np.asarray(L("out_start"))
    o_addr = np.asarray(L("o_addr")); o_st = np.asarray(L("o_st")); o_val = np.asarray(L("o_val")); o_tx = np.asarray(L("o_tx"))
    o_spent = np.asarray(L("o_spent")); i_addr = np.asarray(L("i_addr")); i_g = np.asarray(L("i_g"))
    first_out = np.asarray(L("addr_first_out")); cl1 = np.asarray(L("cl1")); addr_key = np.asarray(L("addr_key"))
    sz1 = np.bincount(cl1)
    A = lambda a: b58enc(bytes(addr_key[a]))
    TX = lambda t: bytes(t_id[t])[::-1].hex()
    ts = lambda t: datetime.fromtimestamp(int(t_time[t]), timezone.utc).strftime("%Y-%m-%d %H:%M")
    rows = {}
    for r in csv.DictReader(open(os.path.join(onc, "ref/early_blocks_0_120000.csv"))):
        rows[int(r["height"])] = r
    lopp = set(json.load(open(os.path.join(onc, "patoshi_heights.json")))["heights"])
    pat = (lopp - {2577, 24504, 49174}) | {14450}
    cbt = np.nonzero(t_cb)[0]

    def find(s):
        k = np.frombuffer(b58dec(s), dtype="S21")[0]
        p = int(np.searchsorted(addr_key, k))
        return p if p < len(addr_key) and addr_key[p] == k else -1

    # Satoshi set (corrected Patoshi coinbases + e-mail seeds) as clusters
    sat_addr = set(int(o_addr[out_start[cbt[h]]]) for h in pat if h < len(cbt))
    for s in ["1GtkM4wviwohP192tec9g83hd9X5qtbk9j", "1PhUXucRd8FzQved2KGK3g1eKfTHPGjgFu", "18jANvQ6AuVGJnea4EhmXiAf6bHR5qKjPB"]:
        a = find(s)
        if a >= 0:
            sat_addr.add(a)
    sat_cl = set(int(cl1[a]) for a in sat_addr)
    # 1PYYjU95 cluster and its counterparties (1 tx away)
    buyer = find("1PYYjU95wUM9XDz8mhkuC1ZcYrn4tB3vXe"); bcl = int(cl1[buyer])
    bmem = np.nonzero(cl1 == bcl)[0]; bm = np.zeros(len(cl1), bool); bm[bmem] = True
    tx_in = np.unique(o_tx[bm[o_addr]])
    i_tx = np.repeat(np.arange(len(t_h), dtype=np.int64), t_nin)
    tx_out = np.unique(i_tx[bm[i_addr]])
    cp = set()
    for t in tx_in:
        cp.update(int(cl1[i_addr[j]]) for j in range(in_start[t], in_start[t + 1]))
    for t in tx_out:
        cp.update(int(cl1[o_addr[gg]]) for gg in range(out_start[t], out_start[t + 1]))
    cp.discard(bcl)
    cp = {c for c in cp if sz1[c] < 300}          # hubs excluded
    R = {"mechanics": __doc__, "buyer_cluster": bcl, "buyer_counterparty_clusters_nonhub": len(cp)}

    # ---------------- two-output transaction classification, 2009-01 .. 2010-12
    hmax = int(np.searchsorted(t_time, D("2011-01-01 00:00")))
    cand = np.nonzero((t_cb[:hmax] == 0) & (t_nout[:hmax] == 2) & (t_nin[:hmax] >= 1))[0]
    week = lambda t: datetime.fromtimestamp(int(t_time[t]), timezone.utc).strftime("%G-W%V")
    weekly = defaultdict(Counter)
    hits = []
    def prov(t):
        ins = []
        for j in range(in_start[t], in_start[t + 1]):
            st = int(o_tx[i_g[j]]); a = int(i_addr[j])
            cbh = int(t_h[st]) if t_cb[st] else None
            ins.append({"addr": A(a), "btc": int(o_val[i_g[j]]) / 1e8, "src_tx": TX(st)[:16], "src_time": ts(st),
                        "coinbase_h": cbh, "patoshi": (cbh in pat) if cbh is not None else None,
                        "extranonce": (int(rows[cbh]["extranonce"] or 0) if cbh is not None and cbh in rows else None),
                        "cl": int(cl1[a]), "cl_size": int(sz1[cl1[a]]), "sat": int(cl1[a]) in sat_cl,
                        "buyer_side": int(cl1[a]) == bcl or int(cl1[a]) in cp})
        outs = []
        for gg in range(out_start[t], out_start[t + 1]):
            a = int(o_addr[gg]); s = int(o_spent[gg])
            outs.append({"n": int(gg - out_start[t]), "addr": A(a), "btc": int(o_val[gg]) / 1e8,
                         "type": {1: "P2PK", 2: "P2PKH", 3: "P2SH"}.get(int(o_st[gg]), "other"),
                         "new": bool(first_out[a] == gg), "cl": int(cl1[a]), "cl_size": int(sz1[cl1[a]]),
                         "sat": int(cl1[a]) in sat_cl, "buyer_side": int(cl1[a]) == bcl or int(cl1[a]) in cp,
                         "spent": ts(s) if s >= 0 else None, "spent_tx": TX(s)[:16] if s >= 0 else None})
        return ins, outs
    cls_of = {}
    for t in cand:
        ia = set(int(x) for x in i_addr[in_start[t]:in_start[t + 1]])
        g0, g1 = int(out_start[t]), int(out_start[t]) + 1
        a0, a1 = int(o_addr[g0]), int(o_addr[g1]); s0, s1 = int(o_st[g0]), int(o_st[g1])
        m0, m1 = a0 in ia, a1 in ia
        n0, n1 = first_out[a0] == g0, first_out[a1] == g1
        if m1 and not m0:
            c = "M0_samekey_pos1"
        elif m0 and not m1:
            c = "samekey_pos0"            # neither 0.1.x (pos1) nor 0.2 (new key) - other software or both mine
        elif m0 and m1:
            c = "both_inputs"
        elif s0 == 2 and s1 == 1 and n1:
            c = "M1_newP2PK_change_pos1"
        elif s0 == 1 and s1 == 2 and n0:
            c = "M1_newP2PK_change_pos0"
        elif s0 == 1 and s1 == 1 and (n0 or n1):
            c = "P2PK_P2PK_new"          # IP payment (0.2+ with new-key change) or pay-to-IP of anything
        elif s0 == 2 and s1 == 2 and (n0 or n1):
            c = "M2_P2PKH_P2PKH"
        else:
            c = "other"
        cls_of[int(t)] = c
        weekly[week(t)][c] += 1
        tt = int(t_time[t])
        pre = None
        if c.startswith("M1_") and T_M1 <= tt < T_020:
            pre = "M1_before_0.2.0"
        elif c.startswith("M1_") and tt < T_M1:
            pre = "M1_before_SVN_commit"
        elif c == "M2_P2PKH_P2PKH" and tt < T_030:
            pre = "M2_before_0.3.0" if tt >= T_M2 else "M2_before_SVN_commit"
        elif c == "P2PK_P2PK_new" and tt < T_020:
            pre = "P2PK_P2PK_before_0.2.0"
        elif c == "samekey_pos0" and tt < T_020:
            pre = "samekey_pos0_2009"
        if pre:
            ins, outs = prov(int(t))
            hits.append({"kind": pre, "class": c, "tx": TX(int(t)), "height": int(t_h[t]), "time": ts(int(t)),
                         "fee": int(fee[t]) / 1e8, "size": int(t_size[t]), "ins": ins, "outs": outs,
                         "touches_satoshi": any(x["sat"] for x in ins + outs),
                         "touches_buyer_side": any(x["buyer_side"] for x in ins + outs)})
    R["weekly_two_output_classes"] = {w: dict(c) for w, c in sorted(weekly.items())}
    R["prerelease_hits"] = hits
    R["hit_counts"] = dict(Counter(h["kind"] for h in hits))
    # null: same classes in the first 8 weeks after the public release, and by how many distinct clusters
    def window(c0, a, b):
        ts_ = [t for t, c in cls_of.items() if c in c0 and a <= t_time[t] < b]
        cl = Counter(int(cl1[i_addr[in_start[t]]]) for t in ts_)
        return {"tx": len(ts_), "distinct_input_clusters": len(cl), "top_cluster_share": round(max(cl.values()) / len(ts_), 3) if ts_ else None}
    W8 = 8 * 7 * 86400
    R["null_after_release"] = {
        "M1_8w_after_0.2.0": window({"M1_newP2PK_change_pos1", "M1_newP2PK_change_pos0"}, T_020, T_020 + W8),
        "M1_8w_before_0.2.0": window({"M1_newP2PK_change_pos1", "M1_newP2PK_change_pos0"}, T_020 - W8, T_020),
        "M0_8w_before_0.2.0": window({"M0_samekey_pos1"}, T_020 - W8, T_020),
        "M0_8w_after_0.2.0": window({"M0_samekey_pos1"}, T_020, T_020 + W8),
        "M2_8w_after_0.3.0": window({"M2_P2PKH_P2PKH"}, T_030, T_030 + W8),
        "M2_window_SVN_only": window({"M2_P2PKH_P2PKH"}, T_M2, T_030),
        "M1_in_M2_window": window({"M1_newP2PK_change_pos1", "M1_newP2PK_change_pos0"}, T_M2, T_030)}
    print("hits", R["hit_counts"], R["null_after_release"], flush=True)

    # ---------------- F1: free large transactions around 0.2.0
    big = np.nonzero((t_cb[:hmax] == 0) & (t_size[:hmax] >= 10000))[0]
    R["large_tx"] = [{"tx": TX(int(t)), "time": ts(int(t)), "size": int(t_size[t]), "fee": int(fee[t]) / 1e8, "nin": int(t_nin[t]),
                      "in_cl": int(cl1[i_addr[in_start[t]]]), "in_cl_size": int(sz1[cl1[i_addr[in_start[t]]]]),
                      "sat": int(cl1[i_addr[in_start[t]]]) in sat_cl}
                     for t in big if t_time[t] < D("2010-03-01 00:00")]

    # ---------------- coinbase scriptSig layout by block
    cbw = defaultdict(Counter); c1hits = []
    for h in range(1, min(120001, len(cbt))):
        r = rows.get(h)
        if not r:
            continue
        sh = bytes.fromhex(r["coinbase_scriptsig_hex"]); tt = int(r["time_unix"])
        bits = bytes.fromhex(r["bits"])[::-1]
        if len(sh) >= 5 and sh[0] == 4 and sh[1:5] == bits:
            rest = sh[5:]
            if rest and 1 <= rest[0] <= 75:
                ln = rest[0]; val = int.from_bytes(rest[1:1 + ln], "little") if ln <= 8 else -1
                c = "bits+xn<0x7f" if 0 < val < 0x7f and len(rest) == 1 + ln else ("bits+xn" if len(rest) == 1 + ln else "bits+xn+extra")
            elif rest and 0x51 <= rest[0] <= 0x60:
                c = "bits+OP_N"
            else:
                c = "bits+other"
        elif len(sh) >= 1 and 1 <= sh[0] <= 75 and len(sh) == 1 + sh[0]:
            c = "single_push_no_bits"
        else:
            c = "other"
        wk = datetime.fromtimestamp(tt, timezone.utc).strftime("%G-W%V")
        cbw[wk][c] += 1
        if c in ("single_push_no_bits", "other", "bits+other") and tt >= D("2010-06-01 00:00") and tt < D("2010-12-31 00:00"):
            a = int(o_addr[out_start[cbt[h]]])
            s = int(o_spent[out_start[cbt[h]]])
            c1hits.append({"height": h, "time": datetime.fromtimestamp(tt, timezone.utc).strftime("%Y-%m-%d %H:%M"), "class": c,
                           "scriptsig": r["coinbase_scriptsig_hex"][:40], "addr": A(a), "cl": int(cl1[a]), "cl_size": int(sz1[cl1[a]]),
                           "in_C1_window": T_C1 <= tt <= T_C1e + 86400 * 2, "spent": ts(s) if s >= 0 else None,
                           "sat": int(cl1[a]) in sat_cl, "buyer_side": int(cl1[a]) == bcl or int(cl1[a]) in cp})
    R["coinbase_weekly"] = {w: dict(c) for w, c in sorted(cbw.items()) if w >= "2010-W30" and w <= "2010-W52"}
    R["coinbase_nonstandard_2010H2"] = c1hits
    print("coinbase nonstandard 2010H2", Counter(x["class"] for x in c1hits), sum(x["in_C1_window"] for x in c1hits), flush=True)
    json.dump(R, open(outp, "w"), indent=1, default=float)
    print("written", outp)


if __name__ == "__main__":
    main()
