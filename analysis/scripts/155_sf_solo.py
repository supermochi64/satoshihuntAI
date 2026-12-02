"""Whole-program code population: pre-2009 SourceForge C++ projects for Windows with one or two developers (the registration profile of the bitcoin project itself:
C++, '32-bit MS Windows (NT/2000/XP)', one developer).  Purpose: a population in which 'same developer, different project' pairs exist, so the obfuscation-proof code
view (150) can be calibrated on whole programs and Bitcoin v0.1 can be ranked among complete code bases instead of posted fragments.

  plan   : project list from the FLOSSmole Dec-2008 SourceForge dump, ordered so that developers with several qualifying projects and projects sharing more of
           bitcoin's registration choices come first                                   -> analysis/cache/sfpop/plan.json
  fetch  : per project: public file listing (at most MAXPAGES folder pages), newest archive dated before 2009 (source-named archives preferred, <= 40 MB),
           unpack only C/C++ files.  One request every 2.5 s, stops on 403/429.         -> ~/satoshis_ssd/sfsolo/{archives,src}/<project>, manifest.jsonl
  feats  : one code profile per project, keyed by developer                              -> analysis/cache/codeviews/sfsolo.npz  (then: ALLPRE=1 150_code_views.py rank sfsolo ...)
usage: python 155_sf_solo.py plan | fetch [N] | feats"""
import bz2, collections, hashlib, html, io, json, os, re, subprocess, sys, tarfile, time, urllib.error, urllib.parse, urllib.request, zipfile, zlib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; META = "/mnt/usb/satoshis_data/sourceforge_pre2009/metadata/2008-Dec/"; CACHE = ROOT / "analysis/cache/sfpop"; BASE = Path(os.environ.get("POPBASE", __import__('os').path.expanduser('~') + "/satoshis_ssd/sfsolo")); LABEL = os.environ.get("POPLABEL", "sfsolo")      # POPBASE/POPLABEL: the same feats step for the GitHub population (157)
UA = "satoshi-research/1.0"; MAXPAGES = int(os.environ.get("MAXPAGES", "6")); ARCH = re.compile(r"\.(zip|tar\.gz|tgz|tar\.bz2|tbz2|7z|rar)$", re.I); CODE = (".c", ".cc", ".cpp", ".cxx", ".h", ".hpp", ".hxx")
SRCNAME = re.compile(r"(?i)src|source"); BINNAME = re.compile(r"(?i)bin|setup|install|win32[-_.]?exe|\bexe\b|demo|doc|manual|help|data|media|art|music|sound|texture|map")


def rows(name):
    hdr = None
    for l in bz2.open(META + name + "2008-Dec.txt.bz2", "rt", errors="replace"):
        if l.startswith("#") or not l.strip(): continue
        c = l.rstrip("\n").split("\t")
        if hdr is None: hdr = c; continue
        yield dict(zip(hdr, c))


