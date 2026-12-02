"""Crawl archived BritishExpats.com (2003-2009) from the Wayback Machine, respecting archive.org's rate limit.
The live site is behind a Cloudflare challenge (not bypassed).  ONE request every DELAY seconds (default 5 s,
~12/min), exponential backoff on errors, every result flushed immediately (resumable).

Stage A  (forums):  CDX-list archived forumdisplay pages of the target forums, fetch them, collect thread ids+titles
                    -> corpus/bx_forum/forum_threads.jsonl
Stage B  (threads): fetch archived pages of those threads (ids from stage A that exist in thread_cdx.json)
                    -> corpus/bx_forum/posts.jsonl.gz-style append file posts.jsonl ; done_threads.txt
usage: 38_bx_wayback_crawl.py A|B"""
import html, json, os, re, sys, time, urllib.request, urllib.error, urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "corpus/bx_forum"
UA = {"User-Agent": "satoshi-research/1.0 (public-archive research; <=12 req/min)"}
DELAY = float(os.environ.get("DELAY", "5"))
# USA, US immigration, marriage visas, living&moving abroad, IT, working abroad, by profession, job offers, meet-ups, trailer park
TARGET_F = [57, 34, 35, 53, 78, 71, 73, 82, 112, 96]
_last = [0.0]


def get(url, tries=14):
    for i in range(tries):
        wait = _last[0] + DELAY - time.time()
        if wait > 0: time.sleep(wait)
        _last[0] = time.time()
        try:
            t = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read().decode("latin-1", "replace")
            if "Internet Archive: Temporarily Offline" in t[:400]: raise IOError("IA offline")
            return t
        except urllib.error.HTTPError as e:
            if e.code in (404, 403, 410): return None
            time.sleep(min(900, 30 * 2 ** i))
        except Exception:
            time.sleep(min(900, 30 * 2 ** i))
    raise SystemExit(f'giving up on {url}')


def stage_a():
    outp = D / "forum_threads.jsonl"
    seen_pages = set()
    if outp.exists():
        for l in open(outp): seen_pages.add(json.loads(l)["src"])
    for f in TARGET_F:
        cdx = get(f"https://web.archive.org/cdx/search/cdx?url=britishexpats.com/forum/forumdisplay.php*&from=2003&to=2009"
                  f"&filter=statuscode:200&filter=original:" + urllib.parse.quote(f".*[?&]f={f}(&.*)?$", safe="") + "&fl=timestamp,original&collapse=urlkey")
        rows = [l.split(" ", 1) for l in (cdx or "").splitlines() if " " in l]
        print(f"forum {f}: {len(rows)} archived listing pages", flush=True)
        for ts, orig in rows:
            if orig in seen_pages: continue
            h = get(f"https://web.archive.org/web/{ts}id_/{orig}")
            th = []
            if h:
                for m in re.finditer(r'showthread\.php\?[^"\']*?t=(\d+)[^"\']*"[^>]*id="thread_title_\d+"[^>]*>(.*?)</a>', h, re.S):
                    th.append([int(m.group(1)), html.unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip()])
                if not th:
                    for m in re.finditer(r'showthread\.php\?[^"\']*?t=(\d+)[^"\']*"[^>]*>([^<]{3,120})</a>', h):
                        th.append([int(m.group(1)), html.unescape(m.group(2)).strip()])
            with open(outp, "a") as fo: fo.write(json.dumps({"f": f, "src": orig, "ts": ts, "threads": th}) + "\n")
            seen_pages.add(orig)


def stage_b():
    sys.path.insert(0, str(Path(__file__).parent))
    T = json.load(open(D / "thread_cdx.json"))
    want = {}
    for l in open(D / "forum_threads.jsonl"):
        r = json.loads(l)
        for tid, title in r["threads"]: want.setdefault(str(tid), (r["f"], title))
    done = set((D / "done_threads.txt").read_text().split()) if (D / "done_threads.txt").exists() else set()
    items = [(t, p, v) for t in want if t in T for p, v in T[t].items() if f"{t}:{p}" not in done]
    print("target threads:", len(want), " archived:", sum(t in T for t in want), " pages to fetch:", len(items), flush=True)
    from importlib import util
    spec = util.spec_from_file_location("p", Path(__file__).parent / "38b_bx_parse.py"); P = util.module_from_spec(spec); spec.loader.exec_module(P)
    n = 0; t0 = time.time()
    with open(D / "posts.jsonl", "a") as fo, open(D / "done_threads.txt", "a") as fd:
        for t, p, (ts, orig) in items:
            h = get(f"https://web.archive.org/web/{ts}id_/{orig}")
            for r in (P.parse(h, int(t), int(p)) if h else []):
                r["target_forum"] = want[t][0]; fo.write(json.dumps(r) + "\n")
            fo.flush(); fd.write(f"{t}:{p}\n"); fd.flush(); n += 1
            if n % 100 == 0: print(f"{n}/{len(items)} {n/(time.time()-t0)*60:.1f}/min", flush=True)


if __name__ == "__main__":
    stage_a() if sys.argv[1] == "A" else stage_b()
