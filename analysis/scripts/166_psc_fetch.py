"""Planet Source Code archive on GitHub (organisation Planet-Source-Code, 16,662 repositories = one per submission, author name is the first part of the repository
name, the suffix __<world>-<id> gives the language world: 1 Visual Basic, 3 C/C++, 2 Java, ...).  Windows hobby and shareware programmers 1998-2010.
  list A B : pages A..B of the public repository listing, one request per 62 s (unauthenticated limit 60/h)     -> analysis/cache/sfpop/psc_list_<A>_<B>.json
  fetch    : zip of the default branch of every C/C++ repository (codeload, 1 request per 2 s), C/C++ files only, same layout as 155/157
             -> ~/satoshis_ssd/psc/{src/<repo>/, manifest.jsonl}   (then POPBASE=... POPLABEL=psc 155_sf_solo.py feats ; 164_idiom_screen.py psc=.../src)
usage: python 166_psc_fetch.py list 1 84 | fetch"""
import glob, hashlib, io, json, os, re, sys, time, urllib.error, urllib.request, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; CACHE = ROOT / "analysis/cache/sfpop"; UA = {"User-Agent": "satoshi-research/1.0"}; BASE = Path(os.environ.get("PSCBASE", __import__('os').path.expanduser('~') + "/satoshis_ssd/psc"))
EXT = (".cpp", ".h", ".hpp", ".cc", ".cxx", ".c", ".hxx", ".inl")


def get(u, t=60):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t)


if __name__ == "__main__":
    if sys.argv[1] == "list":
        a, b = int(sys.argv[2]), int(sys.argv[3]); out = CACHE / f"psc_list_{a}_{b}.json"; R = json.load(open(out)) if out.exists() else {}
        for p in range(a, b + 1):
            if str(p) in R: continue
            try: d = json.load(get(f"https://api.github.com/orgs/Planet-Source-Code/repos?per_page=100&page={p}&sort=full_name"))
            except urllib.error.HTTPError as e:
                print("page", p, "HTTP", e.code, flush=True)
                if e.code in (403, 429): time.sleep(900); continue
                raise
            R[str(p)] = [[r["name"], r["size"], r["language"], r["default_branch"]] for r in d]; json.dump(R, open(out, "w")); print("page", p, len(d), flush=True)
            if not d: break
            time.sleep(62)
        sys.exit()
    rows = {}
    for f in glob.glob(str(CACHE / "psc_list_*.json")):
        for p in json.load(open(f)).values():
            for n, size, lang, br in p: rows[n] = (size, lang, br)
    want = sorted(n for n, (size, lang, br) in rows.items() if re.search(r"__3-\d+$", n) or lang in ("C", "C++")); (BASE / "src").mkdir(parents=True, exist_ok=True); man = BASE / "manifest.jsonl"
    done = {json.loads(l)["project"] for l in open(man)} if man.exists() else set(); print("repositories listed", len(rows), "| C/C++", len(want), "| done", len(done), flush=True); bad = 0
    with open(man, "a") as fo:
        for n in want:
            if n in done: continue
            size, lang, br = rows[n]; rec = {"project": n, "devs": [re.sub(r"__\d+-\d+$", "", n).split("-")[0] if False else n.rsplit("__", 1)[0]], "size_kb": size, "code_files": 0}
            try:
                z = zipfile.ZipFile(io.BytesIO(get(f"https://codeload.github.com/Planet-Source-Code/{n}/zip/refs/heads/{br}", 120).read())); bad = 0; d = BASE / "src" / n; k = 0
                def walk(zf, depth=0):
                    global k
                    for i in zf.infolist():
                        low = i.filename.lower()
                        if low.endswith(".zip") and depth < 2 and i.file_size < 60_000_000:
                            try: walk(zipfile.ZipFile(io.BytesIO(zf.read(i))), depth + 1)
                            except Exception: pass
                        elif low.endswith(EXT) and 0 < i.file_size < 3_000_000:
                            b = zf.read(i); d.mkdir(exist_ok=True); (d / (hashlib.sha1(i.filename.encode()).hexdigest()[:10] + "_" + os.path.basename(i.filename)[-80:])).write_bytes(b); k += 1
                k = 0; walk(z); rec["code_files"] = k
                r = [i for i in z.infolist() if os.path.basename(i.filename).lower() == "readme.md"]
                if r: rec["readme"] = z.read(r[0]).decode("utf-8", "replace")[:1500]
            except urllib.error.HTTPError as e:
                rec["error"] = e.code; bad += 1
                if e.code == 429 or bad >= 4: print("stopping on HTTP", e.code, flush=True); break
            except Exception as e: rec["error"] = repr(e)[:120]
            fo.write(json.dumps(rec) + "\n"); fo.flush(); time.sleep(2)
    print("fetch pass finished", flush=True)
