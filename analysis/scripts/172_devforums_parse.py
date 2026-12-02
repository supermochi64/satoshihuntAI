"""Parse the Wayback captures of corpus/wayback/devforums (153 list mode) into comment rows for 171.
  The Old New Thing (blogs.msdn.com/oldnewthing, 2003-2008): <div class="comment"> ... commentssubhead "DATE by NAME" ... commentsbody
  Joel on Software forums (discuss.joelonsoftware.com, discuss.fogcreek.com): added when those captures arrive (route jos / josold)
usage: python 172_devforums_parse.py   -> corpus/population/devforums/{oldnewthing,jos,josold}.jsonl  rows {post, author, date, text}"""
import html, json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; SRC = ROOT / "corpus/wayback/devforums"; OUT = ROOT / "corpus/population/devforums"; OUT.mkdir(parents=True, exist_ok=True)


def text(h):
    h = re.sub(r"(?i)<br\s*/?>|</p>", "\n", h); return html.unescape(re.sub(r"<[^>]+>", "", h)).strip()


if __name__ == "__main__":
    W = {r: open(OUT / f"{n}.jsonl", "w") for r, n in (("ont", "oldnewthing"), ("jos", "jos"), ("josold", "josold"))}; cnt = dict.fromkeys(W, 0); pages = dict.fromkeys(W, 0)
    for l in open(SRC / "manifest.jsonl"):
        m = json.loads(l); r = m.get("route"); f = SRC / "payloads" / m["key"]
        if r not in W or not f.exists(): continue
        h = f.read_bytes().decode("utf-8", "replace"); pages[r] += 1
        if r == "ont":
            for blk in h.split('<div class="comment">')[1:]:
                hd = re.search(r'(?s)class="commentssubhead">(.*?)</div>', blk); bd = re.search(r'(?s)class="commentsbody">(.*?)</div>', blk)
                if not hd or not bd: continue
                s = text(hd.group(1)); mm = re.match(r"(?s)(.*?\b(?:AM|PM))\s+by\s+(.*)$", s)
                if mm: W[r].write(json.dumps({"post": m["original"], "author": mm.group(2).strip(), "date": mm.group(1).strip(), "text": text(bd.group(1))}) + "\n"); cnt[r] += 1
        else:
            # discussion pages: each post is a block with the body followed by the author line and date ("Name\nDay, Month DD, YYYY")
            for body, who, when in re.findall(r'(?s)<div class="discussBody">(.*?)</div>\s*<div class="discussSign">\s*(.*?)<br\s*/?>\s*(.*?)</div>', h):
                W[r].write(json.dumps({"post": m["original"], "author": text(who), "date": text(when), "text": text(body)}) + "\n"); cnt[r] += 1
    print("pages", pages, "comments", cnt)
