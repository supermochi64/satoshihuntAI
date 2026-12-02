"""Build a resumable SourceForge origin-to-snapshot index from filtered SWH shards."""

import gzip
import json
import os
from pathlib import Path
import re
import sqlite3

ROOT = Path("/mnt/usb/satoshis_data/gap_sources/swh_sourceforge")
SNAPSHOT = re.compile(r"[0-9a-f]{40}")


def links(path):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            snapshot = row["snapshot"]
            if snapshot is None:
                continue
            if not SNAPSHOT.fullmatch(snapshot):
                raise ValueError(f"Invalid snapshot identifier in {path.name}")
            yield row["origin"], snapshot, row["date"], row["date"]


def main():
    if not os.path.ismount("/mnt/usb"):
        raise RuntimeError("USB is unmounted")
    table = "origin_visit_status"
    summary = json.loads((ROOT / f"{table}_summary.json").read_text())
    inventory = json.loads((ROOT / f"{table}_inventory.json").read_text())["shards"]
    if summary["state"] != "complete" or len(inventory) != summary["shards"]:
        raise RuntimeError("Visit-status extraction has not completed")
    database = ROOT / "snapshot_index.sqlite"
    with sqlite3.connect(database) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS origin_snapshot (
            origin TEXT NOT NULL, snapshot TEXT NOT NULL,
            first_observed TEXT NOT NULL, last_observed TEXT NOT NULL,
            PRIMARY KEY (origin, snapshot)) WITHOUT ROWID""")
        db.execute("CREATE TABLE IF NOT EXISTS ingested (shard TEXT PRIMARY KEY)")
        for shard in inventory:
            name = Path(shard["key"]).stem
            if db.execute("SELECT 1 FROM ingested WHERE shard = ?", (name,)).fetchone():
                continue
            path = ROOT / f"{name}.jsonl.gz"
            receipt = json.loads((ROOT / f"{name}.json").read_text())
            if receipt["source"] != shard or receipt["export_bytes"] != path.stat().st_size:
                raise RuntimeError(f"Missing or inconsistent export: {name}")
            with db:
                db.executemany("""INSERT INTO origin_snapshot VALUES (?, ?, ?, ?)
                    ON CONFLICT(origin, snapshot) DO UPDATE SET
                        first_observed = min(first_observed, excluded.first_observed),
                        last_observed = max(last_observed, excluded.last_observed)""", links(path))
                db.execute("INSERT INTO ingested VALUES (?)", (name,))
            print(json.dumps({"indexed_shard": name}), flush=True)
        result = {
            "state": "complete",
            "origin_snapshot_pairs": db.execute("SELECT count(*) FROM origin_snapshot").fetchone()[0],
            "unique_origins": db.execute("SELECT count(DISTINCT origin) FROM origin_snapshot").fetchone()[0],
            "unique_snapshots": db.execute("SELECT count(DISTINCT snapshot) FROM origin_snapshot").fetchone()[0],
            "database": str(database),
            "date_scope": "Observation dates from archive visits. Source revision dates require separate resolution.",
        }
    pending = ROOT / "snapshot_index_summary.json.part"
    pending.write_text(json.dumps(result, indent=2) + "\n")
    pending.replace(ROOT / "snapshot_index_summary.json")
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
