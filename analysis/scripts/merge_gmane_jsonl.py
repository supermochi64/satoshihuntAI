"""Merge an interrupted Gmane JSONL shard into its canonical shard, keyed by article number."""
import json
import sys
from pathlib import Path

dst, src = map(Path, sys.argv[1:3])
rows = {}
for path in (dst, src):
    if not path.exists(): continue
    for line in path.open(errors="replace"):
        try:
            row = json.loads(line)
            rows[int(row["n"])] = row
        except (json.JSONDecodeError, KeyError, TypeError, ValueError):
            pass
tmp = dst.with_suffix(dst.suffix + ".tmp")
with tmp.open("w") as f:
    for n in sorted(rows): f.write(json.dumps(rows[n], sort_keys=True) + "\n")
tmp.replace(dst)
print(dst, len(rows))
