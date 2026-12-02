"""Code micro-dialect, third pass: the conventions in Bitcoin v0.1 that do not depend on his private toolkit or on the type system.
164 counts type prefixes, toolkit macros and five "micro" habits (error text, //// notes, return error().  Six more were never counted (found by reading v0.1,
none of them occurs in the code he copied or generated: Crypto++ sha, wxFormBuilder uibase, json):
  ret     out-parameters named ...Ret           (nFeeRequiredRet, hSocketRet)            >= 3 distinct names
  in      parameter named after the member it sets (nValue = nValueIn; hSocket(hSocketIn))   >= 3 distinct stems
  cs      lock objects named cs_...             (CCriticalSection cs_main, CRITICAL_BLOCK(cs_mapKeys))   >= 3 uses, >= 2 distinct
  mi      map iterator called mi                (iterator mi = map.find(..), (*mi).)     >= 3 uses
  gaps    runs of six or more blank lines between sections                               >= 3
  banner  four-line section banner: line of slashes / "//" / "// Title" / "//"           >= 2   (the bare slash line alone is wxFormBuilder and MFC AppWizard output)
One row per project with >= MINPTS (3) of the 6; the wide prefix rule of 164 and the Bitcoin flag are attached.  Known-answer check: Bitcoin trees must score 6.
usage: python 187_code_micro.py LABEL=DIR [...]   (SINGLE=1: DIR is one project)   -> analysis/results/code_views/code_micro<TAG>.json   (CPU)"""
import collections, importlib.util, json, multiprocessing as mp, os, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sp = importlib.util.spec_from_file_location("i164", Path(__file__).parent / "164_idiom_screen.py"); I = importlib.util.module_from_spec(sp); sp.loader.exec_module(I)
EXT = I.EXT
R_RET = re.compile(r"[\w>]\s*[&*]+\s*([a-z]{1,6}[A-Z]\w*Ret)\s*[,)]")                                 # in a declaration (type before the & or *), not `&dwBytesRet` at a call site
R_IN = re.compile(r"\b([a-z]\w+)\s*=\s*\1In\s*;|\b([a-z]\w+)\(\2In\)")                              # nValue = nValueIn;  hSocket(hSocketIn)  - the stem must exist (dataIn/dataOut stream names do not count)
R_CS = re.compile(r"(?:CCriticalSection|CRITICAL_SECTION|\w*[Mm]utex\w*)\s+(cs_\w+)|CRITICAL_BLOCK\((cs_\w+)\)|(?:Enter|Leave)CriticalSection\(&(cs_\w+)\)")   # a lock, not CSparse cs_malloc or Boost cs_angular_units
R_MI = re.compile(r"iterator\s+mi\b|\bmi\s*=\s*\w+\.(?:find|begin|lower_bound)\s*\(|\(\*mi\)\.|\bmi->(?:first|second)")
R_GAP = re.compile(r"\n(?:[ \t]*\n){6,}"); R_BAN = re.compile(r"^/{40,}[ \t]*\n//[ \t]*\n// \S[^\n]*\n//[ \t]*$", re.M)
WIDE = ("w_bool_f", "w_bool_b", "w_int_n", "w_int_o", "w_str_str", "w_str_o", "w_psz", "w_psz_o", "critical_block", "bitcoin", "wx", "m_")


def new(): return {"ret": set(), "in": set(), "csn": set(), "cs": 0, "mi": 0, "gaps": 0, "banner": 0, "lines": 0, "files": 0, **dict.fromkeys(WIDE, 0)}


def points(a):
    L = a["lines"]      # floors by size: a 3-million-line tree reaches fixed counts by chance (Boost did)
    return [len(a["ret"]) >= max(3, L / 10000), len(a["in"]) >= max(3, L / 5000), a["cs"] >= max(3, L / 2000) and len(a["csn"]) >= 2, a["mi"] >= max(3, L / 3000), a["gaps"] >= max(3, L / 1500), a["banner"] >= max(2, L / 5000)]


