#!/usr/bin/env python3
"""236_onchain_query.py - read-only queries on the graph built by 233 (for hand inspection).

Usage (box): .venv/bin/python analysis/scripts/236_onchain_query.py GRAPH_DIR PATOSHI_JSON CMD ARGS...
  tx TXID [TXID...]            inputs (with source coinbase height, Patoshi flag) and outputs (with spend)
  addr ADDRESS [...]           every receive and spend of the address, cluster size
  cluster ADDRESS              all addresses of the address's H1 cluster with first/last activity
  ledger H0 H1 [OUTFILE]       every non-coinbase tx in heights H0..H1 as JSON lines
  coinbase H [H...]            coinbase output(s) of these heights, address and spend
  fwd TXID DEPTH               forward tree of spends from TXID's outputs (stops at clusters >= 300 addresses)
"""
import hashlib, json, os, sys, time
import numpy as np

B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def b58enc(key):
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


class G:
    def __init__(self, gdir, patfile):
        L = lambda k: np.load(os.path.join(gdir, k + ".npy"), mmap_mode="r")
        for k in ["t_id", "t_h", "t_time", "t_nin", "t_nout", "t_cb", "t_ver", "t_lock", "fee", "out_start", "in_start",
                  "o_val", "o_addr", "o_spent", "o_tx", "i_tx", "i_g", "i_addr", "i_val", "i_seq", "addr_key",
                  "addr_first_out", "addr_nrecv", "cl1", "cl2"]:
            setattr(self, k, L(k))
        self.sz1 = np.bincount(np.asarray(self.cl1))
        self.pat = set(json.load(open(patfile))["heights"])
        self._txidx = None

    def txidx(self, h):
        if self._txidx is None:
            self._srt = np.argsort(np.asarray(self.t_id), kind="stable")
            self._sid = np.asarray(self.t_id)[self._srt]
            self._txidx = True
        k = np.frombuffer(bytes.fromhex(h)[::-1], dtype="S32")[0]
        p = np.searchsorted(self._sid, k, side="right") - 1
        return int(self._srt[p]) if p >= 0 and self._sid[p] == k else -1

    def addr_id(self, s):
        k = np.frombuffer(b58dec(s), dtype="S21")[0]
        p = np.searchsorted(self.addr_key, k)
        return int(p) if p < len(self.addr_key) and self.addr_key[p] == k else -1

    A = lambda self, a: b58enc(bytes(self.addr_key[a]))
    T = lambda self, t: bytes(self.t_id[t])[::-1].hex()
    ts = lambda self, t: time.strftime("%Y-%m-%d %H:%M", time.gmtime(int(self.t_time[t])))

    def txrow(self, t):
        ins = []
        for j in range(self.in_start[t], self.in_start[t + 1]):
            st = int(self.o_tx[self.i_g[j]])
            cbh = int(self.t_h[st]) if self.t_cb[st] else None
            a = int(self.i_addr[j])
            ins.append({"addr": self.A(a), "btc": int(self.i_val[j]) / 1e8, "from_tx": self.T(st)[:16],
                        "from_time": self.ts(st), "cb_h": cbh, "patoshi": (cbh in self.pat) if cbh is not None else None,
                        "cl": int(self.cl1[a]), "cl_size": int(self.sz1[self.cl1[a]])})
        outs = []
        for g in range(self.out_start[t], self.out_start[t + 1]):
            a = int(self.o_addr[g]); s = int(self.o_spent[g])
            outs.append({"n": int(g - self.out_start[t]), "addr": self.A(a), "btc": int(self.o_val[g]) / 1e8,
                         "new": bool(self.addr_first_out[a] == g), "n_recv": int(self.addr_nrecv[a]),
                         "cl": int(self.cl1[a]), "cl_size": int(self.sz1[self.cl1[a]]),
                         "spent_tx": self.T(s)[:16] if s >= 0 else None, "spent_time": self.ts(s) if s >= 0 else None})
        return {"tx": self.T(t), "height": int(self.t_h[t]), "time": self.ts(t), "coinbase": bool(self.t_cb[t]),
                "fee": int(self.fee[t]) / 1e8, "ins": ins, "outs": outs}

    def addr_hist(self, a):
        gs = np.nonzero(np.asarray(self.o_addr) == a)[0]
        rec = []
        for g in gs:
            t = int(self.o_tx[g]); s = int(self.o_spent[g])
            payers = sorted(set(self.A(int(self.i_addr[j])) for j in range(self.in_start[t], self.in_start[t + 1])))
            rec.append({"recv_tx": self.T(t), "time": self.ts(t), "height": int(self.t_h[t]), "btc": int(self.o_val[g]) / 1e8,
                        "coinbase": bool(self.t_cb[t]), "payers": payers[:6], "n_payers": len(payers),
                        "spent_tx": self.T(s) if s >= 0 else None, "spent_time": self.ts(s) if s >= 0 else None})
        return {"addr": self.A(a), "cl": int(self.cl1[a]), "cl_size": int(self.sz1[self.cl1[a]]), "receives": rec}


