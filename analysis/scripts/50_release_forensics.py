"""Extract identity-relevant metadata from the original Bitcoin release artifacts.

No executable is run. PE files are parsed as bytes and archives are listed only.
"""
from __future__ import annotations

import hashlib
import json
import re
import struct
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "corpus/satoshi/supplementary"
SRC = BASE / "downloads/lugaxker_nakamoto-archive/src"
EXTRACTED = BASE / "downloads/extracted"
OUT = BASE / "release_forensics"

ARCHIVES = [SRC / "bitcoin-nov08.tgz", SRC / "bitcoin-0.1.0.rar", SRC / "bitcoin-0.1.0.tgz", SRC / "bitcoin-0.1.3.rar"]
TREES = [EXTRACTED / "nov08", EXTRACTED / "v0.1.0_rar", EXTRACTED / "v0.1.0_tgz", EXTRACTED / "v0.1.3_rar"]


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        while b := f.read(4 << 20): h.update(b)
    return h.hexdigest()


def pe_info(p: Path) -> dict:
    b = p.read_bytes()
    if b[:2] != b"MZ": return {}
    off = struct.unpack_from("<I", b, 0x3C)[0]
    if b[off:off + 4] != b"PE\0\0": return {}
    machine, sections, timestamp = struct.unpack_from("<HHI", b, off + 4)
    ascii_strings = [x.decode("ascii", "replace") for x in re.findall(rb"[ -~]{6,}", b)]
    utf16_strings = [x.decode("utf-16le", "replace") for x in re.findall(rb"(?:[ -~]\x00){6,}", b)]
    strings = ascii_strings + utf16_strings
    interesting = sorted(set(s for s in strings if re.search(
        r"(?i)([A-Z]:\\|documents and settings|users\\|mingw|msys|gcc|libgcc|wxwidgets|openssl|berkeley|boost|\.pdb\b|\.cpp\b|\.obj\b)", s
    )))
    return {
        "machine_hex": hex(machine),
        "sections": sections,
        "coff_timestamp": timestamp,
        "coff_timestamp_utc": datetime.fromtimestamp(timestamp, timezone.utc).isoformat(),
        "interesting_strings": interesting,
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    artifacts = []
    for p in ARCHIVES:
        if not p.exists(): continue
        row = {"path": str(p.relative_to(ROOT)), "bytes": p.stat().st_size, "sha256": sha256(p)}
        if p.suffix.lower() == ".rar":
            proc = subprocess.run(["unrar", "vt", "-p-", str(p)], capture_output=True, text=True)
            listing = OUT / (p.name + ".unrar-vt.txt")
            listing.write_text(proc.stdout + proc.stderr)
            row["archive_listing"] = str(listing.relative_to(ROOT))
            row["listing_exit_code"] = proc.returncode
        artifacts.append(row)
    files = []
    for tree in TREES:
        if not tree.exists(): continue
        for p in sorted(x for x in tree.rglob("*") if x.is_file()):
            st = p.stat()
            row = {
                "tree": tree.name,
                "path": str(p.relative_to(ROOT)),
                "bytes": st.st_size,
                "mtime_ns": st.st_mtime_ns,
                "sha256": sha256(p),
            }
            info = pe_info(p)
            if info: row["pe"] = info
            files.append(row)
    (OUT / "archives.json").write_text(json.dumps(artifacts, indent=2, sort_keys=True) + "\n")
    with (OUT / "files.jsonl").open("w") as f:
        for row in files: f.write(json.dumps(row, sort_keys=True) + "\n")
    summary = {
        "archives": len(artifacts),
        "files": len(files),
        "pe_files": sum("pe" in x for x in files),
        "distinct_file_hashes": len({x["sha256"] for x in files}),
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
