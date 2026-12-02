"""Create a reproducible inventory and SHA-256 manifest for every corpus artifact."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "corpus"
OUT = ROOT / "analysis" / "results" / "inventory"


def digest(path: Path, block: int = 8 << 20) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(block):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-hash", action="store_true", help="inventory metadata without reading all file contents")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    checkpoint = OUT / "hash_checkpoint.jsonl"
    cached = {}
    if checkpoint.exists() and not args.no_hash:
        for line in checkpoint.open(errors="replace"):
            try:
                row = json.loads(line)
                if row.get("sha256"): cached[row["path"]] = row
            except (json.JSONDecodeError, KeyError):
                pass
    # Reuse hashes already verified by acquisition collectors. Size is checked
    # again here; mtime is captured now so later mutations invalidate the cache.
    trusted_manifests = [
        CORPUS / "population/reddit_2005_2010/manifest.jsonl",
        CORPUS / "population/hacker_news_2006_2010/manifest.jsonl",
        CORPUS / "public_records/manifest.jsonl",
    ]
    if not args.no_hash:
        for manifest in trusted_manifests:
            if not manifest.exists(): continue
            for line in manifest.open(errors="replace"):
                try: item = json.loads(line)
                except json.JSONDecodeError: continue
                rel, sha, size = item.get("path"), item.get("sha256"), item.get("bytes")
                if not (rel and sha and isinstance(size, int)): continue
                path = ROOT / rel
                if not path.is_file(): continue
                stat = path.stat()
                if stat.st_size == size:
                    cached.setdefault(rel, {"path": rel, "bytes": size, "mtime_ns": stat.st_mtime_ns, "sha256": sha})
    paths = sorted(p for p in CORPUS.rglob("*") if p.is_file() and ".git/" not in p.as_posix())
    rows = []
    by_top = defaultdict(lambda: {"files": 0, "bytes": 0})
    by_ext = Counter()
    hashes = defaultdict(list)
    checkpoint_out = checkpoint.open("a") if not args.no_hash else None
    try:
        for number, path in enumerate(paths, 1):
            stat = path.stat()
            rel = path.relative_to(ROOT).as_posix()
            top = path.relative_to(CORPUS).parts[0]
            old = cached.get(rel)
            if old and old.get("bytes") == stat.st_size and old.get("mtime_ns") == stat.st_mtime_ns:
                sha = old["sha256"]
            else:
                sha = None if args.no_hash else digest(path)
                if checkpoint_out is not None:
                    checkpoint_out.write(json.dumps({"path": rel, "bytes": stat.st_size,
                                                     "mtime_ns": stat.st_mtime_ns, "sha256": sha}, sort_keys=True) + "\n")
                    checkpoint_out.flush()
            row = {"path": rel, "bytes": stat.st_size, "mtime_ns": stat.st_mtime_ns, "sha256": sha}
            rows.append(row)
            by_top[top]["files"] += 1
            by_top[top]["bytes"] += stat.st_size
            by_ext[path.suffix.lower() or "[none]"] += 1
            if sha: hashes[sha].append(rel)
            if number % 250 == 0:
                print(f"inventoried {number}/{len(paths)}", flush=True)
    finally:
        if checkpoint_out is not None: checkpoint_out.close()
    manifest_tmp = OUT / "manifest.jsonl.tmp"
    with manifest_tmp.open("w") as f:
        for row in rows: f.write(json.dumps(row, sort_keys=True) + "\n")
    os.replace(manifest_tmp, OUT / "manifest.jsonl")
    duplicate_sets = [v for v in hashes.values() if len(v) > 1]
    summary = {
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "root": str(CORPUS.relative_to(ROOT)),
        "hash_algorithm": None if args.no_hash else "sha256",
        "files": len(rows),
        "bytes": sum(r["bytes"] for r in rows),
        "by_collection": dict(sorted(by_top.items())),
        "by_extension": dict(sorted(by_ext.items())),
        "duplicate_sets": len(duplicate_sets),
        "duplicate_files": sum(len(v) for v in duplicate_sets),
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    (OUT / "duplicates.json").write_text(json.dumps(duplicate_sets, indent=2) + "\n")
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
