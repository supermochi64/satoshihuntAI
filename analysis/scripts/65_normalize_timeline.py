"""Normalize the archived SatoshiTimeline JavaScript dataset to JSONL."""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "corpus/satoshi/supplementary/downloads/public_aggregators/2e21bb97e1bb_data.js"
OUT = ROOT / "analysis/results/timeline_crosscheck"


def main():
    data = json.loads(SOURCE.read_text().split("=", 1)[1].rstrip(" ;\n"))
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "events.jsonl").open("w") as stream:
        for event in data["events"]:
            stream.write(json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n")
    with (OUT / "patoshi_blocks.jsonl").open("w") as stream:
        for block in data.get("patoshi_blocks", []):
            stream.write(json.dumps(block, ensure_ascii=False, sort_keys=True) + "\n")
    sources = Counter(x.get("source") for x in data["events"])
    categories = Counter(x.get("category") for x in data["events"])
    summary = {"events": len(data["events"]), "declared_count": data.get("count"),
               "patoshi_blocks": len(data.get("patoshi_blocks", [])),
               "unique_cited_urls": len({x.get("url") for x in data["events"] if x.get("url")}),
               "sources": dict(sources), "categories": dict(categories),
               "generated_from": data.get("generated_from")}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False, sort_keys=True) + "\n")
    print(json.dumps({k: summary[k] for k in ("events", "patoshi_blocks", "unique_cited_urls")}, sort_keys=True))


if __name__ == "__main__":
    main()
