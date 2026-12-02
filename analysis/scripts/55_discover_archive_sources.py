"""Search Internet Archive metadata for still-missing public source families."""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "analysis/results/source_discovery"
QUERIES = [
    'title:(wxWidgets forum) OR description:(wxWidgets forum)',
    'title:(wxFormBuilder) OR description:(wxFormBuilder)',
    'title:(Kuro5hin) OR description:(Kuro5hin)',
    'title:(Slashdot comments) OR description:(Slashdot comments dataset)',
    'title:(Yahoo Groups) AND (dgcchat OR e-gold OR GoldMoney OR digital gold)',
    'title:(Hacker News dump) OR identifier:(HackerNewsCommentsAndStories*)',
    'title:(Tor mailing list) OR description:(or-talk mailing list)',
    'title:(Freenet mailing list) OR description:(Freenet forum)',
    'title:(I2P forum) OR description:(I2P forum)',
    'title:(Two Plus Two poker forum) OR description:(poker software forum)',
    'title:(Mises forum) OR description:(Mises forum archive)',
    'title:(CodeProject archive) OR description:(CodeProject source code)',
    'title:(CodeGuru forum) OR description:(CodeGuru forum)',
    'title:(Planet Source Code) OR identifier:(github.com-Planet-Source-Code*)',
    'title:(Bitcoin blockchain dataset) AND (2009 OR early)',
]


def search(q):
    p = urllib.parse.urlencode({"q": q, "fl[]": ["identifier", "title", "description", "date", "downloads", "mediatype"],
                               "rows": 100, "page": 1, "output": "json", "sort[]": "downloads desc"}, doseq=True)
    req = urllib.request.Request("https://archive.org/advancedsearch.php?" + p,
                                 headers={"User-Agent": "satoshi-public-corpus/1.0 (source discovery)"})
    with urllib.request.urlopen(req, timeout=120) as r: return json.load(r)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for q in QUERIES:
        try:
            d = search(q); docs = d.get("response", {}).get("docs", [])
            rows.append({"query": q, "count": d.get("response", {}).get("numFound"), "results": docs})
            print(q, len(docs), flush=True)
        except Exception as exc:
            rows.append({"query": q, "error": repr(exc), "results": []})
        time.sleep(1)
    (OUT / "internet_archive_search.json").write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__": main()
