"""Parse PokerAI phpBB3 (subsilver2 / prosilver) Wayback captures into de-duplicated posts.  (26 Nov 2026)
Reads the manifest and payloads written by 245_wayback_pokerai.py (read only; that job is never touched).
  viewtopic pages -> one record per post: post id, topic id, author, date (board time as printed), own text with quotes removed, code blocks separately
  viewforum pages -> one record per topic title: topic starter, topic creation date (the 'Posted:' tooltip), title text
Output (box drive, never the repo): OUT/posts.jsonl, OUT/parse_summary.json; per-page parse cache ~/satoshis_ssd/pokerai_parse/
usage: python3 255_pokerai_parse.py [SRC_DIR] [OUT_DIR]"""
import collections, gzip, hashlib, html, json, os, re, sys
from datetime import datetime
from pathlib import Path

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else "/mnt/usb/satoshis_data/pokerai_wayback")
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "/mnt/usb/satoshis_data/pokerai_wayback_parsed")
CACHE = Path(os.path.expanduser("~/satoshis_ssd/pokerai_parse"))

DFMT = ("%a %b %d, %Y %I:%M %p", "%b %d, %Y %I:%M %p", "%a %b %d, %Y %H:%M", "%d %b %Y, %H:%M", "%a %d %b %Y %H:%M", "%Y-%m-%d %H:%M")


def pdate(s):
    s = html.unescape(re.sub(r"<[^>]+>", " ", s or "")).replace("\xa0", " ")
    s = re.sub(r"\s+", " ", s).strip(" ,»").strip()
    for f in DFMT:
        try: return datetime.strptime(s, f)
        except ValueError: pass
    m = re.search(r"([A-Z][a-z]{2}) (\d{1,2}), (\d{4})(?: (\d{1,2}):(\d{2}) ?([ap]m))?", s)
    if m:
        try:
            d = datetime.strptime(f"{m.group(1)} {m.group(2)} {m.group(3)}", "%b %d %Y")
            if m.group(4):
                h = int(m.group(4)) % 12 + (12 if m.group(6) == "pm" else 0); d = d.replace(hour=h, minute=int(m.group(5)))
            return d
        except ValueError: pass
    return None


def balanced(h, start, tag="div"):
    """h[start:] begins with <tag ...>; return (inner_start, end_of_closing_tag)."""
    o = h.find(">", start) + 1; depth = 1; i = o
    rx = re.compile(rf"<(/?){tag}\b", re.I)
    for m in rx.finditer(h, o):
        depth += -1 if m.group(1) else 1
        if depth == 0: return o, h.find(">", m.start()) + 1
    return o, len(h)


def cut_blocks(h, open_rx, tag):
    """remove every balanced block whose opening tag matches open_rx; return (rest, [blocks])"""
    out, blocks, i = [], [], 0
    rx = re.compile(open_rx, re.I)
    while True:
        m = rx.search(h, i)
        if not m: out.append(h[i:]); break
        out.append(h[i:m.start()]); s, e = balanced(h, m.start(), tag); blocks.append(h[s:e]); i = e
    return "".join(out), blocks


def text(h):
    h = re.sub(r"<br\s*/?>", "\n", h, flags=re.I); h = re.sub(r"</(p|div|li|tr)>", "\n", h, flags=re.I)
    return html.unescape(re.sub(r"<[^>]+>", "", h)).replace("\xa0", " ").strip()


def split_body(body):
    body, _q1 = cut_blocks(body, r'<div class="quotecontent"', "div")
    body = re.sub(r'<div class="quotetitle">.*?</div>', "", body, flags=re.S)
    body, _q2 = cut_blocks(body, r"<blockquote", "blockquote")
    body, c1 = cut_blocks(body, r'<div class="codecontent"', "div")
    body = re.sub(r'<div class="codetitle">.*?</div>', "", body, flags=re.S)
    body, c2 = cut_blocks(body, r'<dl class="codebox"', "dl")
    code = [text(re.sub(r"<dt>.*?</dt>", "", c, flags=re.S)) for c in c1 + c2]
    return text(body), "\n\n".join(code)


def topic_id(url, h):
    m = re.search(r"[?&]t=(\d+)", url) or re.search(r'viewtopic\.php\?f=\d+&amp;t=(\d+)', h)
    return m.group(1) if m else None


