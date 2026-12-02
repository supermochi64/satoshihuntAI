"""Export every pre-CUTOFF comment of a short list of accounts as corpus/leads/<prefix>_<slug>/docs.jsonl (for 05b stylometry).
usage: ... | KEEP=a,b,c python 97_extract_keep.py stdin PREFIX      (pushshift or Slashdot JSON lines; Slashdot keys are 'sd:<uid>:<name>')
       KEEP=a,b python 97_extract_keep.py hn PREFIX DIR"""
import calendar, glob, html, json, os, re, sys, time
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
KEEP = set(os.environ["KEEP"].split(",")); UID = {k.split(":")[1] for k in KEEP if k.startswith("sd:")}
CUT_TS = calendar.timegm(time.strptime(os.environ.get("CUTOFF", "2008-11-01"), "%Y-%m-%d"))
kind, prefix = sys.argv[1], sys.argv[2]; D = defaultdict(list)
def add(a, ts, b):
    b = "\n".join(l for l in html.unescape(b).split("\n") if not l.lstrip().startswith((">", "&gt;")))
    if ts < CUT_TS and len(b.split()) >= 10:
        D[a].append({"date": time.strftime("%Y-%m-%d", time.gmtime(ts)), "datetime_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ts)), "genre": "comment", "source_url": prefix, "text": b})
if kind == "hn":
    import pyarrow.parquet as pq
    for f in sorted(glob.glob(os.path.join(sys.argv[3], "*.parquet"))):
        for d in pq.read_table(f, columns=["by", "time", "text"]).to_pylist():
            if d["by"] in KEEP: add(d["by"], int(d["time"].timestamp()), re.sub(r"<[^>]+>", "\n", d["text"] or ""))
else:
    pre = re.compile(("|".join(re.escape('"' + k + '"') for k in KEEP if not k.startswith("sd:")) or "\x00") + "|" + ("|".join(r', "?%s"?\]' % u for u in UID) or "\x00"))
    for line in sys.stdin:
        if not pre.search(line): continue
        try: d = json.loads(line)
        except Exception: continue
        a = d.get("author")
        if isinstance(a, list):
            if len(a) < 2 or str(a[1]) not in UID: continue
            try: ts = calendar.timegm(time.strptime(d.get("time") or "", "%A %B %d %Y %I:%M%p"))
            except Exception: continue
            add("sd_" + str(a[1]), ts, d.get("text") or "")
        elif a in KEEP: add(a, int(d.get("created_utc", 0)), d.get("body") or "")
for a, dd in D.items():
    slug = prefix + "_" + re.sub(r"[^A-Za-z0-9]+", "_", a)[:40]; out = ROOT / "corpus/leads" / slug; out.mkdir(parents=True, exist_ok=True)
    with open(out / "docs.jsonl", "w") as f:
        for x in dd: f.write(json.dumps(dict(x, author=slug)) + "\n")
    print(slug, len(dd), sum(len(x["text"].split()) for x in dd))
