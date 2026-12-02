"""Binary/resource trace of Satoshi's private toolkit on old software discs (archive.org cover discs / shareware CDs).
Closed-source code still ships as executables: toolkit string literals, RTTI names and reused rc/ bitmaps survive in them.
Per archive.org item: pick the .iso, download into a self-cleaning /dev/shm temp dir, 7z-extract, expand nested archives and
installers (7z; upx -d for packed exes), then scan EVERY file's bytes for
  strong : toolkit-only literals (ASCII + UTF-16LE)        weak : generic-ish toolkit names (counted)
  rc     : pixel-data slices of the v0.1 rc/ bitmaps+icons src  : code_idiolect.specific() on source-like files
Files containing 'bitcoin' are flagged (post-2009 Bitcoin copies are not evidence).
usage: python 88_binary_toolkit_scan.py IDS.txt [--selftest]   -> analysis/results/bintrace/<id>.json (resumable)"""
import json, os, re, shutil, subprocess, sys, tempfile, time, urllib.parse, urllib.request
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import code_idiolect as C

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "analysis/results/bintrace"
RC = ROOT / "corpus/satoshi/supplementary/code/v0.1.0_2009-01-08/src/rc"
UA = "satoshi-research/1.0"
MAX_ISO = 1_300_000_000
STRONG = ["break caught by", "CCriticalBlock", "CDataStream::read() : end of data", "CDataStream::ignore() : end of data",
          "CAutoFile::read : ", "CAutoFile::write : ", "CAutoFile::operator", "CFixedFieldString", "%s       \n%s       \n%s in %s",
          "%s       \\n%s       \\n%s in %s", "UNKNOWN EXCEPTION       ", "OutputDebugStringF", "IMPLEMENT_RANDOMIZE_STACK",
          "fcriticalblockonce", "CATCH_PRINT_EXCEPTION", "TRY_CRITICAL_BLOCK", ".?AVCCriticalBlock@@",
          ".?AVCAutoFile@@", "14CCriticalBlock", "PAIRTYPE(", "#define loop "]
WEAK = ["IMPLEMENT_SERIALIZE", "CRITICAL_BLOCK", ".?AVCDataStream@@", "CDataStream", "CAutoFile", "strprintf", "i64tostr", "PrintException",
        "************************\n%s", "11CDataStream", "ParseHex", "CFlatData"]
SRC = (".c", ".cpp", ".cxx", ".cc", ".h", ".hpp", ".hxx", ".inl")
ARC = (".chm", ".hxs", ".zip", ".rar", ".7z", ".arj", ".lzh", ".tgz", ".gz", ".tar", ".cab", ".exe", ".ex_", ".msi", ".ace", ".bz2")


def rc_needles():
    """most varied 40-byte window of each bitmap's pixel data (file header is dropped inside PE resources, pixels are not)."""
    out = {}
    for f in sorted(RC.glob("*")):
        b = f.read_bytes()
        if b[:2] == b"BM":
            off = int.from_bytes(b[10:14], "little"); px = b[off:]
        else:
            px = b[62:]                                   # .ico: skip dir + header
        if "mask" in f.name: continue                     # 1-bit masks are too generic
        best = max(range(0, max(len(px) - 40, 1)), key=lambda i: len(set(px[i:i + 40])))
        w = px[best:best + 40]
        if len(set(w)) >= 6: out["rc:" + f.name] = w
    return out


def build():
    N = {}
    for s in STRONG:
        N["S:" + s] = s.encode(); N["S16:" + s] = s.encode("utf-16-le")
    for s in WEAK: N["W:" + s] = s.encode()
    N.update(rc_needles())
    by = {v: k for k, v in N.items()}
    rx = re.compile(b"|".join(re.escape(v) for v in sorted(by, key=len, reverse=True)))
    return by, rx


BY, RX = build()