def parse_topic(h, url):
    tid = topic_id(url, h); posts = []
    title = re.search(r'<h2><a [^>]*>(.*?)</a></h2>', h, re.S) or re.search(r'<h2[^>]*>(.*?)</h2>', h, re.S)
    title = text(title.group(1)) if title else ""
    # subsilver2
    anchors = list(re.finditer(r'<a name="p(\d+)"></a>', h))
    for k, m in enumerate(anchors):
        seg = h[m.start(): anchors[k + 1].start() if k + 1 < len(anchors) else len(h)]
        a = re.search(r'class="postauthor"[^>]*>(.*?)</b>', seg, re.S); d = re.search(r"<b>Posted:</b>(.*?)</div>", seg, re.S)
        b = re.search(r'<div class="postbody"', seg)
        if not (a and b): continue
        s, e = balanced(seg, b.start()); own, code = split_body(seg[s:e - 6])
        posts.append({"pid": m.group(1), "author": text(a.group(1)), "date": pdate(d.group(1)) if d else None, "text": own, "code": code})
    if posts: return tid, title, posts, "subsilver2"
    # prosilver
    for m in re.finditer(r'<div id="p(\d+)" class="post', h):
        s, e = balanced(h, m.start()); seg = h[s:e]
        a = re.search(r'<p class="author">(.*?)</p>', seg, re.S)
        c = re.search(r'<div class="content"', seg)
        if not (a and c): continue
        au = re.search(r"<strong>(.*?)</strong>", a.group(1), re.S); dd = a.group(1).split("&raquo;")[-1]
        cs, ce = balanced(seg, c.start()); own, code = split_body(seg[cs:ce - 6])
        posts.append({"pid": m.group(1), "author": text(au.group(1)) if au else "", "date": pdate(dd), "text": own, "code": code})
    return tid, title, posts, "prosilver" if posts else "none"


def parse_forum(h):
    rows = []
    for m in re.finditer(r'<a (?:title="Posted: ([^"]*)" )?href="\./viewtopic\.php\?f=\d+&amp;t=(\d+)[^"]*" class="topictitle">(.*?)</a>', h, re.S):
        seg = h[m.end(): m.end() + 1500]
        a = re.search(r'class="topicauthor">(.*?)</p>', seg, re.S) or re.search(r"by <a [^>]*>(.*?)</a>", seg, re.S)
        rows.append({"tid": m.group(2), "title": text(m.group(3)), "author": text(a.group(1)) if a else "", "date": pdate(m.group(1)) if m.group(1) else None})
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True); CACHE.mkdir(parents=True, exist_ok=True)
    man = []
    for l in open(SRC / "manifest.jsonl"):
        try: man.append(json.loads(l))
        except ValueError: pass          # line still being written by the collector
    posts, titles = {}, {}; st = collections.Counter(); caps = []
    cache_p = CACHE / "pokerai_parse_cache.jsonl"; cache = {}
    if cache_p.exists():
        for l in open(cache_p):
            try: c = json.loads(l); cache[c["key"]] = c
            except ValueError: pass
    cw = open(cache_p, "a")
    for r in man:
        if r.get("route") != "forum": continue
        url = r["original"]; caps.append(r["timestamp"])
        c = cache.get(r["key"])
        if c is None:                                            # parse once; the USB drive is slow (FUSE), so parsed pages are cached on the SSD
            try: h = gzip.decompress(open(r["payload"], "rb").read()).decode("utf-8", "replace")
            except Exception: st["unreadable"] += 1; continue
            if "viewtopic" in url:
                tid, title, ps, style = parse_topic(h, url)
                for p in ps: p["date"] = p["date"].strftime("%Y-%m-%d %H:%M") if p["date"] else None
                c = {"key": r["key"], "type": "topic", "tid": tid, "title": title, "posts": ps, "style": style}
            elif "viewforum" in url:
                rows = parse_forum(h)
                for t in rows: t["date"] = t["date"].strftime("%Y-%m-%d %H:%M") if t["date"] else None
                c = {"key": r["key"], "type": "forum", "rows": rows}
            else: c = {"key": r["key"], "type": "other"}
            cw.write(json.dumps(c) + "\n"); cw.flush()
        if c["type"] == "topic":
            tid, title, ps, style = c["tid"], c["title"], c["posts"], c["style"]; st["topic_pages"] += 1; st["style_" + style] += 1
            for p in ps:
                key = p["pid"]
                if key in posts: st["dup_posts"] += 1; continue
                posts[key] = {"src": "pokerai", "kind": "post", "pid": p["pid"], "tid": tid, "title": title, "author": p["author"],
                              "date": p["date"], "capture": r["timestamp"], "text": p["text"], "code": p["code"]}
        elif c["type"] == "forum":
            st["forum_pages"] += 1
            for t in c["rows"]:
                if t["tid"] in titles: continue
                titles[t["tid"]] = {"src": "pokerai", "kind": "title", "pid": None, "tid": t["tid"], "title": t["title"], "author": t["author"],
                                    "date": t["date"], "capture": r["timestamp"], "text": t["title"], "code": ""}
    with open(OUT / "posts.jsonl", "w") as w:
        for p in list(posts.values()) + list(titles.values()): w.write(json.dumps(p) + "\n")
    dates = sorted(p["date"][:7] for p in posts.values() if p["date"])
    summ = {"manifest_rows": len(man), "forum_captures": len(caps), "stats": dict(st), "posts": len(posts), "titles": len(titles),
            "posts_dated": len(dates), "posts_by_year": dict(collections.Counter(d[:4] for d in dates)),
            "authors_posts": len({p["author"] for p in posts.values()}), "posts_2006_oct2008": sum(1 for d in dates if "2006-01" <= d <= "2008-10"),
            "capture_range": [min(caps), max(caps)] if caps else None}
    json.dump(summ, open(OUT / "parse_summary.json", "w"), indent=1)
    print(json.dumps(summ), flush=True)


if __name__ == "__main__":
    main()
