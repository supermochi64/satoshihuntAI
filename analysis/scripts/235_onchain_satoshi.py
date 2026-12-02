#!/usr/bin/env python3
"""235_onchain_satoshi.py - Satoshi-attributable coins, where they went, and links to BitcoinTalk addresses.

Usage (box):
  .venv/bin/python analysis/scripts/235_onchain_satoshi.py GRAPH_DIR SEEDS_JSON BTALK_MENTIONS_GZ OUT_DIR

SEEDS_JSON: {"patoshi_heights": [...], "extra_patoshi_heights": [...],
             "satoshi_addresses": {"addr": "source"}, "recipient_addresses": {"addr": "who / source"}}

Definitions
  SAT  = union of H1 (common-input) clusters of every Patoshi coinbase address and every address Satoshi
         gave as his own in an e-mail. (Patoshi coinbases use one fresh key per block; an unspent one is a
         singleton cluster.)
  hop-k downstream: hop 1 = outputs, to addresses outside SAT, of transactions that spend a SAT output;
         hop k+1 = outputs of transactions spending hop-k outputs (outside SAT). Expansion stops at a
         "hub" cluster (>= HUB_ADDR addresses or >= HUB_RECV received outputs) - the hub is recorded but its
         onward spends are not followed (a hub mixes everybody's coins).
  value share: Satoshi-derived share of each downstream output, proportional to the input value share.
Null for forum links: for every forum-posted address that exists on chain, "touch_k" = its H1 cluster
  contains an address that received a hop<=k output. Base rates are computed (a) over all forum addresses,
  (b) over random chain addresses matched on first-seen month and receive-count bucket. A member link is
  reported with its own matched base rate.
"""
import gzip, hashlib, json, os, sys, time
from collections import defaultdict, Counter
import numpy as np

HUB_ADDR = 300
HUB_RECV = 3000
MAXHOP = 3
B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def b58enc(key):
    if key[0] == 0xff:
        return "nonstd:" + key[1:9].hex()
    raw = key + hashlib.sha256(hashlib.sha256(key).digest()).digest()[:4]
    n = int.from_bytes(raw, "big")
    s = ""
    while n:
        n, r = divmod(n, 58)
        s = B58[r] + s
    return "1" * (len(raw) - len(raw.lstrip(b"\x00"))) + s


def b58dec(s):
    n = 0
    for c in s:
        n = n * 58 + B58.index(c)
    raw = n.to_bytes(25, "big")
    assert hashlib.sha256(hashlib.sha256(raw[:21]).digest()).digest()[:4] == raw[21:], s
    return raw[:21]


