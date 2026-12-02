#!/usr/bin/env python3
"""Server Fault and Super User (public Stack Exchange data dumps, publisher-hash-verified by 244) as text-store venues `sf` and `su` for the writer verifier.

Same treatment as venue `so` in 140_text_store.py: every post body (questions and answers) and every comment dated before 2011-01-01 becomes one document of
author `sf:<site user id>` / `su:<site user id>`; post HTML goes through 140.so_text (code blocks and block quotes removed, tags dropped, list items as '* ')
and 140.clean (quoted lines, signatures); comments are plain text and go through 140.clean only.  Bitcoin-topic documents and documents < 60 characters are
dropped exactly as 140's Out.add does.  Then 140's finalize (de-duplication, repeated paragraphs, eras, 40k-word cap, >= 800 words) writes the store.
The 7z archives are streamed (`7z x -so`); nothing expanded is written.  Only public numeric user ids are kept; no profile fields.

  ingest SITE   SITE = serverfault | superuser   (posts and comments; shards under $STORE_TMP/<venue>/)
  finalize VENUE                                   (140 finalize for sf / su -> /mnt/usb/satoshis_data/claude_ml/store/<venue>/)
  links                                            (site user id -> network account id for sf, su and so, from the users label exports; used only to
                                                    build cross-site same-person calibration pairs in 253; written to the SSD, never to the repo)
usage: STORE_TMP=~/satoshis_ssd/store_tmp python 251_se_ingest.py ingest serverfault
"""
import gzip, importlib.util, json, os, subprocess, sys, time, xml.etree.ElementTree as ET
import multiprocessing as mp
from pathlib import Path

HERE = Path(__file__).resolve().parent
sp = importlib.util.spec_from_file_location("t140", HERE / "140_text_store.py"); T = importlib.util.module_from_spec(sp); sys.modules["t140"] = T; sp.loader.exec_module(T)
SE = Path("/mnt/usb/satoshis_data/gap_sources/stackexchange"); VEN = {"serverfault": "sf", "superuser": "su"}; END = "2011-01-01"
LINKS = Path(os.path.expanduser("~/satoshis_ssd/sfsu/account_links.json"))


def member(site, name):
    venue = VEN[site]; d = T.TMP / venue; d.mkdir(parents=True, exist_ok=True); tag = name.split(".")[0].lower()
    if (d / f"done.{tag}").exists(): print(site, name, "already done", flush=True); return
    files = [gzip.open(d / f"shard-{i:02d}.{tag}.part.gz", "wt", compresslevel=3) for i in range(T.NS)]
    pr = subprocess.Popen(["7z", "x", "-so", str(SE / f"{site}.com.7z"), name], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=1 << 22)
    it = ET.iterparse(pr.stdout, events=("start", "end")); _, root = next(it); rows = kept = drop_btc = 0; t0 = time.time(); users = set()
    for ev, el in it:
        if ev != "end" or el.tag != "row": continue
        rows += 1; r = el.attrib; dt = r.get("CreationDate", "")
        if dt and dt < END:
            uid = r.get("OwnerUserId") if tag == "posts" else r.get("UserId")
            if uid and uid != "-1":
                txt = T.clean(T.so_text(r.get("Body") or "")) if tag == "posts" else T.clean(r.get("Text") or "")
                if len(txt) >= 60:
                    if T.SKIP.search(txt): drop_btc += 1
                    else:
                        a = f"{venue}:{uid}"; files[T.shard_of(a)].write(json.dumps([a, int(dt[:4]) * 100 + int(dt[5:7]), txt]) + "\n"); kept += 1; users.add(uid)
        el.clear()
        if rows % 5000 == 0: root.clear()
        if rows % 500000 == 0: print(site, name, "rows", rows, "kept", kept, f"{time.time() - t0:.0f}s", flush=True)
    rc = pr.wait()
    for f in files: f.close()
    if rc: raise SystemExit(f"7z failed {rc}")
    json.dump({"site": site, "member": name, "rows": rows, "kept_docs_pre2011": kept, "dropped_bitcoin_topic": drop_btc, "authors": len(users), "seconds": round(time.time() - t0)}, open(d / f"done.{tag}", "w"))
    print(site, name, "done: rows", rows, "kept", kept, "authors", len(users), flush=True)


def ingest(site):
    ps = [mp.Process(target=member, args=(site, m)) for m in ("Posts.xml", "Comments.xml")]
    for p in ps: p.start()
    for p in ps: p.join()
    d = T.TMP / VEN[site]
    for i in range(T.NS):                                            # concatenated gzip members = one valid gzip shard, as 140 finalize expects
        with open(d / f"shard-{i:02d}.jsonl.gz", "wb") as fo:
            for tag in ("posts", "comments"):
                p = d / f"shard-{i:02d}.{tag}.part.gz"; fo.write(p.read_bytes())
    for i in range(T.NS):
        for tag in ("posts", "comments"): (d / f"shard-{i:02d}.{tag}.part.gz").unlink()
    print("ingest", site, "complete", flush=True)


def finalize(venue):
    t0 = time.time()
    with mp.Pool(int(os.environ.get("NPROC", "6"))) as pool: r = pool.map(T.finalize_shard, [(venue, i) for i in range(T.NS)], chunksize=1)
    print(f"finalize {venue}: authors {sum(a for a, _ in r)}, author-era slots kept {sum(k for _, k in r)}, {time.time() - t0:.0f}s", flush=True)


def links():
    """site user id -> account id (network-wide id published in every site's Users.xml); keys 'sf:<id>', 'su:<id>', 'so:<id>'"""
    out = {}; acc = set()
    for venue, f in (("sf", SE / "serverfault_normalized/users_labels.tsv.gz"), ("su", SE / "superuser_normalized/users_labels.tsv.gz"),
                     ("so", Path("/mnt/usb/satoshis_data/algorithm_data_expansion/stackoverflow_normalized/users_labels.tsv.gz"))):
        n = 0
        with gzip.open(f, "rt", errors="replace") as fh:
            next(fh)
            for l in fh:
                c = l.rstrip("\n").split("\t")
                if len(c) >= 3 and c[2] and c[0] and not c[0].startswith("-") and (venue != "so" or c[2] in acc):      # Stack Overflow: only accounts that also exist on SF / SU
                    out[f"{venue}:{c[0]}"] = c[2]; n += 1
                    if venue != "so": acc.add(c[2])
        print(venue, "users with an account id", n, flush=True)
    LINKS.parent.mkdir(parents=True, exist_ok=True); json.dump(out, open(LINKS, "w"))


if __name__ == "__main__":
    m = sys.argv[1]
    if m == "ingest": ingest(sys.argv[2])
    elif m == "finalize": finalize(sys.argv[2])
    elif m == "links": links()