def plan():
    T = {}
    for n in ("sfRawOpSysData", "sfRawLicenseData", "sfRawTopicData", "sfRawProgLangData", "sfRawStatusData", "sfRawUserIntData"):
        d = collections.defaultdict(set)
        for r in rows(n): d[r["proj_unixname"]].add(r.get("description"))
        T[n] = d
    info = {r["proj_unixname"]: r for r in rows("sfProjectInfo")}; devs = collections.defaultdict(set)
    for r in rows("sfRawDeveloperProjectData"): devs[r["proj_unixname"]].add(r["dev_loginname"])
    L, O, Lic, Top, UI, St = (T[k] for k in ("sfRawProgLangData", "sfRawOpSysData", "sfRawLicenseData", "sfRawTopicData", "sfRawUserIntData", "sfRawStatusData"))
    win = lambda p: any("Windows" in x for x in O.get(p, ())); winonly = lambda p: bool(O.get(p)) and all("Windows" in x or "MS-DOS" in x for x in O[p])
    pop = [p for p, v in L.items() if "C++" in v and win(p) and 1 <= len(devs.get(p, ())) <= 2 and re.fullmatch(r"[a-zA-Z0-9_.-]+", p) and p != "bitcoin"]
    nproj = collections.Counter(d for p in pop for d in devs[p]); out = []
    for p in pop:
        s = 3 * winonly(p) + 2 * any("MIT" in x or "BSD" in x or "Public Domain" in x for x in Lic.get(p, ())) + 2 * any(re.search(r"Cryptograph|File Sharing|Financial|E-Commerce|Distributed|Security", t) for t in Top.get(p, ()))
        s += any(re.search(r"Internet|Communications|Networking|Database|Games|Chat", t) for t in Top.get(p, ())) + (info.get(p, {}).get("date_registered", "") >= "2004") + any("Win32" in x or "wxWidgets" in x for x in UI.get(p, ()))
        s += any(re.search(r"Production|Beta", x) for x in St.get(p, ())) + 4 * (max(nproj[d] for d in devs[p]) >= 2) + 2 * (O.get(p) == {"32-bit MS Windows (NT/2000/XP)"})
        out.append({"project": p, "score": int(s), "devs": sorted(devs[p]), "os": sorted(O.get(p, ())), "license": sorted(Lic.get(p, ())), "topics": sorted(Top.get(p, ())), "ui": sorted(UI.get(p, ())), "registered": info.get(p, {}).get("date_registered")})
    out.sort(key=lambda r: (-r["score"], r["project"])); CACHE.mkdir(parents=True, exist_ok=True); json.dump(out, open(CACHE / "plan.json", "w"))
    print("projects", len(out), "| developers with >= 2 qualifying projects:", sum(1 for d, c in nproj.items() if c >= 2), "| score histogram", sorted(collections.Counter(r["score"] for r in out).items()))


def get(url, cap):
    time.sleep(3.0); r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=90); b = r.read(cap + 1)
    if len(b) > cap: raise ValueError("larger than cap")
    return b


def unpack(path, dest):
    """only C/C++ files, <= 400 kB each, <= 6 MB and 400 files per project; never writes outside dest (names are flattened to a hash + basename)"""
    n = tot = 0; dest.mkdir(parents=True, exist_ok=True)
    def put(name, data):
        nonlocal n, tot
        if n >= 400 or tot >= 6_000_000 or not name.lower().endswith(CODE) or not (200 < len(data) <= 400_000): return
        (dest / (hashlib.sha1(name.encode("utf-8", "replace")).hexdigest()[:10] + "_" + re.sub(r"[^A-Za-z0-9_.-]", "_", os.path.basename(name))[-60:])).write_bytes(data); n += 1; tot += len(data)
    low = str(path).lower()
    try:
        if low.endswith(".zip"):
            with zipfile.ZipFile(path) as z:
                for i in z.infolist():
                    if not i.is_dir() and i.filename.lower().endswith(CODE) and i.file_size <= 400_000: put(i.filename, z.read(i))
        elif low.endswith((".tar.gz", ".tgz", ".tar.bz2", ".tbz2")):
            with tarfile.open(path) as t:
                for m in t:
                    if m.isfile() and m.name.lower().endswith(CODE) and m.size <= 400_000: put(m.name, t.extractfile(m).read())
        else:                                                         # 7z / rar: list, then stream wanted members to stdout one by one
            ls = subprocess.run(["7z", "l", "-slt", "-ba", str(path)], capture_output=True, timeout=120).stdout.decode("utf-8", "replace")
            for name in re.findall(r"(?m)^Path = (.+)$", ls)[:5000]:
                if name.lower().endswith(CODE) and n < 400: put(name, subprocess.run(["7z", "e", "-so", str(path), name], capture_output=True, timeout=60).stdout)
    except Exception as e: return n, repr(e)[:80]
    return n, ""


