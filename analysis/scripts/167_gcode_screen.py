"""Naming-dialect screen (164) over the whole Google Code archive: public Hugging Face dataset nyuuzyou/google-code-archive (488,618 projects, 65.8 M files, 71 parquet
files, 50 GB; C++ 5.1 M and C 4.2 M files).  Google Code opened in 2006, so it holds exactly the hobby and one-person projects of 2006-2010 that never reached GitHub.
Each parquet file is downloaded to the SSD, its C/C++ rows are counted per project with the regexes of 164, and the file is deleted again (only counts are kept).
  scan [K]  : all files, K in parallel (default 4)   -> analysis/cache/gcode/part_<nn>.json   (resumable)
  rank      : merge, score, print                    -> analysis/results/code_views/idiom_screen_gcode.json
  pull NAME [...] : second pass, write the C/C++ files of the named projects to ~/satoshis_ssd/gcode/src/<project>/ (for the syntax view and reading)
usage: python 167_gcode_screen.py scan 4 | rank | pull project ..."""
import collections, importlib.util, json, multiprocessing as mp, os, re, sys, urllib.request
from pathlib import Path
TAG = os.environ.get("GC_TAG", "gcode"); ROOT = Path(__file__).resolve().parents[2]; CACHE = ROOT / f"analysis/cache/{TAG}"; TMP = Path(__import__('os').path.expanduser('~') + "/satoshis_ssd/gcode_tmp"); SRC = Path(__import__('os').path.expanduser('~') + f"/satoshis_ssd/{os.environ.get('GC_TAG', 'gcode')}/src")
URL = os.environ.get("GC_URL", "https://huggingface.co/datasets/nyuuzyou/google-code-archive/resolve/main/data/google_code_%04d.parquet"); NFILES = int(os.environ.get("GC_N", "71"))      # CodePlex: GC_TAG=codeplex GC_N=10 GC_URL=https://huggingface.co/datasets/nyuuzyou/ms-codeplex-archive/resolve/main/data/codeplex_%04d.parquet
LANGS = set(os.environ.get("GC_LANGS", "C++,C").split(","))                             # second pass (type-agnostic and less-conscious habits, other languages): GC_TAG=gcode2 GC_LANGS=C++,C,C#,Java,Objective-C,D
sp = importlib.util.spec_from_file_location("i164", Path(__file__).parent / "164_idiom_screen.py"); I = importlib.util.module_from_spec(sp); sp.loader.exec_module(I)


def download(k):
    TMP.mkdir(parents=True, exist_ok=True); f = TMP / f"{TAG}_{k:04d}.parquet"; req = urllib.request.Request(URL % k, headers={"User-Agent": "satoshi-research/1.0"})
    with urllib.request.urlopen(req, timeout=120) as r, open(f, "wb") as fo:
        while True:
            b = r.read(1 << 22)
            if not b: break
            fo.write(b)
    return f


def scan(k):
    out = CACHE / f"part_{k:02d}.json"
    if out.exists(): return k, -1
    import pyarrow.parquet as pq
    try:
        f = download(k); R = {}; nf = 0
        for b in pq.ParquetFile(f).iter_batches(batch_size=4000, columns=["code", "repo_name", "language", "license"]):
            d = b.to_pydict()
            for code, repo, lang, lic in zip(d["code"], d["repo_name"], d["language"], d["license"]):
                if lang not in LANGS or not code: continue
                if lang not in ("C++", "C"): repo = f"{repo}#{lang}"
                r = R.get(repo)
                if r is None: r = R[repo] = {"c": dict.fromkeys(I.RX, 0), "lines": 0, "files": 0, "license": lic}
                t = code[:1_500_000]; r["lines"] += t.count("\n"); r["files"] += 1; nf += 1; c = r["c"]
                for name, rx in I.RX.items(): c[name] += len(rx.findall(t))
        json.dump({p: {"c": {a: v for a, v in r["c"].items() if v}, "lines": r["lines"], "files": r["files"], "license": r["license"]} for p, r in R.items()}, open(str(out) + ".tmp", "w")); os.replace(str(out) + ".tmp", out); f.unlink(); return k, nf
    except Exception as e:
        return k, repr(e)[:200]


