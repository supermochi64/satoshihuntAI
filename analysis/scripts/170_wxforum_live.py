"""wxWidgets Discussion Forum (forums.wxwidgets.org, phpBB, opened 2004): the user forum of the GUI toolkit Bitcoin v0.1 is written with.  Public topic pages,
topic ids are chronological (t=20000 is June 2008, t=28000 June 2010), one request per 2 s, stops on 403/429 or five failures in a row.
Each post is stored with its prose and its code blocks separately, so both the habit screen (163) and the naming-dialect counts (164) can be applied per member.
usage: python 170_wxforum_live.py [FIRST LAST]   -> corpus/population/wxforum_live/posts.jsonl  rows {t, forum, title, p, author, date, text, code}   (resumable)"""
import html, json, re, sys, time, urllib.error, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "corpus/population/wxforum_live"; OUT.mkdir(parents=True, exist_ok=True); UA = {"User-Agent": "satoshi-research/1.0"}; fails = 0


def get(u):
    global fails
    time.sleep(2.0)
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read().decode("utf-8", "replace"); fails = 0; return r
    except urllib.error.HTTPError as e:
        if e.code in (403, 429, 503): print("STOP on HTTP", e.code, u, flush=True); sys.exit(2)
        return ""
    except Exception as e:
        fails += 1
        if fails >= 5: print("STOP after five failures", repr(e)[:80], flush=True); sys.exit(3)
        time.sleep(30); return None


def strip(h):
    h = re.sub(r"(?i)<br\s*/?>", "\n", h); return html.unescape(re.sub(r"<[^>]+>", "", h)).strip()


def posts(h, t, forum, title):
    out = []
    for pid, blk in re.findall(r'(?s)<div id="p(\d+)" class="post (.*?)<div class="back2top"', h):
        au = re.search(r'class="username[^"]*"[^>]*>([^<]+)<', blk); dt = re.search(r'<time datetime="([^"]+)"', blk); c = re.search(r'(?s)<div class="content">(.*)', blk)
        if not c: continue
        body = re.split(r'<div id="sig\d+"|<div class="notice"|<dl class="attachbox"', c.group(1))[0]; code = [strip(x) for x in re.findall(r"(?s)<code[^>]*>(.*?)</code>", body)]
        body = re.sub(r"(?s)<div class=\"codebox\">.*?</code></pre></div>", " ", body); body = re.sub(r"(?s)<blockquote.*?</blockquote>", " ", body)
        out.append({"t": t, "forum": forum, "title": title, "p": int(pid), "author": html.unescape(au.group(1)) if au else "", "date": dt.group(1) if dt else "", "text": strip(body), "code": code})
    return out


if __name__ == "__main__":
    a, b = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (1, 30500); donep = OUT / "done.txt"; done = {int(x) for x in donep.read_text().split()} if donep.exists() else set(); n = 0
    with open(OUT / "posts.jsonl", "a") as fo, open(donep, "a") as fd:
        for t in range(a, b + 1):
            if t in done: continue
            h = None
            while h is None: h = get(f"https://forums.wxwidgets.org/viewtopic.php?t={t}")
            if h and 'class="post ' in h:
                title = re.search(r'<h2 class="topic-title">\s*<a[^>]*>([^<]*)', h); forum = re.findall(r'viewforum\.php\?f=(\d+)', h); title = html.unescape(title.group(1)) if title else ""; forum = int(forum[-1]) if forum else 0; P = posts(h, t, forum, title)
                starts = sorted({int(x) for x in re.findall(rf"viewtopic\.php\?t={t}&amp;[^\"]*start=(\d+)", h)} | {int(x) for x in re.findall(r"[?&;]start=(\d+)", h)})
                for s in range(15, (max(starts) if starts else 0) + 1, 15):
                    h2 = None
                    while h2 is None: h2 = get(f"https://forums.wxwidgets.org/viewtopic.php?t={t}&start={s}")
                    P += posts(h2, t, forum, title)
                seen = set()
                for p in P:
                    if p["p"] not in seen: seen.add(p["p"]); fo.write(json.dumps(p) + "\n"); n += 1
                fo.flush()
            fd.write(f"{t}\n"); fd.flush()
            if t % 200 == 0: print("topic", t, "posts", n, flush=True)
    print("finished", n, flush=True)
