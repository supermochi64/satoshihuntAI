#!/usr/bin/env python3
"""232_chain_parse.py - parse Bitcoin Core block files (blk*.dat, written with -blocksxor=0)
into flat numpy arrays for heights 0..MAXH (main chain only).

Usage (on the box):
  .venv/bin/python analysis/scripts/232_chain_parse.py BLOCKS_DIR OUT_DIR MAXH [WORKERS]

Output in OUT_DIR:
  chain.npz            heights, block hash, time, file/offset of every main-chain block
  part_XXXX.npz        per chunk of blocks: block / tx / output / input arrays (see parse_range)
  DONE                 written last

Address keys (21 bytes): version byte + hash160.
  0x00 + hash160(pubkey)  for P2PK outputs (stype 1) - same key a block explorer shows as the 1... address
  0x00 + h160             for P2PKH (stype 2)
  0x05 + h160             for P2SH (stype 3)
  0xff + sha256(script)[:20] for anything else (stype 4 bare multisig, 5 OP_RETURN, 9 other)
Signature info per input (first DER push of scriptSig): r (first 8 bytes of 32-byte big-endian r as uint64),
sighash byte, DER length, high-S flag. Used only for linkage (duplicate r), never for key recovery.
"""
import hashlib, os, struct, sys, glob, time
import numpy as np
from multiprocessing import Pool

MAGIC = b"\xf9\xbe\xb4\xd9"
N_ORDER = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
HALF_N = N_ORDER // 2


def sha256d(b):
    return hashlib.sha256(hashlib.sha256(b).digest()).digest()


def hash160(b):
    return hashlib.new("ripemd160", hashlib.sha256(b).digest()).digest()


def varint(buf, p):
    b = buf[p]
    if b < 0xfd:
        return b, p + 1
    if b == 0xfd:
        return struct.unpack_from("<H", buf, p + 1)[0], p + 3
    if b == 0xfe:
        return struct.unpack_from("<I", buf, p + 1)[0], p + 5
    return struct.unpack_from("<Q", buf, p + 1)[0], p + 9


def index_file(path):
    """Return list of (block_hash, prev_hash, file_path, data_offset, size)."""
    out = []
    with open(path, "rb") as f:
        data = f.read()
    p, n = 0, len(data)
    while p + 8 <= n:
        if data[p:p + 4] != MAGIC:
            # zero padding at end of pre-allocated file, or garbage: skip to next magic
            q = data.find(MAGIC, p + 1)
            if q < 0:
                break
            p = q
            continue
        size = struct.unpack_from("<I", data, p + 4)[0]
        start = p + 8
        if start + size > n or size < 80:
            break
        hdr = data[start:start + 80]
        out.append((sha256d(hdr), hdr[4:36], path, start, size))
        p = start + size
    return out


def classify(script):
    L = len(script)
    if L == 25 and script[0] == 0x76 and script[1] == 0xa9 and script[2] == 0x14 and script[23] == 0x88 and script[24] == 0xac:
        return 2, b"\x00" + script[3:23]
    if L == 23 and script[0] == 0xa9 and script[1] == 0x14 and script[22] == 0x87:
        return 3, b"\x05" + script[2:22]
    if (L == 67 and script[0] == 0x41 and script[66] == 0xac) or (L == 35 and script[0] == 0x21 and script[34] == 0xac):
        return 1, b"\x00" + hash160(script[1:-1])
    if L and script[-1] == 0xae:
        st = 4
    elif L and script[0] == 0x6a:
        st = 5
    else:
        st = 9
    return st, b"\xff" + hashlib.sha256(script).digest()[:20]