def main():
    gdir, patf, cmd = sys.argv[1], sys.argv[2], sys.argv[3]
    args = sys.argv[4:]
    g = G(gdir, patf)
    if cmd == "tx":
        for h in args:
            t = g.txidx(h)
            print(json.dumps(g.txrow(t) if t >= 0 else {"tx": h, "missing": True}))
    elif cmd == "addr":
        for s in args:
            a = g.addr_id(s)
            print(json.dumps(g.addr_hist(a) if a >= 0 else {"addr": s, "missing": True}))
    elif cmd == "cluster":
        a = g.addr_id(args[0]); c = int(g.cl1[a])
        mem = np.nonzero(np.asarray(g.cl1) == c)[0]
        out = []
        for m in mem[:2000]:
            fo = int(g.addr_first_out[m])
            out.append({"addr": g.A(int(m)), "first": g.ts(int(g.o_tx[fo])), "n_recv": int(g.addr_nrecv[m])})
        print(json.dumps({"cluster": c, "size": int(len(mem)), "members": out}))
    elif cmd == "ledger":
        h0, h1 = int(args[0]), int(args[1])
        th = np.asarray(g.t_h); cb = np.asarray(g.t_cb)
        idx = np.nonzero((th >= h0) & (th <= h1) & (cb == 0))[0]
        fo = open(args[2], "w") if len(args) > 2 else sys.stdout
        for t in idx:
            fo.write(json.dumps(g.txrow(int(t))) + "\n")
        if fo is not sys.stdout:
            fo.close()
        print("ledger rows", len(idx), file=sys.stderr)
    elif cmd == "coinbase":
        cbt = np.nonzero(np.asarray(g.t_cb))[0]
        for h in args:
            print(json.dumps(g.txrow(int(cbt[int(h)]))))
    elif cmd == "fwd":
        t = g.txidx(args[0]); depth = int(args[1])
        frontier = [(t, 0)]
        seen = set()
        while frontier:
            t, d = frontier.pop(0)
            if t in seen or d > depth:
                continue
            seen.add(t)
            r = g.txrow(t)
            print(json.dumps({"depth": d, "tx": r["tx"][:16], "time": r["time"], "ins_n": len(r["ins"]),
                              "in_btc": round(sum(i["btc"] for i in r["ins"]), 8),
                              "outs": [(o["addr"], o["btc"], o["cl_size"], o["spent_time"]) for o in r["outs"]]}))
            for gg in range(g.out_start[t], g.out_start[t + 1]):
                s = int(g.o_spent[gg]); a = int(g.o_addr[gg])
                if s >= 0 and g.sz1[g.cl1[a]] < 300:
                    frontier.append((s, d + 1))
    elif cmd == "who":
        # who ADDRESS MENTIONS_GZ : counterparties (1 tx away, in and out) of the address's H1 cluster,
        # annotated with BitcoinTalk handles whose posted addresses fall in the counterparty's cluster.
        import gzip
        from collections import defaultdict
        a = g.addr_id(args[0]); c = int(g.cl1[a])
        cl_handles = defaultdict(set)
        for l in gzip.open(args[1], "rt"):
            m = json.loads(l)
            aa = g.addr_id(m["addr"])
            if aa >= 0:
                cl_handles[int(g.cl1[aa])].add(m["handle"])
        cl1 = np.asarray(g.cl1); o_addr = np.asarray(g.o_addr); i_addr = np.asarray(g.i_addr)
        o_tx = np.asarray(g.o_tx); i_tx = np.asarray(g.i_tx)
        mem = np.nonzero(cl1 == c)[0]
        memset = np.zeros(len(cl1), bool); memset[mem] = True
        tx_in = np.unique(o_tx[memset[o_addr]])      # txs paying the cluster
        tx_out = np.unique(i_tx[memset[i_addr]])     # txs spent by the cluster
        payers, payees = defaultdict(float), defaultdict(float)
        for t in tx_in:
            for j in range(g.in_start[t], g.in_start[t + 1]):
                cc = int(cl1[i_addr[j]])
                if cc != c:
                    payers[cc] += int(g.i_val[j]) / 1e8
        for t in tx_out:
            for gg in range(g.out_start[t], g.out_start[t + 1]):
                cc = int(cl1[o_addr[gg]])
                if cc != c:
                    payees[cc] += int(g.o_val[gg]) / 1e8
        rep = {"addr": args[0], "cluster": c, "size": int(len(mem)), "own_handles": sorted(cl_handles.get(c, [])),
               "n_tx_in": int(len(tx_in)), "n_tx_out": int(len(tx_out)),
               "payers": sorted([{"cl": k, "size": int(g.sz1[k]), "btc": round(v, 2), "handles": sorted(cl_handles.get(k, []))[:8]}
                                 for k, v in payers.items()], key=lambda r: -r["btc"])[:40],
               "payees": sorted([{"cl": k, "size": int(g.sz1[k]), "btc": round(v, 2), "handles": sorted(cl_handles.get(k, []))[:8]}
                                 for k, v in payees.items()], key=lambda r: -r["btc"])[:40]}
        print(json.dumps(rep))


if __name__ == "__main__":
    main()