def fetch(limit):
    P = json.load(open(CACHE / "plan.json")); (BASE / "archives").mkdir(parents=True, exist_ok=True); man = BASE / "manifest.jsonl"
    done = {json.loads(l)["project"] for l in open(man)} if man.exists() else set(); k = 0; refusals = 0      # a single 403 is usually one project with a disabled file area; 429 or three 403s in a row = the site asking us to stop
    with open(man, "a") as fo:
        for r in P:
            p = r["project"]
            if p in done: continue
            if k >= limit or shutil_free() < 60: break
            k += 1; rec = {"project": p, "devs": r["devs"], "score": r["score"], "pages": 0, "candidates": 0}; queue = [f"https://sourceforge.net/projects/{p}/files/"]; files = []; stop = False
            while queue and rec["pages"] < MAXPAGES:
                url = queue.pop(0)
                try: text = get(url, 8 << 20).decode("utf-8", "replace")
                except urllib.error.HTTPError as e:
                    if e.code in (403, 429): refusals += 1; stop = e.code == 429 or refusals >= 3
                    rec["error"] = f"HTTP {e.code}"; break
                except Exception as e: rec["error"] = repr(e)[:80]; break
                rec["pages"] += 1
                if "net.sf.files = " not in text: rec.setdefault("error", "no file list"); break
                try: listing, _ = json.JSONDecoder().raw_decode(text.split("net.sf.files = ", 1)[1])
                except Exception: break
                dates = {}; sizes = {}
                for name, body in re.findall(r'<tr\s+title="([^"]+)"[^>]*>(.*?)</tr>', text, re.S):
                    m = re.search(r'<abbr\s+title="([0-9]{4}-[0-9]{2}-[0-9]{2})', body)
                    if m: dates[html.unescape(name)] = m.group(1)
                    z = re.search(r'files_size_h"[^>]*>\s*([\d.]+)\s*(Bytes|kB|MB|GB)', body)
                    if z: sizes[html.unescape(name)] = float(z.group(1)) * {"Bytes": 1, "kB": 1e3, "MB": 1e6, "GB": 1e9}[z.group(2)]
                for e in listing.values():
                    path = (e.get("full_path") or "").lstrip("/")
                    if not path or ".." in path.split("/"): continue
                    if e.get("type") == "d": queue.append(f"https://sourceforge.net/projects/{p}/files/" + urllib.parse.quote(path, safe="/") + "/"); continue
                    d = dates.get(e.get("name", ""))
                    z = sizes.get(e.get("name", ""), 1e6)
                    if d and d < "2009-01-01" and ARCH.search(path) and 2000 < z <= 40_000_000: files.append((d, path, int(z)))
            if stop: fo.write(json.dumps(rec) + "\n"); print("access refusal: stopping", rec.get("error"), flush=True); break
            if "error" not in rec: refusals = 0
            rec["candidates"] = len(files)
            if files:
                src = [f for f in files if SRCNAME.search(f[1])] or [f for f in files if not BINNAME.search(os.path.basename(f[1]))] or files
                for d, path, size in sorted(src, reverse=True)[:2]:                 # newest first; a second try if the first holds no C/C++
                    try: b = get(f"https://downloads.sourceforge.net/project/{p}/" + urllib.parse.quote(path, safe="/"), 40_000_000)
                    except urllib.error.HTTPError as e:
                        if e.code in (403, 429): stop = True
                        rec["error"] = f"download HTTP {e.code}"; break
                    except Exception as e: rec["error"] = repr(e)[:80]; continue
                    ad = BASE / "archives" / p; ad.mkdir(exist_ok=True); ap = ad / re.sub(r"[^A-Za-z0-9_.-]", "_", os.path.basename(path))[-80:]; ap.write_bytes(b)
                    n, err = unpack(ap, BASE / "src" / p); rec.update({"file": path, "date": d, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest(), "code_files": n})
                    if err: rec["unpack_error"] = err
                    if n >= 3: break
                    ap.unlink()
            fo.write(json.dumps(rec) + "\n"); fo.flush()
            if k % 25 == 0: print(k, "projects |", p, rec.get("code_files"), flush=True)
            if stop: print("access refusal: stopping", flush=True); break
    print("fetch pass done:", k, "projects", flush=True)


def shutil_free():
    import shutil; return shutil.disk_usage(BASE).free / 1e9


WINRX = re.compile(r'(?m)^\s*#\s*include\s*[<"](windows\.h|winsock2?\.h|tchar\.h|afx\w*\.h|atl\w*\.h|wx/[\w/.]+|commctrl\.h|shlobj\.h)[>"]|\bWINAPI\b|\bHWND\b|\bLPCTSTR\b|\bwxString\b')