def points(c, lines):
    c = collections.defaultdict(int, c); r = lambda a, b: a / max(a + b, 1)
    return [c["bool_f"] >= 3 and c["bool_f"] > c["bool_other"], c["int_n"] >= 5 and c["int_n"] > c["int_other"], c["str_str"] >= 3 and c["str_str"] > c["str_other"], c["vec_v"] + c["vch"] >= 3 and c["vec_v"] + c["vch"] > c["vec_other"],
            c["map_map"] >= 2 and c["map_map"] > c["map_other"], c["psz_pch"] >= 2, c["vch"] >= 2, c["m_"] <= 0.002 * lines, c["BOOL_dw_lp"] <= 0.005 * lines, r(c["if_sp"], c["if_nosp"]) >= 0.9 and c["if_sp"] >= 20,
            r(c["allman"], c["kr"]) >= 0.8 and c["allman"] >= 10, r(c["star_type"], c["star_var"]) >= 0.8 and c["star_type"] >= 10, c["sp4_indent"] >= 50 and c["tab_indent"] <= 0.02 * c["sp4_indent"]]


if __name__ == "__main__":
    CACHE.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "scan":
        with mp.Pool(int(sys.argv[2]) if len(sys.argv) > 2 else 4) as pool:
            for k, n in pool.imap_unordered(scan, range(NFILES)): print("file", k, "C/C++ files", n, flush=True)
    elif sys.argv[1] == "rank":
        R = {}
        for f in sorted(CACHE.glob("part_*.json")):
            for p, r in json.load(open(f)).items():
                a = R.setdefault(p, {"c": collections.Counter(), "lines": 0, "files": 0, "license": r["license"], "parts": []}); a["c"].update(r["c"]); a["lines"] += r["lines"]; a["files"] += r["files"]; a["parts"].append(int(f.stem[5:]))
        rows = []
        for p, r in R.items():
            if r["lines"] < 300: continue
            pts = points(r["c"], r["lines"]); c = r["c"]
            rows.append({"project": p, "lines": r["lines"], "files": r["files"], "naming": int(sum(pts[:7])), "score": int(sum(pts)), "points": [int(x) for x in pts], "parts": r["parts"], "license": r["license"],
                         "toolkit": [k for k in ("loop_macro", "critical_block", "pairtype", "strprintf", "impl_serialize", "foreach_boost", "w4786", "winnt0400", "banner") if c[k]], "bitcoin_derived": bool((c["critical_block"] or c["impl_serialize"]) and c["bitcoin"] >= 5),
                         "counts": {k: c[k] for k in ("bool_f", "bool_other", "int_n", "int_other", "str_str", "str_other", "vch", "vec_v", "vec_other", "map_map", "map_other", "psz_pch", "m_", "wx", "boost", "openssl", "bdb", "winsock", "bitcoin") if c[k]}})
        rows.sort(key=lambda r: (-r["naming"], -r["score"])); json.dump({"points": I.POINTS, "rows": [r for r in rows if r["naming"] >= 2 or r["toolkit"]]}, open(ROOT / f"analysis/results/code_views/idiom_screen_{TAG}.json", "w"))
        print("parts", len(list(CACHE.glob("part_*.json"))), "| projects with C/C++", len(R), "| >= 300 lines", len(rows), "| naming histogram:", sorted(collections.Counter(r["naming"] for r in rows).items()))
        for r in [r for r in rows if r["naming"] >= 4][:150]:
            c = r["counts"]; print(f"  {r['project'][:40]:40s} lines {r['lines']:8d} naming {r['naming']}/7 all {r['score']}/13 {'BITCOIN-DERIVED ' if r['bitcoin_derived'] else ''}| {r['toolkit']} | wx {c.get('wx', 0)} boost {c.get('boost', 0)} ssl {c.get('openssl', 0)} bdb {c.get('bdb', 0)} sock {c.get('winsock', 0)} | f {c.get('bool_f', 0)}:{c.get('bool_other', 0)} n {c.get('int_n', 0)}:{c.get('int_other', 0)} str {c.get('str_str', 0)}:{c.get('str_other', 0)} vch {c.get('vch', 0)} v {c.get('vec_v', 0)}:{c.get('vec_other', 0)} map {c.get('map_map', 0)}:{c.get('map_other', 0)} psz {c.get('psz_pch', 0)} m_ {c.get('m_', 0)}")
        tk = [r for r in rows if not r["bitcoin_derived"] and set(r["toolkit"]) & {"loop_macro", "critical_block", "pairtype", "impl_serialize"}]; print("\nnot Bitcoin-derived, with loop / CRITICAL_BLOCK / PAIRTYPE / IMPLEMENT_SERIALIZE:", len(tk))
        for r in tk[:60]: print(f"  {r['project'][:40]:40s} lines {r['lines']:8d} naming {r['naming']}/7 all {r['score']}/13 | {r['toolkit']} | bitcoin words {r['counts'].get('bitcoin', 0)}")
    elif sys.argv[1] == "rank2":                                                     # type-agnostic prefix rule + less conscious habits (see 164), per project and language
        R = {}
        for f in sorted(CACHE.glob("part_*.json")):
            for p, r in json.load(open(f)).items():
                a = R.setdefault(p, {"c": collections.Counter(), "lines": 0}); a["c"].update(r["c"]); a["lines"] += r["lines"]
        rows = []
        for p, r in R.items():
            if r["lines"] < 300: continue
            c = r["c"]; wide = [c["w_bool_f"] >= 5 and c["w_bool_f"] > 2 * c["w_bool_b"], c["w_int_n"] >= 8 and c["w_int_n"] > c["w_int_o"], c["w_str_str"] >= 5 and c["w_str_str"] > c["w_str_o"], c["w_psz"] >= 3 and c["w_psz"] > c["w_psz_o"]]
            micro = [c["err_fn_colon"] >= 5, c["slash4"] >= 3, c["slash3_note"] >= 1, c["return_error"] >= 3, c["debug_print"] >= 1]
            rows.append({"project": p, "lines": r["lines"], "wide": int(sum(wide)), "micro": int(sum(micro)), "naming": int(sum(points(c, r["lines"])[:7])), "bitcoin_derived": bool((c["critical_block"] or c["impl_serialize"]) and c["bitcoin"] >= 5), "c": {k: v for k, v in c.items() if k.startswith("w_") or k in ("err_fn_colon", "slash4", "slash3_note", "return_error", "debug_print", "m_", "wx", "winsock", "openssl", "bitcoin")}})
        json.dump([r for r in rows if r["wide"] >= 2 or r["micro"] >= 2], open(ROOT / f"analysis/results/code_views/idiom_wide_{TAG}.json", "w"))
        print("projects >= 300 lines", len(rows), "| wide histogram (of 4):", sorted(collections.Counter(r["wide"] for r in rows).items()), "| micro histogram (of 5):", sorted(collections.Counter(r["micro"] for r in rows).items()))
        show = lambda r: print(f"  {r['project'][:44]:44s} lines {r['lines']:8d} wide {r['wide']}/4 micro {r['micro']}/5 strict {r['naming']}/7 {'BITCOIN-DERIVED ' if r['bitcoin_derived'] else ''}| f {r['c'].get('w_bool_f', 0)}:{r['c'].get('w_bool_b', 0)} n {r['c'].get('w_int_n', 0)}:{r['c'].get('w_int_o', 0)} str {r['c'].get('w_str_str', 0)}:{r['c'].get('w_str_o', 0)} psz {r['c'].get('w_psz', 0)}:{r['c'].get('w_psz_o', 0)} | Func() : {r['c'].get('err_fn_colon', 0)} //// {r['c'].get('slash4', 0)} ///note {r['c'].get('slash3_note', 0)} return error( {r['c'].get('return_error', 0)} debug print {r['c'].get('debug_print', 0)} | m_ {r['c'].get('m_', 0)} wx {r['c'].get('wx', 0)}")
        print("\nby type-agnostic prefixes, then less conscious habits:")
        for r in sorted(rows, key=lambda r: (-r["wide"], -r["micro"], -r["c"].get("w_bool_f", 0)))[:80]: show(r)
        print("\nby less conscious habits, then prefixes:")
        for r in sorted(rows, key=lambda r: (-r["micro"], -r["wide"], -r["c"].get("err_fn_colon", 0)))[:60]: show(r)
    elif sys.argv[1] == "pull":
        import pyarrow.parquet as pq, hashlib
        want = set(sys.argv[2:]); idx = json.load(open(ROOT / f"analysis/results/code_views/idiom_screen_{TAG}.json"))["rows"]; parts = sorted({k for r in idx if r["project"] in want for k in r["parts"]})
        for k in parts:
            f = download(k)
            for b in pq.ParquetFile(f).iter_batches(batch_size=4000, columns=["code", "repo_name", "path", "language"]):
                d = b.to_pydict()
                for code, repo, path, lang in zip(d["code"], d["repo_name"], d["path"], d["language"]):
                    if repo in want and lang in ("C++", "C") and code:
                        (SRC / repo).mkdir(parents=True, exist_ok=True); (SRC / repo / (hashlib.sha1(path.encode()).hexdigest()[:10] + "_" + os.path.basename(path)[-80:])).write_text(code, errors="replace")
            f.unlink(); print("part", k, "done", flush=True)
