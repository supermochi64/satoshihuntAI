"""Second pass over the cover / shareware / developer discs (the item lists of scan 88) with the needles of 190: what a closed-source Windows developer ships.
Scan 88 looked for his invented toolkit names and his bitmaps byte for byte; a program he wrote before the toolkit existed has neither.  Per file, on every disc:
  ssl   binary with OpenSSL built for signatures only (>= 8 "<module> part of OpenSSL" strings, Big Number present, no RSA / DES / AES / RC4 / Blowfish)
  err   binary or source with >= 8 distinct error texts of the form "Function() : message"            (v0.1 bitcoin.exe: about 90)
  doc   readme-like text with "Unpack the files into a directory", or his readme skeleton: at least two of the headings Intro / Operating Systems / Setup
        underlined with dashes, or "Run NAME.EXE"-free variants are NOT counted (too common)
  tree  a folder holding headers.h + makefile.vc + makefile, or two or more *16mask.bmp bitmaps
  mask  a PE with two or more resource names like SEND16MASK / ADDRESSBOOK20MASK        libroot  a PE built with libraries at the drive root (/wxWidgets/include/wx/, /boost/boost/)
  vtime a folder whose files are all stamped to one minute that reads like a version (his releases; also Borland and Microsoft products - filter by vendor)
Besides the hits, a compact inventory of every PE file is kept per disc (<id>.inv.jsonl.gz: path, size, link time, linker version, VersionInfo, PDB path), so that
later questions need no third pass over 1.2 TB.
Download, image handling and nested-archive expansion are those of 88 (one disc at a time into /dev/shm, self-cleaning).  Files are read as bytes, never run.
usage: PYTHONPATH=<libs> python 194_disc_artifacts.py IDS.txt [...]     -> analysis/results/disc_art/<id>.json (resumable)     NPROC (4)
       python 194_disc_artifacts.py --selftest DIR                      (DIR = an unpacked tree; his 0.1.0 release must fire ssl, err, doc, tree)"""
import gzip, importlib.util, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.parse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
HERE = Path(__file__).parent; ROOT = HERE.parents[1]; OUT = ROOT / "analysis/results/disc_art"
R_PART = re.compile(rb"([A-Za-z0-9_.\- ]{2,14}) part of OpenSSL \d"); CIPH = {b"RSA", b"DES", b"AES", b"RC4", b"Blowfish", b"RC2", b"IDEA"}
R_ERR = re.compile(rb"[\"\x00]([A-Z][A-Za-z0-9_]{2,30}(?:::[A-Za-z0-9_~]{2,30})?\(\) : [A-Za-z%][^()\"\x00-\x1f]{3,60})(?=[\"\\\x00]|\n\x00)")
R_UNPACK = re.compile(rb"Unpack the files into a directory", re.I); R_HEAD = [re.compile(rb"^[ \t]*" + h + rb"[ \t]*\r?\n[ \t]*-{3,}[ \t]*\r?$", re.M) for h in (rb"Intro", rb"Operating Systems", rb"Setup")]
R_MASK = re.compile(rb"(?:[A-Z]\x00){3,16}(?:1\x006\x00|2\x000\x00)M\x00A\x00S\x00K\x00"); R_LIBROOT = re.compile(rb"\x00[/\\\\](?:wxWidgets[/\\\\]include[/\\\\]wx|boost[/\\\\]boost)[/\\\\]", re.I)
R_PDB = re.compile(rb"[A-Za-z]:\\[\x20-\x7e]{3,180}\.pdb"); R_VI = {k: re.compile(("".join(c + "\x00" for c in k)).encode() + rb"\x00{1,6}((?:[\x20-\x7e]\x00){2,80})") for k in ("CompanyName", "ProductName", "LegalCopyright", "FileDescription")}
DOCEXT = (".txt", ".doc", ".1st", ".me", ".nfo", ".diz", ".htm", ".html", ".rtf", ".wri"); BINEXT = (".dll", ".exe", ".lib", ".ocx", ".a", ".obj"); SRCEXT = (".cpp", ".h", ".c", ".cc", ".hpp", ".cxx")


