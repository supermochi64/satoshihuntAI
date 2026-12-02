"""Top-20 deep dive v86 (30 Nov 2026), group B: code material of the five leads for the robust code views (150) and the toolkit strings.
  files   per codename: the code-looking lines (code_idiolect.code_text, the line filter 150 uses for posted code) of every own post collected by 296b_dd_mail
          (all members of the codename, all dates) -> satoshis_ssd/dd296b/code/<codename>/posted.cpp; counts of code lines per year and of the toolkit
          identifiers (204 TOOLKIT regex plus the literal list below) in the FULL post texts -> analysis/results/deep_dive_v86/B/code_material.json
  Then (shell, box):  150_code_views.py extract dir dd296b_<cn> <dir>  and  150 rank mailcode satoshi_v010 dd296b_<cn> ...  (the 'direct' line gives the
  lead's posted-code profile's rank for Bitcoin v0.1 among the 15,644 posted-code profiles; calibration in satoshi-screen: top-1 % weak support, outside
  the top 10-20 % real evidence against, but only for C/C++ fragments of >= 150 lines).
usage (box): python 296b_code.py"""
import collections, importlib.util, json, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; W = Path(os.path.expanduser("~/satoshis_ssd/dd296b")); OUT = ROOT / "analysis/results/deep_dive_v86/B"
TOOL = re.compile(r"\b(CRITICAL_BLOCK|IMPLEMENT_SERIALIZE|CDataStream|CAutoFile|strprintf|PAIRTYPE|READWRITE|foreach\s*\(|loop\s*$|vfReachable|pindex\w*|vch\w+|psz\w+|mapArgs|CCriticalSection|GetTime\(\)|ParseHex|HexStr)\b", re.M)
STRONG = ("CRITICAL_BLOCK", "IMPLEMENT_SERIALIZE", "CDataStream", "CAutoFile", "strprintf", "PAIRTYPE", "READWRITE", "CCriticalSection", "mapArgs")


def main():
    sys.path.insert(0, str(HERE)); import code_idiolect as ci
    acc = json.load(open(W / "accounts.private.json")); by = collections.defaultdict(list)
    for slug in acc: by["L-" + slug[1:4]].append(slug)
    res = {}
    for cn, slugs in sorted(by.items()):
        lines = []; per_year = collections.Counter(); tk = collections.Counter(); ndoc = 0
        for s in slugs:
            p = W / "raw" / f"{s}.jsonl"
            if not p.exists(): continue
            for l in open(p):
                d = json.loads(l); t = d["text"]; ndoc += 1; c = ci.code_text(t); lines += c; per_year[str((d.get("ym") or 0) // 100)] += len(c)
                for m in TOOL.finditer(t): tk[m.group(1).split("(")[0].strip()] += 1
        od = W / "code" / cn; od.mkdir(parents=True, exist_ok=True); (od / "posted.cpp").write_text("\n".join(lines) + "\n")
        res[cn] = {"documents": ndoc, "code_lines": len(lines), "code_lines_by_year": dict(sorted(per_year.items())),
                   "toolkit_hits_all_names": dict(tk), "toolkit_strong_hits": {k: tk[k] for k in STRONG if tk[k]}}
        print(cn, json.dumps(res[cn]), flush=True)
    OUT.mkdir(parents=True, exist_ok=True); json.dump(res, open(OUT / "code_material.json", "w"), indent=1)


if __name__ == "__main__":
    main()
