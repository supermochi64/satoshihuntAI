"""Co-citation fingerprint of the Bitcoin whitepaper's reference list (public data: OpenAlex).
For each whitepaper reference indexed in OpenAlex, fetch every work citing it published <= 2008-12-31,
then rank works / authors / institutions by how many of Satoshi's references they co-cite.
Output: analysis/results/academic/cocite.json"""
import json, time, urllib.request, urllib.parse
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "analysis/results/academic"; OUT.mkdir(parents=True, exist_ok=True)
REFS = {  # whitepaper refs [3]-[7]; [1] b-money, [2] Massias, [8] Feller not (properly) indexed
    "haber91": "W1997911919", "haber91b": "W2160638522", "bayer93": "W1572490578",
    "haber97": "W1993716793", "hashcash": "W1553435762", "merkle80": "W2005725110",
}
SEL = "id,display_name,publication_year,authorships,host_venue,primary_location"


def get(url):
    for i in range(8):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-script"}), timeout=60))
        except Exception as e:
            time.sleep(2 ** i)
    raise RuntimeError(url)


def citers(item):
    key, wid = item
    works, page = [], 1
    while True:      # page-number paging (cursor paging needs an API key)
        u = (f"https://api.openalex.org/works?filter=cites:{wid},to_publication_date:2008-12-31"
             f"&per-page=200&page={page}&select=id,display_name,publication_year,authorships")
        d = get(u)
        works += d["results"]; page += 1
        if len(d["results"]) < 200:
            break
    return key, works


if __name__ == "__main__":
    t = time.time()
    with ThreadPoolExecutor(4) as ex:
        res = dict(ex.map(citers, REFS.items()))
    print({k: len(v) for k, v in res.items()}, f"{time.time()-t:.1f}s")
    group = {"haber91": "haber91", "haber91b": "haber91", "bayer93": "bayer93", "haber97": "haber97", "hashcash": "hashcash", "merkle80": "merkle80"}
    W = {}; refs_of = defaultdict(set)
    for k, ws in res.items():
        for w in ws:
            W[w["id"]] = w; refs_of[w["id"]].add(group[k])
    works = sorted(({"id": i, "title": W[i]["display_name"], "year": W[i]["publication_year"], "refs": sorted(r), "n": len(r),
                     "authors": [a["author"]["display_name"] for a in W[i]["authorships"]],
                     "insts": sorted({ins.get("display_name") or "" for a in W[i]["authorships"] for ins in a.get("institutions", [])} - {""}),
                     "countries": sorted({c for a in W[i]["authorships"] for c in a.get("countries", [])})}
                    for i, r in refs_of.items()), key=lambda x: (-x["n"], -(x["year"] or 0)))
    auth = defaultdict(lambda: {"refs": set(), "works": 0, "insts": Counter(), "countries": Counter()})
    for w in works:
        for a in W[w["id"]]["authorships"]:
            r = auth[a["author"]["display_name"]]; r["refs"] |= set(w["refs"]); r["works"] += 1
            r["insts"].update(ins.get("display_name") for ins in a.get("institutions", []) if ins.get("display_name"))
            r["countries"].update(a.get("countries", []))
    authors = sorted(({"author": k, "nrefs": len(v["refs"]), "refs": sorted(v["refs"]), "works": v["works"],
                       "insts": v["insts"].most_common(3), "countries": v["countries"].most_common(3)} for k, v in auth.items()),
                     key=lambda x: (-x["nrefs"], -x["works"]))
    json.dump({"counts": {k: len(v) for k, v in res.items()}, "works": works, "authors": authors}, open(OUT / "cocite.json", "w"), indent=1)
    print("works citing >=3 refs:", sum(w["n"] >= 3 for w in works), " >=2:", sum(w["n"] >= 2 for w in works))
    for w in works[:40]:
        if w["n"] < 2: break
        print(w["n"], w["year"], w["refs"], w["title"][:70], "|", ", ".join(w["authors"][:4]), "|", w["countries"], w["insts"][:2])
    print("\nAUTHORS co-citing >=3 refs:")
    for a in authors:
        if a["nrefs"] < 3: break
        print(a["nrefs"], a["works"], a["author"], a["refs"], a["countries"], a["insts"])