def sig_info(ss):
    """First push of scriptSig: if DER signature, return (r8, sighash, derlen, highS, has_pubkey)."""
    try:
        if not ss:
            return 0, 0, 0, 0, 0
        op = ss[0]
        if op < 1 or op > 75:
            return 0, 0, 0, 0, 0
        push = ss[1:1 + op]
        rest = ss[1 + op:]
        has_pub = 1 if (len(rest) >= 34 and rest[0] in (33, 65)) else 0
        if len(push) < 9 or push[0] != 0x30:
            return 0, 0, 0, 0, has_pub
        sighash = push[-1]
        der = push[:-1]
        if der[2] != 0x02:
            return 0, sighash, len(der), 0, has_pub
        rl = der[3]
        r = der[4:4 + rl]
        if der[4 + rl] != 0x02:
            return 0, sighash, len(der), 0, has_pub
        sl = der[5 + rl]
        s = der[6 + rl:6 + rl + sl]
        rb = r.lstrip(b"\x00").rjust(32, b"\x00")[-32:]
        r8 = int.from_bytes(rb[:8], "big")
        highS = 1 if int.from_bytes(s, "big") > HALF_N else 0
        return r8, sighash, len(der), highS, has_pub
    except Exception:
        return 0, 0, 0, 0, 0


def parse_range(args):
    """Parse a list of (height, path, offset, size) and save one part file."""
    part_id, recs, outdir = args
    fn = os.path.join(outdir, "part_%04d.npz" % part_id)
    if os.path.exists(fn):
        return part_id, -1
    B_h, B_t, B_ntx = [], [], []
    T_id, T_h, T_ver, T_lock, T_nin, T_nout, T_size, T_cb = [], [], [], [], [], [], [], []
    O_val, O_key, O_st = [], [], []
    I_prev, I_vout, I_seq, I_r8, I_sh, I_dl, I_hs, I_hp = [], [], [], [], [], [], [], []
    files = {}
    for (h, path, off, size) in recs:
        if path not in files:
            files[path] = open(path, "rb")
        f = files[path]
        f.seek(off)
        buf = f.read(size)
        btime = struct.unpack_from("<I", buf, 68)[0]
        ntx, p = varint(buf, 80)
        B_h.append(h); B_t.append(btime); B_ntx.append(ntx)
        for ti in range(ntx):
            t0 = p
            ver = struct.unpack_from("<i", buf, p)[0]; p += 4
            nin, p = varint(buf, p)
            cb = 0
            nin_real = 0
            for ii in range(nin):
                prev = buf[p:p + 32]; vout = struct.unpack_from("<I", buf, p + 32)[0]; p += 36
                sl, p = varint(buf, p)
                ss = buf[p:p + sl]; p += sl
                seq = struct.unpack_from("<I", buf, p)[0]; p += 4
                if ti == 0 and ii == 0 and vout == 0xffffffff and prev == b"\x00" * 32:
                    cb = 1
                    continue
                r8, sh, dl, hs, hp = sig_info(ss)
                I_prev.append(prev); I_vout.append(vout); I_seq.append(seq)
                I_r8.append(r8); I_sh.append(sh); I_dl.append(dl); I_hs.append(hs); I_hp.append(hp)
                nin_real += 1
            nout, p = varint(buf, p)
            for oi in range(nout):
                val = struct.unpack_from("<q", buf, p)[0]; p += 8
                sl, p = varint(buf, p)
                st, key = classify(buf[p:p + sl]); p += sl
                O_val.append(val); O_key.append(key); O_st.append(st)
            lock = struct.unpack_from("<I", buf, p)[0]; p += 4
            raw = buf[t0:p]
            T_id.append(sha256d(raw)); T_h.append(h); T_ver.append(ver); T_lock.append(lock)
            T_nin.append(nin_real); T_nout.append(nout); T_size.append(p - t0); T_cb.append(cb)
        if p != len(buf):
            raise RuntimeError("block %d parse length mismatch %d vs %d" % (h, p, len(buf)))
    for f in files.values():
        f.close()
    tmp = fn + ".tmp.npz"
    np.savez(tmp,
             b_h=np.array(B_h, np.int32), b_t=np.array(B_t, np.uint32), b_ntx=np.array(B_ntx, np.int32),
             t_id=np.array(T_id, dtype="S32"), t_h=np.array(T_h, np.int32), t_ver=np.array(T_ver, np.int32),
             t_lock=np.array(T_lock, np.uint32), t_nin=np.array(T_nin, np.int32), t_nout=np.array(T_nout, np.int32),
             t_size=np.array(T_size, np.int32), t_cb=np.array(T_cb, np.int8),
             o_val=np.array(O_val, np.int64), o_key=np.array(O_key, dtype="S21"), o_st=np.array(O_st, np.int8),
             i_prev=np.array(I_prev, dtype="S32"), i_vout=np.array(I_vout, np.uint32), i_seq=np.array(I_seq, np.uint32),
             i_r8=np.array(I_r8, np.uint64), i_sh=np.array(I_sh, np.uint8), i_dl=np.array(I_dl, np.int16),
             i_hs=np.array(I_hs, np.int8), i_hp=np.array(I_hp, np.int8))
    os.replace(tmp, fn)
    return part_id, len(T_id)


