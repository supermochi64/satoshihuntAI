"""Polite Wayback Machine collector for dead or changed public pages of shortlisted accounts.
usage: python 153_wayback_fetch.py list LABEL FILE.tsv   -> corpus/wayback/LABEL/{manifest.jsonl, payloads/<key>}
       python 153_wayback_fetch.py LABEL 'URL_PATTERN*' [LIMIT] [FROM] [TO]   -> corpus/wayback/LABEL/{index.tsv, pages/<n>.html, text.jsonl}
One request every 1.6 s, User-Agent satoshi-research/1.0, stops on 429/403/refused connections (no retries around a block)."""
import html, json, os, re, sys, time, urllib.parse, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; UA = {"User-Agent": "satoshi-research/1.0"}
def get(u):
    time.sleep(1.6); r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60); return r.read()
if sys.argv[1] == "list":                                             # list mode: python 153_wayback_fetch.py list LABEL FILE.tsv (timestamp, original[, key, route]) - raw bytes of every type, resumable
    import hashlib
    label = sys.argv[2]; out = ROOT / "corpus/wayback" / label; (out / "payloads").mkdir(parents=True, exist_ok=True); done = {json.loads(l)["key"] for l in open(out / "manifest.jsonl")} if (out / "manifest.jsonl").exists() else set(); fails = 0; n = 0
    with open(out / "manifest.jsonl", "a") as fo:
        for l in open(sys.argv[3]):
            c = l.rstrip("\n").split("\t")
            if len(c) < 2: continue
            key = c[2] if len(c) > 2 else hashlib.sha256((c[0] + "\t" + c[1]).encode()).hexdigest()
            if key in done: continue
            try: b = get(f"https://web.archive.org/web/{c[0]}id_/{c[1]}"); fails = 0
            except urllib.error.HTTPError as e:
                if e.code in (429, 403): print("stopped by the archive:", e.code); break
                continue
            except Exception as e:
                fails += 1
                if fails >= 4: print("stopped after repeated connection failures:", repr(e)[:80]); break
                time.sleep(20); continue
            (out / "payloads" / key).write_bytes(b); fo.write(json.dumps({"key": key, "timestamp": c[0], "original": c[1], "route": c[3] if len(c) > 3 else "", "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}) + "\n"); fo.flush(); n += 1
            if n % 100 == 0: print(label, n, "fetched", flush=True)
    print(label, "fetched", n, flush=True); sys.exit(0)
label, pat = sys.argv[1], sys.argv[2]; limit = sys.argv[3] if len(sys.argv) > 3 else "1500"; out = ROOT / "corpus/wayback" / label; (out / "pages").mkdir(parents=True, exist_ok=True)
q = "https://web.archive.org/cdx/search/cdx?url=" + urllib.parse.quote(pat, safe="*/:~+().") + f"&limit={limit}&fl=timestamp,original,mimetype,length&collapse=urlkey&filter=statuscode:200"
if len(sys.argv) > 4: q += "&from=" + sys.argv[4]
if len(sys.argv) > 5: q += "&to=" + sys.argv[5]
try: rows = [l.split(" ") for l in get(q).decode("utf-8", "replace").splitlines() if l.strip()]
except Exception as e: print(label, "index failed:", repr(e)[:120]); sys.exit(1)
rows = [r for r in rows if len(r) >= 3 and ("html" in r[2] or "text" in r[2] or r[2] in ("unk", "warc/revisit"))]
open(out / "index.tsv", "w").write("\n".join("\t".join(r) for r in rows) + "\n"); print(label, "captures to fetch:", len(rows), flush=True); n = 0
with open(out / "text.jsonl", "a") as fo:
    for i, r in enumerate(rows):
        f = out / "pages" / f"{i:05d}.html"
        if not f.exists():
            try: b = get(f"https://web.archive.org/web/{r[0]}id_/{r[1]}")
            except urllib.error.HTTPError as e:
                if e.code in (429, 403): print("stopped by the archive:", e.code); break
                continue
            except Exception as e: continue
            f.write_bytes(b)
        t = f.read_bytes().decode("utf-8", "replace"); txt = re.sub(r"[ \t]+", " ", html.unescape(re.sub(r"(?is)<script.*?</script>|<style.*?</style>", " ", t))); txt = re.sub(r"(?i)<(p|br|div|li|tr|h\d)[^>]*>", "\n", txt); txt = re.sub(r"<[^>]+>", " ", txt)
        fo.write(json.dumps({"timestamp": r[0], "url": r[1], "text": txt.strip()[:200000], "links": sorted(set(re.findall(r'(?i)href\s*=\s*["\']?([^"\' >]+)', t)))[:300]}) + "\n"); n += 1
print(label, "saved", n, "pages", flush=True)
