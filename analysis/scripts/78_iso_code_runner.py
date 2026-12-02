"""Download archive.org disc images one at a time into a self-cleaning RAM temp dir, extract with 7z, run 77_code_tree_scan.
usage: python 78_iso_code_runner.py LABEL=archive_item/path_in_item [...]   (path url-quoted as needed)"""
import subprocess, sys, tempfile, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for spec in sys.argv[1:]:
    label, path = spec.split("=", 1)
    with tempfile.TemporaryDirectory(dir="/dev/shm", prefix=f"iso_{label}_") as tmp:
        iso = Path(tmp) / "disc.img"; ex = Path(tmp) / "x"; ex.mkdir()
        url = "https://archive.org/download/" + urllib.parse.quote(path)
        subprocess.run(["curl", "-s", "-L", "-A", "satoshi-research/1.0", "-o", str(iso), url], check=False)
        subprocess.run(["7z", "x", "-y", "-bd", f"-o{ex}", str(iso)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        iso.unlink(missing_ok=True)
        with open(ROOT / f"mag_{label}.out", "w") as fo:
            subprocess.run([sys.executable, str(Path(__file__).parent / "77_code_tree_scan.py"), str(ex), label], stdout=fo, stderr=subprocess.STDOUT)
    print("finished", label, flush=True)
