"""Renaming- and formatting-proof clone search: does any other program contain code that Bitcoin v0.1 also contains?
Assumption (project rule): Satoshi disguised names and layout.  Every earlier code needle was a NAME (CRITICAL_BLOCK, strprintf, vch...) or a layout/naming habit,
all of which a rename and a formatter remove.  What survives is the code itself: a programmer carries utility functions, serialisation templates, socket loops and
parsing helpers from project to project.  Here every identifier becomes one token, every number and string literal another, comments and whitespace vanish, and
only keywords, operators and punctuation stay.  Windows of K (40) consecutive tokens are hashed; a window of his that also occurs in another project is a
"Type-2 clone".  Windows that occur in many unrelated projects (loop and switch boilerplate) are dropped by their project frequency.
   build   his window set from Bitcoin v0.1 (his own files; the Crypto++ SHA code and the wxFormBuilder output are left out)
   scan    LABEL=DIR ...   per project the windows shared with him            -> satoshis_ssd/clone_parts/<label>.npz
   rank    rare shared windows (in at most DF projects besides Bitcoin copies) -> analysis/results/code_views/clone_search.json
Known-answer check built in: the scan lists Bitcoin-derived trees separately; they must share most of his windows however they are named or formatted, and
`selftest` renames every identifier and reflows v0.1 itself and must recover 100 %.
usage: python 198_clone_search.py build | selftest | scan LABEL=DIR [...] | rank      (CPU, numpy; NPROC)"""
import json, multiprocessing as mp, os, re, sys, zlib
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; SRC = ROOT / "corpus/satoshi/supplementary/code/v0.1.0_2009-01-08/src"; PARTS = Path(os.environ.get("CLONE_PARTS", __import__('os').path.expanduser('~') + "/satoshis_ssd/clone_parts"))
K = int(os.environ.get("K", "40")); EXT = (".cpp", ".h", ".hpp", ".cc", ".cxx", ".c", ".hxx", ".inl")
KW = """auto break case catch char class const continue default delete do double else enum explicit extern false float for friend goto if inline int long namespace new operator private protected public
register return short signed sizeof static struct switch template this throw true try typedef typename union unsigned using virtual void volatile while bool define include ifdef ifndef endif pragma elif undef""".split()
TOK = re.compile(r"""//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|[A-Za-z_]\w*|\d[\w.]*|->|::|<<=|>>=|<<|>>|<=|>=|==|!=|&&|\|\||\+\+|--|[-+*/%&|^]=|[^\s]""", re.S)
VOC = {w: i + 4 for i, w in enumerate(KW)}; OPS = {}


def tokens(text):
    """token ids and the line of every token; identifiers -> 1, numbers -> 2, strings/chars -> 3, keywords and operators keep their own id"""
    ids = []; lines = []; line = 1; pos = 0
    for m in TOK.finditer(text):
        t = m.group(0); line += text.count("\n", pos, m.start()); pos = m.start()
        c = t[0]
        if t.startswith("//") or t.startswith("/*"): continue
        if c == '"' or c == "'": i = 3
        elif c.isalpha() or c == "_": i = VOC.get(t, 1)
        elif c.isdigit(): i = 2
        else: i = 200 + (zlib.crc32(t.encode()) % 800)
        ids.append(i); lines.append(line)
    return np.array(ids, np.uint64), np.array(lines, np.int32)


POW = (np.uint64(1000003) ** np.arange(K, dtype=np.uint64))


def windows(ids):
    if len(ids) < K: return np.zeros(0, np.uint64)
    return (np.lib.stride_tricks.sliding_window_view(ids, K) * POW).sum(1, dtype=np.uint64)


def informative(ids):
    """a window must contain enough structure: at least 8 keyword/operator kinds, so that `a, b, c, d, ...` lists and initialiser tables do not count"""
    if len(ids) < K: return np.zeros(0, bool)
    w = np.lib.stride_tricks.sliding_window_view(ids, K); s = np.sort(w, 1); return ((s[:, 1:] != s[:, :-1]).sum(1) + 1) >= 10


def his():
    H = []; where = {}
    for f in sorted(SRC.glob("*")):
        if not f.name.lower().endswith(EXT) or re.search(r"sha\.|uibase", f.name): continue
        ids, ln = tokens(f.read_text(encoding="latin-1")); h = windows(ids); ok = informative(ids)
        for j in np.flatnonzero(ok): where.setdefault(int(h[j]), (f.name, int(ln[j])))
        H.append(h[ok])
    return np.unique(np.concatenate(H)), where


