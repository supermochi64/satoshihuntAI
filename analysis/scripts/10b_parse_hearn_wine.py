"""Parse Mike Hearn's pre-Bitcoin wine list messages (bodies from marc.info author index, so authorship is
given by the index; date = marc id prefix, a Unix timestamp)."""
import re, json, datetime
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
OUT = Path("corpus/candidates_extra/mike_hearn_wine")
def parse(f):
    t = f.read_text(errors="replace")
    keep = []
    for line in t.splitlines():
        s = line.strip()
        if s.startswith(">") or re.match(r"^(On .*|.*) wrote:$", s): continue
        if s in ("--", "-- "): break
        if s.startswith(("diff ", "--- ", "+++ ", "@@", "Index: ", "====", "ChangeLog:", "Changelog:")): break
        keep.append(line)
    text = "\n".join(keep).strip()
    ts = int(f.stem[:10])
    d = datetime.datetime.fromtimestamp(ts, datetime.timezone.utc)
    return {"id": f.stem, "author": "mike_hearn_wine", "date": d.date().isoformat(), "datetime_utc": d.isoformat(),
            "genre": "email", "source_url": "https://marc.info/?m=" + f.stem, "text": text, "words": len(text.split())}
if __name__ == "__main__":
    with ProcessPoolExecutor(12) as ex:
        recs = [r for r in ex.map(parse, sorted((OUT / "raw").glob("*.eml")), chunksize=16) if r["words"] >= 5]
    with open(OUT / "docs.jsonl", "w") as f:
        for r in recs: f.write(json.dumps(r) + "\n")
    print(len(recs), "msgs", sum(r["words"] for r in recs), "words", min(r["date"] for r in recs), max(r["date"] for r in recs))
