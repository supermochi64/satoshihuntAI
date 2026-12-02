"""Collect selected public SourceForge SVN repositories via documented rsync."""

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

OUT = Path("/mnt/usb/satoshis_data/sourceforge_pre2009/svn_backups")
PROJECTS = ("wxformbuilder", "pokersource", "wxwindows", "mingw", "gnucleus",
            "mute-net", "shareaza")
LIMIT = 2 * 1024**3
RESERVE = 110 * 1024**3


def collect(project):
    dest = OUT / project
    receipt = dest / "receipt.json"
    if receipt.is_file():
        print(receipt.read_text(), flush=True)
        return
    dest.mkdir(exist_ok=True)
    source = f"svn.code.sf.net::p/{project}/code/"
    repo = dest / "repo"
    repo.mkdir(exist_ok=True)
    args = ["rsync", "-rt", "--timeout=30", "--stats", "--include=/format",
            "--include=/db/***", "--exclude=*", source, str(repo) + "/"]
    probe = subprocess.run(args[:1] + ["--dry-run"] + args[1:], text=True,
                           capture_output=True, timeout=120)
    if probe.returncode:
        error = probe.stderr.strip()
        if re.search(r"no such file|not found|chdir .*failed", error, re.I) and not re.search(
            r"permission denied|access denied|authentication|forbidden", error, re.I
        ):
            print(json.dumps({"project": project, "state": "repo_path_unavailable", "error": error}), flush=True)
            return
        raise RuntimeError(f"rsync probe stopped: {error}")
    match = re.search(r"Total file size: ([\d,]+) bytes", probe.stdout)
    if not match:
        raise RuntimeError("Unable to size repository")
    size = int(match[1].replace(",", ""))
    if size > LIMIT or shutil.disk_usage(OUT).free < size + RESERVE:
        print(json.dumps({"project": project, "state": "deferred_capacity", "source_bytes": size}), flush=True)
        return
    subprocess.run(args, check=True, timeout=1800)
    if not (repo / "format").is_file() or not (repo / "db/current").is_file():
        raise RuntimeError(f"Invalid SVN repository layout: {project}")
    files = []
    for path in sorted(repo.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        files.append({"path": str(path.relative_to(repo)), "bytes": path.stat().st_size, "sha256": digest})
    if sum(row["bytes"] for row in files) != size:
        raise RuntimeError(f"Repository size changed during transfer: {project}")
    manifest = dest / "files.json"
    pending = manifest.with_suffix(".part")
    pending.write_text(json.dumps(files, indent=2) + "\n")
    pending.replace(manifest)
    result = {"project": project, "state": "downloaded", "source": source,
              "path": str(repo), "files": len(files), "bytes": size,
              "youngest_revision": (repo / "db/current").read_text().split()[0],
              "file_manifest": str(manifest)}
    pending = receipt.with_suffix(".part")
    pending.write_text(json.dumps(result, indent=2) + "\n")
    pending.replace(receipt)
    print(json.dumps(result), flush=True)


def main():
    if not os.path.ismount("/mnt/usb"):
        raise RuntimeError("USB is unmounted")
    OUT.mkdir(parents=True, exist_ok=True)
    for project in PROJECTS:
        collect(project)
        time.sleep(5)


if __name__ == "__main__":
    main()
