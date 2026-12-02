"""Whole-program code population 2: public GitHub C++ repositories (not forks) whose last push is before 2011, i.e. code frozen in the years Bitcoin was written.
One profile per repository, keyed by owner, so 'same owner, other repository' pairs calibrate the code view on complete programs (155 feats, POPBASE/POPLABEL).
  list  : public search API without a token (10 requests / minute), sliced by push date so no slice exceeds 1,000 hits  -> analysis/cache/sfpop/gh_early.json
  fetch : tarball of the default branch from codeload.github.com, one request every 1.5 s, only C/C++ files are kept (<= 30 MB repositories)
          -> ~/satoshis_ssd/ghearly/{src/<owner>__<repo>, manifest.jsonl}
usage: python 157_gh_early.py list | fetch [N]"""
import importlib.util, json, os, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; LIST = ROOT / "analysis/cache/sfpop/gh_early.json"; BASE = Path(__import__('os').path.expanduser('~') + "/satoshis_ssd/ghearly"); UA = {"User-Agent": "satoshi-research/1.0", "Accept": "application/vnd.github+json"}
SLICES = ["2007-01-01..2009-03-31", "2009-04-01..2009-08-31", "2009-09-01..2009-12-31", "2010-01-01..2010-02-28", "2010-03-01..2010-04-30", "2010-05-01..2010-06-15", "2010-06-16..2010-07-31", "2010-08-01..2010-09-10", "2010-09-11..2010-10-15",
          "2010-10-16..2010-11-15", "2010-11-16..2010-12-10", "2010-12-11..2010-12-31"]


def lst():
    out = {}; LIST.parent.mkdir(parents=True, exist_ok=True)
    for lang in ("C++", "C"):
        for sl in SLICES:
            for page in range(1, 11):
                q = urllib.parse.quote(f"language:{lang} pushed:{sl} fork:false"); time.sleep(6.5)
                try: d = json.load(urllib.request.urlopen(urllib.request.Request(f"https://api.github.com/search/repositories?q={q}&per_page=100&page={page}&sort=updated&order=asc", headers=UA), timeout=60))
                except urllib.error.HTTPError as e:
                    print("stopped:", e.code, lang, sl, page, flush=True)
                    if e.code in (403, 429): json.dump(list(out.values()), open(LIST, "w")); return
                    break
                for r in d.get("items", []): out[r["full_name"]] = {"full_name": r["full_name"], "owner": (r.get("owner") or {}).get("login") or r["full_name"].split("/")[0], "owner_type": (r.get("owner") or {}).get("type") or "User", "created": (r.get("created_at") or "")[:10], "pushed": (r.get("pushed_at") or "")[:10], "size_kb": r["size"], "branch": r["default_branch"], "language": lang, "stars": r["stargazers_count"]}
                if page == 1: print(lang, sl, "total", d.get("total_count"), flush=True)
                if len(d.get("items", [])) < 100: break
            json.dump(list(out.values()), open(LIST, "w"))
    print("repositories listed:", len(out), flush=True)


def fetch(limit):
    sp = importlib.util.spec_from_file_location("s155", Path(__file__).parent / "155_sf_solo.py"); S = importlib.util.module_from_spec(sp); sp.loader.exec_module(S)
    R = [r for r in json.load(open(LIST)) if 20 <= r["size_kb"] <= 30_000 and r["owner_type"] == "User"]; own = {}
    for r in R: own[r["owner"]] = own.get(r["owner"], 0) + 1
    R.sort(key=lambda r: (-(own[r["owner"]] >= 2), r["language"] != "C++", r["full_name"].lower())); (BASE / "src").mkdir(parents=True, exist_ok=True); man = BASE / "manifest.jsonl"
    done = {json.loads(l)["project"] for l in open(man)} if man.exists() else set(); k = 0; fails = 0
    with open(man, "a") as fo:
        for r in R:
            p = r["full_name"].replace("/", "__")
            if p in done: continue
            if k >= limit: break
            k += 1; rec = {"project": p, "devs": [r["owner"]], "created": r["created"], "pushed": r["pushed"], "language": r["language"], "size_kb": r["size_kb"]}; time.sleep(1.5)
            try:
                b = urllib.request.urlopen(urllib.request.Request(f"https://codeload.github.com/{r['full_name']}/tar.gz/refs/heads/{urllib.parse.quote(r['branch'])}", headers={"User-Agent": UA["User-Agent"]}), timeout=120).read(60_000_000); fails = 0
                with tempfile.NamedTemporaryFile(suffix=".tar.gz", dir=BASE) as tf:
                    tf.write(b); tf.flush(); n, err = S.unpack(Path(tf.name), BASE / "src" / p)
                rec.update({"bytes": len(b), "code_files": n});
                if err: rec["unpack_error"] = err
            except urllib.error.HTTPError as e:
                rec["error"] = f"HTTP {e.code}"
                if e.code in (403, 429): print("access refusal: stopping", flush=True); fo.write(json.dumps(rec) + "\n"); break
            except Exception as e:
                rec["error"] = repr(e)[:80]; fails += 1
                if fails >= 6: print("repeated failures: stopping", flush=True); break
            fo.write(json.dumps(rec) + "\n"); fo.flush()
            if k % 100 == 0: print(k, "repositories |", p, rec.get("code_files"), flush=True)
    print("fetch pass done:", k, flush=True)


if __name__ == "__main__":
    lst() if sys.argv[1] == "list" else fetch(int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 9)
