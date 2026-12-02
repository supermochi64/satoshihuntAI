#!/usr/bin/env python3
"""Build a unique source-document index for the public COPA text dataset.

The local parquet files remain the authoritative downloaded payload.  This
small companion uses Hugging Face's public rows endpoint because the base
environment intentionally has no parquet engine installed.
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "corpus" / "public_records" / "derived_copa_hf" / "document_paths.jsonl"
DATASET = "YL95/copa_v_wright_CPT_file_folder_path_train_val_test"
BASE = "https://datasets-server.huggingface.co/rows?" + urllib.parse.urlencode(
    {"dataset": DATASET, "config": "default", "split": "train"}
)


def main() -> None:
    docs: dict[str, dict] = {}
    seen_rows = 0
    for offset in range(0, 100_000, 100):
        url = f"{BASE}&offset={offset}&length=100"
        with urllib.request.urlopen(url, timeout=60) as response:
            payload = json.load(response)
        rows = payload.get("rows", [])
        if not rows:
            break
        seen_rows += len(rows)
        for wrapper in rows:
            row = wrapper["row"]
            path = row["path"]
            docs.setdefault(
                path,
                {
                    "path": path,
                    "folder_name": row["folder name"],
                    "file_name": row["file name"],
                    "original_word_count": row["original word count"],
                    "original_token_count": row["original token count"],
                },
            )
        if len(rows) < 100:
            break

    with OUT.open("w", encoding="utf-8") as f:
        for path in sorted(docs):
            f.write(json.dumps(docs[path], ensure_ascii=False, sort_keys=True) + "\n")
    print(json.dumps({"rows_seen": seen_rows, "unique_documents": len(docs), "output": str(OUT)}))


if __name__ == "__main__":
    main()
