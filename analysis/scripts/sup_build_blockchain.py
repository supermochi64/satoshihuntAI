"""Build the early-block dataset (heights 0..49,999) with Patoshi labels.

Inputs (downloaded, untrusted; all verified here where possible):
  blockchain/downloads/github_repos/zakkeasterbrook_-patoshi-timing-audit/data/headers_0_49999.bin
      raw 80-byte headers. VERIFIED here: sha256d hash chain from the hard-coded genesis hash, prev-hash links,
      and proof-of-work (hash <= target from nBits).
  blockchain/downloads/mempool_space/blocks_0_49999_raw.jsonl
      mempool.space /api/v1/blocks: coinbase scriptSig hex per block. Cross-checked: block hash must equal the
      locally computed header hash.
  blockchain/downloads/jlopp/findNonPatoshiDeltasAfterFastPatoshiBlocks.php   (Lopp 2022 Patoshi height list)
  blockchain/downloads/github_repos/bensig_patoshi-addresses/patoshi_pubkeys_COMPLETE.csv
  blockchain/downloads/github_repos/zakkeasterbrook_-patoshi-timing-audit/data/patoshi_heights.json

Output: blockchain/early_blocks_0_49999.csv, blockchain/patoshi_heights.json, blockchain/BUILD_REPORT.txt

Usage: python -I sup_build_blockchain.py SUPPLEMENTARY_DIR
"""
import csv
import hashlib
import json
import os
import re
import struct
import sys
from datetime import datetime, timezone

SUP = sys.argv[1]
BC = os.path.join(SUP, "blockchain")
DL = os.path.join(BC, "downloads")
GENESIS = "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"
report = []


def sha256d(b):
    return hashlib.sha256(hashlib.sha256(b).digest()).digest()


def target_from_bits(bits):
    exp = bits >> 24
    mant = bits & 0xFFFFFF
    return mant * (1 << (8 * (exp - 3)))


raw = open(os.path.join(DL, "github_repos", "zakkeasterbrook_-patoshi-timing-audit", "data", "headers_0_49999.bin"), "rb").read()
assert len(raw) % 80 == 0
n = len(raw) // 80
hdrs = []
prev_hash = b"\x00" * 32
ok = True
for h in range(n):
    b = raw[80 * h: 80 * h + 80]
    ver, prev, merkle, t, bits, nonce = struct.unpack("<I32s32sIII", b)
    hh = sha256d(b)
    hhex = hh[::-1].hex()
    if prev != prev_hash:
        ok = False
        report.append(f"prev-hash link broken at {h}")
    if int.from_bytes(hh, "little") > target_from_bits(bits):
        ok = False
        report.append(f"PoW fails at {h}")
    if h == 0 and hhex != GENESIS:
        ok = False
        report.append("genesis hash mismatch")
    prev_hash = hh
    hdrs.append(dict(height=h, hash=hhex, version=ver, prev_hash=prev[::-1].hex(), merkle_root=merkle[::-1].hex(),
                     time=t, bits=bits, nonce=nonce))
report.append(f"headers: {n}; chain/PoW/genesis verification: {'PASS' if ok else 'FAIL'}")

# coinbase data (may be partial)
cb = {}
p = os.path.join(DL, "mempool_space", "blocks_0_49999_raw.jsonl")
mism = 0
if os.path.exists(p):
    for line in open(p):
        r = json.loads(line)
        h = r["height"]
        if h < n and r["hash"] != hdrs[h]["hash"]:
            mism += 1
            continue
        cb[h] = r
report.append(f"coinbase records from mempool.space: {len(cb)} (hash mismatches vs verified headers, dropped: {mism})")


