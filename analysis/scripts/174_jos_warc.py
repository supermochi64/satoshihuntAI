"""Joel on Software discussion groups (joel, biz, design, dotnet, interview; 2004-2012) from the public archive.org item
warc_discuss_joelonsoftware_com_20160513 (collection warczone, 75 GB of WARC).  Only the thread pages are needed (49,433 records, 0.5 GB compressed), so each
record is read with one HTTP range request at the offset the item's own CDX index gives; nothing else of the 75 GB is downloaded.  Replaces the Wayback route.
usage (box): python 174_jos_warc.py [WORKERS]   -> corpus/population/devforums/jos_warc.jsonl  rows {group, thread, post, author, date, text};  resumable (done.txt)
prerequisite: satoshis_ssd/jos/sel.cdx  (CDX lines of default.asp?<group>.N.N.N with status 200)"""
import gzip, html, json, os, re, sys, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
W = Path(os.environ.get("JOS_WORK", os.path.expanduser("~/satoshis_ssd/jos")))
OUT = Path(os.environ.get("JOS_OUT", str(ROOT / "corpus/population/devforums")))
OUT.mkdir(parents=True, exist_ok=True)
POST = re.compile(r'<a name="discussTopic(\d+)"></a>.*?<div class="discussBody[A-Za-z]*">(.*?)</div>\s*<div class="discussSign">(.*?)<div class="clear">', re.S)
MON = {m: i + 1 for i, m in enumerate("January February March April May June July August September October November December".split())}


def text(h):
    h = re.sub(r"<br\s*/?>", "\n", h); h = re.sub(r"<[^>]+>", " ", h); return re.sub(r"[ \t\xa0]+", " ", html.unescape(h)).strip()


def fetch(l):
    c = l.split(); off, ln, f, url = int(c[-2]), int(c[-3]), c[-1], c[2]
    for k in range(4):
        try:
            b = urllib.request.urlopen(urllib.request.Request("https://archive.org/download/" + f, headers={"User-Agent": "satoshi-research/1.0", "Range": f"bytes={off}-{off + ln - 1}"}), timeout=120).read(); break
        except urllib.error.HTTPError as e:
            if e.code in (403, 429, 503): return url, None, e.code
            time.sleep(5)
        except Exception: time.sleep(10)
    else: return url, None, 0
    try: h = gzip.decompress(b).decode("utf-8", "replace")
    except Exception: return url, [], 0
    g, _, th = url.split("?")[-1].split(".")[:3]; rows = []
    for pid, body, sign in POST.findall(h):
        a = text(re.split(r"<br", sign, maxsplit=1)[0]); d = re.search(r"(\w+) (\d{1,2}), (\d{4})", sign); date = f"{d.group(3)}-{MON.get(d.group(1), 0):02d}-{int(d.group(2)):02d}" if d else ""
        rows.append({"group": g, "thread": th, "post": pid, "author": a, "date": date, "text": text(body)})
    return url, rows, 0


if __name__ == "__main__":
    nw = int(sys.argv[1]) if len(sys.argv) > 1 else 4; dn = OUT / "jos_warc_done.txt"; done = set(open(dn).read().split()) if dn.exists() else set()
    best = {}                                                                   # one capture per topic: the one with the largest reply count in its URL
    for l in open(W / "sel.cdx"):
        u = l.split()[2]; p = u.split("?")[-1].split(".")
        if len(p) < 4 or not p[3].isdigit(): continue
        k = (p[0], p[2])
        if k not in best or int(p[3]) > best[k][0]: best[k] = (int(p[3]), l)
    todo = [v[1] for v in best.values() if v[1].split()[2] not in done]; print("topics", len(best), "| to fetch", len(todo), flush=True); n = 0; posts = 0; stop = threading.Event()
    def job(l): return (None, None, -1) if stop.is_set() else fetch(l)
    with open(OUT / "jos_warc.jsonl", "a") as fo, open(dn, "a") as fd, ThreadPoolExecutor(nw) as ex:
        for url, rows, code in ex.map(job, todo):
            if code == -1: continue
            if rows is None:
                if code: print("STOP on HTTP", code, url, flush=True); stop.set()
                continue
            for r in rows: fo.write(json.dumps(r, ensure_ascii=False) + "\n")
            fd.write(url + "\n"); n += 1; posts += len(rows)
            if n % 500 == 0: fo.flush(); fd.flush(); print(n, "pages", posts, "posts", flush=True)
    print("jos pages", n, "posts", posts, flush=True)
