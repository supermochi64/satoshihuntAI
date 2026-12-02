"""Naming-dialect screen (the regexes of 164) over code posted in messages: every author of a text venue gets the counts of Satoshi's prefix habits in the code
lines of his posts (bool fX, int nX, string strX, vector vX / vchX, map mapX, psz/pch, vch) plus the toolkit macros.  Cheap pre-filter: only messages that contain
a declaration-like line.  Counts are additive, so shard files need not hold complete authors.
usage: python 173_post_code_screen.py VENUE [...]   -> analysis/results/code_views/post_code_<venue>.json   (CPU, 12 processes)"""
import collections, glob, gzip, importlib.util, json, multiprocessing as mp, os, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sp = importlib.util.spec_from_file_location("i164", Path(__file__).parent / "164_idiom_screen.py"); I = importlib.util.module_from_spec(sp); sp.loader.exec_module(I)
sp = importlib.util.spec_from_file_location("s163", Path(__file__).parent / "163_small_screen.py"); S = importlib.util.module_from_spec(sp); sp.loader.exec_module(S)
KEYS = ["bool_f", "bool_other", "int_n", "int_other", "str_str", "str_other", "vch", "vec_v", "vec_other", "map_map", "map_other", "psz_pch", "m_", "BOOL_dw_lp", "loop_macro", "critical_block", "pairtype", "strprintf", "foreach_boost", "w4786", "winnt0400", "wx", "bitcoin"]
PRE = re.compile(r"\b(?:bool|int|string|vector<|map<|char\s*\*|unsigned)\s+\w+\s*[;=,)(]|#\s*(?:define|pragma|include)\b")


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
            if c is None: c = A[x[0]] = [0] * (len(KEYS) + 2)
            c[-2] += 1; c[-1] += t.count(";")
            for i, k in enumerate(KEYS): c[i] += len(I.RX[k].findall(t))
    except EOFError: pass
    return {a: c for a, c in A.items() if c[0] + c[2] + c[4] + c[6] + c[7] + c[9] + c[11] + sum(c[14:19]) > 0}


if __name__ == "__main__":
    for v in sys.argv[1:]:
        fs = sorted(glob.glob(f"{S.SH[v]}/{v}/shard-*.jsonl.gz")); T = {}
        with mp.Pool(int(os.environ.get("NPROC", "12"))) as pool:
            for A in pool.imap_unordered(work, fs):
                for a, c in A.items():
                    t = T.get(a)
                    if t is None: T[a] = c
                    else:
                        for i, x in enumerate(c): t[i] += x
        rows = []
        for a, c in T.items():
            d = dict(zip(KEYS + ["posts", "semis"], c)); pts = [d["bool_f"] >= 2 and d["bool_f"] > d["bool_other"], d["int_n"] >= 3 and d["int_n"] > d["int_other"], d["str_str"] >= 2 and d["str_str"] > d["str_other"], d["vec_v"] + d["vch"] >= 2 and d["vec_v"] + d["vch"] > d["vec_other"],
                                                             d["map_map"] >= 1 and d["map_map"] > d["map_other"], d["psz_pch"] >= 2, d["vch"] >= 1]
            tk = [k for k in ("loop_macro", "critical_block", "pairtype", "strprintf", "foreach_boost") if d[k]]
            if sum(pts) >= 2 or tk: rows.append({"author": a, "naming": int(sum(pts)), "points": [int(x) for x in pts], "toolkit": tk, **{k: v for k, v in d.items() if v}})
        rows.sort(key=lambda r: (-r["naming"], -len(r["toolkit"]), -r.get("bool_f", 0))); out = ROOT / "analysis/results/code_views"; out.mkdir(parents=True, exist_ok=True); json.dump(rows, open(out / f"post_code_{v}.json", "w"))
        print(f"{v}: authors with any Satoshi-side prefix {len(T)} | naming histogram {sorted(collections.Counter(r['naming'] for r in rows).items())}", flush=True)
        for r in rows[:60]: print(f"   {r['author'][:44]:44s} naming {r['naming']}/7 {r['toolkit']} posts {r.get('posts', 0)} | f {r.get('bool_f', 0)}:{r.get('bool_other', 0)} n {r.get('int_n', 0)}:{r.get('int_other', 0)} str {r.get('str_str', 0)}:{r.get('str_other', 0)} vch {r.get('vch', 0)} v {r.get('vec_v', 0)}:{r.get('vec_other', 0)} map {r.get('map_map', 0)}:{r.get('map_other', 0)} psz {r.get('psz_pch', 0)} m_ {r.get('m_', 0)} dw/lp {r.get('BOOL_dw_lp', 0)} bitcoin {r.get('bitcoin', 0)}", flush=True)
