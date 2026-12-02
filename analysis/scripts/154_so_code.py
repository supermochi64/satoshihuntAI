"""Stack Overflow C/C++ code per user, 2008-2012: the population in which the same person has prose (text store venue 'so', key 'so:<id>') and code written in the
years Bitcoin was written.  Two streaming passes over Codex's normalised export (all cores):
  1) ids of questions tagged C / C++ / Win32 / MFC / wxWidgets / Boost / Qt / STL ...
  2) <pre><code> blocks of those questions and of their answers, per user and period
then one obfuscation-proof code profile (150 features) per user-period with >= MINL code lines.  Periods ('era' in 150.rank): 1 = 2008-09, 2 = 2010, 3 = 2011-12.
usage: python 154_so_code.py     -> analysis/cache/codeviews/socode.npz  (keys: ["so|<user id>", period, code lines]), analysis/cache/sfpop/so_code_users.json"""
import collections, html, importlib.util, json, os, re, subprocess, sys, time
from pathlib import Path
import multiprocessing as mp
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; SRC = "/mnt/usb/satoshis_data/algorithm_data_expansion/stackoverflow_normalized/posts_2008_2014.jsonl.gz"; MINL = 60
TAGS = re.compile(rb'"tags": "[^"]*\|(c\+\+|c|visual-c\+\+|mfc|winapi|wxwidgets|boost|stl|qt|c\+\+11|pointers|templates|win32|atl|com|openssl|berkeley-db|sockets|winsock)\|')
PRE = re.compile(r"(?is)<pre[^>]*>\s*<code[^>]*>(.*?)</code>\s*</pre>"); QS = None


def chunks():
    pr = subprocess.Popen(["gzip", "-dc", SRC], stdout=subprocess.PIPE, bufsize=1 << 22); buf = []; size = 0
    for line in pr.stdout:
        buf.append(line); size += len(line)
        if size >= 48_000_000: yield buf; buf = []; size = 0
    if buf: yield buf


def p1(lines):
    out = []
    for l in lines:
        if b'"post_type": "1"' in l and TAGS.search(l):
            m = re.search(rb'"id": "(\d+)"', l)
            if m: out.append(int(m.group(1)))
    return out


def init2(qs):
    global QS; QS = qs


def p2(lines):
    out = []
    for l in lines:
        if b"<pre" not in l: continue
        m = re.search(rb'"id": "(\d+)"', l); pm = re.search(rb'"parent_id": "(\d+)"', l)
        if not ((m and int(m.group(1)) in QS) or (pm and int(pm.group(1)) in QS)): continue
        try: d = json.loads(l)
        except Exception: continue
        dt = d.get("datetime_utc") or ""; u = d.get("user_id")
        if not u or dt[:4] > "2012": continue
        code = [html.unescape(re.sub(r"<[^>]+>", "", c)) for c in PRE.findall(d.get("text") or "")]; code = [c for c in code if c.count("\n") >= 3 and re.search(r"[;{}]\s*$", c, re.M)]
        if code: out.append((u, 1 if dt[:4] <= "2009" else 2 if dt[:4] == "2010" else 3, "\n\n".join(code)))
    return out


def feat(args):
    key, text = args
    try: return key, C.pack(C.features(text[:380_000]))
    except Exception: return key, None


sp = importlib.util.spec_from_file_location("c150", Path(__file__).parent / "150_code_views.py"); C = importlib.util.module_from_spec(sp); sys.modules["c150"] = C; sp.loader.exec_module(C)
if __name__ == "__main__":
    t0 = time.time(); NP = int(os.environ.get("NPROC", "10")); qs = set()
    with mp.Pool(NP) as pool:
        for r in pool.imap_unordered(p1, chunks()): qs.update(r)
    print(f"C/C++-family questions: {len(qs)} ({time.time() - t0:.0f}s)", flush=True); acc = collections.defaultdict(list)
    with mp.Pool(NP, initializer=init2, initargs=(qs,)) as pool:
        for r in pool.imap_unordered(p2, chunks()):
            for u, e, c in r: acc[(u, e)].append(c)
    jobs = []
    for (u, e), cs in acc.items():
        t = "\n\n".join(cs); n = sum(1 for l in t.split("\n") if l.strip())
        if n >= MINL: jobs.append((("so|" + str(u), e, n), t))
    print(f"user-periods with code: {len(acc)} | with >= {MINL} lines: {len(jobs)} ({time.time() - t0:.0f}s)", flush=True); del acc
    keys = []; R = {f: [] for f in C.FAMS}; Cc = {f: [] for f in C.FAMS}; V = {f: [] for f in C.FAMS}
    with mp.Pool(14) as pool:
        for key, pk in pool.imap_unordered(feat, jobs, chunksize=20):
            if pk is None: continue
            i = len(keys); keys.append(key)
            for f in C.FAMS: idx, cnt = pk[f]; R[f].append(np.full(len(idx), i, np.int32)); Cc[f].append(idx); V[f].append(cnt)
    sv = {"keys": np.array([json.dumps(k) for k in keys]), "variant": np.zeros(len(keys), np.int8)}
    for f in C.FAMS: sv["r_" + f] = np.concatenate(R[f]); sv["c_" + f] = np.concatenate(Cc[f]); sv["v_" + f] = np.concatenate(V[f])
    C.OUT.mkdir(parents=True, exist_ok=True); np.savez(C.OUT / "socode.npz", **sv); (ROOT / "analysis/cache/sfpop").mkdir(parents=True, exist_ok=True)
    json.dump(sorted({k[0] for k in keys}), open(ROOT / "analysis/cache/sfpop/so_code_users.json", "w")); print(f"socode.npz: {len(keys)} profiles, {len({k[0] for k in keys})} users ({time.time() - t0:.0f}s)", flush=True)