def project(args):
    """scored for the whole tree AND for every single directory with >= 300 lines; the best is kept (a small program that ships sqlite or Boost beside its own
    code would otherwise never reach the size floors, and bundled Boost must not lend its blank runs and banners to code beside it)"""
    label, d = args; D = {}; tot = new()
    for dp, _, fs in os.walk(d):
        for f in fs:
            if not f.lower().endswith(EXT): continue
            try: t = open(os.path.join(dp, f), encoding="latin-1").read(1_500_000).replace("\r\n", "\n")
            except Exception: continue
            a = D.get(dp)
            if a is None: a = D[dp] = new()
            a["files"] += 1; a["lines"] += t.count("\n"); a["ret"].update(R_RET.findall(t)); a["in"].update(x or y for x, y in R_IN.findall(t)); c = [x or y or z for x, y, z in R_CS.findall(t)]; a["csn"].update(c); a["cs"] += len(c)
            a["mi"] += len(R_MI.findall(t)); a["gaps"] += len(R_GAP.findall(t)); a["banner"] += len(R_BAN.findall(t))
            for k in WIDE: a[k] += len(I.RX[k].findall(t))
    for a in D.values():
        for k, x in a.items():
            if isinstance(x, set): tot[k] |= x
            else: tot[k] += x
    if tot["lines"] < 300: return None
    cand = [("", tot)] + [(os.path.relpath(dp, d), a) for dp, a in D.items() if a["lines"] >= 300 and len(D) > 1]; sub, a = max(cand, key=lambda c: (sum(points(c[1])), c[1]["lines"])); pts = points(a)
    if sum(pts) < int(os.environ.get("MINPTS", "3")): return ("h", int(sum(pts)))
    w = a; wide = [w["w_bool_f"] >= 5 and w["w_bool_f"] > 2 * w["w_bool_b"], w["w_int_n"] >= 8 and w["w_int_n"] > w["w_int_o"], w["w_str_str"] >= 5 and w["w_str_str"] > w["w_str_o"], w["w_psz"] >= 3 and w["w_psz"] > w["w_psz_o"]]
    return {"pop": label, "project": os.path.basename(d.rstrip("/")), "dir": sub, "files": a["files"], "lines": a["lines"], "tree_lines": tot["lines"], "micro6": int(sum(pts)), "points": [int(x) for x in pts], "ret": sorted(a["ret"])[:12], "in": sorted(a["in"])[:12], "cs_names": sorted(a["csn"])[:8], "n_ret": len(a["ret"]), "n_in": len(a["in"]),
            "cs": a["cs"], "mi": a["mi"], "gaps": a["gaps"], "banner": a["banner"], "wide": int(sum(wide)), "bitcoin_derived": bool(tot["critical_block"] and tot["bitcoin"] >= 5), "bitcoin_ids": tot["bitcoin"], "wx": w["wx"], "m_": w["m_"]}


if __name__ == "__main__":
    jobs = []
    for a in sys.argv[1:]:
        label, d = a.split("=", 1); jobs += [(label, d)] if os.environ.get("SINGLE") else [(label, os.path.join(d, x)) for x in sorted(os.listdir(d)) if os.path.isdir(os.path.join(d, x))]
    H = collections.Counter(); R = []
    with mp.Pool(int(os.environ.get("NPROC", "10"))) as pool:
        for r in pool.imap_unordered(project, jobs, chunksize=8):
            if r is None: continue
            if isinstance(r, tuple): H[r[1]] += 1
            else: H[r["micro6"]] += 1; R.append(r)
    R.sort(key=lambda r: (r["bitcoin_derived"], -r["micro6"], -r["wide"], -r["n_ret"] - r["n_in"])); out = ROOT / "analysis/results/code_views"; out.mkdir(parents=True, exist_ok=True); json.dump({"hist": dict(H), "rows": R}, open(out / f"code_micro{os.environ.get('TAG', '')}.json", "w"))
    print("projects", sum(H.values()), "| micro points histogram (of 6):", sorted(H.items()), "| Bitcoin-derived among rows:", sum(r["bitcoin_derived"] for r in R), flush=True)
    for r in R[:int(os.environ.get("TOP", "80"))]: print(f"  {r['pop']:8s} {(r['project'] + ('/' + r['dir'] if r['dir'] else ''))[:44]:44s} lines {r['lines']:7d} micro {r['micro6']}/6 {r['points']} wide {r['wide']}/4 {'BITCOIN-DERIVED ' if r['bitcoin_derived'] else ''}| Ret {r['n_ret']} In {r['n_in']} cs_ {r['cs']} mi {r['mi']} gaps {r['gaps']} banner {r['banner']} | wx {r['wx']} m_ {r['m_']} | {r['ret'][:4]} {r['in'][:5]} {r['cs_names'][:3]}", flush=True)
