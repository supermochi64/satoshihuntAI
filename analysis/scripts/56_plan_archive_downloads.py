"""Resolve exact Internet Archive file lists for newly discovered source items."""
import concurrent.futures as cf
import json
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DISC = ROOT / "analysis/results/source_discovery/internet_archive_search.json"
OUT = ROOT / "analysis/results/source_discovery/internet_archive_download_plan.json"
DIRECT = {
    "35-million-slashdot-comments",
    "kr5ddit_kuro5hin_partial_diary_snapshot_2015",
    "wiki-sourceforgenet_apps_mediawiki_wxformbuilder",
    "psccd.-7z",
    "PSC-JUMBO_RESOURCE_CDS",
    "planet-source-code-cds",
}
PATTERN = re.compile(r"(?i)(dgc|e[-_. ]?gold|goldmoney|1mdc|digital[-_. ]?gold|crowsnest|wxformbuilder|kuro5hin|slashdot|planet[-_. ]?source)")


def metadata(identifier):
    req = urllib.request.Request(f"https://archive.org/metadata/{identifier}",
                                 headers={"User-Agent": "satoshi-public-corpus/1.0 (metadata planning)"})
    with urllib.request.urlopen(req, timeout=180) as r: return json.load(r)


def resolve(identifier):
    try:
        d = metadata(identifier); files = []
        for f in d.get("files", []):
            name = f.get("name", "")
            if identifier in DIRECT or PATTERN.search(name):
                try: size = int(f.get("size", 0))
                except (TypeError, ValueError): size = 0
                files.append({"name": name, "size": size, "sha1": f.get("sha1"), "md5": f.get("md5"),
                              "format": f.get("format"), "source": f.get("source")})
        return {"identifier": identifier, "title": d.get("metadata", {}).get("title"), "files": files,
                "bytes": sum(x["size"] for x in files), "error": None}
    except Exception as exc:
        return {"identifier": identifier, "files": [], "bytes": 0, "error": repr(exc)}


def main():
    found = json.load(DISC.open())
    yahoo = set()
    for q in found:
        if "Yahoo Groups" in q["query"]:
            yahoo.update(x["identifier"] for x in q["results"])
    identifiers = sorted(DIRECT | yahoo)
    with cf.ThreadPoolExecutor(max_workers=6) as pool: rows = list(pool.map(resolve, identifiers))
    rows.sort(key=lambda x: x["identifier"])
    OUT.write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n")
    for r in rows:
        if r["files"] or r["error"]: print(r["identifier"], len(r["files"]), r["bytes"], r["error"])


if __name__ == "__main__": main()
