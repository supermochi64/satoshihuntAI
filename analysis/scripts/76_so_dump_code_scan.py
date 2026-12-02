"""Stream the Stack Overflow data dump Posts.7z (archive.org 'stackexchange') without storing it: the 7z holds one LZMA2 stream
starting at byte 32 (header read via range request: coder 0x21, prop 0x14).  Usage on the box:
  curl -s -r 32- https://archive.org/download/stackexchange/stackoverflow.com-Posts.7z | python 76_so_dump_code_scan.py
Posts are in Id order; we stop once CreationDate passes STOP (2011-06-30) for 20k consecutive rows.
Per OwnerUserId: code-idiolect counts (code_idiolect.py) over <pre><code> blocks (posts mentioning bitcoin excluded from SPECIFIC),
prose words + British/American spelling counts, UTC hour histogram, months, tags; samples of Satoshi-specific code lines.
Output analysis/cache/so/so_users.json.gz (+ progress in so_scan.log)."""
import gzip, html, json, lzma, re, sys, time
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import code_idiolect as C

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "analysis/cache/so"; OUT.mkdir(parents=True, exist_ok=True)
STOP = "2011-06-30"
ATTR = re.compile(r'(\w+)="([^"]*)"')
CODE = re.compile(r"<pre[^>]*><code>(.*?)</code></pre>", re.S)
TAG = re.compile(r"<[^>]+>")
BRIT = re.compile(r"\b(colour|behaviour|favour|honour|initialis|serialis|optimis|recognis|organis|realis|analys|centre|licence|cancelled|travelled|maths)\w*", re.I)
AMER = re.compile(r"\b(color|behavior|favor|honor|initializ|serializ|optimiz|recogniz|organiz|realiz|analyz|center|canceled|traveled|math)\b\w*", re.I)


def new():
    return {"name": "", "posts": 0, "code_posts": 0, "code_lines": 0, "spec": Counter(), "conv": Counter(), "hours": Counter(), "months": Counter(),
            "tags": Counter(), "words": 0, "brit": 0, "amer": 0, "samples": [], "first": "", "last": ""}


def main():
    A = defaultdict(new); dec = lzma.LZMADecompressor(format=lzma.FORMAT_RAW, filters=[{"id": lzma.FILTER_LZMA2, "dict_size": 1 << 26}])
    buf = b""; n = late = 0; t0 = time.time(); src = sys.stdin.buffer; log = open(OUT / "so_scan.log", "w"); qtags = {}
    while True:
        chunk = src.read(1 << 22)
        if not chunk: break
        buf += dec.decompress(chunk)
        *lines, buf = buf.split(b"\n")
        for ln in lines:
            if b"<row " not in ln: continue
            a = dict(ATTR.findall(ln.decode("utf-8", "replace")))
            d = a.get("CreationDate", ""); n += 1
            if d > STOP:
                late += 1
                if late > 20000: break
                continue
            late = 0
            if a.get("PostTypeId") == "1": qtags[a.get("Id")] = a.get("Tags", "")
            u = a.get("OwnerUserId") or ("name:" + a.get("OwnerDisplayName", "?"))
            body = html.unescape(a.get("Body", "")); e = A[u]
            e["name"] = a.get("OwnerDisplayName") or e["name"]; e["posts"] += 1; e["months"][d[:7]] += 1; e["hours"][int(d[11:13])] += 1
            e["first"] = e["first"] or d[:10]; e["last"] = d[:10]
            tg = a.get("Tags") or qtags.get(a.get("ParentId"), "")
            for t in re.findall(r"<([^>]+)>", html.unescape(tg)): e["tags"][t] += 1
            codes = [html.unescape(x) for x in CODE.findall(body)]
            prose = TAG.sub(" ", CODE.sub(" ", body)); e["words"] += len(prose.split()); e["brit"] += len(BRIT.findall(prose)); e["amer"] += len(AMER.findall(prose))
            if codes:
                L = [l for c in codes for l in C.code_text(c)]
                if len(L) >= 3:
                    ct = "\n".join(L); e["code_posts"] += 1; e["code_lines"] += len(L); e["conv"].update(C.conv(ct))
                    if "bitcoin" not in body.lower():
                        sp = C.specific(ct); e["spec"].update(sp)
                        if sp and len(e["samples"]) < 25:
                            e["samples"] += [f"{d[:10]} | {l.strip()[:160]}" for l in L if C.specific(l)][: 25 - len(e["samples"])]
        else:
            if n and n % 200000 < 1000: print(f"{time.time()-t0:.0f}s rows={n} date={d[:10]} users={len(A)}", file=log, flush=True)
            continue
        break
    with gzip.open(OUT / "so_users.json.gz", "wt") as fo: json.dump(A, fo)
    print(f"done rows={n} users={len(A)} {time.time()-t0:.0f}s", file=log, flush=True)


if __name__ == "__main__":
    main()