def main():
    blocks_dir, outdir, maxh = sys.argv[1], sys.argv[2], int(sys.argv[3])
    workers = int(sys.argv[4]) if len(sys.argv) > 4 else 8
    os.makedirs(outdir, exist_ok=True)
    xor = os.path.join(blocks_dir, "xor.dat")
    if os.path.exists(xor) and any(open(xor, "rb").read()):
        sys.exit("blocks are XOR-obfuscated; restart node with -blocksxor=0 on a fresh datadir")
    files = sorted(glob.glob(os.path.join(blocks_dir, "blk*.dat")))
    t0 = time.time()
    chain_fn = os.path.join(outdir, "chain.npz")
    if os.path.exists(chain_fn):
        z = np.load(chain_fn, allow_pickle=True)
        main_recs = list(zip(z["height"].tolist(), z["path"].tolist(), z["off"].tolist(), z["size"].tolist()))
    else:
        with Pool(workers) as pool:
            idx = [r for lst in pool.map(index_file, files) for r in lst]
        print("indexed %d block records in %.0fs" % (len(idx), time.time() - t0), flush=True)
        by_hash = {}
        children = {}
        for r in idx:
            by_hash[r[0]] = r
            children.setdefault(r[1], []).append(r[0])
        genesis = bytes.fromhex("000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f")[::-1]
        assert genesis in by_hash, "genesis missing"
        # BFS heights, then walk back from deepest tip
        height = {genesis: 0}
        frontier = [genesis]
        while frontier:
            nxt = []
            for hsh in frontier:
                for c in children.get(hsh, []):
                    if c not in height:
                        height[c] = height[hsh] + 1
                        nxt.append(c)
            frontier = nxt
        tip = max(height, key=height.get)
        chain = []
        cur = tip
        while True:
            chain.append(cur)
            if cur == genesis:
                break
            cur = by_hash[cur][1]
        chain.reverse()
        forks = sum(1 for k, v in children.items() if len(v) > 1)
        print("main chain tip height %d, %d blocks off-chain, %d fork points" % (len(chain) - 1, len(by_hash) - len(chain), forks), flush=True)
        chain = chain[:maxh + 1]
        main_recs = [(i, by_hash[hsh][2], by_hash[hsh][3], by_hash[hsh][4]) for i, hsh in enumerate(chain)]
        np.savez(chain_fn, height=np.arange(len(chain), dtype=np.int32),
                 hash=np.array([h[::-1] for h in chain], dtype="S32"),
                 path=np.array([r[1] for r in main_recs]), off=np.array([r[2] for r in main_recs], np.int64),
                 size=np.array([r[3] for r in main_recs], np.int64))
    # chunk by bytes (~40 MB per part)
    tasks, cur, cur_b, pid = [], [], 0, 0
    for r in main_recs:
        cur.append(r); cur_b += r[3]
        if cur_b > 40_000_000:
            tasks.append((pid, cur, outdir)); pid += 1; cur, cur_b = [], 0
    if cur:
        tasks.append((pid, cur, outdir))
    print("%d parts" % len(tasks), flush=True)
    ntx = 0
    with Pool(workers) as pool:
        for part, n in pool.imap_unordered(parse_range, tasks):
            ntx += max(n, 0)
            print("part %d tx %d (%.0fs)" % (part, n, time.time() - t0), flush=True)
    open(os.path.join(outdir, "DONE"), "w").write("parts=%d tx_new=%d secs=%.0f\n" % (len(tasks), ntx, time.time() - t0))
    print("done", flush=True)


if __name__ == "__main__":
    main()
