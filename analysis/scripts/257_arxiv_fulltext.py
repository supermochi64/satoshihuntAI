#!/usr/bin/env python3
"""Full texts of the pre-Nov-2008 arXiv cs.CR papers (records from 244_collect_gap_sources.py arxiv), for the paper-genre comparison with the white paper (258).

Source: arXiv's public bulk dataset on Google Cloud Storage (bucket `arxiv-dataset`, published by arXiv with the Kaggle metadata set), first version (v1) of each
paper, i.e. the text as submitted before Nov 2008.  Used instead of export.arxiv.org because that host's robots.txt is `Disallow: /` for every agent, and
arxiv.org asks for a 15 s crawl delay; the bucket is the route arXiv offers for bulk full text.  Requests are paced (>= 3 s apart), User-Agent
satoshi-research/1.0, one connection, stop on 403/429.  Resumable: a paper whose PDF and receipt exist is skipped.

Output (box, external drive): /mnt/usb/satoshis_data/gap_sources/arxiv_cs_cr/fulltext/{pdf,txt}/<id>.{pdf,txt} and receipts.jsonl (url, bytes, sha256, version).
Text: `pdftotext -enc UTF-8` (no layout), the same tool used for the white paper (bitcoin.pdf) in 258.

usage: python 257_arxiv_fulltext.py fetch      (network, paced; writes to the USB drive)
       python 257_arxiv_fulltext.py text       (pdftotext for every PDF; also the white paper -> fulltext/txt/WHITEPAPER.txt)
       python 257_arxiv_fulltext.py stats
"""
import gzip, hashlib, json, os, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

BASE = Path("/mnt/usb/satoshis_data/gap_sources/arxiv_cs_cr"); OUT = BASE / "fulltext"; PDF = Path(os.environ.get("PDF_DIR", OUT / "pdf")); TXT = Path(os.environ.get("TXT_DIR", OUT / "txt")); REC = OUT / "receipts.jsonl"   # PDF_DIR / TXT_DIR: work on an SSD copy (the USB drive is slow when shared)
UA = "satoshi-research/1.0"; GAP = float(os.environ.get("GAP", "3.2")); BUCKET = "https://storage.googleapis.com/arxiv-dataset/"
WHITEPAPER = Path(__file__).resolve().parents[2] / "corpus/satoshi/supplementary/downloads/lugaxker_nakamoto-archive/src/bitcoin.pdf"
if not WHITEPAPER.exists(): WHITEPAPER = OUT / "WHITEPAPER_bitcoin.pdf"          # box: the corpus is not mirrored; a copy of the same file sits next to the papers
_last = [0.0]


def get(url):
    """one paced GET; returns (status, bytes)"""
    wait = _last[0] + GAP - time.time()
    if wait > 0: time.sleep(wait)
    _last[0] = time.time()
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=120) as r: return r.status, r.read()
    except urllib.error.HTTPError as e: return e.code, b""


def safe(aid): return aid.replace("/", "_")


def prefix(aid):
    """bucket object prefix of an arXiv id: old style 'cs/0001026' -> arxiv/cs/pdf/0001/0001026, new style '0801.0001' -> arxiv/arxiv/pdf/0801/0801.0001"""
    if "/" in aid:
        arch, num = aid.split("/"); return f"arxiv/{arch.split('.')[0]}/pdf/{num[:4]}/{num}"
    return f"arxiv/arxiv/pdf/{aid[:4]}/{aid}"


def fetch():
    PDF.mkdir(parents=True, exist_ok=True); TXT.mkdir(parents=True, exist_ok=True)
    done = {json.loads(l)["id"] for l in open(REC)} if REC.exists() else set()
    recs = [json.loads(l) for l in gzip.open(BASE / "records_pre2008_11.jsonl.gz", "rt")]
    print(f"records {len(recs)}, already fetched {len(done)}", flush=True)
    with open(REC, "a") as fo:
        for k, d in enumerate(recs):
            aid = d["id"]
            if aid in done: continue
            p = prefix(aid); st, body = get(BUCKET + p + "v1.pdf"); ver = "v1"
            if st == 404:                                         # v1 missing in the bucket: list the versions and take the lowest
                s2, lst = get("https://storage.googleapis.com/storage/v1/b/arxiv-dataset/o?" + urllib.parse.urlencode({"prefix": p + "v", "maxResults": 20}))
                names = sorted((it["name"] for it in json.loads(lst or b"{}").get("items", []) if it["name"].endswith(".pdf")), key=lambda n: int(n.rsplit("v", 1)[1][:-4])) if s2 == 200 else []
                if names: ver = "v" + names[0].rsplit("v", 1)[1][:-4]; st, body = get(BUCKET + names[0])
            if st in (403, 429):
                print("refused", st, aid, "- stopping", flush=True); sys.exit(2)
            row = {"id": aid, "status": st, "version": ver, "url": BUCKET + p + ver + ".pdf", "t": int(time.time())}
            if st == 200 and body[:4] == b"%PDF":
                (PDF / f"{safe(aid)}.pdf").write_bytes(body); row.update(bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
            elif st == 200: row["status"] = "not_pdf"
            fo.write(json.dumps(row) + "\n"); fo.flush()
            if k % 25 == 0: print(k, aid, row["status"], row.get("bytes"), flush=True)
    print("fetch done", flush=True)


def text():
    TXT.mkdir(parents=True, exist_ok=True); n = 0
    jobs = [(p, TXT / (p.stem + ".txt")) for p in sorted(PDF.glob("*.pdf"))] + [(WHITEPAPER, TXT / "WHITEPAPER.txt")]
    for src, dst in jobs:
        if dst.exists() or not src.exists(): continue
        r = subprocess.run(["pdftotext", "-enc", "UTF-8", str(src), str(dst)], capture_output=True, timeout=300)
        n += r.returncode == 0
    print("texts written", n, flush=True)


def stats():
    rows = [json.loads(l) for l in open(REC)] if REC.exists() else []
    from collections import Counter
    print(Counter(str(r["status"]) for r in rows), Counter(r["version"] for r in rows if r["status"] == 200), "txt files", len(list(TXT.glob("*.txt"))))


if __name__ == "__main__":
    {"fetch": fetch, "text": text, "stats": stats}[sys.argv[1]]()