def feats():
    """one profile per project (>= 300 code lines); key = (developer, project index, lines) so that 150.rank() treats 'same developer, other project' as the true pair.
    Files that occur in several projects of different developers (bundled third-party code) are dropped by content hash."""
    import importlib.util, multiprocessing as mp, numpy as np
    sp = importlib.util.spec_from_file_location("c150", Path(__file__).parent / "150_code_views.py"); C = importlib.util.module_from_spec(sp); sys.modules["c150"] = C; sp.loader.exec_module(C)
    M = [json.loads(l) for l in open(BASE / "manifest.jsonl")]; M = [m for m in M if (m.get("code_files") or 0) >= 3]; seen = collections.defaultdict(set); texts = {}
    for m in M:
        fs = {}
        for f in sorted((BASE / "src" / m["project"]).glob("*")):
            t = f.read_bytes().decode("latin-1"); h = zlib.crc32(re.sub(r"\s+", "", t).encode("latin-1")); fs[h] = (f.name, t); seen[h].add(m["devs"][0])
        texts[m["project"]] = fs
    docs = []; meta = {}; idx = collections.Counter()
    for m in M:
        own = [(n, t) for h, (n, t) in texts[m["project"]].items() if len(seen[h]) == 1 and not re.search(r"(?i)^[0-9a-f]{10}_(sqlite3|zlib|png|jpeg|resource|stdafx|tinyxml|lua|glew|expat|unzip|zip|md5|sha\d*|crc\d*|getopt|inflate|deflate)", n)]
        lines = sum(t.count("\n") for _, t in own)
        if lines < 300 or len(own) < 2: continue
        if os.environ.get("WINONLY") and sum(1 for _, t in own if WINRX.search(t)) < max(2, 0.1 * len(own)): continue     # WINONLY=1: only programs written against Win32 / MFC / ATL / wxWidgets (the genre of Bitcoin v0.1), so platform is not what is being matched
        dev = ("gh|" if LABEL.startswith("gh") else "sf|") + m["devs"][0]; idx[dev] += 1; meta[m["project"]] = (dev, idx[dev], lines)
        docs += [((m["project"], n), t) for n, t in own]
    print("projects with >= 300 own code lines:", len(meta), "| files", len(docs), "| developers with >= 2 projects:", sum(1 for d, c in idx.items() if c >= 2), flush=True)
    del texts, seen                                                                  # the raw texts of 12,000 repositories plus 14 forked workers ran out of memory
    batches = [[(k, t, False) for k, t in docs[i:i + 40]] for i in range(0, len(docs), 40)]; acc = {p: {f: collections.Counter() for f in C.FAMS} for p in meta}
    with mp.Pool(int(os.environ.get("NPROC", "14")), maxtasksperchild=200) as pool:
        for res in pool.imap_unordered(C.work, batches, chunksize=2):
            for key, v, pk in res:
                for f in C.FAMS:
                    i_, c_ = pk[f]; a = acc[key[0]][f]
                    for x, y in zip(i_.tolist(), c_.tolist()): a[x] += y
    keys = []; R = {f: [] for f in C.FAMS}; Cc = {f: [] for f in C.FAMS}; V = {f: [] for f in C.FAMS}; names = []
    for p, (dev, j, lines) in meta.items():
        i = len(keys); keys.append((dev, j, lines)); names.append(p)
        for f in C.FAMS:
            a = acc[p][f]; R[f].append(np.full(len(a), i, np.int32)); Cc[f].append(np.fromiter(a.keys(), np.uint16, len(a))); V[f].append(np.minimum(np.fromiter(a.values(), np.int64, len(a)), 65535).astype(np.uint16))
    sv = {"keys": np.array([json.dumps(k) for k in keys]), "variant": np.zeros(len(keys), np.int8)}
    for f in C.FAMS: sv["r_" + f] = np.concatenate(R[f]); sv["c_" + f] = np.concatenate(Cc[f]); sv["v_" + f] = np.concatenate(V[f])
    np.savez(C.OUT / f"{LABEL}.npz", **sv); json.dump(names, open(C.OUT / f"{LABEL}_projects.json", "w")); print(LABEL + ".npz:", len(keys), "project profiles", flush=True)


if __name__ == "__main__":
    {"plan": plan, "fetch": lambda: fetch(int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 9), "feats": feats}[sys.argv[1]]()