def scan_file(args):
    p, origin = args; lf = p.lower()
    try:
        sz = os.path.getsize(p)
        if sz < 64 or sz > 80_000_000: return None
        with open(p, "rb") as f: head = f.read(2); isbin = head == b"MZ" or lf.endswith(BINEXT); isdoc = lf.endswith(DOCEXT) or os.path.basename(lf).startswith("readme"); issrc = lf.endswith(SRCEXT)
        if not (isbin or isdoc or issrc): return None
        b = open(p, "rb").read()
    except Exception: return None
    r = {}
    if isbin:
        parts = {m.strip() for m in R_PART.findall(b)}
        if len(parts) >= 8 and not (parts & CIPH) and any(x.startswith(b"Big Number") for x in parts): r["ssl"] = ",".join(sorted(x.decode("latin-1") for x in parts))[:200]
    if isbin and head == b"MZ":
        mk = {m.decode("utf-16-le", "replace") for m in R_MASK.findall(b)}
        if len(mk) >= 2: r["mask"] = sorted(mk)[:8]                                     # resource names like SEND16MASK, ADDRESSBOOK20MASK (his bitmap naming, any toolkit)
        if R_LIBROOT.search(b): r["libroot"] = 1                                       # libraries kept at the drive root: /wxWidgets/include/wx/..., /boost/boost/...
    if isbin or issrc:
        e = {m[:70].decode("latin-1") for m in R_ERR.findall(b)[:600]}
        if len(e) >= 8: r["err_n"] = len(e); r["err"] = sorted(e)[:8]
    if isdoc and sz < 400_000:
        d = (["unpack"] if R_UNPACK.search(b) else []) + (["skeleton"] if sum(bool(h.search(b)) for h in R_HEAD) >= 2 else [])
        if d: r["doc"] = d
    inv = None
    if isbin and head == b"MZ" and lf.endswith((".exe", ".dll", ".ocx", ".scr")):   # compact inventory of every PE, so that later questions need no third pass
        try:
            pe = int.from_bytes(b[0x3c:0x40], "little"); ts = int.from_bytes(b[pe + 8:pe + 12], "little") if b[pe:pe + 4] == b"PE\x00\x00" else 0; lk = f"{b[pe + 26]}.{b[pe + 27]}" if ts else ""
        except Exception: ts = 0; lk = ""
        vi = {}
        for k, rx in R_VI.items():
            m = rx.search(b)
            if m: vi[k[:4]] = m.group(1).decode("utf-16-le", "replace")[:80]
        pdb = R_PDB.search(b); inv = [origin[-200:], sz, ts, lk, vi, pdb.group(0).decode("latin-1")[:160] if pdb else ""]
    if not r: return ("inv", inv) if inv else None
    r["path"] = origin[-220:]; r["bitcoin"] = bool(re.search(rb"bitcoin|CBlockIndex", b, re.I)); r["_inv"] = inv; return r


def scan_tree(M, top, tmp, nproc):
    origin = {top: ""}; M.expand(top, tmp, origin); jobs = []; dirs = {}; vt = []
    for base, o in origin.items():
        if o is None: continue
        for dp, _, fs in os.walk(base):
            low = [f.lower() for f in fs]
            if ("headers.h" in low and "makefile.vc" in low and "makefile" in low) or sum(f.endswith("16mask.bmp") for f in low) >= 2: dirs[(o + "!" + os.path.relpath(dp, base))[-220:]] = sorted(low)[:40]
            mt = {}
            for f in fs:
                p = os.path.join(dp, f)
                if os.path.islink(p): continue
                jobs.append((p, o + "!" + os.path.relpath(p, base)))
                try: t = int(os.path.getmtime(p))
                except OSError: continue
                if t % 60 == 0: mt.setdefault(t, []).append(f)
            for t, names in mt.items():                                                 # version-as-file-time: >= 4 files of one folder stamped to the same minute, seconds zero, minute:hour looking like a version (h:mm with h <= 9)
                tm = time.gmtime(t)
                if len(names) >= 4 and len(names) >= 0.8 * len(fs) and tm.tm_hour <= 9 and 1985 <= tm.tm_year <= 2010 and any(n.lower().endswith((".exe", ".dll")) for n in names) and (tm.tm_hour, tm.tm_min) != (0, 0):
                    vt.append({"path": (o + "!" + os.path.relpath(dp, base))[-200:], "vtime": f"{tm.tm_year}-{tm.tm_mon:02d}-{tm.tm_mday:02d} {tm.tm_hour}:{tm.tm_min:02d}", "n": len(names), "names": sorted(names)[:12], "bitcoin": False})
    with ProcessPoolExecutor(nproc) as ex: res = [r for r in ex.map(scan_file, jobs, chunksize=128) if r]
    inv = [r[1] for r in res if isinstance(r, tuple)] + [r.pop("_inv") for r in res if isinstance(r, dict) and r.get("_inv")]; rows = [r for r in res if isinstance(r, dict)]
    for r in rows: r.pop("_inv", None)
    return rows + vt + [{"path": d, "tree": names, "bitcoin": any("bitcoin" in n for n in names)} for d, names in dirs.items()], len(jobs), inv


