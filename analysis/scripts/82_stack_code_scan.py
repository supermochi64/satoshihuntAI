"""(82) The Stack dedup v1 (bigcode/the-stack-dedup, data/cpp + data/c; gated, token in ~/.cache/huggingface/token).
Adapted from 79: scan codeparrot/github-code (HF, 1126 parquet shards, GitHub snapshot) for Satoshi's C++ idiolect outside Bitcoin.
Each worker downloads one shard into a self-cleaning RAM temp dir, reads repo_name/path/content, keeps C/C++ files.
Records: (1) every file with Satoshi-specific features (strong >= 1), flagged 'derived' if it mentions bitcoin/Satoshi Nakamoto/
CTransaction/CBlockIndex; (2) per-repo convention counters over C/C++ files (repos with >= 50 code lines).
usage: python 79_github_code_scan.py START END NPROC  -> analysis/cache/ghcode/shard_XXXXX.json.gz (skips done shards)"""
import gzip, json, re, subprocess, sys, tempfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import code_idiolect as C

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "analysis/cache/stack"; OUT.mkdir(parents=True, exist_ok=True)
EXT = re.compile(r"\.(c|cc|cpp|cxx|h|hh|hpp|hxx|inl)$", re.I)
QUICK = re.compile(r"CRITICAL_BLOCK|CCriticalBlock|PAIRTYPE|IMPLEMENT_SERIALIZE|READWRITE\(|strprintf|\bvch[A-Z]|OutputDebugStringF|IMPLEMENT_RANDOMIZE_STACK|CATCH_PRINT_EXCEPTION|define\s+loop\s|UBEGIN|CDataStream|i64tostr|ParseHex|HexStr")
DERIV = re.compile(r"bitcoin|Satoshi Nakamoto|CTransaction|CBlockIndex|litecoin|namecoin|CWallet", re.I)


TOKEN = open(Path.home() / ".cache/huggingface/token").read().strip()
JOBS = [("cpp", k, 110) for k in range(110)] + [("c", k, 126) for k in range(126)]


def shard(j):
    lang, k, n = JOBS[j]; i = j
    out = OUT / f"shard_{lang}_{k:05d}.json.gz"
    if out.exists(): return i, "skip"
    import pyarrow.parquet as pq
    url = f"https://huggingface.co/datasets/bigcode/the-stack-dedup/resolve/main/data/{lang}/data-{k:05d}-of-{n:05d}.parquet"
    with tempfile.TemporaryDirectory(dir="/dev/shm", prefix="gh_") as tmp:
        p = Path(tmp) / "s.parquet"; hf = Path(tmp) / "h.txt"
        hf.touch(mode=0o600); hf.write_text("Authorization: Bearer " + TOKEN + "\n")
        r = subprocess.run(["curl", "-s", "-L", "--retry", "5", "-A", "satoshi-research/1.0", "-H", "@" + str(hf), "-o", str(p), url])
        if r.returncode or not p.exists() or p.stat().st_size < 1000: return i, "fail"
        pf = pq.ParquetFile(p); hits = []; repos = defaultdict(lambda: {"conv": Counter(), "lines": 0, "files": 0})
        for g in range(pf.num_row_groups):
            t = pf.read_row_group(g, columns=["max_stars_repo_name", "max_stars_repo_path", "content"])
            for repo, path, code in zip(*(t.column(c).to_pylist() for c in ("max_stars_repo_name", "max_stars_repo_path", "content"))):
                if not path or not EXT.search(path) or not code: continue
                L = C.code_text(code)
                if len(L) < 5: continue
                ct = "\n".join(L); rr = repos[repo]; rr["lines"] += len(L); rr["files"] += 1; rr["conv"].update(C.conv(ct))
                if QUICK.search(code):
                    sp = C.specific(ct); s, st = C.spec_score(sp)
                    if st >= 1:
                        hits.append({"repo": repo, "path": path, "spec": sp, "strong": st, "score": s, "derived": bool(DERIV.search(code)),
                                     "samples": [l.strip()[:140] for l in L if C.specific(l)][:6]})
    res = {"hits": hits, "repos": {k: {"conv": dict(v["conv"]), "lines": v["lines"], "files": v["files"]} for k, v in repos.items() if v["lines"] >= 50}}
    with gzip.open(out, "wt") as fo: json.dump(res, fo)
    return i, f"hits={len(hits)} repos={len(res['repos'])}"


if __name__ == "__main__":
    a, b, n = map(int, sys.argv[1:4])
    with ProcessPoolExecutor(n) as ex:
        for i, msg in ex.map(shard, range(a, b)): print(i, msg, flush=True)