def parse_extranonce(sig_hex):
    """Early coinbase scriptSig = PUSH(nBits, 4 bytes) PUSH(extraNonce) [...]. Return (bits_push_hex, extranonce_int, n_bytes)."""
    if not sig_hex:
        return None, None, None
    b = bytes.fromhex(sig_hex)
    pushes = []
    i = 0
    while i < len(b) and len(pushes) < 3:
        op = b[i]
        i += 1
        if 1 <= op <= 75:
            pushes.append(b[i:i + op])
            i += op
        elif op == 0x4c and i < len(b):
            l = b[i]
            pushes.append(b[i + 1:i + 1 + l])
            i += 1 + l
        else:
            pushes.append(bytes([op]))  # opcode
    if len(pushes) >= 2 and len(pushes[0]) == 4:
        en = pushes[1]
        return pushes[0][::-1].hex(), int.from_bytes(en, "little"), len(en)
    return None, None, None


# Patoshi labels
php = open(os.path.join(DL, "jlopp", "findNonPatoshiDeltasAfterFastPatoshiBlocks.php"), encoding="utf-8").read()
m = re.search(r"\$patoshiBlocks\s*=\s*array\(([^)]*)\)", php)
lopp = [int(x) for x in m.group(1).split(",") if x.strip()]
zak = json.load(open(os.path.join(DL, "github_repos", "zakkeasterbrook_-patoshi-timing-audit", "data", "patoshi_heights.json")))
bens = []
with open(os.path.join(DL, "github_repos", "bensig_patoshi-addresses", "patoshi_pubkeys_COMPLETE.csv")) as f:
    rd = csv.DictReader(f)
    pub = {}
    for row in rd:
        hgt = int(row["Block Height"])
        bens.append(hgt)
        pub.setdefault(hgt, row["Address/Pubkey"])
bens_set = sorted(set(bens))
report.append(f"Patoshi lists: Lopp PHP={len(lopp)} (unique {len(set(lopp))}), zakk JSON={len(zak)}, bensig CSV unique heights={len(bens_set)}")
report.append(f"Lopp==zakk: {sorted(set(lopp)) == sorted(set(zak))}; Lopp==bensig: {sorted(set(lopp)) == bens_set}")
pset = set(lopp)
json.dump({"source": "jlopp/bitcoin-utils@66ee906 findNonPatoshiDeltasAfterFastPatoshiBlocks.php (Lopp 2022, after Lerner)",
           "count": len(pset), "heights": sorted(pset)},
          open(os.path.join(BC, "patoshi_heights.json"), "w"))

cols = ["height", "hash", "time_unix", "time_utc", "version", "bits", "nonce", "nonce_lsb", "nonce_lsb_in_patoshi_band",
        "patoshi_lopp2022", "coinbase_scriptsig_hex", "coinbase_bits_push", "extranonce", "extranonce_bytes",
        "tx_count", "patoshi_coinbase_pubkey_bensig", "prev_hash", "merkle_root"]
with open(os.path.join(BC, "early_blocks_0_49999.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(cols)
    for hd in hdrs:
        h = hd["height"]
        c = cb.get(h, {})
        sig = c.get("coinbase_scriptsig_hex")
        bp, en, enb = parse_extranonce(sig)
        lsb = hd["nonce"] & 0xFF
        w.writerow([h, hd["hash"], hd["time"], datetime.fromtimestamp(hd["time"], timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    hd["version"], f"{hd['bits']:08x}", hd["nonce"], lsb, int(lsb <= 9 or 19 <= lsb <= 58),
                    int(h in pset), sig, bp, en, enb, c.get("tx_count"), pub.get(h), hd["prev_hash"], hd["merkle_root"]])
with_cb = sum(1 for h in range(n) if h in cb)
contig = -1
while contig + 1 < n and (contig + 1) in cb:
    contig += 1
report.append(f"early_blocks_0_49999.csv written: {n} rows; coinbase/extranonce present for {with_cb} rows "
              f"(max contiguous height with coinbase: {contig})")
open(os.path.join(BC, "BUILD_REPORT.txt"), "w").write("\n".join(report) + "\n")
print("\n".join(report))
