"""Extract the top population-screen leads into corpus/leads/<slug>/docs.jsonl (same schema as candidates)
so the full validated stylometry pipeline can be run on them.  Streams the big JSONL files (memory-lean)."""
import json, glob, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
scr = json.load(open(ROOT / "analysis/results/population/screen.json"))
N = int(sys.argv[1]) if len(sys.argv) > 1 else 15
leads = [r["author"] for r in scr["ranking"] if not r["author"].startswith(("CAND:", "CTRL:"))][:N]
slug = {a: re.sub(r"[^a-z0-9]+", "_", a.split("@")[0].lower()).strip("_") + "__lead" for a in leads}
outs = {a: [] for a in leads}
for f in glob.glob(str(ROOT / "corpus/population/*/messages.jsonl")):
    with open(f) as fh:
        for l in fh:
            r = json.loads(l)
            a = (r.get("author_email") or "").lower().strip() or (r.get("author_name") or "").strip().lower()
            if a in outs:
                outs[a].append({"id": r.get("msg_id"), "author": slug[a], "title": r.get("subject"), "date": (r.get("datetime_utc") or "")[:10] or None,
                                "datetime_utc": r.get("datetime_utc"), "date_offset": r.get("date_offset"), "genre": "email",
                                "source_url": r.get("source_url"), "text": r.get("text"), "words": r.get("words"), "list": Path(f).parent.name})
for a, recs in outs.items():
    d = ROOT / "corpus/leads" / slug[a]; d.mkdir(parents=True, exist_ok=True)
    with open(d / "docs.jsonl", "w") as fh:
        for r in recs: fh.write(json.dumps(r) + "\n")
    print(slug[a], len(recs), sum(r["words"] or 0 for r in recs))
