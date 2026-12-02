"""Aggregate script-79 shards (analysis/cache/ghcode/shard_*.json.gz).
(1) Toolkit users outside Bitcoin: repos with Satoshi-specific hits where NO hit is 'derived' (bitcoin/Satoshi Nakamoto/CTransaction/
    CBlockIndex/CWallet/altcoin names), repo name not coin-like, and hit files not Bitcoin's canonical file set.
(2) Convention matches: per-repo log10 LR (P_sat/P_pop from rank75.json) for repos with no derived hits; >= 8 testable.
-> analysis/results/code_idiolect/github_rank81.json"""
import glob, gzip, json, math, re, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import code_idiolect as C

ROOT = Path(__file__).resolve().parents[2]
R75 = json.load(open(ROOT / "analysis/results/code_idiolect/rank75.json")); PS, PP = R75["P_sat"], R75["P_pop"]
COIN = re.compile(r"coin|bitcoin|btc|chain|crypto|wallet|cash|token|ledger|mining|miner|satoshi|altcoin|dash|zcash|monero|nxt|peer|qt", re.I)
BTCF = re.compile(r"(^|/)(main\.(cpp|h)|net\.(cpp|h)|serialize\.h|util\.(cpp|h)|key\.(cpp|h)|script\.(cpp|h)|base58\.h|bignum\.h|uint256\.h|db\.(cpp|h)|wallet\.(cpp|h)|addrman\.(cpp|h)|protocol\.(cpp|h)|init\.cpp|rpc\w*\.cpp|spork|masternode|kernel\.cpp|txdb|irc\.cpp|bitcoinrpc|checkpoints|alert\.(cpp|h)|sync\.h|allocators\.h|version\.(cpp|h)|clientversion|chainparams|streams\.h|hash\.(cpp|h)|pow\.(cpp|h)|miner\.(cpp|h)|txmempool|keystore|crypter|coins\.(cpp|h)|leveldb|qt/)", re.I)


def lr(res):
    s = 0.0
    for q, v in res.items():
        if v is None or q not in PS: continue
        ps, pp = PS[q], min(max(PP[q], .01), .99); s += math.log10(ps / pp) if v else math.log10((1 - ps) / (1 - pp))
    return s


H = defaultdict(list); RP = {}; nsh = 0
SRC = sys.argv[1] if len(sys.argv) > 1 else "ghcode"; LABEL = sys.argv[2] if len(sys.argv) > 2 else "github_rank81"
for f in sorted(glob.glob(str(ROOT / f"analysis/cache/{SRC}/shard_*.json.gz"))):
    d = json.load(gzip.open(f, "rt")); nsh += 1
    for h in d["hits"]: H[h["repo"]].append(h)
    for r, v in d["repos"].items():
        x = RP.setdefault(r, {"conv": Counter(), "lines": 0, "files": 0}); x["conv"].update(v["conv"]); x["lines"] += v["lines"]; x["files"] += v["files"]
BTCID = re.compile(r"SER_DISK|SER_NETWORK|SER_GETHASH|CLIENT_VERSION|PROTOCOL_VERSION|CAutoFile|CPubKey|scriptPubKey|masternode|darkSend|zerocoin|sapling|CHashWriter|COutPoint|CTxOut|CTxIn|GetHash\(\)|vchPubKey|vchSig|vchCryptedSecret")
EXCLUDED_REPOS = {"npocmaka/Windows-Server-2003", "King0987654/windows2000"}   # leaked proprietary source: not used
H = {r: hs for r, hs in H.items() if r not in EXCLUDED_REPOS}; RP = {r: x for r, x in RP.items() if r not in EXCLUDED_REPOS}
derived = {r for r, hs in H.items() if any(h["derived"] for h in hs) or COIN.search(r) or any(BTCF.search(h["path"]) for h in hs)
           or any(BTCID.search(x) for h in hs for x in h["samples"]) or any(re.search(r"/(wallet|zerocoin|sapling|masternode|budget)", h["path"]) for h in hs)}

tool = []
for r, hs in H.items():
    if r in derived: continue
    sp = Counter(); [sp.update(h["spec"]) for h in hs]; s, st = C.spec_score(sp)
    if st >= 2 or s >= 12:
        tool.append({"repo": r, "strong": st, "score": s, "spec": dict(sp), "files": sorted({h["path"] for h in hs})[:15], "samples": [x for h in hs for x in h["samples"]][:12]})
tool.sort(key=lambda t: (-t["strong"], -t["score"]))
conv = []
for r, x in RP.items():
    if r in derived or COIN.search(r): continue
    m, n, res = C.conventions(x["conv"], x["lines"])
    if n < 8: continue
    conv.append({"repo": r, "log10_LR": round(lr(res), 2), "conv": f"{m}/{n}", "lines": x["lines"], "files": x["files"], "failed": [q for q, v in res.items() if v is False],
                 "key": {k: x["conv"].get(k, 0) for k in ("bool_f", "bool_b", "stl_vmap", "stl_other", "str_str", "psz_pch", "int_n", "int_i", "m_", "dw_lp", "cclass")}})
L = np.array([c["log10_LR"] for c in conv]) if conv else np.zeros(1)
conv.sort(key=lambda c: -c["log10_LR"])
out = {"shards": nsh, "repos_cpp": len(RP), "repos_with_hits": len(H), "derived": len(derived), "toolkit_nonderived": tool,
       "conv_pctl_50_90_99_999": [round(float(np.percentile(L, q)), 2) for q in (50, 90, 99, 99.9)], "conv_top": conv[:500]}
json.dump(out, open(ROOT / f"analysis/results/code_idiolect/{LABEL}.json", "w"), indent=1)
print(f"shards {nsh} C/C++ repos {len(RP)} repos-with-hits {len(H)} derived {len(derived)} | conv testable {len(conv)} pctl {out['conv_pctl_50_90_99_999']}")
print("\n== TOOLKIT USE OUTSIDE BITCOIN ==")
for t in tool[:40]: print(t["strong"], t["score"], t["repo"], t["spec"], t["files"][:4], t["samples"][:3])
print("\n== TOP CONVENTION REPOS ==")
for c in conv[:40]: print(f"{c['log10_LR']:5.2f} {c['conv']} {c['repo']} lines={c['lines']} fail={c['failed']} key={c['key']}")
