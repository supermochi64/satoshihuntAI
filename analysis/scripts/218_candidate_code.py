"""Toolkit scan of named candidates' own pre-2009 source code (23 Nov 2026, named-candidate pass).
Why: Satoshi's private toolkit (CRITICAL_BLOCK, loop / BEGIN / END macros, PAIRTYPE, IMPLEMENT_SERIALIZE, CDataStream / CAutoFile, strprintf, ...) is found in no public
non-Bitcoin code.  Its presence in a candidate's earlier code would be hard evidence; absence is neutral (he could have written new code for Bitcoin).  The robust style
comparison is 150 (`extract dir` + `rank ghearly satoshi_v010 LABEL ...`), run by the chain next to this script.
  input   leadcode/<label>/ source trees (C / C++ files; SKIP_RE drops third-party files by basename)
  output  analysis/results/code_views/candidate_toolkit.json: per label files, lines, hits per toolkit item with file:line examples
usage: python3 218_candidate_code.py LABEL=DIR [LABEL=DIR ...]   (SKIP_<LABEL>=regex for third-party files)"""
import glob, json, os, re, sys
from pathlib import Path
HERE = Path(__file__).parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE))
import code_idiolect as ci
STRONG = [k for k, (_, w) in ci.SPECIFIC.items() if w >= 6]        # items weighted >= 6 in code_idiolect: Satoshi-only macros and helpers; vch / pindex / int64 n / ss are generic


def scan(label, d):
    skip = re.compile(os.environ.get("SKIP_" + label, "$^")); files = lines = 0; hits = {k: [] for k in ci.SPECIFIC}
    for f in sorted(glob.glob(d + "/**/*", recursive=True)):
        if not f.lower().endswith((".cpp", ".cc", ".c", ".cxx", ".h", ".hpp")) or not os.path.isfile(f) or skip.search(os.path.basename(f)): continue
        txt = open(f, errors="replace").read(); files += 1; lines += txt.count("\n")
        for k, r in ci.SRX.items():
            for m in r.finditer(txt):
                if len(hits[k]) < 8: hits[k].append(f"{os.path.relpath(f, d)}:{txt.count(chr(10), 0, m.start()) + 1}: {txt[m.start():m.end() + 40].splitlines()[0][:90]}")
                else: hits[k].append(None)
    strong = {k: len(v) for k, v in hits.items() if v and k in STRONG}
    return {"files": files, "lines": lines, "strong_items_present": strong, "all_items": {k: len(v) for k, v in hits.items() if v},
            "examples": {k: [x for x in v if x][:8] for k, v in hits.items() if v}}


def main(args):
    o = ROOT / "analysis/results/code_views/candidate_toolkit.json"; res = json.load(open(o)) if o.exists() else {}
    for a in args:
        label, d = a.split("=", 1); res[label] = scan(label, d); r = res[label]
        print(f"{label:22s} files {r['files']:5d} lines {r['lines']:7d}  strong toolkit items: {r['strong_items_present'] or 'none'}  all: {r['all_items']}", flush=True)
    o.parent.mkdir(parents=True, exist_ok=True); json.dump(res, open(o, "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])
