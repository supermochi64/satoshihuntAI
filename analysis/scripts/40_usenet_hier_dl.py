"""Stream-download Giganews Usenet mbox.gz files for the items in corpus/usenet/hier_plan.json from archive.org,
keeping only messages dated 2000-2010 (saves disk).  Output: corpus/usenet/raw_hier/<file>.mbox.gz (filtered).
Resumable (done list), 2 workers, each file streamed (constant memory)."""
import gzip, json, re, sys, time, urllib.request, zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "corpus/usenet/raw_hier"; OUT.mkdir(parents=True, exist_ok=True)
DONE = OUT / "done.txt"
UA = {"User-Agent": "satoshi-research/1.0 (public-archive research)"}
YR = re.compile(rb"^Date:.*?\b((?:19|20)\d\d)\b", re.I | re.M)


def files_of(item):
    for i in range(5):
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(f"https://archive.org/metadata/{item}", headers=UA), timeout=120))
            return [f["name"] for f in d.get("files", []) if f["name"].endswith(".mbox.gz")]
        except Exception: time.sleep(20 * (i + 1))
    return []


def fetch(item, name):
    url = f"https://archive.org/download/{item}/{urllib.request.quote(name)}"
    tmp = OUT / (name + ".part"); kept = tot = 0
    for i in range(5):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300)
            dec = zlib.decompressobj(16 + zlib.MAX_WBITS); buf = b""; cur = []
            with gzip.open(tmp, "wb", compresslevel=6) as fo:
                def flush(msg):
                    nonlocal kept, tot
                    if not msg: return
                    tot += 1
                    m = YR.search(msg[:4000])
                    if m and 2000 <= int(m.group(1)) <= 2010: fo.write(msg); kept += 1
                while True:
                    blk = r.read(1 << 20)
                    if not blk: break
                    buf += dec.decompress(blk)
                    while dec.unused_data:                      # multi-member gzip: restart on next member
                        rest = dec.unused_data; dec = zlib.decompressobj(16 + zlib.MAX_WBITS); buf += dec.decompress(rest)
                    lines = buf.split(b"\n"); buf = lines.pop()
                    for l in lines:
                        if l.startswith(b"From ") and cur: flush(b"\n".join(cur) + b"\n"); cur = []
                        cur.append(l)
                buf += dec.flush()
                if buf: cur.append(buf)
                flush(b"\n".join(cur) + b"\n")
            if kept: tmp.rename(OUT / name)
            else: tmp.unlink()
            return name, kept, tot
        except Exception as e:
            err = e; time.sleep(30 * (i + 1))
    if tmp.exists(): tmp.unlink()
    return name, -1, str(err)


if __name__ == "__main__":
    plan = json.load(open(ROOT / "corpus/usenet/hier_plan.json"))
    done = set(DONE.read_text().split()) if DONE.exists() else set()
    jobs = []
    for item, _ in plan:
        for n in files_of(item):
            if n not in done: jobs.append((item, n))
        time.sleep(1)
    print("files to fetch:", len(jobs), flush=True)
    with ThreadPoolExecutor(2) as ex, open(DONE, "a") as fd:
        for name, kept, tot in ex.map(lambda j: fetch(*j), jobs):
            print(name, kept, tot, flush=True)
            if kept >= 0: fd.write(name + "\n"); fd.flush()
