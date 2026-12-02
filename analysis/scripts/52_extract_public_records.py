"""Extract searchable text from collected public-record PDFs without altering originals."""
import gzip
import hashlib
import json
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "corpus/public_records"
OUT = BASE / "text"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for pdf in sorted(BASE.rglob("*.pdf")):
        if OUT in pdf.parents: continue
        rel = pdf.relative_to(BASE).as_posix()
        name = hashlib.sha256(rel.encode()).hexdigest()[:12] + "_" + pdf.name + ".txt.gz"
        dest = OUT / name
        if not dest.exists():
            p = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True)
            text = p.stdout
            with gzip.open(dest, "wb", compresslevel=6) as f: f.write(text)
        else:
            with gzip.open(dest, "rb") as f: text = f.read()
            p = subprocess.CompletedProcess([], 0)
        rows.append({
            "source": str(pdf.relative_to(ROOT)),
            "text_path": str(dest.relative_to(ROOT)),
            "source_bytes": pdf.stat().st_size,
            "text_bytes": len(text),
            "text_sha256": hashlib.sha256(text).hexdigest(),
            "exit_code": p.returncode,
        })
    (BASE / "text_manifest.jsonl").write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in rows))
    print(json.dumps({"pdfs": len(rows), "text_bytes": sum(x["text_bytes"] for x in rows),
                      "empty": sum(x["text_bytes"] == 0 for x in rows),
                      "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}, sort_keys=True))


if __name__ == "__main__":
    main()
