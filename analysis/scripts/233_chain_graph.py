#!/usr/bin/env python3
"""233_chain_graph.py - build the transaction / address graph from 232's parts and cluster addresses.

Usage (box): .venv/bin/python analysis/scripts/233_chain_graph.py PARSED_DIR GRAPH_DIR

Steps and checks
  1. concatenate parts in height order; check one coinbase per block
  2. resolve every input to the output it spends (txid lookup; BIP30 duplicate coinbase txids
     d5d27987.. and e3bf3d07.. resolve to the later copy, as in Bitcoin Core)
  3. checks: every input resolves, no output spent twice, sum(in) >= sum(out) for every non-coinbase tx,
     coinbase value <= subsidy + fees
  4. address ids (21-byte keys from 232)
  5. clusters
     H1 common-input ownership: all input addresses of one transaction belong to one wallet.
     H2 (stored separately, never mixed into H1 results) one-time change, Meiklejohn et al. 2013 style:
        in a non-coinbase tx with >= 2 outputs, exactly one output address is new (first appearance on
        chain), no output address appears among the inputs, and that new address never receives again
        within the data; that output is taken as change and joined to the inputs' cluster.
Outputs (GRAPH_DIR, numpy): see the save() calls at the end.
"""
import glob, json, os, sys, time
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


