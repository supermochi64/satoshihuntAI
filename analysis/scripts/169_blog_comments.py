"""Comment sections of the blogs Satoshi's readers read, before Nov 2008 (public pages, one request per 1.5 s, stops on 403/429).
  schneier [FROM_YM TO_YM]   Schneier on Security (cryptography and security readership; blog opened Oct 2004): monthly archive pages -> posts -> comments
  blogger HOST               a Blogspot blog through its public comment feed (e.g. unenumerated.blogspot.com: bit gold 2005/2008, Nick Szabo's readers)
-> corpus/population/blog_comments/<name>.jsonl  rows {post, author, date, text}   (resumable: fetched post URLs in <name>.done.txt)"""
import html, json, re, sys, time, urllib.error, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "corpus/population/blog_comments"; OUT.mkdir(parents=True, exist_ok=True); UA = {"User-Agent": "satoshi-research/1.0"}; bad = 0


def get(u):
    global bad
    for attempt in range(3):
        try:
            time.sleep(1.5); r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read().decode("utf-8", "replace"); bad = 0; return r
        except urllib.error.HTTPError as e:
            if e.code in (403, 429): print("STOP on HTTP", e.code, u, flush=True); sys.exit(2)
            if e.code == 404: return ""
        except Exception: time.sleep(10)
    bad += 1
    if bad >= 5: print("STOP: five failures in a row", flush=True); sys.exit(3)
    return ""


def text(h):
    h = re.sub(r"(?is)<blockquote.*?</blockquote>", " ", h); h = re.sub(r"(?i)<br\s*/?>|</p>", "\n", h); return html.unescape(re.sub(r"<[^>]+>", "", h)).strip()


