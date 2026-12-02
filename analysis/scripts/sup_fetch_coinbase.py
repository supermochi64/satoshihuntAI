"""Politely fetch early-block header fields + coinbase scriptSig from mempool.space.

Endpoint: https://mempool.space/api/v1/blocks/{height}  -> up to 15 blocks (height, height-1, ...)
with extras.coinbaseRaw (the coinbase input scriptSig, hex).

Writes JSONL (one block per line) to the output path, resumable (skips heights already present).
Stops on HTTP 429 / repeated errors. Usage:
  python -I sup_fetch_coinbase.py OUT.jsonl MAX_HEIGHT [SLEEP_SECONDS]
"""
import json
import sys
import time
import urllib.request
import urllib.error

out_path = sys.argv[1]
max_h = int(sys.argv[2])
sleep_s = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5

have = set()
try:
    with open(out_path) as f:
        for line in f:
            have.add(json.loads(line)["height"])
except FileNotFoundError:
    pass

UA = "satoshi-research-corpus/0.1 (polite batch fetch, contact via repo owner)"
errors = 0
with open(out_path, "a") as out:
    top = 14
    while top - 14 <= max_h:
        batch = set(range(max(0, top - 14), min(top, max_h) + 1))
        if batch <= have:
            top += 15
            continue
        url = f"https://mempool.space/api/v1/blocks/{top}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.loads(r.read())
            errors = 0
        except urllib.error.HTTPError as e:
            print(f"HTTP {e.code} at {url}", flush=True)
            if e.code == 429:
                print("Throttled -> stopping (rerun later to resume).", flush=True)
                sys.exit(2)
            errors += 1
            if errors > 5:
                sys.exit(3)
            time.sleep(10 * errors)
            continue
        except Exception as e:  # network hiccup
            print(f"ERR {e!r} at {url}", flush=True)
            errors += 1
            if errors > 5:
                sys.exit(3)
            time.sleep(10 * errors)
            continue
        for b in data:
            h = b["height"]
            if h in have or h > max_h:
                continue
            ex = b.get("extras") or {}
            rec = {
                "height": h,
                "hash": b["id"],
                "timestamp": b["timestamp"],
                "nonce": b["nonce"],
                "bits": b.get("bits"),
                "version": b.get("version"),
                "merkle_root": b.get("merkle_root"),
                "previousblockhash": b.get("previousblockhash"),
                "tx_count": b.get("tx_count"),
                "size": b.get("size"),
                "coinbase_scriptsig_hex": ex.get("coinbaseRaw"),
                "coinbase_address": ex.get("coinbaseAddress"),
                "reward_sats": ex.get("reward"),
            }
            out.write(json.dumps(rec) + "\n")
            have.add(h)
        out.flush()
        if top % 1500 < 15:
            print(f"up to height {top} ({len(have)} blocks)", flush=True)
        top += 15
        time.sleep(sleep_s)
print(f"done: {len(have)} blocks", flush=True)
