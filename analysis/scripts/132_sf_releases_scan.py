"""Run the toolkit-literal / rc-bitmap / Satoshi-identifier scan of script 88 over the pre-2009 SourceForge release archives that Codex
collected on the external drive (read-only; archives are unpacked into a self-cleaning /dev/shm temp dir, nothing is executed).
Adds what Codex's script 92 does not look at: binary members, UTF-16 strings and the pixel data of Bitcoin 0.1's toolbar bitmaps/icons
(are they derived from wxWidgets / wxFormBuilder artwork?).   usage: python 132_sf_releases_scan.py  -> analysis/results/bintrace_sf/<name>.json"""
import importlib.util, json, os, sys, tempfile, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sp = importlib.util.spec_from_file_location("b88", Path(__file__).parent / "88_binary_toolkit_scan.py"); B = importlib.util.module_from_spec(sp); sys.modules["b88"] = B; sp.loader.exec_module(B)
SRC = Path("/mnt/usb/satoshis_data/sourceforge_pre2009/source_releases"); OUT = ROOT / "analysis/results/bintrace_sf"
if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in SRC.rglob("*") if p.is_file() and p.suffix.lower() in (".gz", ".bz2", ".zip", ".tgz", ".7z", ".rar", ".exe", ".tar", ".xz", ".lzma"))
    print("archives", len(files), flush=True)
    for p in files:
        res = OUT / (p.parent.name + "__" + p.name[:120] + ".json")
        if res.exists() or p.stat().st_size > 400_000_000: continue
        t0 = time.time(); info = {"archive": str(p), "bytes_archive": p.stat().st_size}
        try:
            with tempfile.TemporaryDirectory(dir="/dev/shm", prefix="sf_") as tmp:
                top = Path(tmp) / "x"; top.mkdir(); nest = Path(tmp) / "nest"; nest.mkdir()
                os.symlink(p, top / p.name)
                rows, nfiles, nbytes = B.scan_tree(str(top), str(nest))
                info.update(files=nfiles, bytes=nbytes, rows=rows)
        except Exception as e: info["error"] = repr(e)[:300]
        info["secs"] = round(time.time() - t0); json.dump(info, open(res, "w"), indent=1)
        strong = [r for r in info.get("rows", []) if any(not k.startswith("W:") for k in r["hits"]) or r["spec"]]
        print(f"{p.parent.name}/{p.name[:70]}: files={info.get('files')} flagged={len(info.get('rows', []))} strong={len(strong)} {info.get('error', '')} {info['secs']}s", flush=True)
        for r in strong[:6]: print("   !!", "BITCOIN" if r["bitcoin"] else "", r["path"][-120:], {k: v for k, v in r["hits"].items() if not k.startswith("W:")}, r["spec"], flush=True)
    print("ALL DONE", flush=True)
