"""Acquire small/medium public gaps in the Satoshi population corpus.

Modes (run on the compute box):
  stackexchange  official Server Fault and Super User dump archives
  metafilter     official post/comment timing tables and public usernames
  arxiv          official OAI-PMH cs.CR metadata; export submissions created
                 before 2008-11-01 while retaining every raw response page

Downloads are resumable, preserve hashes and source URLs, use an honest user
agent, and never bypass an access refusal.  Bulk payloads go only to the USB.
"""
import gzip
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

BASE = Path("/mnt/usb/satoshis_data/gap_sources")
UA = "satoshi-research/1.0"

STACK = {
    "serverfault.com.7z": {
        "bytes": 859606467,
        "md5": "1b075d4c7ae7396da965874f156e0fdf",
        "sha1": "d9e7c0987f9e11c44d279aa95e1345f8563b1f81",
    },
    "superuser.com.7z": {
        "bytes": 1294499667,
        "md5": "37179ccf3098d75f272419388f2db657",
        "sha1": "bb6ffb10cdd148dedde5a978d4efe2bd52f1d2a1",
    },
}
MEFI = [
    "postdata_mefi.txt.zip", "postdata_askme.txt.zip", "postdata_meta.txt.zip",
    "commentdata_mefi.txt.zip", "commentdata_askme.txt.zip", "commentdata_meta.txt.zip",
    "postdata_music.txt.zip", "postdata_fanfare.txt.zip",
    "commentdata_music.txt.zip", "commentdata_fanfare.txt.zip",
    "usernames.txt.zip",
]


def request(url, start=None, timeout=90):
    headers = {"User-Agent": UA, "Accept-Encoding": "identity"}
    if start:
        headers["Range"] = f"bytes={start}-"
    return urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout)


