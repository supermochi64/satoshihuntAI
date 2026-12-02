"""Blocks 0..120,000 (mempool.space dump added 13 Nov 2026; untrusted -> verified here).
1. Verify: rebuild each 80-byte header from fields, sha256d == hash, prev-hash links, PoW (hash <= target from bits), genesis.
2. Patoshi fingerprint beyond the published list (which ends <50k): nonce low byte in Patoshi range [0..9]u[19..58]
   (random miners: 50/256 = 19.5%) and the extranonce lineage, per 1000-block window -> where does the pattern stop, does it recur
   (e.g. around Satoshi's last posts, Dec 2010 ~ block 97-100k)?
3. Hour-of-day / weekday of the last Patoshi-pattern blocks vs Satoshi's posting clock.
Output analysis/results/blockchain/blocks_120k.json"""
import hashlib, json, struct, sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
BC = ROOT / "corpus/satoshi/supplementary/blockchain"
OUT = ROOT / "analysis/results/blockchain"; OUT.mkdir(parents=True, exist_ok=True)
GEN = "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"


def sha256d(b): return hashlib.sha256(hashlib.sha256(b).digest()).digest()


def target(bits): return (bits & 0xFFFFFF) << (8 * ((bits >> 24) - 3))


def extranonce(h):
    """coinbase scriptSig: push(nBits 4B) then push(extranonce); return int or None"""
    try:
        b = bytes.fromhex(h); i = 0; n = b[i]; i += 1 + n          # skip bits push
        n = b[i]; i += 1
        return int.from_bytes(b[i:i + n], "little") if 0 < n <= 8 else None
    except Exception: return None


if __name__ == "__main__":
    B = {}
    for l in open(BC / "downloads/mempool_space/blocks_0_120000_raw.jsonl"):
        r = json.loads(l); B[r["height"]] = r
    N = max(B) + 1; bad = []
    for h in range(N):
        r = B[h]
        hdr = struct.pack("<I", r["version"]) + bytes.fromhex(r["previousblockhash"] or "0" * 64)[::-1] + bytes.fromhex(r["merkle_root"])[::-1] \
            + struct.pack("<III", r["timestamp"], r["bits"], r["nonce"])
        d = sha256d(hdr)
        ok = d[::-1].hex() == r["hash"] and int.from_bytes(d, "little") <= target(r["bits"]) and (h == 0 or r["previousblockhash"] == B[h - 1]["hash"])
        if not ok: bad.append(h)
    print("verified:", N - len(bad), "bad:", len(bad), "genesis ok:", B[0]["hash"] == GEN, flush=True)
    pat = set(json.load(open(BC / "patoshi_heights.json"))["heights"])
    print("published Patoshi list: n", len(pat), "max height", max(pat))
    lsb = np.array([B[h]["nonce"] & 0xFF for h in range(N)])
    inr = (lsb <= 9) | ((lsb >= 19) & (lsb <= 58))
    ts = np.array([B[h]["timestamp"] for h in range(N)])
    xn = [extranonce(B[h]["coinbase_scriptsig_hex"]) for h in range(N)]
    win = []
    for a in range(0, N - 1, 1000):
        s = slice(a, a + 1000); k = int(inr[s].sum()); n = int(inr[s].size)
        pl = sum(1 for h in range(a, min(a + 1000, N)) if h in pat)
        win.append({"from": a, "date": datetime.fromtimestamp(int(ts[a]), timezone.utc).date().isoformat(), "n": n, "in_range": k,
                    "share": round(k / n, 3), "excess_over_random": round(k / n - 50 / 256, 3), "published_patoshi": pl})
    # fine-grained: after the last published Patoshi block, find surplus of in-range nonces (binomial z per 500 blocks)
    lastp = max(pat)
    fine = []
    for a in range(lastp - 4000, N - 1, 500):
        k = int(inr[a:a + 500].sum()); n = 500; p = 50 / 256
        fine.append({"from": a, "date": datetime.fromtimestamp(int(ts[a]), timezone.utc).date().isoformat(), "share": round(k / n, 3),
                     "z": round((k - n * p) / (n * p * (1 - p)) ** 0.5, 2)})
    # last Patoshi blocks: clock
    lp = sorted(pat)[-200:]
    hrs = Counter(datetime.fromtimestamp(B[h]["timestamp"], timezone.utc).hour for h in lp)
    tail = [{"height": h, "utc": datetime.fromtimestamp(B[h]["timestamp"], timezone.utc).isoformat(), "extranonce": xn[h]} for h in sorted(pat)[-15:]]
    # blocks after lastp with Patoshi-range nonce AND extranonce continuing the Patoshi lineage (close to last Patoshi extranonce)
    xl = [xn[h] for h in sorted(pat)[-50:] if xn[h] is not None]
    cand = [h for h in range(lastp + 1, N) if inr[h] and xn[h] is not None and xl and abs(xn[h] - xl[-1]) < 2000 and xn[h] > 100]
    res = {"verified_blocks": N - len(bad), "bad": bad[:50], "published_patoshi_max": lastp,
           "published_patoshi_last_utc": datetime.fromtimestamp(B[lastp]["timestamp"], timezone.utc).isoformat(),
           "windows_1000": win, "fine_500_after_lastp": fine, "last200_patoshi_utc_hours": dict(sorted(hrs.items())),
           "patoshi_tail": tail, "post_lastp_lineage_candidates": cand[:200], "n_post_lineage": len(cand)}
    json.dump(res, open(OUT / "blocks_120k.json", "w"), indent=1)
    for w in win[::1]:
        if w["from"] % 5000 == 0 or 45000 <= w["from"] <= 60000: print(w)
    print("fine after last Patoshi:", [(f["from"], f["date"], f["share"], f["z"]) for f in fine if abs(f["z"]) >= 2.5][:40])
    print("tail:", tail[-5:])
    print("lineage candidates after last published:", len(cand), cand[:30])
