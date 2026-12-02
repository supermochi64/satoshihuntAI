"""Export habit-triad / rhythm leads found by 90_list_combined_screen.py as corpus/leads/ml_<slug>/docs.jsonl for 05b stylometry.
Selection: rows with triad (double space + British forms + -ize) or (hour_r >= 0.6 and dbl_space >= 0.5), >= 3000 words.
usage: python 91_list_leads_export.py LABEL DIR   (same DIR as given to 90)"""
import glob, json, os, re, sys
from email.utils import parsedate_tz, mktime_tz
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
label, d = sys.argv[1], sys.argv[2]
rows = json.load(open(ROOT / f"analysis/results/list_screen/{label}.json"))["rows"]
EXTRA = set(os.environ.get("ADDRS", "").split(","))
sel = {r["addr"]: r for r in rows if r["addr"] in EXTRA or r["words"] >= 3000 and (r["triad"] or ((r["hour_r"] or 0) >= 0.6 and (r["dbl_space"] or 0) >= 0.5))}
docs = {a: [] for a in sel}
for f in sorted(glob.glob(os.path.join(d, "*.jsonl"))):
    for l in open(f, errors="replace"):
        try: x = json.loads(l)
        except Exception: continue
        a = (x.get("addr") or x.get("name") or "?").lower()
        if a not in docs: continue
        p = parsedate_tz(x.get("date") or "")
        if not p: continue
        try: ts = mktime_tz(p)
        except Exception: continue
        dt = datetime.fromtimestamp(ts, timezone.utc)
        t = "\n".join(s for s in (x.get("text") or "").split("\n") if not s.lstrip().startswith((">", "|")) and not re.match(r"^.{0,90}(wrote|writes):\s*$", s))
        t = re.split(r"\n-- ?\n", t)[0].strip()
        if len(t.split()) < 20: continue
        docs[a].append({"date": dt.strftime("%Y-%m-%d"), "datetime_utc": dt.strftime("%Y-%m-%dT%H:%M:%SZ"), "genre": "email", "source_url": "population:" + x.get("group", label), "text": t})
for a, dd in docs.items():
    slug = "ml_" + re.sub(r"[^a-z0-9]+", "_", a)[:44].strip("_")
    out = ROOT / "corpus/leads" / slug; out.mkdir(parents=True, exist_ok=True)
    with open(out / "docs.jsonl", "w") as f:
        for x in dd: f.write(json.dumps(dict(x, author=slug)) + "\n")
    json.dump(sel[a], open(out / "screen_row.json", "w"), indent=1)
    print(slug, len(dd), sel[a]["words"], sel[a]["name"])