def run_item(M, ident, nproc):
    res = OUT / f"{ident}.json"
    if res.exists(): return
    t0 = time.time(); info = {"id": ident}
    try:
        name = M.pick_iso(ident)
        if not name: info["skip"] = "no suitable image"
        else:
            with tempfile.TemporaryDirectory(dir="/dev/shm", prefix="da_") as tmp:
                img = Path(tmp) / ("disc" + Path(name).suffix.lower()); ex = Path(tmp) / "x"; ex.mkdir(); nest = Path(tmp) / "nest"; nest.mkdir()
                subprocess.run(["curl", "-s", "-L", "--retry", "3", "--retry-delay", "30", "-A", M.UA, "-o", str(img), f"https://archive.org/download/{ident}/" + urllib.parse.quote(name)], check=False, timeout=7200)
                info["image"] = name; info["image_bytes"] = img.stat().st_size if img.exists() else 0
                if img.suffix in (".bin", ".mdf", ".img") and img.exists(): img = M.raw_to_iso(img)
                subprocess.run(["7z", "x", "-y", "-bd", "-p-", f"-o{ex}", str(img)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=1800); img.unlink(missing_ok=True)
                rows, nfiles, inv = scan_tree(M, str(ex), str(nest), nproc); info.update(files=nfiles, rows=rows, pe=len(inv))
                with gzip.open(OUT / f"{ident}.inv.jsonl.gz", "wt") as g: g.write("".join(json.dumps(x) + "\n" for x in inv))
    except Exception as e: info["error"] = repr(e)[:300]
    info["secs"] = round(time.time() - t0); json.dump(info, open(res, "w"))
    rows = info.get("rows", []); kinds = {k: sum(1 for r in rows if k in r) for k in ("ssl", "err_n", "doc", "tree", "mask", "libroot", "vtime")}
    print(f"{ident}: files={info.get('files')} MB={info.get('image_bytes', 0) // 1_000_000} {kinds} {info.get('skip') or info.get('error') or ''} {info['secs']}s", flush=True)
    for r in rows:
        if "ssl" in r or "doc" in r or "tree" in r or "mask" in r or "libroot" in r: print("   !!", "BITCOIN" if r["bitcoin"] else "", r["path"][-120:], {k: (v if k != "tree" else v[:8]) for k, v in r.items() if k in ("ssl", "doc", "tree", "err_n", "mask", "libroot")}, flush=True)


if __name__ == "__main__":
    sp = importlib.util.spec_from_file_location("m88", HERE / "88_binary_toolkit_scan.py"); M = importlib.util.module_from_spec(sp); sys.path.insert(0, str(HERE)); sp.loader.exec_module(M)
    OUT.mkdir(parents=True, exist_ok=True); nproc = int(os.environ.get("NPROC", "4"))
    if sys.argv[1] == "--selftest":
        with tempfile.TemporaryDirectory(prefix="da_self_") as tmp:
            rows, n, inv = scan_tree(M, sys.argv[2], tmp, 2); print("files", n, "| PE inventory", inv[:2])
            for r in rows: print({k: (v if k not in ("err", "tree") else v[:3]) for k, v in r.items()})
        sys.exit()
    for f in sys.argv[1:]:
        for ident in open(f).read().split(): run_item(M, ident, nproc); time.sleep(3)
    print("ALL DONE", flush=True)
