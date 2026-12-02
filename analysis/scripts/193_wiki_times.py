"""English Wikipedia edit times Jan 2009 - Oct 2010 for the timing screen (180): a population of exact UTC timestamps never screened.
Source: the public "MediaWiki history" dumps (dumps.wikimedia.org/other/mediawiki_history/<snapshot>/enwiki/<snapshot>.enwiki.YYYY-MM.tsv.bz2, about 0.6 GB a month),
streamed and decompressed on the fly; nothing but (editor name or IP, time) is kept, plus the titles of edits to pages on his subjects (for reading later).
Bots are dropped.  Editors are keyed by user name; unregistered editors by IP address ("ip:" prefix).  Two streams at most (shared public server).
usage: PYTHONPATH=<libs> python 193_wiki_times.py probe            (prints the columns of one row, to check the layout)
       PYTHONPATH=<libs> python 193_wiki_times.py scan [WORKERS<=2] -> satoshis_ssd/timing_cache/wiki_parts/<YYYY-MM>.npz and topics_<YYYY-MM>.jsonl
       PYTHONPATH=<libs> python 193_wiki_times.py combine           -> satoshis_ssd/timing_cache/wiki.npz (A, T, names) as 180 reads it"""
import bz2, calendar, json, multiprocessing as mp, os, re, sys, time, urllib.request
from pathlib import Path
import numpy as np
SNAP = os.environ.get("WIKI_SNAP", "2026-10"); URL = "https://dumps.wikimedia.org/other/mediawiki_history/%s/enwiki/%s.enwiki.%s.tsv.bz2"
CACHE = Path(__import__('os').path.expanduser('~') + "/satoshis_ssd/timing_cache"); PARTS = CACHE / "wiki_parts"; MONTHS = [f"{y}-{m:02d}" for y in (2009, 2010) for m in range(1, 13) if (y, m) <= (2010, 10)]
C_ENT, C_TYPE, C_TS, C_USER, C_BOT1, C_BOT2, C_ANON, C_TITLE, C_NS = 2, 3, 4, 9, 14, 15, 19, 30, 33          # 0-based; checked with `probe`
TOPIC = re.compile(r"bitcoin|crypto|hashcash|proof.of.work|digital.(?:cash|currency|gold|signature)|e-?gold|timestamp|merkle|hash.(?:function|tree|chain)|peer.to.peer|gnutella|byzantine|double.spending|electronic.(?:money|cash)|elliptic.curve|sha-?(?:1|2|256)|b-money|bit.gold|micropayment|ecash|liberty.reserve|austrian.school|fractional.reserve|wxwidgets|berkeley.db|openssl|poker", re.I)


def stream(mon):
    req = urllib.request.Request(URL % (SNAP, SNAP, mon), headers={"User-Agent": "satoshi-research/1.0"}); d = bz2.BZ2Decompressor(); buf = b""
    with urllib.request.urlopen(req, timeout=120) as r:
        while True:
            c = r.read(1 << 20)
            if not c: break
            while c:
                buf += d.decompress(c); c = b""
                if d.eof: c = d.unused_data; d = bz2.BZ2Decompressor()                  # multi-stream bz2
            *ls, buf = buf.split(b"\n")
            for l in ls: yield l
    if buf: yield buf


def one(mon):
    out = PARTS / f"{mon}.npz"
    if out.exists(): return mon, -1
    err = ""
    for attempt in range(3):
        try:
            if attempt: time.sleep(180 * attempt)
            ids = {}; A = []; T = []; top = []; n = 0
            for l in stream(mon):
                f = l.split(b"\t")
                if len(f) <= C_NS or f[C_ENT] != b"revision" or f[C_TYPE] != b"create" or f[C_BOT1] or f[C_BOT2]: continue
                u = f[C_USER].decode("utf-8", "replace"); ts = f[C_TS]
                if not u or len(ts) < 19: continue
                try: t = calendar.timegm((int(ts[0:4]), int(ts[5:7]), int(ts[8:10]), int(ts[11:13]), int(ts[14:16]), int(ts[17:19])))
                except Exception: continue
                if f[C_ANON] == b"true": u = "ip:" + u
                A.append(ids.setdefault(u, len(ids))); T.append(t); n += 1
                if TOPIC.search(f[C_TITLE].decode("utf-8", "replace")): top.append([u, t, f[C_TITLE].decode("utf-8", "replace"), f[C_NS].decode()])
            np.savez(out, A=np.array(A, np.int32), T=np.array(T, np.int64), names=np.array(list(ids), dtype=object)); open(PARTS / f"topics_{mon}.jsonl", "w").write("".join(json.dumps(x) + "\n" for x in top)); return mon, n
        except Exception as e: err = repr(e)[:200]
    return mon, err


if __name__ == "__main__":
    if sys.argv[1] == "probe":
        for i, l in enumerate(stream("2009-01")):
            f = l.split(b"\t")
            if len(f) > 20 and f[C_ENT] == b"revision":
                print(len(f), "columns"); [print(j, repr(x[:60])) for j, x in enumerate(f) if x][:60]; break
            if i > 200000: print("no revision row in the first 200000 lines; columns of line 0:", [x[:20] for x in f][:12]); break
        sys.exit()
    if sys.argv[1] == "scan":
        PARTS.mkdir(parents=True, exist_ok=True)
        with mp.Pool(min(int(sys.argv[2]) if len(sys.argv) > 2 else 2, 2)) as pool:
            for k, (mon, r) in enumerate(pool.imap_unordered(one, MONTHS)): print(f"{mon}: {r} ({k + 1}/{len(MONTHS)})", flush=True)
        sys.exit()
    miss = [m for m in MONTHS if not (PARTS / f"{m}.npz").exists()]
    if miss: sys.exit(f"missing months: {miss}")
    ids = {}; A = []; T = []
    for m in MONTHS:
        z = np.load(PARTS / f"{m}.npz", allow_pickle=True); mp_ = np.array([ids.setdefault(x, len(ids)) for x in z["names"]], np.int32); A.append(mp_[z["A"]]); T.append(z["T"])
    A = np.concatenate(A); T = np.concatenate(T); names = np.array(list(ids), dtype=object); np.savez(CACHE / "wiki.npz", A=A, T=T, names=names)
    c = np.bincount(A, minlength=len(names)); print(f"edits {len(A)} | editors {len(names)} | with >= 100 edits {int((c >= 100).sum())} | unregistered (ip) among those {int(sum(1 for i in np.flatnonzero(c >= 100) if names[i].startswith('ip:')))}")