if __name__ == "__main__":
    if sys.argv[1] == "schneier":
        a, b = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (200410, 200812); outp = OUT / "schneier.jsonl"; donep = OUT / "schneier.done.txt"; done = set(donep.read_text().split()) if donep.exists() else set(); ym = a
        with open(outp, "a") as fo, open(donep, "a") as fd:
            while ym <= b:
                y, m = divmod(ym, 100); posts = []; page = 1
                while True:
                    h = get(f"https://www.schneier.com/blog/archives/{y}/{m:02d}/" + (f"page/{page}/" if page > 1 else "")); ps = re.findall(rf"https://www\.schneier\.com/blog/archives/{y}/{m:02d}/[a-z0-9_\-]+\.html", h); new = [p for p in dict.fromkeys(ps) if p not in posts]
                    if not new: break
                    posts += new; page += 1
                n = 0
                for p in posts:
                    if p in done: continue
                    cp = 1; seen = set()
                    while True:
                        h = get(p + (f"/comment-page-{cp}/" if cp > 1 else ""))
                        for cid, blk in re.findall(r'(?s)<article class="comment[^"]*" id="comment-(\d+)">(.*?)</article>', h):
                            if cid in seen: continue
                            seen.add(cid); au = re.search(r'(?s)<span class="commenter">(.*?)</span>', blk); dt = re.search(r'#comment-\d+">\s*([^<]+?)\s*</a>', blk); body = blk.split("</p>", 1)[1] if "</p>" in blk else ""
                            fo.write(json.dumps({"post": p, "id": cid, "author": text(au.group(1)) if au else "", "date": dt.group(1) if dt else "", "text": text(body)}) + "\n"); n += 1
                        nxt = re.findall(r"/comment-page-(\d+)/", h); cp += 1
                        if not nxt or cp > max(map(int, nxt)): break
                    fd.write(p + "\n"); fd.flush(); fo.flush()
                print(ym, "posts", len(posts), "new comments", n, flush=True); ym = ym + 1 if m < 12 else (y + 1) * 100 + 1
    elif sys.argv[1] == "fc":                                                        # Financial Cryptography (Ian Grigg et al.), Movable Type, entries numbered from 1; e-mail links of commenters are not stored
        a, b = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (1, 1125); outp = OUT / "financialcryptography.jsonl"; have = {json.loads(l)["post"] for l in open(outp)} if outp.exists() else set(); n = 0
        with open(outp, "a") as fo:
            for i in range(a, b + 1):
                u = f"https://financialcryptography.com/mt/archives/{i:06d}.html"
                if u in have: continue
                h = get(u); pd = re.search(r'class="posted">Posted by (\S+) at ([^<\n]+)', h); fo.write(json.dumps({"post": u, "author": "POST:" + (pd.group(1) if pd else ""), "date": pd.group(2).strip() if pd else "", "text": ""}) + "\n")
                for body, au, dt in re.findall(r'(?s)<div class="comments-body">(.*?)<span class="comments-post">Posted by:\s*(.*?)\s+at\s+([^<]+)</span>', h):
                    fo.write(json.dumps({"post": u, "author": text(au), "date": dt.strip(), "text": text(body)}) + "\n"); n += 1
                fo.flush()
                if i % 50 == 0: print(i, "comments so far", n, flush=True)
        print("fc comments", n)
    elif sys.argv[1] == "citp":                                                      # Freedom to Tinker (Princeton CITP; security and policy readers), WordPress block theme
        a, b = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (200208, 200812); outp = OUT / "freedom_to_tinker.jsonl"; donep = OUT / "freedom_to_tinker.done.txt"; done = set(donep.read_text().split()) if donep.exists() else set(); ym = a
        with open(outp, "a") as fo, open(donep, "a") as fd:
            while ym <= b:
                y, m = divmod(ym, 100); posts = []; page = 1
                while True:
                    h = get(f"https://blog.citp.princeton.edu/{y}/{m:02d}/" + (f"page/{page}/" if page > 1 else "")); new = [p for p in dict.fromkeys(re.findall(rf"https://blog\.citp\.princeton\.edu/{y}/{m:02d}/\d+/[a-z0-9\-]+/", h)) if p not in posts]
                    if not new: break
                    posts += new; page += 1
                n = 0
                for p in posts:
                    if p in done: continue
                    h = get(p)
                    for blk in re.split(r'<li id="comment-\d+"', h)[1:]:
                        au = re.search(r'(?s)wp-block-comment-author-name">(.*?)</div>', blk); dt = re.search(r'datetime="([^"]+)"', blk); body = re.search(r'(?s)wp-block-comment-content">(.*?)</div>', blk)
                        if body: fo.write(json.dumps({"post": p, "author": text(au.group(1)) if au else "", "date": dt.group(1) if dt else "", "text": text(body.group(1))}) + "\n"); n += 1
                    fd.write(p + "\n"); fd.flush(); fo.flush()
                print(ym, "posts", len(posts), "new comments", n, flush=True); ym = ym + 1 if m < 12 else (y + 1) * 100 + 1
    elif sys.argv[1] == "samizdata":                                                 # Samizdata (British libertarian group blog, since Nov 2001), WordPress; comments inline on the post page
        a, b = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (200111, 200912); outp = OUT / "samizdata.jsonl"; donep = OUT / "samizdata.done.txt"; done = set(donep.read_text().split()) if donep.exists() else set(); ym = a
        with open(outp, "a") as fo, open(donep, "a") as fd:
            while ym <= b:
                y, m = divmod(ym, 100); posts = []; page = 1
                while True:
                    h = get(f"https://www.samizdata.net/{y}/{m:02d}/" + (f"page/{page}/" if page > 1 else "")); new = [q for q in dict.fromkeys(re.findall(rf"https://www\.samizdata\.net/{y}/{m:02d}/[a-z0-9_\-]+/", h)) if q not in posts and "/page/" not in q]
                    if not new: break
                    posts += new; page += 1
                n = 0
                for q in posts:
                    if q in done: continue
                    h = get(q)
                    for blk in re.split(r'<li class="comment[^"]*" id="comment-\d+"', h)[1:]:
                        au = re.search(r'(?s)class="authorname">(.*?)</span>', blk); dt = re.search(r'#comment-\d+">\s*([A-Z][a-z]+ \d{1,2}, \d{4})', blk); body = re.search(r'(?s)commentmetadata">.*?</div>(.*?)</div>\s*</li>', blk)
                        if body: fo.write(json.dumps({"post": q, "author": text(au.group(1)) if au else "", "date": dt.group(1) if dt else "", "text": text(body.group(1))}) + "\n"); n += 1
                    fd.write(q + "\n"); fd.flush(); fo.flush()
                print(ym, "posts", len(posts), "new comments", n, flush=True); ym = ym + 1 if m < 12 else (y + 1) * 100 + 1
    elif sys.argv[1] == "lw":                                                        # Overcoming Bias / early LessWrong comments before 2009 (imported into lesswrong.com; public GraphQL API), newest first
        before = sys.argv[2] if len(sys.argv) > 2 else "2009-01-01"; n = 0
        with open(OUT / "overcomingbias_lw.jsonl", "a") as fo:
            while True:
                time.sleep(2.0); q = json.dumps({"query": '{ comments(input:{terms:{view:"allRecentComments", before:"%s", limit:400}}){ results { _id postedAt postId user{displayName} contents{markdown} } } }' % before}).encode()
                try: rs = json.load(urllib.request.urlopen(urllib.request.Request("https://www.lesswrong.com/graphql", data=q, headers={**UA, "Content-Type": "application/json"}), timeout=120))["data"]["comments"]["results"]
                except urllib.error.HTTPError as e: print("STOP on HTTP", e.code, "at", before, flush=True); break
                if not rs: break
                for r in rs: fo.write(json.dumps({"post": r["postId"], "id": r["_id"], "author": (r.get("user") or {}).get("displayName") or "", "date": r["postedAt"], "text": ((r.get("contents") or {}).get("markdown") or "")}) + "\n"); n += 1
                nb = min(r["postedAt"] for r in rs)
                if nb == before: break
                before = nb; fo.flush(); print(before, n, flush=True)
        print("lw comments", n)
    else:
        host = sys.argv[2]; name = host.split(".")[0]; start = 1; n = 0
        with open(OUT / f"{name}.jsonl", "w") as fo:
            while True:
                d = get(f"https://{host}/feeds/comments/default?alt=json&max-results=200&start-index={start}")
                if not d: break
                es = json.loads(d)["feed"].get("entry", [])
                if not es: break
                for e in es:
                    post = next((l["href"] for l in e.get("link", []) if l.get("rel") == "alternate"), ""); fo.write(json.dumps({"post": post.split("?")[0], "author": e["author"][0]["name"]["$t"], "date": e["published"]["$t"], "text": text(e.get("content", e.get("summary", {})).get("$t", ""))}) + "\n"); n += 1
                start += len(es); print(start - 1, flush=True)
        print(name, "comments", n)
