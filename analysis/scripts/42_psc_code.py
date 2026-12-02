"""Planet Source Code archive (github.com/Planet-Source-Code, 16.6k repos, one per submission, name <author>-<title>__<lang>-<id>).
Stage list : list all repos via GitHub API (unauthenticated, 60 req/h -> sleeps 65 s/page) -> corpus/code_population/psc/repos.jsonl
Stage clone: shallow-clone C/C++ repos (language field C/C++ or lang id 3) -> corpus/code_population/psc/repos/<name>
Stage scan : Satoshi fingerprints (fX bools, vch prefix, CRITICAL_BLOCK, loop macro, '#define  ' two spaces, IMPLEMENT_SERIALIZE,
             apps-Hungarian n/str/map/v prefixes, 'foreach', '// ' comment style) per author -> analysis/results/code/psc_scan.json"""
import json, re, subprocess, sys, time, urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "corpus/code_population/psc"; (D / "repos").mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "satoshi-research/1.0", "Accept": "application/vnd.github+json"}


def stage_list():
    out = D / "repos.jsonl"; have = sum(1 for _ in open(out)) if out.exists() else 0
    page = have // 100 + 1
    with open(out, "a") as fo:
        while True:
            for i in range(6):
                try:
                    r = json.load(urllib.request.urlopen(urllib.request.Request(
                        f"https://api.github.com/orgs/Planet-Source-Code/repos?per_page=100&page={page}&sort=full_name", headers=UA), timeout=60)); break
                except Exception: time.sleep(600)
            else: return
            if not r: return
            for x in r: fo.write(json.dumps({"name": x["name"], "lang": x.get("language"), "size": x.get("size"), "url": x["clone_url"]}) + "\n")
            fo.flush(); print("page", page, len(r), flush=True); page += 1; time.sleep(65)


def stage_clone():
    rows = [json.loads(l) for l in open(D / "repos.jsonl")]
    sel = [r for r in rows if (r["lang"] in ("C++", "C") or re.search(r"__3-\d+$", r["name"]))]
    print("C/C++ repos:", len(sel), flush=True)
    for r in sel:
        p = D / "repos" / r["name"]
        if p.exists(): continue
        subprocess.run(["git", "clone", "-q", "--depth", "1", r["url"], str(p)], timeout=300, capture_output=True)
        time.sleep(1)


FP = {"fX_bool": r"\bbool\s+f[A-Z]\w*", "vch": r"\bvch[A-Z]?\w*", "CRITICAL_BLOCK": r"\bCRITICAL_BLOCK\s*\(", "loop_macro": r"#define\s+loop\b",
      "define2sp": r"^#define  \S", "IMPLEMENT_SERIALIZE": r"IMPLEMENT_SERIALIZE", "foreach": r"\bforeach\s*\(", "n_int": r"\bint\s+n[A-Z]\w*",
      "str_string": r"\bstring\s+str[A-Z]\w*", "map_": r"\bmap<[^>]+>\s+map[A-Z]\w*", "v_vector": r"\bvector<[^>]+>\s+v[A-Z]\w*",
      "p_ptr": r"\b\w+\*\s*p[A-Z]\w*", "psz": r"\bpsz[A-Z]\w*", "CWnd": r"\bCWnd\b", "wx": r"\bwx[A-Z]\w+"}


def stage_scan():
    acc = defaultdict(lambda: defaultdict(int))
    for p in (D / "repos").iterdir():
        author = p.name.split("-")[0]
        for f in p.rglob("*"):
            if f.suffix.lower() not in (".cpp", ".h", ".c", ".hpp", ".cc", ".cxx"): continue
            try: t = f.read_text("latin-1")
            except Exception: continue
            a = acc[author]; a["lines"] += t.count("\n"); a["files"] += 1
            for k, rx in FP.items(): a[k] += len(re.findall(rx, t, re.M))
    rows = []
    for au, a in acc.items():
        L = max(a["lines"], 1)
        score = sum(bool(a[k]) for k in ("fX_bool", "vch", "CRITICAL_BLOCK", "loop_macro", "define2sp", "IMPLEMENT_SERIALIZE", "str_string", "map_", "v_vector"))
        rows.append({"author": au, "score": score, **{k: a[k] for k in a}, "per_kloc_fX": round(1000 * a["fX_bool"] / L, 2)})
    rows.sort(key=lambda r: (-r["score"], -r["per_kloc_fX"]))
    (ROOT / "analysis/results/code").mkdir(parents=True, exist_ok=True)
    json.dump(rows, open(ROOT / "analysis/results/code/psc_scan.json", "w"), indent=1)
    for r in rows[:25]: print(r)


if __name__ == "__main__":
    {"list": stage_list, "clone": stage_clone, "scan": stage_scan}[sys.argv[1]]()
