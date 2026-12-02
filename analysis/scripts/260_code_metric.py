"""Code metric upgrade, step 1: FILE-level obfuscation-robust features for the whole-program populations (27 Nov 2026).

150_code_views.py stores one summed profile per program, so nothing finer than a whole repository can be compared.  This script re-extracts the same
robust families (P2 T2 S2 X V M; features() of 150, imported unchanged) one row per FILE, for every file 155_sf_solo.feats() would keep, plus:
  - an obfuscated twin of every file: obfuscate() of 150 (rename every project identifier into another convention + clang-format with a random style,
    InsertBraces, QualifierAlignment, RemoveParentheses).  The seed is the PROJECT, so a whole program gets one convention and one style, as a real
    author running a formatter would;
  - a 64-hash MinHash of token 5-shingles per file (near-duplicate / vendored / forked code detection across owners, used by 261);
  - the whitespace-free crc32 of 155 (exact duplicates), line counts, file names.
The file filter replicates 155.feats() exactly (>= 3 code files in the manifest; a file whose whitespace-free text occurs under two developers is dropped;
the bundled-library name regex; >= 300 own lines and >= 2 own files per program), so the per-program sums reproduce analysis/cache/codeviews/ghearly.npz
('check' verifies this).

usage (box, repo mirror as cwd):
  python analysis/scripts/260_code_metric.py extract gh|sf        -> ~/satoshis_ssd/code_metric/files_<pop>/
  python analysis/scripts/260_code_metric.py check gh             compares the per-program sums with codeviews/ghearly.npz
Output files: meta.json (projects: name, owner key, index j, lines, file range), files.json (file names), arrays.npz (proj, lines, wscrc, minhash),
<FAM>_<var>.npz (r = file row, c = hashed dim, v = count; var 0 plain, 1 obfuscated).  NPROC (default 12) worker processes."""
import collections, importlib.util, json, multiprocessing as mp, os, re, sys, time, zlib
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sp = importlib.util.spec_from_file_location("c150", ROOT / "analysis/scripts/150_code_views.py"); C = importlib.util.module_from_spec(sp); sys.modules["c150"] = C; sp.loader.exec_module(C)
FAMS6 = ["P2", "T2", "S2", "X", "V", "M"]
SSD = Path(os.path.expanduser("~")) / "satoshis_ssd"; OUTD = SSD / "code_metric"
POPS = {"gh": (SSD / "ghearly", "gh|"), "sf": (SSD / "sfsolo", "sf|")}
VENDOR = re.compile(r"(?i)^[0-9a-f]{10}_(sqlite3|zlib|png|jpeg|resource|stdafx|tinyxml|lua|glew|expat|unzip|zip|md5|sha\d*|crc\d*|getopt|inflate|deflate)")   # as 155
NH = 64; PR = (1 << 61) - 1; _rs = np.random.RandomState(260); HA = _rs.randint(1, 1 << 31, NH).astype(np.uint64); HB = _rs.randint(0, 1 << 31, NH).astype(np.uint64)
TOK = re.compile(r"[A-Za-z_]\w*|\d+|[^\s\w]")


def minhash(text):
    t = TOK.findall(text)
    if len(t) < 5: return np.full(NH, 0xFFFFFFFF, np.uint32)
    sh = np.fromiter((zlib.crc32(" ".join(t[i:i + 5]).encode("latin-1", "replace")) for i in range(len(t) - 4)), np.uint64, len(t) - 4)
    sh = np.unique(sh); m = ((sh[:, None] * HA[None, :] + HB[None, :]) % np.uint64(PR)) & np.uint64(0xFFFFFFFF)
    return m.min(0).astype(np.uint32)


def scan(args):
    """pass 1: whitespace-free crc32 of every file of one project (155's dedupe key)"""
    base, proj = args; out = {}
    for f in sorted((base / "src" / proj).glob("*")):
        try: t = f.read_bytes().decode("latin-1")
        except Exception: continue
        out[zlib.crc32(re.sub(r"\s+", "", t).encode("latin-1"))] = (f.name, t.count("\n"))
    return proj, out


def featproj(args):
    """pass 2: per kept file -> packed plain features, packed obfuscated features, minhash"""
    base, proj, names = args; res = []; seed = zlib.crc32(proj.encode())
    for n in names:
        t = (base / "src" / proj / n).read_bytes().decode("latin-1")
        try: p0 = C.pack(C.features(t))
        except Exception: p0 = None
        try: p1 = C.pack(C.features(C.obfuscate(t, seed)))
        except Exception: p1 = None
        res.append((n, t.count("\n"), zlib.crc32(re.sub(r"\s+", "", t).encode("latin-1")), minhash(t), None if p0 is None else {f: p0[f] for f in FAMS6}, None if p1 is None else {f: p1[f] for f in FAMS6}))
    return proj, res