def project(args):
    label, d, HS = args; got = []; files = lines = 0; btc = 0
    for dp, _, fs in os.walk(d):
        for f in fs:
            if not f.lower().endswith(EXT): continue
            try: t = open(os.path.join(dp, f), encoding="latin-1").read(2_000_000)
            except Exception: continue
            files += 1; lines += t.count("\n"); btc += len(re.findall(r"\bCBlockIndex\b|\bCTransaction\b|\bbitcoin\b", t[:400000], re.I))
            ids, _ = tokens(t); h = windows(ids)
            if len(h): got.append(np.unique(h[np.isin(h, HS)]))
    g = np.unique(np.concatenate(got)) if got else np.zeros(0, np.uint64)
    return label, os.path.basename(d.rstrip("/")), files, lines, btc, g


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode in ("build", "selftest"):
        HS, where = his(); print(f"Bitcoin v0.1 own code: {len(HS)} distinct informative {K}-token windows", flush=True)
        if mode == "selftest":                                       # rename every identifier, strip comments, put everything on one line per statement
            hit = tot = 0
            for f in sorted(SRC.glob("*")):
                if not f.name.lower().endswith(EXT) or re.search(r"sha\.|uibase", f.name): continue
                t = f.read_text(encoding="latin-1"); names = {}
                t2 = re.sub(r"//[^\n]*|/\*.*?\*/", " ", t, flags=re.S); t2 = re.sub(r"\b[A-Za-z_]\w*\b", lambda m: m.group(0) if m.group(0) in VOC else names.setdefault(m.group(0), f"zz{len(names)}"), t2); t2 = re.sub(r"\s+", " ", t2).replace(";", ";\n\t\t")
                ids, _ = tokens(t2); h = windows(ids); ok = informative(ids); tot += int(ok.sum()); hit += int(np.isin(h[ok], HS).sum())
            print(f"selftest: after renaming all identifiers and reflowing, {hit} of {tot} windows are found again ({hit / max(tot, 1) * 100:.1f} %)")
        sys.exit()
    if mode == "show":                                               # show DIR: both sides of every shared window, to judge boilerplate by eye
        HS, where = his(); d = sys.argv[2]; n = 0
        for dp, _, fs in os.walk(d):
            for f in sorted(fs):
                if not f.lower().endswith(EXT): continue
                p = os.path.join(dp, f); t = open(p, encoding="latin-1").read(2_000_000); ids, ln = tokens(t); h = windows(ids); L = t.split("\n"); last = -99
                for j in np.flatnonzero(np.isin(h, HS)):
                    a = int(ln[j])
                    if a - last < 6: continue
                    last = a; hf, hl = where.get(int(h[j]), ("?", 0)); n += 1
                    print(f"\n### {os.path.relpath(p, d)}:{a}   <->   v0.1 {hf}:{hl}"); print("\n".join("   | " + x for x in L[a - 1:a + 5]))
                    try: print("\n".join("   > " + x for x in (SRC / hf).read_text(encoding="latin-1").split("\n")[hl - 1:hl + 5]))
                    except Exception: pass
        print(f"\n{n} shared regions"); sys.exit()
    if mode == "scan":
        PARTS.mkdir(parents=True, exist_ok=True); HS, _ = his()
        for a in sys.argv[2:]:
            label, d = a.split("=", 1); jobs = [(label, os.path.join(d, x), HS) for x in sorted(os.listdir(d)) if os.path.isdir(os.path.join(d, x))]; R = []
            with mp.Pool(int(os.environ.get("NPROC", "6"))) as pool:
                for r in pool.imap_unordered(project, jobs, chunksize=4): R.append(r)
            np.savez_compressed(PARTS / f"{label}.npz", proj=np.array([r[1] for r in R], dtype=object), files=np.array([r[2] for r in R]), lines=np.array([r[3] for r in R]), btc=np.array([r[4] for r in R]), n=np.array([len(r[5]) for r in R]), h=np.concatenate([r[5] for r in R]) if R else np.zeros(0, np.uint64))
            print(f"{label}: {len(R)} projects | with any shared window {sum(len(r[5]) > 0 for r in R)}", flush=True)
        sys.exit()
    HS, where = his(); DF = int(os.environ.get("DF", "3")); P = []
    for f in sorted(PARTS.glob("*.npz")):
        z = np.load(f, allow_pickle=True); off = np.concatenate([[0], np.cumsum(z["n"])])
        for i in range(len(z["proj"])): P.append((f.stem, str(z["proj"][i]), int(z["files"][i]), int(z["lines"][i]), int(z["btc"][i]), z["h"][off[i]:off[i + 1]]))
    der = [p for p in P if p[4] >= 20 and len(p[5]) >= 0.05 * len(HS)]; oth = [p for p in P if not (p[4] >= 20 and len(p[5]) >= 0.05 * len(HS))]
    print(f"projects {len(P)} | Bitcoin-derived (known-answer check): {len(der)}: " + ", ".join(f"{p[1][:30]} {len(p[5]) / len(HS) * 100:.0f} %" for p in sorted(der, key=lambda p: -len(p[5]))[:8]), flush=True)
    allh = np.concatenate([np.unique(p[5]) for p in oth]) if oth else np.zeros(0, np.uint64); u, c = np.unique(allh, return_counts=True); rare = u[c <= DF]; print(f"his windows seen in other projects: {len(u)} of {len(HS)} | in at most {DF} projects: {len(rare)}")
    rows = []
    for lab, name, files, lines, btc, h in oth:
        r = h[np.isin(h, rare)]
        if len(r) >= int(os.environ.get("MINW", "5")):
            ex = sorted({where[int(x)] for x in r if int(x) in where})[:6]; rows.append({"pop": lab, "project": name, "files": files, "lines": lines, "shared_rare": int(len(r)), "shared_all": int(len(h)), "bitcoin_words": btc, "his_code_at": ex})
    rows.sort(key=lambda r: -r["shared_rare"]); (ROOT / "analysis/results/code_views").mkdir(parents=True, exist_ok=True); json.dump(rows, open(ROOT / "analysis/results/code_views/clone_search.json", "w"), indent=1)
    print(f"projects sharing >= {os.environ.get('MINW', '5')} rare windows with him: {len(rows)}")
    for r in rows[:int(os.environ.get("TOP", "60"))]: print(f"   {r['pop']:8s} {r['project'][:40]:40s} lines {r['lines']:7d} rare shared {r['shared_rare']:5d} (all shared {r['shared_all']:5d}) bitcoin words {r['bitcoin_words']:3d} | his code at {r['his_code_at'][:4]}", flush=True)
