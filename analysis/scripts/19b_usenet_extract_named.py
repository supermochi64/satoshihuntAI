"""Extract all posts (headers + own text, quotes removed, whitespace preserved) of selected Usenet authors from
Giganews mbox.gz dumps, streaming in parallel.  Output: corpus/leads_usenet/<slug>/docs.jsonl.
Authors = everyone who posted from an LA-hub host (Covad 'lsanca' / Verizon LA DSL) in 2005-2010 in the scanned
Microsoft developer groups (from analysis/results/usenet/covad_hits.json)."""
import sys, gzip, re, json, email, email.policy
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from email.utils import parsedate_to_datetime, parseaddr

ROOT = Path(__file__).resolve().parents[2]


def norm(frm):
    n, a = parseaddr(frm)
    return (a or n).lower().strip()


def clean(body):
    out = []
    for line in body.splitlines():
        s = line.strip()
        if s.startswith(">") or re.match(r"^(On .*|.*) (wrote|writes|schrieb):\s*$", s) or re.match(r'^".*" <.*> wrote in message', s):
            continue
        if s in ("--", "-- "):
            break
        out.append(line.replace("\xa0", " "))
    return "\n".join(out).strip()


def extract(args):
    path, wanted = args
    recs, cur = [], []
    def flush(lines):
        if not lines:
            return
        msg = email.message_from_bytes(b"".join(lines))
        a = norm(msg.get("From", ""))
        if a not in wanted:
            return
        try:
            dt = parsedate_to_datetime(msg.get("Date")).astimezone(__import__("datetime").timezone.utc).isoformat()
        except Exception:
            dt = None
        part = msg
        if msg.is_multipart():
            part = next((p for p in msg.walk() if p.get_content_type() == "text/plain"), None)
            if part is None:
                return
        pl = part.get_payload(decode=True) or b""
        text = clean(pl.decode(part.get_content_charset() or "latin-1", "replace"))
        if len(text.split()) < 5:
            return
        off = (msg.get("Date") or "").strip()[-5:]
        recs.append({"author": a, "name": parseaddr(msg.get("From", ""))[0], "date": (dt or "")[:10], "datetime_utc": dt,
                     "date_offset": off, "genre": "email", "groups": msg.get("Newsgroups"), "source_url": "usenet:" + (msg.get("Message-ID") or ""),
                     "host": (msg.get("NNTP-Posting-Host") or "")[:80], "text": text, "words": len(text.split())})
    with gzip.open(path, "rb") as fh:
        for line in fh:
            if line.startswith(b"From ") and cur:
                flush(cur); cur = []
            cur.append(line)
    flush(cur)
    return recs


if __name__ == "__main__":
    hits = json.load(open(ROOT / "analysis/results/usenet/covad_hits.json"))
    la = set(sys.argv[1].split(",")) if sys.argv[1] != "LA" else {norm(h["from"]) for h in hits if re.search(r"lsanca|lsan|losangeles", h["host"], re.I) and "2005" <= h["date"][:4] <= "2010"}
    la.discard("")
    print("LA-host authors 2005-2010:", len(la))
    files = sys.argv[2:]
    allr = []
    with ProcessPoolExecutor(4) as ex:
        for recs in ex.map(extract, [(f, la) for f in files]):
            allr += recs
    by = {}
    for r in allr:
        by.setdefault(r["author"], []).append(r)
    out = ROOT / "corpus/leads_usenet"
    for a, rs in by.items():
        w = sum(r["words"] for r in rs)
        if w < 3000:
            continue
        slug = "usenet_" + re.sub(r"[^a-z0-9]+", "_", a)[:40]
        d = out / slug; d.mkdir(parents=True, exist_ok=True)
        with open(d / "docs.jsonl", "w") as f:
            for r in sorted(rs, key=lambda r: r["datetime_utc"] or ""):
                f.write(json.dumps(r) + "\n")
        (d / "SOURCES.md").write_text(f"Usenet posts by {a} extracted from Giganews dumps on archive.org ({', '.join(Path(x).name for x in files)}). Selected because the author posted from a Los Angeles-hub DSL host in 2005-2010.\n")
        print(f"{slug:50s} posts={len(rs):5d} words={w:7d} {rs[0]['date']}..{rs[-1]['date']}")