def main():
    gdir, seeds_fn, ment_fn, odir = sys.argv[1:5]
    os.makedirs(odir, exist_ok=True)
    t0 = time.time()
    L = lambda k: np.load(os.path.join(gdir, k + ".npy"), mmap_mode="r")
    t_id, t_h, t_time, t_nin, t_nout, t_cb = L("t_id"), L("t_h"), L("t_time"), L("t_nin"), L("t_nout"), L("t_cb")
    t_ver, t_lock, fee = L("t_ver"), L("t_lock"), L("fee")
    out_start, in_start = np.asarray(L("out_start")), np.asarray(L("in_start"))
    o_val, o_addr, o_spent, o_tx, o_st = np.asarray(L("o_val")), np.asarray(L("o_addr")), np.asarray(L("o_spent")), np.asarray(L("o_tx")), L("o_st")
    i_tx, i_g, i_addr, i_val = np.asarray(L("i_tx")), np.asarray(L("i_g")), np.asarray(L("i_addr")), np.asarray(L("i_val"))
    i_seq, i_r8 = L("i_seq"), np.asarray(L("i_r8"))
    addr_key = np.asarray(L("addr_key"))
    first_out, n_recv = np.asarray(L("addr_first_out")), np.asarray(L("addr_nrecv"))
    cl1, cl2 = np.asarray(L("cl1")), np.asarray(L("cl2"))
    na = len(addr_key)
    sz1 = np.bincount(cl1)
    sz2 = np.bincount(cl2)
    recv_cl1 = np.bincount(cl1, weights=n_recv)
    seeds = json.load(open(seeds_fn))
    txhex = lambda t: bytes(t_id[t])[::-1].hex()
    ts = lambda t: time.strftime("%Y-%m-%d %H:%M", time.gmtime(int(t_time[t])))
    addr_s = lambda a: b58enc(bytes(addr_key[a]))

    def find_addr(s):
        k = np.frombuffer(b58dec(s), dtype="S21")[0]
        p = np.searchsorted(addr_key, k)
        return int(p) if p < na and addr_key[p] == k else -1

    def is_hub(a):
        c = cl1[a]
        return bool(sz1[c] >= HUB_ADDR or recv_cl1[c] >= HUB_RECV)

    cb_tx = np.nonzero(np.asarray(t_cb))[0]           # index = height
    R = {"params": {"HUB_ADDR": HUB_ADDR, "HUB_RECV": HUB_RECV, "MAXHOP": MAXHOP}}

    # ---------- 1. Patoshi coinbases ----------
    excl = {int(k): v for k, v in seeds.get("exclude_patoshi_heights", {}).items()}
    pat = sorted(set(seeds["patoshi_heights"]) - set(excl))
    extra = sorted(set(seeds.get("extra_patoshi_heights", [])) - set(pat))
    def coinbase_rows(heights, label):
        rows = []
        for h in heights:
            t = cb_tx[h]
            for g in range(out_start[t], out_start[t + 1]):
                rows.append((h, int(g)))
        spent = [(h, g) for h, g in rows if o_spent[g] >= 0]
        return rows, spent
    pat_rows, pat_spent = coinbase_rows(pat, "patoshi")
    ext_rows, ext_spent = coinbase_rows(extra, "extra")
    pat_addrs = set(int(o_addr[g]) for h, g in pat_rows)
    R["patoshi"] = {"blocks": len(pat), "excluded_false_positives": excl, "outputs": len(pat_rows),
                    "btc_mined": float(sum(o_val[g] for h, g in pat_rows) / 1e8),
                    "spent_by_216000": len(pat_spent),
                    "spent_list": [{"height": h, "btc": o_val[g] / 1e8, "spend_tx": txhex(o_spent[g]),
                                    "spend_height": int(t_h[o_spent[g]]), "spend_time": ts(o_spent[g])} for h, g in pat_spent],
                    "extra_heights_checked": extra,
                    "extra_spent": [{"height": h, "btc": o_val[g] / 1e8, "spend_tx": txhex(o_spent[g]),
                                     "spend_height": int(t_h[o_spent[g]]), "spend_time": ts(o_spent[g])} for h, g in ext_spent]}
    print("patoshi spent", len(pat_spent), flush=True)

    # ---------- 2. SAT clusters ----------
    seed_info = {}
    sat_seed_addrs = set(pat_addrs)
    for s, src in seeds["satoshi_addresses"].items():
        a = find_addr(s)
        seed_info[s] = {"source": src, "addr_id": a}
        if a >= 0:
            sat_seed_addrs.add(a)
            seed_info[s].update({"cluster_size": int(sz1[cl1[a]]), "n_recv": int(n_recv[a]),
                                 "first_seen": ts(o_tx[first_out[a]])})
    sat_cl = set(int(cl1[a]) for a in sat_seed_addrs)
    sat_mask_cl = np.zeros(len(sz1), bool); sat_mask_cl[list(sat_cl)] = True
    sat_addr_mask = sat_mask_cl[cl1]
    sat_addrs = np.nonzero(sat_addr_mask)[0]
    big = sorted(((int(sz1[c]), c) for c in sat_cl), reverse=True)[:15]
    R["sat_clusters"] = {"n_clusters": len(sat_cl), "n_addresses": int(len(sat_addrs)),
                         "non_singleton": [{"cluster": c, "size": s,
                                            "has_patoshi": int(any(cl1[a] == c for a in pat_addrs if sz1[cl1[a]] > 1)),
                                            "addresses_sample": [addr_s(a) for a in np.nonzero(cl1 == c)[0][:12]]}
                                           for s, c in big if s > 1],
                         "seed_addresses": seed_info}
    # H2 view of the same seeds (reported only)
    sat_cl2 = set(int(cl2[a]) for a in sat_seed_addrs)
    R["sat_clusters"]["H2_sizes_top"] = sorted((int(sz2[c]) for c in sat_cl2), reverse=True)[:10]
    print("SAT clusters", len(sat_cl), len(sat_addrs), big[:5], flush=True)

    # ---------- 3. Satoshi transactions (inputs from SAT) ----------
    sat_in = sat_addr_mask[i_addr]
    sat_tx = np.unique(i_tx[sat_in])
    sat_tx_rows = []
    for t in sat_tx:
        ins = range(in_start[t], in_start[t + 1])
        outs = range(out_start[t], out_start[t + 1])
        sat_tx_rows.append({
            "tx": txhex(t), "height": int(t_h[t]), "time": ts(t), "ver": int(t_ver[t]), "locktime": int(t_lock[t]),
            "fee": int(fee[t]),
            "inputs": [{"addr": addr_s(i_addr[j]), "btc": i_val[j] / 1e8, "sat": bool(sat_addr_mask[i_addr[j]]),
                        "from_coinbase_h": (int(t_h[o_tx[i_g[j]]]) if t_cb[o_tx[i_g[j]]] else None),
                        "patoshi": bool(int(i_addr[j]) in pat_addrs), "seq": int(i_seq[j])} for j in ins],
            "outputs": [{"n": int(g - out_start[t]), "addr": addr_s(o_addr[g]), "btc": o_val[g] / 1e8,
                         "sat": bool(sat_addr_mask[o_addr[g]]), "cl_size": int(sz1[cl1[o_addr[g]]]),
                         "new": bool(first_out[o_addr[g]] == g), "spent_tx": (txhex(o_spent[g]) if o_spent[g] >= 0 else None),
                         "spent_time": (ts(o_spent[g]) if o_spent[g] >= 0 else None)} for g in outs]})
    R["sat_transactions"] = sat_tx_rows
    # payments INTO SAT from outside (upstream)
    sat_out = np.nonzero(sat_addr_mask[o_addr])[0]
    inflow = []
    for g in sat_out:
        t = o_tx[g]
        if t_cb[t]:
            continue
        ins = range(in_start[t], in_start[t + 1])
        if all(sat_addr_mask[i_addr[j]] for j in ins):
            continue
        inflow.append({"tx": txhex(t), "time": ts(t), "to": addr_s(o_addr[g]), "btc": o_val[g] / 1e8,
                       "from": sorted(set(addr_s(i_addr[j]) for j in ins if not sat_addr_mask[i_addr[j]]))[:10],
                       "from_cluster_sizes": sorted(set(int(sz1[cl1[i_addr[j]]]) for j in ins))})
    R["sat_inflows"] = inflow
    print("sat tx", len(sat_tx), "inflows", len(inflow), flush=True)

    # ---------- 4. downstream ----------
    share = {}           # output g -> satoshi share (btc*1e8)
    hop_of = {}
    frontier_tx = set(int(t) for t in sat_tx)
    tx_share = {}        # tx -> satoshi fraction of inputs
    for t in frontier_tx:
        ins = range(in_start[t], in_start[t + 1])
        tot = sum(int(i_val[j]) for j in ins)
        sv = sum(int(i_val[j]) for j in ins if sat_addr_mask[i_addr[j]])
        tx_share[t] = sv / tot if tot else 0
    hub_hits = defaultdict(lambda: {"btc_sat": 0.0, "hops": set(), "first": None, "size": 0, "recv": 0, "sample": ""})
    hop_rows = []
    for hop in range(1, MAXHOP + 1):
        next_tx = set()
        for t in sorted(frontier_tx):
            f = tx_share.get(t, 0)
            for g in range(out_start[t], out_start[t + 1]):
                a = int(o_addr[g])
                if sat_addr_mask[a]:
                    continue
                if g in hop_of:
                    continue
                hop_of[g] = hop
                share[g] = f * float(o_val[g])
                hub = is_hub(a)
                c = int(cl1[a])
                hop_rows.append((hop, g, a, c, hub))
                if hub:
                    hh = hub_hits[c]
                    hh["btc_sat"] += share[g] / 1e8; hh["hops"].add(hop)
                    hh["first"] = hh["first"] or ts(t); hh["size"] = int(sz1[c]); hh["recv"] = int(recv_cl1[c])
                    hh["sample"] = hh["sample"] or addr_s(a)
                    continue
                s = o_spent[g]
                if s >= 0 and hop < MAXHOP:
                    next_tx.add(int(s))
        # share of next txs
        for t in next_tx:
            ins = range(in_start[t], in_start[t + 1])
            tot = sum(int(i_val[j]) for j in ins)
            sv = sum(share.get(int(i_g[j]), 0.0) for j in ins) + sum(int(i_val[j]) for j in ins if sat_addr_mask[i_addr[j]])
            tx_share[t] = min(1.0, sv / tot) if tot else 0
        frontier_tx = next_tx
        print("hop", hop, "outputs so far", len(hop_rows), "next tx", len(next_tx), flush=True)
    touched_addr = np.array(sorted(set(a for _, _, a, _, _ in hop_rows)), dtype=np.int64)
    touched_cl_by_hop = {}
    for k in range(1, MAXHOP + 1):
        touched_cl_by_hop[k] = set(c for hop, g, a, c, hub in hop_rows if hop <= k)
    R["downstream"] = {
        "outputs_by_hop": dict(Counter(h for h, *_ in hop_rows)),
        "addresses_by_hop": {k: len(set(a for h, g, a, c, hb in hop_rows if h == k)) for k in range(1, MAXHOP + 1)},
        "clusters_by_hop": {k: len(set(c for h, g, a, c, hb in hop_rows if h == k)) for k in range(1, MAXHOP + 1)},
        "sat_btc_by_hop": {k: round(sum(share[g] for h, g, a, c, hb in hop_rows if h == k) / 1e8, 4) for k in range(1, MAXHOP + 1)},
        "hubs": sorted([{"cluster": c, "size": v["size"], "recv": v["recv"], "sat_btc": round(v["btc_sat"], 4),
                         "hops": sorted(v["hops"]), "first_time": v["first"], "sample_addr": v["sample"]}
                        for c, v in hub_hits.items()], key=lambda r: -r["sat_btc"])[:40],
        "hop1_detail": [{"addr": addr_s(a), "btc": o_val[g] / 1e8, "sat_btc": round(share[g] / 1e8, 4),
                         "tx": txhex(o_tx[g]), "time": ts(o_tx[g]), "cl": c, "cl_size": int(sz1[c]), "hub": hub,
                         "spent": (ts(o_spent[g]) if o_spent[g] >= 0 else None)}
                        for h, g, a, c, hub in hop_rows if h == 1]}

    # ---------- 5. recipients named in e-mails ----------
    rec = {}
    for s, who in seeds.get("recipient_addresses", {}).items():
        a = find_addr(s)
        if a < 0:
            rec[s] = {"who": who, "on_chain": False}
            continue
        gs = np.nonzero(o_addr == a)[0]
        rec[s] = {"who": who, "on_chain": True, "cluster_size": int(sz1[cl1[a]]), "n_recv": int(n_recv[a]),
                  "received": [{"tx": txhex(o_tx[g]), "time": ts(o_tx[g]), "btc": o_val[g] / 1e8,
                                "hop_from_sat": hop_of.get(int(g)),
                                "payer_in_SAT": bool(any(sat_addr_mask[i_addr[j]] for j in range(in_start[o_tx[g]], in_start[o_tx[g] + 1])))}
                               for g in gs[:20]]}
    R["email_recipients"] = rec

    # ---------- 6. forum addresses ----------
    ments = [json.loads(l) for l in gzip.open(ment_fn, "rt")]
    keys = np.array([bytes([m["ver"]]) + bytes.fromhex(m["h160"]) for m in ments], dtype="S21")
    pos = np.searchsorted(addr_key, keys)
    pos = np.clip(pos, 0, na - 1)
    found = addr_key[pos] == keys
    m_addr = np.where(found, pos, -1)
    handles_per_addr = defaultdict(set)
    for m, a in zip(ments, m_addr):
        handles_per_addr[m["addr"]].add(m["handle"])
    touched_mask_by_hop = {}
    for k in range(1, MAXHOP + 1):
        cm = np.zeros(len(sz1), bool); cm[list(touched_cl_by_hop[k])] = True
        touched_mask_by_hop[k] = cm
    # hub-free variant: touched clusters that are not hubs
    nonhub_cl = {k: set(c for h, g, a, c, hub in hop_rows if h <= k and not hub) for k in range(1, MAXHOP + 1)}
    nonhub_mask = {}
    for k in range(1, MAXHOP + 1):
        cm = np.zeros(len(sz1), bool); cm[list(nonhub_cl[k])] = True
        nonhub_mask[k] = cm
    uniq_forum = sorted(set(int(a) for a in m_addr if a >= 0))
    uf = np.array(uniq_forum, dtype=np.int64)
    base = {"forum_addresses_posted": len(set(m["addr"] for m in ments)), "on_chain": len(uf)}
    for k in range(1, MAXHOP + 1):
        base["touch_any_hop<=%d" % k] = float(touched_mask_by_hop[k][cl1[uf]].mean()) if len(uf) else 0
        base["touch_nonhub_hop<=%d" % k] = float(nonhub_mask[k][cl1[uf]].mean()) if len(uf) else 0
    base["in_SAT_cluster"] = int(sat_addr_mask[uf].sum())
    # matched random null: bucket by first-seen month and receive-count bucket
    rng = np.random.default_rng(7)
    fo_month = (np.asarray(t_time)[o_tx[np.minimum(first_out, len(o_tx) - 1)]] // (30 * 86400)).astype(np.int32)
    fo_q = fo_month // 3
    rbucket = np.minimum(np.log2(np.maximum(n_recv, 1)).astype(np.int32), 6)
    bucket = fo_q * 16 + rbucket
    border = np.argsort(bucket, kind="stable")
    bsorted = bucket[border]
    def matched_rate(a, k, nonhub=False, n=4000):
        # share of random chain addresses with the same first-seen quarter and receive-count bucket
        # (the address itself excluded) whose H1 cluster touches the hop<=k set
        b = bucket[a]
        lo, hi = np.searchsorted(bsorted, b), np.searchsorted(bsorted, b, side="right")
        if hi - lo < 50:
            return None, int(hi - lo)
        samp = border[rng.integers(lo, hi, n)]
        samp = samp[samp != a]
        mask = nonhub_mask[k] if nonhub else touched_mask_by_hop[k]
        return float(mask[cl1[samp]].mean()), int(hi - lo)
    # population-level expectation: random addresses first seen 2010-2012 vs forum addresses
    t2010 = 1262304000; t2013 = 1356998400
    fo_time = np.asarray(t_time)[o_tx[first_out]]
    popidx = np.nonzero((fo_time >= t2010) & (fo_time < t2013))[0]
    ps = popidx[rng.integers(0, len(popidx), 200000)]
    pop = {}
    for k in range(1, MAXHOP + 1):
        pop["hop<=%d" % k] = {"random_rate_any": float(touched_mask_by_hop[k][cl1[ps]].mean()),
                              "random_rate_nonhub": float(nonhub_mask[k][cl1[ps]].mean()),
                              "forum_observed_any": int(touched_mask_by_hop[k][cl1[uf]].sum()),
                              "forum_observed_nonhub": int(nonhub_mask[k][cl1[uf]].sum()),
                              "forum_expected_any": float(touched_mask_by_hop[k][cl1[ps]].mean() * len(uf)),
                              "forum_expected_nonhub": float(nonhub_mask[k][cl1[ps]].mean() * len(uf))}
    base["population_null"] = pop
    via_by_cl = defaultdict(list)
    for h, g, aa, cc, hub in hop_rows:
        if len(via_by_cl[cc]) < 5:
            via_by_cl[cc].append((h, g))
    links = []
    for m, a in zip(ments, m_addr):
        if a < 0:
            continue
        c = int(cl1[a])
        hit = None
        for k in range(1, MAXHOP + 1):
            if touched_mask_by_hop[k][c]:
                hit = k; break
        in_sat = bool(sat_addr_mask[a])
        if hit is None and not in_sat:
            continue
        nonhub_hit = next((k for k in range(1, MAXHOP + 1) if nonhub_mask[k][c]), None)
        r_any, nb = matched_rate(a, hit or MAXHOP)
        r_nh, _ = matched_rate(a, nonhub_hit or MAXHOP, nonhub=True)
        # which downstream outputs land in this cluster (first 5)
        via = via_by_cl.get(c, [])
        kind = ("patoshi_coinbase_address_itself" if int(a) in pat_addrs else
                "satoshi_seed_cluster" if in_sat else "nonhub_path" if nonhub_hit else "hub_path_only")
        links.append({"kind": kind, "handle": m["handle"], "author_id": m["author_id"], "dt": m["dt"], "addr": m["addr"],
                      "own_flag": m["own"], "n_handles_posting_addr": len(handles_per_addr[m["addr"]]),
                      "thread": m["thread_id"], "title": m["title"], "ctx": m["ctx"][:200],
                      "in_SAT": in_sat, "cluster": c, "cluster_size": int(sz1[c]), "cluster_recv": int(recv_cl1[c]),
                      "cluster_is_hub": bool(sz1[c] >= HUB_ADDR or recv_cl1[c] >= HUB_RECV),
                      "min_hop": hit, "min_hop_nonhub": nonhub_hit,
                      "null_matched_any": r_any, "null_matched_nonhub": r_nh, "null_bucket_n": nb,
                      "via": [{"hop": h, "addr": addr_s(o_addr[g]), "btc": o_val[g] / 1e8, "sat_btc": round(share[g] / 1e8, 6),
                               "tx": txhex(o_tx[g]), "time": ts(o_tx[g])} for h, g in via]})
    R["forum"] = {"base_rates": base, "n_link_rows": len(links),
                  "n_link_handles": len(set(l["handle"] for l in links)),
                  "satoshi_posted_addresses": [m["addr"] for m in ments if (m["handle"] or "").lower() == "satoshi"]}
    json.dump(links, open(os.path.join(odir, "forum_links.json"), "w"), indent=0)
    print("forum links", len(links), base, flush=True)

    # ---------- 7. duplicate ECDSA r values (linkage only) ----------
    nz = np.nonzero(i_r8 != 0)[0]
    r = i_r8[nz]
    o = np.argsort(r, kind="stable")
    rs = r[o]
    dup = np.nonzero(rs[1:] == rs[:-1])[0]
    dup_idx = set()
    for d in dup:
        dup_idx.add(int(nz[o[d]])); dup_idx.add(int(nz[o[d + 1]]))
    groups = defaultdict(set)
    for j in dup_idx:
        groups[int(i_r8[j])].add(int(i_addr[j]))
    multi_addr = {k: v for k, v in groups.items() if len(v) > 1}
    sat_dup = [k for k, v in multi_addr.items() if any(sat_addr_mask[a] for a in v)]
    R["dup_r"] = {"inputs_with_sig": int(len(nz)), "dup_inputs": len(dup_idx), "r_values_reused": len(groups),
                  "r_reused_across_addresses": len(multi_addr), "involving_SAT": len(sat_dup),
                  "sat_examples": [[addr_s(a) for a in multi_addr[k]][:6] for k in sat_dup[:10]]}
    print("dup r", R["dup_r"], flush=True)
    R["secs"] = round(time.time() - t0)
    json.dump(R, open(os.path.join(odir, "satoshi_onchain.json"), "w"), indent=1, default=lambda x: sorted(x) if isinstance(x, set) else str(x))
    print("done", R["secs"], flush=True)


if __name__ == "__main__":
    main()