def scan_file(args):
    p, rel = args
    try:
        sz = os.path.getsize(p)
        if sz < 64 or sz > 300_000_000: return None
        with open(p, "rb") as f: data = f.read()
    except Exception:
        return None
    if data[:2] == b"MZ" and b"UPX!" in data[:4096]:
        up = p + ".upxd"
        try:
            subprocess.run(["upx", "-d", "-qq", "-o", up, p], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
            if os.path.exists(up):
                with open(up, "rb") as f: data += f.read()
                os.unlink(up)
        except Exception: pass
    hits = {}; ctx = []
    for m in RX.finditer(data):
        k = BY[m.group(0)]; hits[k] = hits.get(k, 0) + 1
        if not k.startswith("W:") and len(ctx) < 6:
            a = max(m.start() - 80, 0); ctx.append(re.sub(rb"[^\x20-\x7e]+", b" ", data[a:m.end() + 120]).decode("ascii", "replace"))
    spec = {}
    if rel.lower().endswith(SRC) and sz < 3_000_000:
        try:
            sp = C.specific("\n".join(C.code_text(data.decode("latin-1")))); s, st = C.spec_score(sp)
            if st >= 2: spec = sp
        except Exception: pass
    strong = [k for k in hits if not k.startswith("W:")]; weak = [k for k in hits if k.startswith("W:")]
    if not strong and len(weak) < 2 and not spec: return None
    return {"path": rel, "size": sz, "hits": hits, "ctx": ctx, "spec": spec, "bitcoin": b"bitcoin" in data.lower(), "mz": data[:2] == b"MZ"}


IMG = (".iso", ".bin", ".mdf", ".img", ".nrg")
SYNC = b"\x00" + b"\xff" * 10 + b"\x00"


def raw_to_iso(img):
    """raw 2352-byte-sector images (.bin/.mdf/.img): keep the 2048 user bytes of each sector so 7z can read the ISO9660 tree."""
    with open(img, "rb") as f: head = f.read(16)
    if head[:12] != SYNC: return img
    off = 16 if head[15] == 1 else 24
    out = img.with_suffix(".conv.iso")
    with open(img, "rb") as f, open(out, "wb") as g:
        while True:
            buf = f.read(2352 * 4096)
            if not buf: break
            n = len(buf) // 2352
            g.write(b"".join(buf[i * 2352 + off:i * 2352 + off + 2048] for i in range(n)))
    img.unlink(); return out


def free_shm():
    s = os.statvfs("/dev/shm"); return s.f_bavail * s.f_frsize


def expand(top, tmp, origin, depth=0):
    """one 7z pass per nested archive/installer; records dst -> origin chain."""
    if depth > 2: return
    for dp, _, fs in os.walk(top):
        for f in fs:
            p = os.path.join(dp, f)
            if f.lower().endswith((".bin", ".mdf", ".img", ".iso", ".nrg")):       # disc image packed inside an archive
                try:
                    if os.path.getsize(p) < 30_000_000 or free_shm() < 6_000_000_000: continue
                    if not f.lower().endswith((".iso", ".nrg")): p = str(raw_to_iso(Path(p)))
                except OSError: continue
            elif not f.lower().endswith(ARC): continue
            try:
                if os.path.getsize(p) < 20_000 or free_shm() < 5_000_000_000: continue
            except OSError: continue
            dst = Path(tmp) / f"n{len(origin)}"; dst.mkdir()
            try: subprocess.run(["7z", "x", "-y", "-bd", "-p-", f"-o{dst}", p], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
            except subprocess.TimeoutExpired: pass
            names = os.listdir(dst)
            if not names or any(n in (".text", ".rsrc", ".data", ".rdata", "CODE", "UPX0") for n in names):   # plain PE split, not an installer
                shutil.rmtree(dst, ignore_errors=True); origin[str(dst)] = None; continue
            origin[str(dst)] = origin.get(top, "") + "!" + os.path.relpath(p, top)
            expand(str(dst), tmp, origin, depth + 1)


def scan_tree(top, tmp):
    origin = {top: ""}
    expand(top, tmp, origin)
    jobs = []
    for base, o in origin.items():
        if o is None: continue
        for dp, _, fs in os.walk(base):
            for f in fs:
                p = os.path.join(dp, f)
                if not os.path.islink(p): jobs.append((p, o + "!" + os.path.relpath(p, base)))
    nbytes = 0
    for p, _ in jobs:
        try: nbytes += os.path.getsize(p)
        except OSError: pass
    with ProcessPoolExecutor(12) as ex:
        rows = [r for r in ex.map(scan_file, jobs, chunksize=64) if r]
    return rows, len(jobs), nbytes


def pick_iso(ident):
    req = urllib.request.Request(f"https://archive.org/metadata/{ident}", headers={"User-Agent": UA})
    md = json.load(urllib.request.urlopen(req, timeout=60))
    c = [(int(f.get("size", 0)), f["name"]) for f in md.get("files", []) if f["name"].lower().endswith(IMG + (".zip", ".7z", ".rar")) and f.get("source") == "original"]
    c = [x for x in c if 5_000_000 < x[0] <= MAX_ISO]
    iso = [x for x in c if x[1].lower().endswith(IMG)] or c
    return max(iso)[1] if iso else None


def run_item(ident):
    res = OUT / f"{ident}.json"
    if res.exists():
        try:
            if "skip" not in json.load(open(res)): return
        except Exception: return
    t0 = time.time(); info = {"id": ident}
    try:
        name = pick_iso(ident)
        if not name: info["skip"] = "no suitable image"
        else:
            with tempfile.TemporaryDirectory(dir="/dev/shm", prefix="bt_") as tmp:
                img = Path(tmp) / ("disc" + Path(name).suffix.lower()); ex = Path(tmp) / "x"; ex.mkdir(); nest = Path(tmp) / "nest"; nest.mkdir()
                url = f"https://archive.org/download/{ident}/" + urllib.parse.quote(name)
                subprocess.run(["curl", "-s", "-L", "--retry", "3", "--retry-delay", "20", "-A", UA, "-o", str(img), url], check=False, timeout=7200)
                info["image"] = name; info["image_bytes"] = img.stat().st_size if img.exists() else 0
                if img.suffix in (".bin", ".mdf", ".img") and img.exists(): img = raw_to_iso(img)
                subprocess.run(["7z", "x", "-y", "-bd", "-p-", f"-o{ex}", str(img)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=1800)
                img.unlink(missing_ok=True)
                rows, nfiles, nbytes = scan_tree(str(ex), str(nest))
                info.update(files=nfiles, bytes=nbytes, rows=rows)
                if os.environ.get("CONV"):                 # developer discs: also rank project dirs by the 12-convention LR (script 77)
                    shutil.rmtree(nest, ignore_errors=True)
                    subprocess.run([sys.executable, str(Path(__file__).parent / "77_code_tree_scan.py"), str(ex), "bt_" + ident[:60]], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3600)
    except Exception as e:
        info["error"] = repr(e)[:300]
    info["secs"] = round(time.time() - t0)
    json.dump(info, open(res, "w"), indent=1)
    strong = [r for r in info.get("rows", []) if any(not k.startswith("W:") for k in r["hits"]) or r["spec"]]
    print(f"{ident}: files={info.get('files')} GB={info.get('bytes', 0) / 1e9:.2f} flagged={len(info.get('rows', []))} strong={len(strong)} "
          f"{info.get('skip') or info.get('error') or ''} {info['secs']}s", flush=True)
    for r in strong[:8]: print("   !!", "BITCOIN" if r["bitcoin"] else "", r["path"][-110:], {k: v for k, v in r["hits"].items() if not k.startswith("W:")}, r["spec"], flush=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if "--selftest" in sys.argv:                           # positive control: Satoshi's own release archive must light up
        with tempfile.TemporaryDirectory(dir="/dev/shm", prefix="bt_self_") as tmp:
            ex = Path(tmp) / "x"; ex.mkdir(); nest = Path(tmp) / "nest"; nest.mkdir()
            for a in sys.argv[1:]:
                if a != "--selftest": shutil.copy(a, ex)
            rows, nfiles, nbytes = scan_tree(str(ex), str(nest))
            print("files", nfiles, "bytes", nbytes, "flagged", len(rows))
            for r in rows: print(r["path"][-70:], r["hits"], r["spec"])
        sys.exit()
    for ident in open(sys.argv[1]).read().split():
        run_item(ident)
        time.sleep(3)
    print("ALL DONE", flush=True)
