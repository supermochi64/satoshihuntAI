"""Resume every planned Gmane body shard with four bounded concurrent connections."""
from __future__ import annotations

import concurrent.futures as cf
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INGEST = ROOT / "analysis/scripts/31_gmane_toolchain.py"
SETS = [
    (ROOT / "analysis/results/toolchain", ROOT / "corpus/population/toolchain"),
    (ROOT / "analysis/results/gmane2", ROOT / "corpus/population/gmane2"),
]
LOG = ROOT / "analysis/results/gmane_resume.jsonl"


def count_ids(path: Path) -> int:
    return sum(1 for x in path.read_text().split() if x.strip())


def run(job):
    res, cor, ids = job
    group = ids.stem.removeprefix("ids_")
    env = os.environ.copy()
    env.update({
        "RESDIR": str(res.relative_to(ROOT)),
        "CORDIR": str(cor.relative_to(ROOT)),
        "GMANE_DELAY": "0",
    })
    started = time.time()
    proc = subprocess.run([sys.executable, str(INGEST), "bodies", group, str(ids)], cwd=ROOT, env=env,
                          capture_output=True, text=True)
    row = {"group": group, "ids": str(ids.relative_to(ROOT)), "exit_code": proc.returncode,
           "seconds": round(time.time() - started, 3), "stdout": proc.stdout[-1000:], "stderr": proc.stderr[-2000:]}
    with LOG.open("a") as f: f.write(json.dumps(row, sort_keys=True) + "\n")
    print(json.dumps(row, sort_keys=True), flush=True)
    return row


def main():
    jobs = []
    for res, cor in SETS:
        for ids in sorted(res.glob("ids_*.txt")):
            group = ids.stem.removeprefix("ids_")
            expected = count_ids(ids)
            out = cor / f"{group}.jsonl"
            unavailable = cor / f"{group}.unavailable.txt"
            have = sum(1 for _ in out.open(errors="replace")) if out.exists() else 0
            missing = max(0, expected - have - (sum(1 for _ in unavailable.open()) if unavailable.exists() else 0))
            if missing: jobs.append((res, cor, ids, missing))
    jobs.sort(key=lambda x: -x[3])
    print(json.dumps({"groups": len(jobs), "planned_missing": sum(x[3] for x in jobs)}), flush=True)
    # Eight independent groups keeps the crawl I/O-bound without opening a large
    # connection fan-out against the public NNTP service.
    with cf.ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(run, [(a, b, c) for a, b, c, _ in jobs]))
    failed = sum(r["exit_code"] != 0 for r in rows)
    print(json.dumps({"completed_groups": len(rows), "failed_groups": failed}), flush=True)
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
