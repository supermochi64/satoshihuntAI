"""Shipped-artefact scan: needles from his release files that are NOT his invented toolkit names (which scan 88 used and which probably date from 2007-08).
A Windows developer who wrote little in public still shipped archives, binaries and readme files.  For every release archive of a project:
  ssl     a binary carrying OpenSSL built for signatures only: >= 8 "<module> part of OpenSSL" version strings, with Big Number / SHA present and none of
          RSA, DES, AES, RC4, Blowfish   (his libeay32.dll; build flags -DOPENSSL_NO_RSA -DOPENSSL_NO_DES -DOPENSSL_NO_AES ..., readme: "does not use any encryption")
  err     error-text dialect  "Function() : message"  in binaries or sources, >= 5 distinct strings   (85 in v0.1)
  tree    file-tree habits: headers.h, makefile.vc beside makefile, build-*.txt, *16mask.bmp bitmaps, src/ + obj/ + rc/ folders   (>= 3 of 5)
  rar     RAR packed solid with -m5 whose entries carry the NTFS "compressed" attribute (his 0.1.0 and 0.1.3 archives)
  doc     readme/help prose with his forms: "Unpack the files into a directory", "Run NAME.EXE" in capitals, sourcecode, doubleclick
One row per project with any needle; a hit is two independent needles in a project that is not Bitcoin.  Archives are untrusted: they are only unpacked
(7z / unrar / bsdtar, time and size limits) and read as bytes, never executed.
usage: python 190_artifact_scan.py LABEL=DIR [...]  (DIR/<project>/<archive files>; ONE=1: DIR is one project)  -> analysis/results/code_views/artifact_scan<TAG>.json   (CPU)"""
import collections, json, multiprocessing as mp, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; TMP = os.environ.get("ART_TMP", __import__('os').path.expanduser('~') + "/satoshis_ssd/art_tmp"); ARC = (".zip", ".rar", ".7z", ".gz", ".tgz", ".bz2", ".exe", ".tar", ".msi", ".cab")
R_PART = re.compile(rb"([A-Za-z0-9_.\- ]{2,14}) part of OpenSSL \d"); CIPH = {b"RSA", b"DES", b"AES", b"RC4", b"Blowfish", b"RC2", b"IDEA"}
R_ERR = re.compile(rb"[\"\x00]([A-Z][A-Za-z0-9_]{2,30}(?:::[A-Za-z0-9_~]{2,30})?\(\) : [A-Za-z%][^()\"\x00-\x1f]{3,60})(?=[\"\\\x00]|\n\x00)"); R_BTC = re.compile(rb"CBlockIndex|CTransaction|bitcoin", re.I)   # a string literal / C string, message without brackets: `X() : m_a(0)` constructor lists are not error texts
R_DOC = [("unpack", re.compile(rb"Unpack the files into a directory", re.I)), ("run_exe", re.compile(rb"\b[Rr]un [A-Z][A-Z0-9_]{2,14}\.EXE\b")), ("sourcecode", re.compile(rb"\bsourcecode\b")), ("doubleclick", re.compile(rb"\bdoubleclick", re.I))]
HAVE = {t: shutil.which(t) for t in ("7z", "unrar", "bsdtar")}


def unpack(f, d):
    cmds = []
    if HAVE["7z"]: cmds.append(["7z", "x", "-y", "-bd", "-p-", f"-o{d}", f])
    if f.lower().endswith(".rar") and HAVE["unrar"]: cmds.append(["unrar", "x", "-y", "-p-", "-inul", f, d + "/"])
    if HAVE["bsdtar"]: cmds.append(["bsdtar", "-xf", f, "-C", d])
    for c in cmds:
        try:
            if subprocess.run(c, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=120).returncode in (0, 1) and os.listdir(d): return True
        except Exception: pass
    return False


def rar_info(f):
    if not (f.lower().endswith(".rar") and HAVE["unrar"]): return False
    try: t = subprocess.run(["unrar", "lt", "-p-", f], capture_output=True, timeout=60).stdout.decode("latin-1")
    except Exception: return False
    att = re.findall(r"Attributes: (\S+)", t); comp = re.findall(r"Compression: .*", t); files = [a for a in att if "D" not in a]
    return bool(files) and sum("C" in a for a in files) >= 0.8 * len(files) and bool(re.search(r"Details: .*solid|Solid", t, re.I) or t.count("-m5") >= 0.8 * len(comp)) and any("-m5" in c for c in comp)