def download(url, dest, expected=None, hashes=None):
    """Resume one ordinary public file and verify size/publisher hashes."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(dest.suffix + ".part")
    start = part.stat().st_size if part.exists() else 0
    try:
        with request(url, start=start) as response:
            if start and response.status != 206:
                raise RuntimeError("server did not honor the resume range")
            with open(part, "ab") as out:
                while block := response.read(8 * 1024 * 1024):
                    out.write(block)
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403, 429):
            raise SystemExit(f"access refusal {exc.code}; stopped without bypass: {url}")
        raise
    if expected is not None and part.stat().st_size != expected:
        raise RuntimeError(f"size mismatch for {url}: {part.stat().st_size} != {expected}")
    digesters = {name: hashlib.new(name) for name in (hashes or {})}
    sha256 = hashlib.sha256()
    with open(part, "rb") as f:
        while block := f.read(8 * 1024 * 1024):
            sha256.update(block)
            for h in digesters.values():
                h.update(block)
    for name, expected_hash in (hashes or {}).items():
        if digesters[name].hexdigest() != expected_hash:
            raise RuntimeError(f"publisher {name} mismatch for {url}")
    os.replace(part, dest)
    receipt = {
        "state": "complete", "url": url, "path": str(dest),
        "bytes": dest.stat().st_size, "sha256": sha256.hexdigest(),
        "publisher_hashes": hashes or {}, "completed_utc": int(time.time()),
    }
    dest.with_suffix(dest.suffix + ".receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(receipt), flush=True)


def stackexchange():
    out = BASE / "stackexchange"
    for name, meta in STACK.items():
        dest = out / name
        if dest.exists() and dest.with_suffix(dest.suffix + ".receipt.json").exists():
            continue
        download("https://archive.org/download/stackexchange/" + name, dest,
                 meta["bytes"], {"md5": meta["md5"], "sha1": meta["sha1"]})


def metafilter():
    out = BASE / "metafilter_infodump"
    for name in MEFI:
        dest = out / name
        if dest.exists() and dest.with_suffix(dest.suffix + ".receipt.json").exists():
            continue
        download("https://mefi.us/infodump/" + name, dest)
    summary = {
        "state": "complete",
        "source": "https://stuff.metafilter.com/infodump/",
        "files": [str(out / n) for n in MEFI],
        "scope": "Public user labels and post/comment timing tables; no post bodies.",
        "limitation": "Timing is controllable under the project rule and may add accounts only, never reject them.",
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")


OAI = "http://www.openarchives.org/OAI/2.0/"
ARXIV = "http://arxiv.org/OAI/arXiv/"


def txt(node, path, ns):
    child = node.find(path, ns)
    return "" if child is None or child.text is None else child.text.strip()


def arxiv():
    out = BASE / "arxiv_cs_cr"
    pages = out / "oai_pages"
    pages.mkdir(parents=True, exist_ok=True)
    manifest = out / "manifest.jsonl"
    records = out / "records_pre2008_11.jsonl.gz"
    if records.exists():
        raise SystemExit(f"preserving completed output: {records}")
    token = None
    page_no = 0
    selected = total = 0
    with gzip.open(records.with_suffix(records.suffix + ".part"), "wt", encoding="utf-8", compresslevel=3) as result, open(manifest, "a") as ledger:
        while True:
            query = {"verb": "ListRecords"}
            if token:
                query["resumptionToken"] = token
            else:
                query.update(metadataPrefix="arXiv", set="cs:cs:CR")
            url = "https://export.arxiv.org/oai2?" + urllib.parse.urlencode(query)
            time.sleep(3)
            try:
                with request(url) as response:
                    raw = response.read()
            except urllib.error.HTTPError as exc:
                if exc.code in (401, 403, 429, 503):
                    raise SystemExit(f"arXiv refusal/backoff {exc.code}; stopped without retry loop")
                raise
            root = ET.fromstring(raw)
            errors = root.findall(f"{{{OAI}}}error")
            if errors:
                raise RuntimeError("; ".join((e.get("code", "") + ": " + (e.text or "")) for e in errors))
            page_path = pages / f"page_{page_no:05d}.xml.gz"
            page_path.write_bytes(gzip.compress(raw, compresslevel=6, mtime=0))
            ledger.write(json.dumps({
                "page": page_no, "url": url, "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(), "path": str(page_path),
            }) + "\n")
            ledger.flush()
            ns = {"o": OAI, "a": ARXIV}
            for rec in root.findall(".//o:record", ns):
                total += 1
                meta = rec.find("o:metadata/a:arXiv", ns)
                if meta is None:
                    continue
                created = txt(meta, "a:created", ns)
                if not created or created >= "2008-11-01":
                    continue
                row = {
                    "id": txt(meta, "a:id", ns), "created": created,
                    "updated": txt(meta, "a:updated", ns),
                    "title": txt(meta, "a:title", ns),
                    "abstract": txt(meta, "a:abstract", ns),
                    "categories": txt(meta, "a:categories", ns).split(),
                    "authors": [], "doi": txt(meta, "a:doi", ns),
                    "journal_ref": txt(meta, "a:journal-ref", ns),
                    "source": "arXiv OAI-PMH set cs:cs:CR",
                }
                for author in meta.findall("a:authors/a:author", ns):
                    row["authors"].append({
                        "keyname": txt(author, "a:keyname", ns),
                        "forenames": txt(author, "a:forenames", ns),
                        "suffix": txt(author, "a:suffix", ns),
                    })
                result.write(json.dumps(row, ensure_ascii=False) + "\n")
                selected += 1
            rt = root.find(".//o:resumptionToken", ns)
            token = "" if rt is None or rt.text is None else rt.text.strip()
            print(json.dumps({"page": page_no, "records_seen": total, "selected": selected, "more": bool(token)}), flush=True)
            page_no += 1
            if not token:
                break
    os.replace(records.with_suffix(records.suffix + ".part"), records)
    summary = {
        "state": "complete", "raw_pages": page_no, "records_seen": total,
        "pre_2008_11_records": selected, "output": str(records),
        "scope": "Metadata/abstracts for cs.CR submissions whose created date precedes 2008-11-01.",
        "limitation": "Formal papers may be multi-authored; attribution requires separate evidence.",
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary), flush=True)


def arxiv_pdfs():
    """Grab v1 PDFs for the bounded historical metadata set."""
    out = BASE / "arxiv_cs_cr"
    dest = out / "v1_pdfs"
    dest.mkdir(exist_ok=True)
    with gzip.open(out / "records_pre2008_11.jsonl.gz", "rt", encoding="utf-8") as stream:
        ids = sorted({json.loads(line)["id"] for line in stream})
    saved = 0
    consecutive_errors = 0
    with (dest / "missing.jsonl").open("a") as missing:
        for ident in ids:
            if not re.fullmatch(r"(?:[a-zA-Z.-]+/\d{7}|\d{4}\.\d{4,5})", ident):
                raise ValueError(f"Unexpected arXiv identifier {ident!r}")
            pdf = dest / (ident.replace("/", "_") + "v1.pdf")
            receipt = pdf.with_suffix(".pdf.receipt.json")
            if pdf.is_file() and receipt.is_file():
                saved += 1
                continue
            url = f"https://export.arxiv.org/pdf/{ident}v1"
            time.sleep(15)
            try:
                with request(url) as response:
                    body = response.read(64 * 1024**2 + 1)
            except urllib.error.HTTPError as error:
                if error.code not in (404, 410, 500, 502, 504):
                    raise
                missing.write(json.dumps({"id": ident, "url": url, "status": error.code}) + "\n")
                missing.flush()
                consecutive_errors = consecutive_errors + 1 if error.code >= 500 else 0
                if consecutive_errors >= 3:
                    raise
                continue
            consecutive_errors = 0
            if len(body) > 64 * 1024**2 or not body.startswith(b"%PDF-"):
                raise RuntimeError(f"Unexpected PDF response for {ident}")
            pending = pdf.with_suffix(".pdf.part")
            pending.write_bytes(body)
            pending.replace(pdf)
            receipt.write_text(json.dumps({"id": ident, "version": 1, "url": url,
                               "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}) + "\n")
            saved += 1
            if saved % 25 == 0:
                print(json.dumps({"saved": saved, "planned": len(ids)}), flush=True)
    result = {"state": "complete" if saved == len(ids) else "partial", "saved": saved, "planned": len(ids)}
    (dest / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result), flush=True)


def ubuntu_poker_eval():
    """Preserve six contemporary Poker-Eval source packages and checksums."""
    dest = BASE / "ubuntu_poker_eval"
    dest.mkdir(exist_ok=True)
    base_url = "https://old-releases.ubuntu.com/ubuntu/pool/universe/p/poker-eval/"
    for version in ("126.0", "127.0", "129.0", "132.0", "133.0", "134.0"):
        control = f"poker-eval_{version}-1.dsc"
        if not (dest / control).is_file():
            time.sleep(1)
            download(base_url + control, dest / control)
        text = (dest / control).read_text()
        for name in (f"poker-eval_{version}.orig.tar.gz", f"poker-eval_{version}-1.diff.gz"):
            match = re.search(r"(?m)^ ([0-9a-f]{32}) (\d+) " + re.escape(name) + r"$", text)
            if not match:
                raise RuntimeError(f"Ubuntu source-control checksum missing for {name}")
            receipt = dest / (name + ".receipt.json")
            if receipt.is_file() and (dest / name).is_file():
                continue
            time.sleep(1)
            download(base_url + name, dest / name, int(match[2]), {"md5": match[1]})


if __name__ == "__main__":
    if not os.path.ismount("/mnt/usb"):
        raise SystemExit("USB is not mounted")
    BASE.mkdir(parents=True, exist_ok=True)
    mode = os.sys.argv[1]
    {"stackexchange": stackexchange, "metafilter": metafilter, "arxiv": arxiv,
     "arxiv_pdfs": arxiv_pdfs, "ubuntu_poker_eval": ubuntu_poker_eval}[mode]()
