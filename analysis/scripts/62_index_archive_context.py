"""Create searchable, integrity-checked listings for newly collected archives."""
from __future__ import annotations

import hashlib
import json
import subprocess
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "corpus/population/internet_archive_context"
OUT = ROOT / "analysis/results/archive_context"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    archives = sorted(p for p in BASE.rglob("*") if p.is_file() and p.suffix.lower() in (".zip", ".iso", ".7z"))
    listing = []
    summaries = []
    for number, path in enumerate(archives, 1):
        rel = str(path.relative_to(ROOT))
        error = None
        members = 0
        unpacked = 0
        if path.suffix.lower() == ".zip":
            try:
                with zipfile.ZipFile(path) as archive:
                    infos = archive.infolist()
                    for info in infos:
                        listing.append({"archive": rel, "member": info.filename, "size": info.file_size,
                                        "compressed_size": info.compress_size, "crc32": f"{info.CRC:08x}",
                                        "timestamp": "%04d-%02d-%02dT%02d:%02d:%02d" % info.date_time})
                        members += 1
                        unpacked += info.file_size
                    try:
                        bad = archive.testzip()
                        if bad:
                            error = f"CRC failure: {bad}"
                    except NotImplementedError:
                        # Info-ZIP supports methods that Python's stdlib may not.
                        check = subprocess.run(["unzip", "-t", str(path)], text=True, capture_output=True)
                        if check.returncode:
                            error = check.stdout.strip() or check.stderr.strip() or "unzip integrity failure"
            except Exception as exc:
                error = repr(exc)
        else:
            result = subprocess.run(["bsdtar", "-tf", str(path)], text=True, capture_output=True)
            if result.returncode:
                error = result.stderr.strip() or f"bsdtar exit {result.returncode}"
            for name in result.stdout.splitlines():
                listing.append({"archive": rel, "member": name, "size": None,
                                "compressed_size": None, "crc32": None, "timestamp": None})
                members += 1
        summaries.append({"path": rel, "bytes": path.stat().st_size, "sha256": sha256(path),
                          "members": members, "unpacked_bytes_for_zip": unpacked or None,
                          "integrity": "PASS" if error is None else "FAIL", "error": error})
        print(f"[{number}/{len(archives)}] {rel}: {members} members {error or 'PASS'}", flush=True)
    with (OUT / "members.jsonl").open("w") as stream:
        for row in listing:
            stream.write(json.dumps(row, sort_keys=True) + "\n")
    payload = {"generated_at": datetime.now(timezone.utc).isoformat(), "archives": summaries,
               "archive_count": len(archives), "member_count": len(listing),
               "failures": sum(x["integrity"] != "PASS" for x in summaries)}
    (OUT / "summary.json").write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