def subsidy(h):
    return (50 * 100_000_000) >> (int(h) // 210_000)


def comps(n, a, b):
    m = coo_matrix((np.ones(len(a), np.int8), (a, b)), shape=(n, n))
    return connected_components(m, directed=False)[1].astype(np.int32)


def main():
    pdir, gdir = sys.argv[1], sys.argv[2]
    os.makedirs(gdir, exist_ok=True)
    t0 = time.time()
    parts = sorted(glob.glob(os.path.join(pdir, "part_*.npz")))
    Z = [np.load(p) for p in parts]
    cat = lambda k: np.concatenate([z[k] for z in Z])
    b_h, b_t, b_ntx = cat("b_h"), cat("b_t"), cat("b_ntx")
    order = np.argsort(b_h, kind="stable")
    assert (b_h[order] == np.arange(len(b_h))).all(), "block heights not contiguous"
    # parts are contiguous height ranges, so concatenation in part order is height order
    assert (np.diff(b_h) == 1).all()
    t_id, t_h, t_nin, t_nout, t_cb = cat("t_id"), cat("t_h"), cat("t_nin"), cat("t_nout"), cat("t_cb")
    t_ver, t_lock, t_size = cat("t_ver"), cat("t_lock"), cat("t_size")
    o_val, o_key, o_st = cat("o_val"), cat("o_key"), cat("o_st")
    i_prev, i_vout, i_seq = cat("i_prev"), cat("i_vout"), cat("i_seq")
    i_r8, i_sh, i_dl, i_hs, i_hp = cat("i_r8"), cat("i_sh"), cat("i_dl"), cat("i_hs"), cat("i_hp")
    del Z
    ntx, nout, nin = len(t_id), len(o_val), len(i_prev)
    rep = {"blocks": int(len(b_h)), "tx": int(ntx), "outputs": int(nout), "inputs": int(nin),
           "max_height": int(b_h.max())}
    print(rep, flush=True)
    assert int(t_cb.sum()) == len(b_h), "coinbase count != blocks"
    t_time = b_t[t_h]
    out_start = np.zeros(ntx + 1, np.int64); out_start[1:] = np.cumsum(t_nout)
    in_start = np.zeros(ntx + 1, np.int64); in_start[1:] = np.cumsum(t_nin)
    o_tx = np.repeat(np.arange(ntx, dtype=np.int32), t_nout)
    i_tx = np.repeat(np.arange(ntx, dtype=np.int32), t_nin)

    # 2. resolve inputs
    srt = np.argsort(t_id, kind="stable")
    sid = t_id[srt]
    pos = np.searchsorted(sid, i_prev, side="right") - 1
    ok = (pos >= 0) & (sid[np.clip(pos, 0, None)] == i_prev)
    rep["unresolved_inputs"] = int((~ok).sum())
    assert ok.all(), "unresolved inputs"
    prev_tx = srt[pos].astype(np.int32)
    assert (prev_tx < i_tx).all(), "input spends a later tx"
    assert (i_vout < t_nout[prev_tx]).all(), "vout out of range"
    i_g = out_start[prev_tx] + i_vout.astype(np.int64)
    u, c = np.unique(i_g, return_counts=True)
    rep["double_spent_outputs"] = int((c > 1).sum())
    assert (c == 1).all(), "output spent twice"
    o_spent = np.full(nout, -1, np.int32); o_spent[i_g] = i_tx
    i_val = o_val[i_g]
    # 3. value checks
    sum_in = np.bincount(i_tx, weights=i_val, minlength=ntx)
    sum_out = np.bincount(o_tx, weights=o_val, minlength=ntx)
    fee = sum_in - sum_out
    ncb = t_cb == 0
    rep["negative_fee_tx"] = int((fee[ncb] < -0.5).sum())
    blk_fee = np.bincount(t_h[ncb], weights=fee[ncb], minlength=len(b_h))
    cb_idx = np.nonzero(t_cb)[0]
    cb_out = sum_out[cb_idx]
    sub = np.array([subsidy(h) for h in t_h[cb_idx]], np.float64)
    rep["coinbase_over_limit"] = int((cb_out > sub + blk_fee[t_h[cb_idx]] + 0.5).sum())
    rep["total_fees_btc"] = float(fee[ncb].sum() / 1e8)
    print(rep, flush=True)

    # 4. addresses
    addr_key, o_addr = np.unique(o_key, return_inverse=True)
    o_addr = o_addr.astype(np.int32)
    na = len(addr_key)
    i_addr = o_addr[i_g]
    rep["addresses"] = int(na)
    # first appearance (as output) and number of receiving outputs per address
    first_out = np.full(na, np.iinfo(np.int64).max, np.int64)
    np.minimum.at(first_out, o_addr, np.arange(nout, dtype=np.int64))
    n_recv = np.bincount(o_addr, minlength=na)

    # 5a. H1 common input
    multi = np.nonzero(t_nin >= 2)[0]
    first_in_addr = np.full(ntx, -1, np.int32)
    has_in = t_nin > 0
    first_in_addr[has_in] = i_addr[in_start[:-1][has_in]]
    sel = t_nin[i_tx] >= 2
    a = first_in_addr[i_tx[sel]]; b = i_addr[sel]
    cl1 = comps(na, a, b)
    sz1 = np.bincount(cl1)
    rep["H1_multi_input_tx"] = int(len(multi))
    rep["H1_clusters"] = int(len(sz1)); rep["H1_largest"] = [int(x) for x in np.sort(sz1)[-10:][::-1]]
    print("H1 done", rep["H1_largest"], flush=True)

    # 5b. H2 one-time change
    # output is "new" if this output is the address's first appearance
    o_new = first_out[o_addr] == np.arange(nout, dtype=np.int64)
    new_cnt = np.bincount(o_tx, weights=o_new.astype(np.int64), minlength=ntx)
    # self-change: any output address equal to an input address of the same tx
    pair_in = i_tx.astype(np.int64) * na + i_addr
    pair_out = o_tx.astype(np.int64) * na + o_addr
    self_chg_out = np.isin(pair_out, pair_in)
    self_chg_tx = np.zeros(ntx, bool); self_chg_tx[o_tx[self_chg_out]] = True
    cand = (o_new & (t_cb[o_tx] == 0) & (t_nout[o_tx] >= 2) & (new_cnt[o_tx] == 1) & (~self_chg_tx[o_tx])
            & (n_recv[o_addr] == 1) & (t_nin[o_tx] > 0) & (o_st != 9) & (o_st != 5))
    chg_o = np.nonzero(cand)[0]
    a2 = np.concatenate([a, first_in_addr[o_tx[chg_o]]])
    b2 = np.concatenate([b, o_addr[chg_o]])
    cl2 = comps(na, a2, b2)
    sz2 = np.bincount(cl2)
    rep["H2_change_outputs"] = int(len(chg_o))
    rep["H2_largest"] = [int(x) for x in np.sort(sz2)[-10:][::-1]]
    print("H2 done", rep["H2_largest"], flush=True)

    sv = lambda k, v: np.save(os.path.join(gdir, k + ".npy"), v)
    for k, v in dict(t_id=t_id, t_h=t_h, t_time=t_time, t_nin=t_nin, t_nout=t_nout, t_cb=t_cb, t_ver=t_ver,
                     t_lock=t_lock, t_size=t_size, fee=fee.astype(np.int64), out_start=out_start, in_start=in_start,
                     o_val=o_val, o_addr=o_addr, o_st=o_st, o_spent=o_spent, o_tx=o_tx,
                     i_tx=i_tx, i_g=i_g, i_addr=i_addr, i_val=i_val, i_seq=i_seq, i_r8=i_r8, i_sh=i_sh, i_dl=i_dl,
                     i_hs=i_hs, i_hp=i_hp, addr_key=addr_key, addr_first_out=first_out, addr_nrecv=n_recv,
                     cl1=cl1, cl2=cl2, chg_o=chg_o, b_t=b_t).items():
        sv(k, v)
    rep["secs"] = round(time.time() - t0)
    json.dump(rep, open(os.path.join(gdir, "graph_report.json"), "w"), indent=1)
    print(json.dumps(rep), flush=True)


if __name__ == "__main__":
    main()