def scan_tree(d, R, depth=0):
    names = set(); dirs = set()
    for dp, dn, fs in os.walk(d):
        dirs.update(x.lower() for x in dn)
        for f in fs:
            p = os.path.join(dp, f); lf = f.lower(); names.add(lf)
            try:
                if os.path.islink(p) or not os.path.isfile(p): continue
                sz = os.path.getsize(p)
                if sz > 60_000_000 or sz < 16: continue
                b = open(p, "rb").read()
            except Exception: continue
            if R_BTC.search(b): R["btc"] += 1
            if b[:2] == b"MZ" or lf.endswith((".dll", ".exe", ".lib", ".a", ".so", ".o", ".obj")):
                parts = {m.strip() for m in R_PART.findall(b)}
                if len(parts) >= 5:
                    R["ssl_any"].add(f)
                    if len(parts) >= 8 and not (parts & CIPH) and any(x.startswith(b"Big Number") for x in parts): R["ssl"].add(f + ":" + ",".join(sorted(x.decode("latin-1") for x in parts))[:160])
            if b[:2] == b"MZ" or lf.endswith((".cpp", ".h", ".c", ".cc", ".hpp", ".cxx", ".dll", ".exe")): R["err"].update(m[:70].decode("latin-1") for m in R_ERR.findall(b)[:400])
            if lf.endswith((".txt", ".htm", ".html", ".nfo", ".diz", ".doc", ".rtf", ".1st", ".me")) or lf.startswith("readme"):
                for k, r in R_DOC:
                    if r.search(b): R["doc"].add(k)
            if depth == 0 and lf.endswith(ARC) and not lf.endswith(".exe") and sz < 200_000_000:          # one level of nested archives (installers are tried by 7z at depth 0 only)
                sub = tempfile.mkdtemp(dir=d)
                if unpack(p, sub): scan_tree(sub, R, 1)
    t = ["headers.h" in names, "makefile.vc" in names and ("makefile" in names or "makefile.unix" in names), any(re.match(r"build-\w+\.txt$", n) for n in names), any(n.endswith("16mask.bmp") for n in names), {"src", "obj", "rc"} <= dirs]
    R["tree"] = max(R["tree"], sum(t)); R["tree_pts"] = [int(x) for x in t] if sum(t) >= R["tree"] else R.get("tree_pts", [])


def project(args):
    label, d = args; R = {"ssl": set(), "ssl_any": set(), "err": set(), "doc": set(), "tree": 0, "btc": 0, "rar": 0, "archives": 0, "unpacked": 0}
    os.makedirs(TMP, exist_ok=True); fs = [os.path.join(dp, f) for dp, _, ff in os.walk(d) for f in ff]
    for f in fs:
        try:
            if os.path.getsize(f) > 300_000_000: continue
        except Exception: continue
        R["archives"] += 1; R["rar"] += rar_info(f); t = tempfile.mkdtemp(dir=TMP)
        try:
            if f.lower().endswith(ARC) and unpack(f, t): R["unpacked"] += 1; scan_tree(t, R)
            else: shutil.copy(f, t); scan_tree(t, R)
        except Exception: pass
        finally: shutil.rmtree(t, ignore_errors=True)
    pts = {"ssl": bool(R["ssl"]), "err": len(R["err"]) >= 5, "tree": R["tree"] >= 3, "rar": R["rar"] > 0, "doc": len(R["doc"]) >= 2 or "unpack" in R["doc"]}
    return {"pop": label, "project": os.path.basename(d.rstrip("/")), "archives": R["archives"], "unpacked": R["unpacked"], "needles": [k for k, v in pts.items() if v], "n": int(sum(pts.values())), "ssl": sorted(R["ssl"])[:3], "ssl_any": len(R["ssl_any"]), "err_n": len(R["err"]), "err": sorted(R["err"])[:6],
            "tree": R["tree"], "tree_pts": R.get("tree_pts", []), "doc": sorted(R["doc"]), "bitcoin": R["btc"] > 0}


if __name__ == "__main__":
    jobs = []
    for a in sys.argv[1:]:
        label, d = a.split("=", 1); jobs += [(label, d)] if os.environ.get("ONE") else [(label, os.path.join(d, x)) for x in sorted(os.listdir(d)) if os.path.isdir(os.path.join(d, x))]
    R = []; H = collections.Counter(); N = collections.Counter(); un = ar = 0
    with mp.Pool(int(os.environ.get("NPROC", "6"))) as pool:
        for i, r in enumerate(pool.imap_unordered(project, jobs, chunksize=2)):
            H[r["n"]] += 1; un += r["unpacked"]; ar += r["archives"]; N.update(r["needles"]); N["any OpenSSL binary"] += r["ssl_any"] > 0
            if r["n"] or r["ssl_any"]: R.append(r)
            if (i + 1) % 500 == 0: print(f"   {i + 1}/{len(jobs)} projects", flush=True)
    R.sort(key=lambda r: (r["bitcoin"], -r["n"], -r["err_n"])); out = ROOT / "analysis/results/code_views"; out.mkdir(parents=True, exist_ok=True); json.dump({"hist": dict(H), "needles": dict(N), "rows": R}, open(out / f"artifact_scan{os.environ.get('TAG', '')}.json", "w"))
    print(f"projects {len(jobs)} | files {ar}, unpacked {un} | needles per project: {sorted(H.items())} | by needle: {dict(N)}", flush=True)
    for r in R[:int(os.environ.get("TOP", "80"))]:
        if r["n"]: print(f"  {r['pop']:8s} {r['project'][:36]:36s} needles {r['needles']} {'BITCOIN ' if r['bitcoin'] else ''}| ssl {r['ssl'][:1]} (any OpenSSL {r['ssl_any']}) | err {r['err_n']} {r['err'][:3]} | tree {r['tree']} {r['tree_pts']} | doc {r['doc']}", flush=True)
