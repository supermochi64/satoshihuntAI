"""vBulletin-3 thread-page parser for archived BritishExpats pages."""
import html, re


def to_text(m):
    m = re.sub(r'(?is)<div style="margin:20px[^>]*>.*?</table>\s*</div>', " ", m)
    m = re.sub(r"(?i)<br\s*/?>", "\n", m)
    m = re.sub(r"(?s)<[^>]+>", "", m)
    return html.unescape(m).replace("\xa0", " ").strip()


def parse(h, tid, page):
    title = re.search(r"<title>(.*?)</title>", h, re.S); title = html.unescape(title.group(1)).replace(" : British Expats", "").strip() if title else ""
    nav = h[:h.find('<div id="posts">')] if '<div id="posts">' in h else h[:20000]
    forums = re.findall(r"forumdisplay\.php\?[^\"']*?f=(\d+)", nav)
    tz = re.search(r"All times are ([^.<]{0,40})", h); tz = tz.group(1).strip() if tz else ""
    out = []
    for m in re.finditer(r"<!-- post #(\d+) -->(.*?)<!-- / post #\1 -->", h, re.S):
        pid, b = m.group(1), m.group(2)
        date = re.search(r"<!-- status icon and date -->(.*?)<!-- / status icon and date -->", b, re.S)
        date = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", date.group(1))).strip() if date else ""
        u = re.search(r'class="bigusername"[^>]*>(.*?)</', b, re.S)
        user = html.unescape(re.sub(r"<[^>]+>", "", u.group(1))).strip() if u else ""
        uid = re.search(r"member\.php\?[^\"']*?u=(\d+)", b); uid = uid.group(1) if uid else ""
        loc = re.search(r"Location:\s*([^<]{1,80})", b); loc = html.unescape(loc.group(1)).strip() if loc else ""
        jd = re.search(r"Join Date:\s*([^<]{1,30})", b); jd = jd.group(1).strip() if jd else ""
        msg = re.search(r"<!-- message -->(.*?)<!-- / message -->", b, re.S)
        if not msg: continue
        out.append({"tid": tid, "page": page, "title": title, "forums": forums, "tz": tz, "pid": pid, "uid": uid, "user": user,
                    "location": loc, "joined": jd, "date_raw": date, "text": to_text(msg.group(1))})
    return out
