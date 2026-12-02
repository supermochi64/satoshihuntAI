"""Type-agnostic prefix screen over code posted in messages (companion of 173).
173 and the older Usenet code screens (74/75, code_idiolect.CONV) count Satoshi's prefixes only on the C++ standard types (`bool fX`, `string strX`).  A Windows
programmer of his generation wrote most earlier code against Win32/MFC types, where the same habit reads `BOOL fDone`, `CString strName`, `LPCTSTR pszName`,
`DWORD nSize` - invisible to those screens.  This one counts the prefix whatever the type (regexes w_* of 164):
  flag f over b/is/has | counter n over i/dw/u/l/c/cb | string str over s/sz/cs | char pointer psz/pch over sz/lpsz/lp
House style for comparison: MFC and most Windows shops write BOOL bX and CString sX/csX/szX; `f` for flags is the Microsoft-internal / Petzold form.
usage: python 175_post_code_wide.py VENUE [...]   -> analysis/results/code_views/post_code_wide_<venue>.json   (CPU)"""
import collections, glob, gzip, importlib.util, json, multiprocessing as mp, os, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sp = importlib.util.spec_from_file_location("i164", Path(__file__).parent / "164_idiom_screen.py"); I = importlib.util.module_from_spec(sp); sp.loader.exec_module(I)
sp = importlib.util.spec_from_file_location("s163", Path(__file__).parent / "163_small_screen.py"); S = importlib.util.module_from_spec(sp); sp.loader.exec_module(S)
KEYS = ["w_bool_f", "w_bool_b", "w_int_n", "w_int_o", "w_str_str", "w_str_o", "w_psz", "w_psz_o", "vch", "m_", "loop_macro", "critical_block", "pairtype", "strprintf", "bitcoin"]
PRE = re.compile(r"\b(?:bool|BOOL|boolean|CString|string|LPC?T?W?STR|TCHAR|char\s*\*)\s*&?\s*\w+\s*[;=,)(]")


def work(f):
    A = {}
    try:
        for l in gzip.open(f, "rt", encoding="utf-8", errors="replace"):
            if ";" not in l: continue
            try: x = json.loads(l)
            except Exception: continue
            t = x[2]
            if not PRE.search(t): continue
            c = A.get(x[0])
            if c is None: c = A[x[0]] = [0] * (len(KEYS) + 1)
            c[-1] += 1
            for i, k in enumerate(KEYS): c[i] += len(I.RX[k].findall(t))
    except EOFError: pass
    return {a: c for a, c in A.items() if c[0] + c[4] + c[6] > 0}


if __name__ == "__main__":
    for v in sys.argv[1:]:
        fs = sorted(glob.glob(f"{S.SH[v]}/{v}/shard-*.jsonl.gz")); T = {}
        with mp.Pool(int(os.environ.get("NPROC", "10"))) as pool:
            for A in pool.imap_unordered(work, fs):
                for a, c in A.items():
                    t = T.get(a)
                    if t is None: T[a] = c
                    else:
                        for i, x in enumerate(c): t[i] += x
        rows = []
        for a, c in T.items():
            d = dict(zip(KEYS + ["posts"], c)); pts = [d["w_bool_f"] >= 3 and d["w_bool_f"] > 2 * d["w_bool_b"], d["w_int_n"] >= 4 and d["w_int_n"] > d["w_int_o"], d["w_str_str"] >= 3 and d["w_str_str"] > d["w_str_o"], d["w_psz"] >= 2 and d["w_psz"] > d["w_psz_o"]]
            if sum(pts) >= 2: rows.append({"author": a, "wide": int(sum(pts)), "points": [int(x) for x in pts], **{k: x for k, x in d.items() if x}})
        rows.sort(key=lambda r: (-r["wide"], -r.get("w_bool_f", 0))); out = ROOT / "analysis/results/code_views"; out.mkdir(parents=True, exist_ok=True); json.dump(rows, open(out / f"post_code_wide_{v}.json", "w"))
        nf = sum(1 for c in T.values() if c[0] >= 3 and c[0] > 2 * c[1]); nb = sum(1 for c in T.values() if c[1] >= 3 and c[1] > 2 * c[0])
        print(f"{v}: authors with any f-flag / str / psz {len(T)} | flag-f writers {nf} vs flag-b writers (among these) {nb} | wide histogram {sorted(collections.Counter(r['wide'] for r in rows).items())}", flush=True)
        for r in rows[:int(os.environ.get("TOP", "70"))]: print(f"   {r['author'][:44]:44s} wide {r['wide']}/4 {r['points']} posts {r.get('posts', 0)} | f {r.get('w_bool_f', 0)}:{r.get('w_bool_b', 0)} n {r.get('w_int_n', 0)}:{r.get('w_int_o', 0)} str {r.get('w_str_str', 0)}:{r.get('w_str_o', 0)} psz {r.get('w_psz', 0)}:{r.get('w_psz_o', 0)} vch {r.get('vch', 0)} m_ {r.get('m_', 0)} toolkit {[k for k in ('loop_macro', 'critical_block', 'pairtype', 'strprintf') if r.get(k)]} bitcoin {r.get('bitcoin', 0)}", flush=True)
