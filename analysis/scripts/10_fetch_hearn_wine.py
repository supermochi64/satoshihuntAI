"""Fetch Mike Hearn's PRE-BITCOIN mailing-list writing (2003-2008, mainly wine-devel) from marc.info,
to test whether his stylometric closeness to Satoshi is intrinsic or acquired by accommodation.
Polite: 1 request/second. Raw messages kept under raw/ (untrusted data)."""
import re, time, json, html, urllib.request, email, email.utils, sys
from pathlib import Path
OUT = Path("corpus/candidates_extra/mike_hearn_wine"); RAW = OUT / "raw"; RAW.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (research; stylometry study)"}
def get(u):
    time.sleep(1.0)
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read().decode("latin-1")
authors = ["114512702700002", "107705377400001", "103519148400001"]
links = []
for a in authors:
    for page in range(1, 6):
        h = get(f"https://marc.info/?a={a}&r={page}&w=2")
        found = re.findall(r'href="\?l=([\w.-]+)&m=(\d+)&w=2">', h)
        if not found: break
        links += found
        if len(found) < 30: break
links = sorted(set(links))
print("links", len(links), sorted({l for l, _ in links}))
recs = []
for lst, m in links:
    if "wine" not in lst: continue
    try:
        raw = get(f"https://marc.info/?l={lst}&m={m}&q=raw")
    except Exception as e:
        print("fail", m, e); continue
    (RAW / f"{m}.eml").write_text(raw)
    msg = email.message_from_string(raw)
    frm = msg.get("From", "")
    if "hearn" not in frm.lower(): continue
    body = msg.get_payload(decode=True)
    if body is None and msg.is_multipart():
        for p in msg.walk():
            if p.get_content_type() == "text/plain":
                body = p.get_payload(decode=True); break
    if body is None: continue
    t = body.decode("utf-8", "replace")
    keep = []
    for line in t.splitlines():
        s = line.strip()
        if s.startswith(">") or re.match(r"^On .* wrote:$", s) or re.match(r".*wrote:$", s): continue
        if s == "--" or s == "-- ": break
        if s.startswith(("diff ", "--- ", "+++ ", "@@", "Index: ", "====")): break     # patches: stop at code
        keep.append(line)
    text = "\n".join(keep).strip()
    d = email.utils.parsedate_to_datetime(msg.get("Date")) if msg.get("Date") else None
    recs.append({"id": m, "author": "mike_hearn_wine", "title": msg.get("Subject"), "date": d.date().isoformat() if d else None,
                 "datetime_utc": d.astimezone(__import__("datetime").timezone.utc).isoformat() if d else None,
                 "date_offset": (msg.get("Date") or "")[-5:], "genre": "email", "source_url": f"https://marc.info/?l={lst}&m={m}",
                 "text": text, "words": len(text.split())})
with open(OUT / "docs.jsonl", "w") as f:
    for r in recs: f.write(json.dumps(r) + "\n")
print("msgs", len(recs), "words", sum(r["words"] for r in recs), "dates", min(r["date"] or "9" for r in recs), max(r["date"] or "" for r in recs))
