"""Stream one Giganews mbox.gz from stdin; per author accumulate Satoshi code-idiolect features over code they posted
(unquoted lines only) dated 1995-01-01..2008-12-31 (Bitcoin source was first published 2009-01-09).
Also per author: posts per month 1998-2012 (time-budget test later), UTC hour histogram, Date-offset histogram,
British/American spelling counts in prose, and up to 25 sample code lines carrying Satoshi-specific features.
usage: cat X.mbox.gz | python 74_code_idiolect_usenet.py NAME   -> analysis/cache/codeid/NAME.json.gz"""
import gzip, io, json, re, sys
from collections import Counter, defaultdict
from email.utils import parseaddr, parsedate_tz
from pathlib import Path
import quopri
sys.path.insert(0, str(Path(__file__).parent))
import code_idiolect as C

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "analysis/cache/codeid"; OUT.mkdir(parents=True, exist_ok=True)
BRIT = re.compile(r"\b(colour|behaviour|favour|honour|initialis|serialis|optimis|recognis|organis|realis|analys|centre|licence|cancelled|travelled|maths)\w*", re.I)
AMER = re.compile(r"\b(color|behavior|favor|honor|initializ|serializ|optimiz|recogniz|organiz|realiz|analyz|center|canceled|traveled|math)\b\w*", re.I)
HDR = re.compile(rb"^(From|Date|Content-Transfer-Encoding|NNTP-Posting-Host|X-Trace):[ \t]*(.*)$", re.M | re.I)


def new():
    return {"names": Counter(), "posts": 0, "code_posts": 0, "code_lines": 0, "spec": Counter(), "conv": Counter(), "months": Counter(),
            "hours": Counter(), "tz": Counter(), "brit": 0, "amer": 0, "words": 0, "hosts": Counter(), "samples": []}


def handle(raw, A):
    sep = raw.find(b"\n\n")
    if sep < 0: return
    hd, body = raw[:sep], raw[sep + 2:]
    h = {}
    for m in HDR.finditer(hd): h.setdefault(m.group(1).decode().lower(), m.group(2).decode("latin-1", "replace").strip())
    p = parsedate_tz(h.get("date", ""))
    if not p or not (1995 <= p[0] <= 2012): return
    name, addr = parseaddr(h.get("from", "")); key = (addr or name or "?").lower()[:120]
    if (h.get("content-transfer-encoding") or "").lower() == "quoted-printable":
        try: body = quopri.decodestring(body)
        except Exception: pass
    text = body.decode("utf-8", "replace")
    a = A[key]; a["names"][name[:60]] += 1; a["posts"] += 1; ym = f"{p[0]:04d}-{p[1]:02d}"; a["months"][ym] += 1
    off = p[9] or 0; a["tz"][off // 3600] += 1; a["hours"][(p[3] - off // 3600) % 24] += 1
    host = h.get("nntp-posting-host", "")
    if host: a["hosts"][host[:60]] += 1
    if ym > "2008-12": return
    own = "\n".join(l for l in text.split("\n") if not l.lstrip().startswith((">", "|")))
    a["brit"] += len(BRIT.findall(own)); a["amer"] += len(AMER.findall(own)); a["words"] += len(own.split())
    L = C.code_text(text)
    if len(L) < 3: return
    ct = "\n".join(L); a["code_posts"] += 1; a["code_lines"] += len(L)
    sp = C.specific(ct); a["spec"].update(sp); a["conv"].update(C.conv(ct))
    if sp and len(a["samples"]) < 25:
        for l in L:
            if C.specific(l) and len(a["samples"]) < 25: a["samples"].append(f"{p[0]:04d}-{p[1]:02d}-{p[2]:02d} | {l.strip()[:160]}")


if __name__ == "__main__":
    name = sys.argv[1]; A = defaultdict(new)
    f = gzip.GzipFile(fileobj=sys.stdin.buffer); buf = []
    for line in f:
        if line.startswith(b"From ") and buf:
            try: handle(b"".join(buf), A)
            except Exception: pass
            buf = []
        buf.append(line)
    if buf: handle(b"".join(buf), A)
    out = {k: {**v, "names": dict(v["names"].most_common(3)), "hosts": dict(v["hosts"].most_common(5))} for k, v in A.items()}
    with gzip.open(OUT / f"{name}.json.gz", "wt") as fo: json.dump(out, fo)
    print(name, len(A), sum(v["code_lines"] for v in A.values()), file=sys.stderr)
