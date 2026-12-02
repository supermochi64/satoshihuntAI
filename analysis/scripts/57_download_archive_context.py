"""Download and verify high-value public context corpora from Internet Archive.

Selection intentionally keeps broad historical context while avoiding IA-created
media derivatives and a second repack of the same Planet Source Code ISO set.
Transfers are resumable and every completed file is checked against IA metadata.
"""
from __future__ import annotations

import concurrent.futures as cf
import hashlib
import json
import os
import subprocess
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / "analysis/results/source_discovery/internet_archive_download_plan.json"
DEST = ROOT / "corpus/population/internet_archive_context"
MANIFEST = DEST / "manifest.jsonl"


def selected(identifier: str, f: dict) -> bool:
    name = f["name"]
    low = name.lower()
    if identifier.startswith("yahoo-groups-"):
        return True
    if identifier == "35-million-slashdot-comments":
        return name == "slashdot.json.xz"
    if identifier == "PSC-JUMBO_RESOURCE_CDS":
        return low.endswith(".iso") or low.endswith("readme.txt")
    if identifier == "psccd.-7z":
        return name == "PSCCD.zip"
    if identifier == "wiki-sourceforgenet_apps_mediawiki_wxformbuilder":
        return f.get("source") == "original" and f.get("format") != "Metadata"
    if identifier == "kr5ddit_kuro5hin_partial_diary_snapshot_2015":
        useful = low.endswith((".zip", ".tar.gz", ".txt", ".csv", ".html", ".htm", ".sh"))
        return f.get("source") == "original" and useful and not low.endswith(("_files.xml", "_meta.xml"))
    return False


def digest(path: Path, algorithm: str) -> str:
    h = hashlib.new(algorithm)
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_target(identifier: str, name: str) -> Path:
    rel = PurePosixPath(name)
    if rel.is_absolute() or ".." in rel.parts:
        raise ValueError(f"unsafe archive path: {name!r}")
    return DEST / identifier / Path(*rel.parts)


def verify(path: Path, f: dict) -> tuple[bool, str | None, str | None]:
    if not path.is_file() or path.stat().st_size != int(f.get("size", 0)):
        return False, None, None
    sha1 = digest(path, "sha1") if f.get("sha1") else None
    if f.get("sha1") and sha1.lower() != f["sha1"].lower():
        return False, sha1, None
    md5 = digest(path, "md5") if f.get("md5") else None
    if f.get("md5") and md5.lower() != f["md5"].lower():
        return False, sha1, md5
    return True, sha1, md5


def download(job: tuple[str, dict]) -> dict:
    identifier, f = job
    target = safe_target(identifier, f["name"])
    target.parent.mkdir(parents=True, exist_ok=True)
    ok, sha1, md5 = verify(target, f)
    status = "already_verified" if ok else "downloaded"
    if not ok:
        part = target.with_name(target.name + ".part")
        url = "https://archive.org/download/{}/{}".format(
            urllib.parse.quote(identifier, safe=""),
            urllib.parse.quote(f["name"], safe="/"),
        )
        subprocess.run(
            ["wget", "--continue", "--tries=12", "--timeout=60", "--waitretry=5",
             "--no-verbose", "--output-document", str(part), url],
            check=True,
        )
        ok, sha1, md5 = verify(part, f)
        if not ok:
            raise RuntimeError(f"publisher checksum/size mismatch: {identifier}/{f['name']}")
        os.replace(part, target)
    return {
        "identifier": identifier,
        "name": f["name"],
        "relative_path": str(target.relative_to(ROOT)),
        "size": target.stat().st_size,
        "publisher_sha1": f.get("sha1"),
        "publisher_md5": f.get("md5"),
        "verified_sha1": sha1,
        "verified_md5": md5,
        "source_url": f"https://archive.org/download/{identifier}/{urllib.parse.quote(f['name'], safe='/')}",
        "status": status,
        "verified_at": datetime.now(timezone.utc).isoformat(),
    }


def main() -> None:
    plan = json.loads(PLAN.read_text())
    jobs = [(row["identifier"], f) for row in plan for f in row["files"] if selected(row["identifier"], f)]
    print(f"selected {len(jobs)} files, {sum(int(f['size']) for _, f in jobs):,} bytes", flush=True)
    results = []
    failures = []
    with cf.ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(download, job): job for job in jobs}
        for number, future in enumerate(cf.as_completed(futures), 1):
            identifier, f = futures[future]
            try:
                row = future.result()
                results.append(row)
                print(f"[{number}/{len(jobs)}] {row['status']} {identifier}/{f['name']} ({row['size']:,})", flush=True)
            except Exception as exc:
                failures.append({"identifier": identifier, "name": f["name"], "error": repr(exc)})
                print(f"[{number}/{len(jobs)}] FAILED {identifier}/{f['name']}: {exc!r}", flush=True)
    results.sort(key=lambda x: (x["identifier"], x["name"]))
    DEST.mkdir(parents=True, exist_ok=True)
    temp = MANIFEST.with_suffix(".jsonl.tmp")
    with temp.open("w") as stream:
        for row in results:
            stream.write(json.dumps(row, sort_keys=True) + "\n")
    os.replace(temp, MANIFEST)
    summary = {
        "selected_files": len(jobs),
        "verified_files": len(results),
        "failed_files": failures,
        "verified_bytes": sum(x["size"] for x in results),
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    (DEST / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
