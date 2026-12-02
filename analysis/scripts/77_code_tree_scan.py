"""Scan a directory tree of source code (extracted CD/DVD/ISO, project dumps) for Satoshi's code idiolect.
Nested archives (.zip/.rar/.7z/.arj/.lzh/.tar.gz) are expanded with 7z into a temp dir first (one level, then recursion).
Unit = 'project dir' (path up to the deepest dir holding source files, capped at depth 4 below root).
Per unit: SPECIFIC hits, 12 conventions + log10 LR (P_sat/P_pop from analysis/results/code_idiolect/rank75.json), lines, sample lines.
usage: python 77_code_tree_scan.py ROOT_DIR LABEL   -> analysis/results/code_idiolect/tree_<LABEL>.json"""
import json, math, os, re, subprocess, sys, tempfile, shutil
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import code_idiolect as C

ROOT = Path(__file__).resolve().parents[2]
R75 = json.load(open(ROOT / "analysis/results/code_idiolect/rank75.json")); PS, PP = R75["P_sat"], R75["P_pop"]
SRC = (".c", ".cpp", ".cxx", ".cc", ".h", ".hpp", ".hxx", ".inl", ".txt", ".asc", ".lst")
ARC = (".zip", ".rar", ".7z", ".arj", ".lzh", ".tgz", ".gz", ".tar", ".cab")


def expand(top, tmp, depth=0):
    if depth > 3: return
    for dp, _, fs in os.walk(top):
        for f in fs:
            if f.lower().endswith(ARC):
                dst = Path(tmp) / f"x{abs(hash(os.path.join(dp, f)))}"
                if dst.exists(): continue
                dst.mkdir(parents=True)
                subprocess.run(["7z", "x", "-y", "-bd", "-o" + str(dst), os.path.join(dp, f)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                (dst / ".origin").write_text(os.path.join(dp, f))
                expand(dst, tmp, depth + 1)


def lr(res):
    s = 0.0
    for q, v in res.items():
        if v is None or q not in PS: continue
        ps, pp = PS[q], min(max(PP[q], .01), .99); s += math.log10(ps / pp) if v else math.log10((1 - ps) / (1 - pp))
    return s


def unit_of(path, base):
    rel = Path(path).relative_to(base).parts[:-1]
    return "/".join(rel[:4]) or "."


if __name__ == "__main__":
    top, label = sys.argv[1], sys.argv[2]
    tmp = tempfile.mkdtemp(dir="/dev/shm", prefix="cts_")
    try:
        expand(top, tmp)
        U = defaultdict(lambda: {"conv": Counter(), "spec": Counter(), "lines": 0, "files": 0, "samples": [], "origin": ""})
        for base in (top, tmp):
            for dp, _, fs in os.walk(base):
                for f in fs:
                    if not f.lower().endswith(SRC): continue
                    p = os.path.join(dp, f)
                    try: t = open(p, errors="replace").read()
                    except Exception: continue
                    if len(t) > 3_000_000: continue
                    L = C.code_text(t)
                    if len(L) < 5: continue
                    key = ("ARC:" if base == tmp else "") + unit_of(p, base)
                    u = U[key]; ct = "\n".join(L); u["lines"] += len(L); u["files"] += 1; u["conv"].update(C.conv(ct))
                    sp = C.specific(ct); u["spec"].update(sp)
                    if base == tmp and not u["origin"]:
                        o = Path(p)
                        for par in o.parents:
                            if (par / ".origin").exists(): u["origin"] = (par / ".origin").read_text(); break
                    if sp and len(u["samples"]) < 15: u["samples"] += [f"{f}: {l.strip()[:150]}" for l in L if C.specific(l)][: 15 - len(u["samples"])]
        rows = []
        for k, u in U.items():
            m, n, res = C.conventions(u["conv"], u["lines"]); s, st = C.spec_score(u["spec"])
            rows.append({"unit": k, "origin": u["origin"], "files": u["files"], "lines": u["lines"], "conv": f"{m}/{n}", "log10_LR": round(lr(res), 2),
                         "failed": [q for q, v in res.items() if v is False], "spec_score": s, "strong": st, "spec": dict(u["spec"]), "samples": u["samples"]})
        rows.sort(key=lambda r: (-r["strong"], -r["log10_LR"]))
        out = ROOT / "analysis/results/code_idiolect"; out.mkdir(parents=True, exist_ok=True)
        json.dump(rows, open(out / f"tree_{label}.json", "w"), indent=1)
        print(f"{label}: units={len(rows)} lines={sum(r['lines'] for r in rows)}")
        print("strong-feature units:"); [print("  ", r["strong"], r["spec_score"], r["unit"], r["origin"], r["spec"], r["samples"][:3]) for r in rows if r["strong"] >= 2][:20]
        print("top conventions (>=8 testable):")
        for r in sorted([r for r in rows if int(r["conv"].split("/")[1]) >= 8], key=lambda r: -r["log10_LR"])[:20]:
            print(f"   {r['log10_LR']:5.2f} {r['conv']} {r['unit']} {r['origin'][-60:]} lines={r['lines']} fail={r['failed']}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
