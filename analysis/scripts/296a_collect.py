"""Top-20 deep dive v86, group A (30 Nov 2026), step 2: collect every document we hold for the group-A units that 295 newly scored (nntp / usenet3
ingest shards) plus the verifier text store rows of every venue for the same keys.  Read-only; private individuals: public posts only, no attempt to find out
who is behind a key; a second key is collected only where our own data already links it (295 overlap_pairs shared documents, named.json persons).
Shard rule: both ingests write an author to shard crc32(author) % 64 (168 / 140 shard_of), so only those shards are read.
Targets: keys in ~/satoshis_ssd/dd296a/keys.private.json ('nntp', 'mail'): L-136 display-name key + its overlap mail key (16 of 16 documents shared);
  L-686 its one mail key (no overlap row); L-564 the nntp person member (not in the v86 ordering) + both mail members.
Output (box): ~/satoshis_ssd/dd296a/raw/<key>.jsonl (rows: src, ym, group (nntp only), text) and collect_summary.private.json.
usage: python 296a_collect.py"""
import collections, glob, gzip, json, os, re, zlib
from multiprocessing import Pool
from pathlib import Path

SSD = Path(os.path.expanduser("~/satoshis_ssd")); OUT = SSD / "dd296a"; RAW = OUT / "raw"; RAW.mkdir(parents=True, exist_ok=True)
STORE = Path("/mnt/usb/satoshis_data/claude_ml/store")
KEYS = json.load(open(os.path.expanduser("~/satoshis_ssd/dd296a/keys.private.json")))   # real keys only in the .private file (copy: research_notes/Top20 deep dive v86/A_keys.private.json)
NNTP = KEYS["nntp"]; MAIL = KEYS["mail"]
sh = lambda a: zlib.crc32(a.encode("utf-8", "replace")) % 64
slug = lambda a: re.sub(r"[^a-z0-9]+", "_", a.lower()).strip("_")


def scan(job):
    src, f, keys = job; keys = set(keys); out = []
    pre = [json.dumps(k).encode() for k in keys]
    with gzip.open(f, "rb") as fh:
        for l in fh:
            if not l.startswith(b'["') or not any(l.startswith(b"[" + p + b",") for p in pre): continue
            try: r = json.loads(l)
            except Exception: continue
            if r[0] in keys: out.append({"key": r[0], "src": src, "ym": r[1], "group": r[3] if len(r) > 3 else None, "text": r[2]})
    return out


def store_rows():
    """verifier text store rows (base venues; part index = shard) whose author is a target key; docs are the store's sampled documents (CAP 40k)"""
    import pyarrow.parquet as pq, pyarrow.compute as pc, pyarrow as pa
    keys = NNTP + MAIL; out = []
    for v in ("usenet", "usenet2", "lists", "lists2", "crypto", "so"):
        for i in sorted({sh(a) for a in keys}):
            f = STORE / v / f"part-{i:02d}.parquet"
            if not f.exists(): continue
            t = pq.read_table(f); s = t.filter(pc.is_in(t["author"], value_set=pa.array(keys)))
            for r in s.to_pylist():
                for d in r["docs"]: out.append({"key": r["author"], "src": f"store:{v}:era{r['era']}", "ym": f"{r['ym_min']}-{r['ym_max']}", "group": None, "text": d})
    return out


def main():
    jobs = []
    for i in sorted({sh(a) for a in NNTP}):
        ks = [a for a in NNTP if sh(a) == i]
        jobs += [("nntp", f, ks) for f in sorted(glob.glob(str(SSD / f"store_tmp/nntp/shard-{i:02d}-*.jsonl.gz")))]
    for i in sorted({sh(a) for a in MAIL}):
        ks = [a for a in MAIL if sh(a) == i]
        jobs += [("usenet3", f, ks) for f in sorted(glob.glob(str(SSD / f"store_tmp/usenet3/shard-{i:02d}*.jsonl.gz")))]
    print(len(jobs), "shard files", flush=True)
    rows = []
    with Pool(6) as p:
        for r in p.imap_unordered(scan, jobs): rows += r
    try: rows += store_rows()
    except Exception as e: print("store scan failed:", e, flush=True)
    by = collections.defaultdict(list)
    for r in rows: by[r["key"]].append(r)
    summ = {}
    for k, rs in by.items():
        rs.sort(key=lambda r: (str(r["ym"]), r["src"]))
        with open(RAW / f"{slug(k)}.jsonl", "w") as fh:
            for r in rs: fh.write(json.dumps(r) + "\n")
        yr = collections.Counter(); wy = collections.Counter(); src = collections.Counter(); grp = collections.Counter(); mon = collections.Counter()
        for r in rs:
            y = str(r["ym"])[:4]; yr[y] += 1; wy[y] += len(r["text"].split()); src[r["src"]] += 1; mon[str(r["ym"])] += 1
            if r["group"]: grp[r["group"]] += 1
        summ[k] = {"docs": len(rs), "words": sum(wy.values()), "by_year_docs": dict(sorted(yr.items())), "by_year_words": dict(sorted(wy.items())),
                   "by_month_docs": dict(sorted(mon.items())), "sources": dict(src), "groups": dict(grp.most_common(40))}
        print(k, summ[k]["docs"], summ[k]["words"], dict(src), dict(sorted(yr.items())), flush=True)
    json.dump(summ, open(OUT / "collect_summary.private.json", "w"), indent=1)


if __name__ == "__main__":
    main()
