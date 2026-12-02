#!/usr/bin/env python3
"""239_early_miners.py - non-Patoshi miners of Jan-Feb 2009 by extranonce run, to judge whether the never-moved
first-week coins (Satoshi's 12 Jan 2009 test payments, ledger rows 2-5; the block-360 miner) could be a second
Satoshi machine.

Stock v0.1 miner: the extranonce rises by one each time the outer loop restarts, i.e. on every new network block
(or a nonce wrap), so within one session  height - extranonce  is nearly constant ("run offset" c).  A restart
gives a new c.  Runs are linked into machines/owners by common-input clusters of their coinbase outputs.

Usage (box): .venv/bin/python analysis/scripts/239_early_miners.py ONC_DIR OUT_JSON
"""
import csv, json, os, sys
from collections import defaultdict, Counter
from datetime import datetime, timezone
import numpy as np

B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def b58enc(key):
    import hashlib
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
    t_cb = np.asarray(L("t_cb")); out_start = np.asarray(L("out_start")); o_addr = np.asarray(L("o_addr"))
    o_spent = np.asarray(L("o_spent")); t_time = np.asarray(L("t_time")); cl1 = np.asarray(L("cl1"))
    addr_key = np.asarray(L("addr_key")); in_start = np.asarray(L("in_start")); i_addr = np.asarray(L("i_addr"))
    i_g = np.asarray(L("i_g")); o_tx = np.asarray(L("o_tx")); t_h = np.asarray(L("t_h")); o_val = np.asarray(L("o_val"))
    sz1 = np.bincount(cl1)
    cbt = np.nonzero(t_cb)[0]
    lopp = set(json.load(open(os.path.join(onc, "patoshi_heights.json")))["heights"])
    pat = (lopp - {2577, 24504, 49174}) | {14450}
    rows = {}
    for r in csv.DictReader(open(os.path.join(onc, "ref/early_blocks_0_120000.csv"))):
        h = int(r["height"])
        if h > 9000:
            break
        rows[h] = (int(r["time_unix"]), int(r["extranonce"] or 0), int(r["nonce"]))
    ts = lambda t: datetime.fromtimestamp(int(t), timezone.utc).strftime("%Y-%m-%d %H:%M")

    def find(s):
        k = np.frombuffer(b58dec(s), dtype="S21")[0]
        p = int(np.searchsorted(addr_key, k))
        return p if p < len(addr_key) and addr_key[p] == k else -1

    known = {"Hal (blk 170 payee)": "1Q2TWHE3GMdB6BZKafqwxXtWAWgFt5Jvm3", "Trammell home": "12higDjoCCNXSA95xZMWUdPvXNmkAduhWv",
             "Trammell (Satoshi's 25)": "1DCbY2GYVaAMCBpuBNN5GVg3a47pNK1wdi", "Bohm": "1CHE5JRfc5mr8ZtVUP7nnsS5HC4bWcXoc6",
             "Hearn": "1JuEjh9znXwqsy5RrnKqgzqY4Ldg7rnj5n", "row2 recipient": "1DUDsfc23Dv9sPMEk5RsrtfzCw5ofi5sVW",
             "row3 recipient": "1LzBzVqEeuQyjD2mRWHes3dgWrT9titxvq", "row3 onward": "1BDvQZjaAJH4ecZ8aL3fYgTi7rnn3o2thE",
             "row4 recipient": "13HtsYzne8xVPdGDnmJX8gHgBZerAfJGEf", "row5 recipient": "1ByLSV2gLRcuqUmfdYcpPQH8Npm8cccsFg",
             "rows4-5 + blk360 -> 61": "1BBz9Z15YpELQ4QP5sEKb1SwxkcmPb5TMs",
             "Malmi 2009 miner (tx 442a1629 input)": "12BUWcJkRXPrLG1yYD5bmQyZ7ymXpYLAFj"}
    kcl = {}
    for k, s in known.items():
        a = find(s)
        kcl[k] = {"addr": s, "found": a >= 0, "cl": int(cl1[a]) if a >= 0 else None, "cl_size": int(sz1[cl1[a]]) if a >= 0 else None}
    # runs: offset c = h - e for non-Patoshi blocks, Jan 9 - Feb 28 2009
    blocks = [(h, rows[h][0], rows[h][1]) for h in range(1, 9000) if h in rows and h not in pat
              and rows[h][0] < datetime(2009, 3, 1, tzinfo=timezone.utc).timestamp()]
    runs = defaultdict(list)
    for h, t, e in blocks:
        c = h - e
        key = None
        for cc in (c, c - 1, c + 1, c - 2, c + 2):       # small drift from tx-triggered loop restarts
            if cc in runs:
                key = cc; break
        runs[key if key is not None else c].append(h)
    out_runs = []
    for c, hs in sorted(runs.items(), key=lambda kv: min(kv[1])):
        cls = Counter(); spent = 0; spend_partners = Counter()
        for h in hs:
            gg = int(out_start[cbt[h]]); a = int(o_addr[gg]); cls[int(cl1[a])] += 1
            s = int(o_spent[gg])
            if s >= 0:
                spent += 1
                for gg2 in range(out_start[s], out_start[s + 1]):
                    spend_partners[int(cl1[o_addr[gg2]])] += 1
        links = [k for k, v in kcl.items() if v["cl"] is not None and (v["cl"] in cls or v["cl"] in spend_partners)]
        out_runs.append({"offset": int(c), "n_blocks": len(hs), "first": ts(rows[min(hs)][0]), "last": ts(rows[max(hs)][0]),
                         "heights": hs[:30], "coinbases_spent_by_2013": spent, "coinbase_clusters": len(cls),
                         "largest_coinbase_cluster": max(cls.values()), "links_to_known": links})
    # block 360 run in detail
    r360 = [r for r in out_runs if 360 in r["heights"]]
    R = {"known_clusters": kcl, "n_nonpatoshi_blocks_jan_feb_2009": len(blocks), "n_runs": len(out_runs),
         "runs_ge3_blocks": [r for r in out_runs if r["n_blocks"] >= 3], "run_of_block_360": r360,
         "unspent_share_nonpatoshi_coinbases_jan_feb_2009": round(1 - sum(r["coinbases_spent_by_2013"] for r in out_runs) / max(1, len(blocks)), 3)}
    # who mined in the first week (9-16 Jan 2009) outside Patoshi
    wk = [b for b in blocks if b[1] < datetime(2009, 1, 17, tzinfo=timezone.utc).timestamp()]
    R["first_week_nonpatoshi"] = [{"h": h, "time": ts(t), "extranonce": e, "offset": h - e,
                                   "cl_size": int(sz1[cl1[o_addr[out_start[cbt[h]]]]]),
                                   "spent": ts(t_time[o_spent[out_start[cbt[h]]]]) if o_spent[out_start[cbt[h]]] >= 0 else None}
                                  for h, t, e in wk]
    json.dump(R, open(outp, "w"), indent=1)
    print(json.dumps({k: R[k] for k in ("n_nonpatoshi_blocks_jan_feb_2009", "n_runs", "run_of_block_360", "unspent_share_nonpatoshi_coinbases_jan_feb_2009")}, indent=0)[:3000])
    print("known", json.dumps(kcl))


if __name__ == "__main__":
    main()
