"""All of text Usenet 2002-2010 for the small-sample screen (163) and later the verifier: public Hugging Face dataset nyuuzyou/nntp-text-387m (386.6 M messages,
159,345 newsgroups, 256 parquet files, 204 GB; e-mail addresses redacted, display names and Message-IDs kept).  We held 624 chosen groups plus regional hierarchies;
this is every text group.  Each parquet file is downloaded to the SSD, filtered and deleted again.
Kept: messages dated Jan 2002 - Dec 2010, not in a non-English national hierarchy, >= 20 own words after removing quoted lines, attribution lines and the signature.
Author key = display name (lower case, without the redacted address).  Common first names therefore merge several people; such blobs cannot match and are harmless.
Output in the layout 163 reads: ~/satoshis_ssd/store_tmp/nntp/shard-<00..63>-w<k>.jsonl.gz with rows [author, yyyymm, text, first newsgroup].
usage: python 168_nntp_ingest.py [WORKERS]      (resumable per parquet file: done list in store_tmp/nntp/done_w<k>.txt)"""
import gzip, json, multiprocessing as mp, os, re, sys, urllib.request, zlib
from pathlib import Path
OUT = Path(__import__('os').path.expanduser('~') + "/satoshis_ssd/store_tmp/nntp"); TMP = Path(__import__('os').path.expanduser('~') + "/satoshis_ssd/nntp_tmp"); URL = "https://huggingface.co/datasets/nyuuzyou/nntp-text-387m/resolve/main/data/articles_%02x.parquet"
MON = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}; DRX = re.compile(r"(\d{1,2})\s+([A-Za-z]{3})[a-z]*\s+(\d{2,4})")
FOREIGN = re.compile(r"^(?:it|fr|de|pl|nl|es|ru|relcom|fido7|fido|pt|no|dk|se|swnet|fi|sfnet|hr|hun|cz|sk|tw|japan|fj|han|cn|z-netz|at|ch|be|francom|ukr|medlux|israel|il|tr|gr|bg|ro|si|yu|ba|lt|lv|ee|cl|mx|ar|br|uol|terra|chile|italia|dfn|bln|muc|hamburg|maus|cl|hk|tw|kr|esp|eunet|linux\.debian\.user\.(?!en)|alt\.(?:fr|de|it|pl|nl|es|ru)|free\.(?:it|fr|de|pl|nl|es|ru)|soc\.culture\.(?:italian|german|french|polish|russian|spain)|microsoft\.public\.(?:de|fr|it|es|nl|pl|ru|br|pt|jp|cn|tw|kr|se|no|dk|fi|cz|hu|tr|gr|il|ar|latam|china|japan|korea|scandinavia)|borland\.public\.(?:de|fr|it|es|jp))\.")
ATTR = re.compile(r"(?:wrote|writes|said|schrieb|a écrit|ha scritto)[^\n]{0,40}:\s*$|^In (?:article|message) |^On .{5,90}(?:wrote|said)|wrote in message", re.I)


def clean(body):
    out = []
    for line in body.split("\n"):
        s = line.strip()
        if s.startswith((">", "|", ":")) or ATTR.search(s) or s.startswith("news:"): continue
        if s in ("--", "-- ") or s.startswith("_____") or s.startswith("-----BEGIN PGP SIG"): break
        out.append(line.rstrip("\r"))
    return "\n".join(out).strip()


def worker(k, files):
    import pyarrow.parquet as pq
    OUT.mkdir(parents=True, exist_ok=True); TMP.mkdir(parents=True, exist_ok=True); donef = OUT / f"done_w{k}.txt"; done = set(donef.read_text().split()) if donef.exists() else set()
    W = [gzip.open(OUT / f"shard-{i:02d}-w{k}.jsonl.gz", "at", compresslevel=4, encoding="utf-8") for i in range(64)]
    for x in files:
        if f"{x:02x}" in done: continue
        f = TMP / f"{x:02x}.parquet"; kept = seen = 0
        try:
            with urllib.request.urlopen(urllib.request.Request(URL % x, headers={"User-Agent": "satoshi-research/1.0"}), timeout=180) as r, open(f, "wb") as fo:
                while True:
                    b = r.read(1 << 22)
                    if not b: break
                    fo.write(b)
            for b in pq.ParquetFile(f).iter_batches(batch_size=5000, columns=["newsgroups", "author", "date", "content"]):
                d = b.to_pydict()
                for ng, au, dt, tx in zip(d["newsgroups"], d["author"], d["date"], d["content"]):
                    seen += 1
                    if not tx or not au or not ng or FOREIGN.match(ng): continue
                    m = DRX.search(dt or "")
                    if not m: continue
                    y = int(m.group(3)); y += 2000 if y < 50 else (1900 if y < 100 else 0); mo = MON.get(m.group(2).lower())
                    if not mo or y < 2002 or y > 2010: continue
                    a = re.sub(r"<[^>]*>|\[email\]|[\"'()]", " ", au); a = re.sub(r"\s+", " ", a).strip().lower()
                    if len(a) < 2: continue
                    t = clean(tx)
                    if t.count(" ") < 20: continue
                    W[zlib.crc32(a.encode("utf-8", "replace")) % 64].write(json.dumps([a, y * 100 + mo, t[:60000], ng.split(",")[0]]) + "\n"); kept += 1
            for w in W: w.flush()
            with open(donef, "a") as fd: fd.write(f"{x:02x}\n")
            print(f"file {x:02x} worker {k}: {seen} messages, kept {kept}", flush=True)
        except Exception as e:
            print(f"file {x:02x} worker {k} FAILED {e!r}"[:300], flush=True)
        finally:
            if f.exists(): f.unlink()
    for w in W: w.close()


def reshard(i):
    """second step: the six worker files of shard i -> 16 files shard-<i>-<j>.jsonl.gz that each hold complete authors and fit in memory for 163; worker files are removed"""
    src = sorted(OUT.glob(f"shard-{i:02d}-w*.jsonl.gz")); W = [gzip.open(OUT / f"shard-{i:02d}-{j:02d}.jsonl.gz", "wt", compresslevel=4, encoding="utf-8") for j in range(16)]; n = 0
    for f in src:
        try:
            for l in gzip.open(f, "rt", encoding="utf-8", errors="replace"):
                try: a = json.loads(l)[0]
                except Exception: continue
                W[(zlib.crc32(a.encode("utf-8", "replace")) >> 6) % 16].write(l if l.endswith("\n") else l + "\n"); n += 1
        except EOFError: pass
    for w in W: w.close()
    for f in src: f.unlink()
    return i, n


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "reshard":
        with mp.Pool(8) as pool:
            for i, k in pool.imap_unordered(reshard, range(64)): print("shard", i, "documents", k, flush=True)
        sys.exit()
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 6; ps = [mp.Process(target=worker, args=(k, list(range(k, 256, n)))) for k in range(n)]
    for p in ps: p.start()
    for p in ps: p.join()
    print("all workers finished", flush=True)
