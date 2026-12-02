"""Filter the public Software Heritage origin ORC export one shard at a time."""
from datetime import date
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import time
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

import pyarrow.compute as pc
import pyarrow.orc as orc

DATA = Path("/mnt/usb/satoshis_data/gap_sources/swh_sourceforge")
BUCKET = "https://softwareheritage.s3.amazonaws.com/"
UA = "satoshi-research/1.0"
# Includes original CVS/SVN/Git hosts, Allura and project websites.
SOURCEFORGE = r"(?i)^(?:[a-z][a-z0-9+.-]*://)(?:[^/@]+@)?(?:[a-z0-9_-]+\.)*(?:sourceforge\.(?:net|io)|sf\.net)(?::[0-9]+)?(?:/|$)"


def fetch(url):
    return urlopen(Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"}), timeout=90)


def write_json(path, value):
    pending = path.with_suffix(".json.part")
    pending.write_text(json.dumps(value, indent=2) + "\n")
    pending.replace(path)


def encode_orc_value(value):
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, bytes):
        return value.hex()
    raise TypeError(f"Unsupported ORC field type: {type(value).__name__}")


def listing(table):
    prefix = f"graph/2026-06-04/orc/{table}/"
    url = BUCKET + "?" + urlencode({"list-type": 2, "prefix": prefix, "max-keys": 1000})
    with fetch(url) as response:
        tree = ET.fromstring(response.read())
    if tree.findtext("{*}IsTruncated") != "false":
        raise RuntimeError("Expected an unpaginated origin shard listing")
    rows = [{"key": x.findtext("{*}Key"), "bytes": int(x.findtext("{*}Size")),
             "etag": x.findtext("{*}ETag")} for x in tree.findall("{*}Contents")
             if x.findtext("{*}Key").endswith(".orc")]
    if not rows or any(not row["key"].startswith(prefix) for row in rows):
        raise RuntimeError(f"No valid {table} shards")
    return rows


def scan(row, table):
    name = Path(row["key"]).stem
    receipt = DATA / (name + ".json")
    target = DATA / (name + ".jsonl.gz")
    if receipt.is_file() and target.is_file():
        result = json.loads(receipt.read_text())
        if result["source"] == row and result["export_bytes"] == target.stat().st_size:
            return result
    temp = DATA / (name + ".orc.part")
    if shutil.disk_usage(DATA).free < row["bytes"] + 100 * 1024**3:
        raise RuntimeError("External drive reserve reached")
    digest = hashlib.sha256()
    with fetch(BUCKET + quote(row["key"])) as response, temp.open("wb") as out:
        if response.headers.get("ETag") != row["etag"]:
            raise RuntimeError("S3 ETag changed since listing")
        while block := response.read(4 * 1024**2):
            digest.update(block)
            out.write(block)
    if temp.stat().st_size != row["bytes"]:
        raise RuntimeError("Incomplete ORC transfer")
    pending = target.with_suffix(".gz.part")
    kept = 0
    with temp.open("rb") as source, gzip.open(pending, "wt", encoding="utf-8") as out:
        data = orc.ORCFile(source)
        scanned = data.nrows
        columns = ["url"] if table == "origin" else ["origin", "visit", "date", "status", "snapshot", "type"]
        if any(column not in data.schema.names for column in columns):
            raise RuntimeError(f"Unexpected {table} schema: {data.schema}")
        for index in range(data.nstripes):
            batch = data.read_stripe(index, columns=columns)
            urls = batch.column(batch.schema.get_field_index(columns[0]))
            matched = batch.filter(pc.match_substring_regex(urls, SOURCEFORGE))
            for record in matched.to_pylist():
                out.write(json.dumps(record, ensure_ascii=False, default=encode_orc_value) + "\n")
                kept += 1
    pending.replace(target)
    result = {"source": row, "sha256": digest.hexdigest(), "rows": scanned,
              "sourceforge_rows": kept, "export_bytes": target.stat().st_size,
              "export_sha256": hashlib.sha256(target.read_bytes()).hexdigest()}
    write_json(receipt, result)
    temp.unlink()
    return result


def main(table):
    if not os.path.ismount("/mnt/usb"):
        raise RuntimeError("USB is unmounted")
    DATA.mkdir(parents=True, exist_ok=True)
    rows = listing(table)
    write_json(DATA / f"{table}_inventory.json", {"shards": rows})
    totals = {"rows": 0, "sourceforge_rows": 0}
    for number, row in enumerate(rows, 1):
        result = scan(row, table)
        for name in totals:
            totals[name] += result[name]
        print(json.dumps({"completed_shards": number, "total_shards": len(rows), **totals}), flush=True)
        time.sleep(2)
    write_json(DATA / f"{table}_summary.json", {"state": "complete", "shards": len(rows), **totals})


if __name__ == "__main__":
    table = sys.argv[1] if len(sys.argv) > 1 else "origin"
    if table not in {"origin", "origin_visit_status"}:
        raise SystemExit("expected origin or origin_visit_status")
    main(table)