def extract(pop):
    base, pfx = POPS[pop]; od = OUTD / f"files_{pop}"; od.mkdir(parents=True, exist_ok=True); t0 = time.time()
    M = [json.loads(l) for l in open(base / "manifest.jsonl")]; M = [m for m in M if (m.get("code_files") or 0) >= 3 and (base / "src" / m["project"]).is_dir()]
    seen = collections.defaultdict(set); texts = {}
    with mp.Pool(int(os.environ.get("NPROC", "12"))) as pool:
        for proj, fs in pool.imap_unordered(scan, [(base, m["project"]) for m in M], chunksize=8): texts[proj] = fs
    for m in M:
        for h in texts[m["project"]]: seen[h].add(m["devs"][0])
    print(f"{pop}: scanned {len(M)} projects in {time.time() - t0:.0f}s", flush=True)
    meta = []; idx = collections.Counter(); jobs = []
    for m in M:
        own = [(n, ln) for h, (n, ln) in texts[m["project"]].items() if len(seen[h]) == 1 and not VENDOR.search(n)]
        lines = sum(ln for _, ln in own)
        if lines < 300 or len(own) < 2: continue
        dev = pfx + m["devs"][0]; idx[dev] += 1; meta.append({"project": m["project"], "owner": dev, "j": idx[dev], "lines": lines, "pushed": m.get("pushed") or m.get("date")})
        jobs.append((base, m["project"], [n for n, _ in own]))
    del texts, seen
    print(f"{pop}: {len(meta)} programs, {sum(len(j[2]) for j in jobs)} files, owners with >= 2 programs {sum(1 for v in idx.values() if v >= 2)}", flush=True)
    order = {m["project"]: i for i, m in enumerate(meta)}; got = {}
    with mp.Pool(int(os.environ.get("NPROC", "12")), maxtasksperchild=50) as pool:
        for k, (proj, res) in enumerate(pool.imap_unordered(featproj, jobs, chunksize=1)):
            got[proj] = res
            if k % 500 == 0: print(f"  {k}/{len(jobs)} programs {time.time() - t0:.0f}s", flush=True)
    names = []; fproj = []; flines = []; fcrc = []; fmh = []; R = {(f, v): [] for f in FAMS6 for v in (0, 1)}; Cc = {k: [] for k in R}; V = {k: [] for k in R}
    for pi, m in enumerate(meta):
        a = len(names)
        for n, ln, crc, mh, p0, p1 in got[m["project"]]:
            if p0 is None: continue
            i = len(names); names.append(n); fproj.append(pi); flines.append(ln); fcrc.append(crc); fmh.append(mh)
            for v, p in ((0, p0), (1, p1 if p1 is not None else p0)):
                for f in FAMS6:
                    ii, cc = p[f]; R[f, v].append(np.full(len(ii), i, np.int32)); Cc[f, v].append(ii); V[f, v].append(cc)
        m["f0"], m["f1"] = a, len(names)
    json.dump(meta, open(od / "meta.json", "w")); json.dump(names, open(od / "files.json", "w"))
    np.savez(od / "arrays.npz", proj=np.array(fproj, np.int32), lines=np.array(flines, np.int32), wscrc=np.array(fcrc, np.uint32), minhash=np.stack(fmh))
    for (f, v) in R: np.savez(od / f"{f}_{v}.npz", r=np.concatenate(R[f, v]), c=np.concatenate(Cc[f, v]), v=np.concatenate(V[f, v]))
    print(f"{pop}: wrote {len(names)} files of {len(meta)} programs to {od} in {time.time() - t0:.0f}s", flush=True)


def check(pop):
    import scipy.sparse as ss
    od = OUTD / f"files_{pop}"; meta = json.load(open(od / "meta.json")); arr = np.load(od / "arrays.npz"); z = np.load(ROOT / "analysis/cache/codeviews/ghearly.npz" if pop == "gh" else ROOT / "analysis/cache/codeviews/sfsolo.npz")
    keys = [tuple(json.loads(k)) for k in z["keys"]]; mine = [(m["owner"], m["j"], m["lines"]) for m in meta]
    print("programs: mine", len(mine), "npz", len(keys), "identical key list:", mine == keys, flush=True)
    if mine != keys: print("first mismatch:", next(((a, b) for a, b in zip(mine, keys) if a != b), None)); return
    for f in FAMS6:
        d = np.load(od / f"{f}_0.npz"); F = ss.csr_matrix((d["v"].astype(np.float64), (d["r"], d["c"].astype(np.int64))), shape=(len(arr["proj"]), C.D))
        A = ss.csr_matrix((np.ones(len(arr["proj"])), (arr["proj"], np.arange(len(arr["proj"])))), shape=(len(meta), len(arr["proj"]))) @ F; A.data = np.minimum(A.data, 65535)
        B = ss.csr_matrix((z["v_" + f].astype(np.float64), (z["r_" + f], z["c_" + f].astype(np.int64))), shape=(len(keys), C.D))
        print(f"  {f}: max abs diff {abs(A - B).max():.0f}, total {A.sum():.0f} vs {B.sum():.0f}", flush=True)


if __name__ == "__main__":
    {"extract": extract, "check": check}[sys.argv[1]](sys.argv[2])
