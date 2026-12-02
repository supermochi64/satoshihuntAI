"""Extract Satoshi Nakamoto's own writing from the Satoshi Nakamoto Institute data dump.

Input : <sni_repo>/server/data/{emails,forum_posts}.json  (github.com/NakamotoInstitute/nakamotoinstitute.org)
Output: corpus/satoshi/{emails,forum_posts}.jsonl  (one record per message, quotes of other people removed)
        corpus/satoshi/satoshi_all_clean.txt         (plain concatenation for stylometry)

Quoted text from other people is removed, because stylometry must only see Satoshi's own words.
"""
import json, re, sys, html
from pathlib import Path
from bs4 import BeautifulSoup

sni = Path(sys.argv[1])
out = Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)


def clean_email(t: str) -> str:
    keep = []
    for line in t.splitlines():
        s = line.strip()
        if s.startswith(">"):
            continue                                   # quoted text
        if re.match(r"^(On .* wrote:|.*wrote:)$", s):
            continue                                   # attribution line of a quote
        if s.startswith("---------------------------------------------------------------------"):
            break                                      # mailing list footer
        if s.startswith("The Cryptography Mailing List") or s.startswith("Unsubscribe by sending"):
            break
        keep.append(line)
    return "\n".join(keep).strip()


def clean_post(h: str) -> str:
    soup = BeautifulSoup(h, "lxml")
    for q in soup.select("div.quote, div.quoteheader, blockquote"):
        q.decompose()
    for br in soup.find_all("br"):
        br.replace_with("\n")
    txt = soup.get_text()
    txt = html.unescape(txt)
    return re.sub(r"\n{3,}", "\n\n", txt).strip()


emails = json.load(open(sni / "emails.json"))
posts = json.load(open(sni / "forum_posts.json"))

sat_emails = [e for e in emails if e.get("satoshi_id") and "Satoshi" in (e.get("sent_from") or "")]
sat_posts = [p for p in posts if p.get("satoshi_id")]

all_txt = []
with open(out / "emails.jsonl", "w") as f:
    for e in sat_emails:
        c = clean_email(e["text"])
        rec = {"id": e["id"], "date": e["date"], "source": e["source"], "subject": e["subject"],
               "url": e["url"], "raw": e["text"], "clean": c}
        f.write(json.dumps(rec) + "\n")
        all_txt.append(c)
with open(out / "forum_posts.jsonl", "w") as f:
    for p in sat_posts:
        c = clean_post(p["text"])
        rec = {"id": p["id"], "date": p["date"], "thread_id": p["thread_id"], "subject": p["subject"],
               "url": p["url"], "raw_html": p["text"], "clean": c}
        f.write(json.dumps(rec) + "\n")
        all_txt.append(c)

(out / "satoshi_all_clean.txt").write_text("\n\n".join(all_txt))
words = sum(len(t.split()) for t in all_txt)
print(f"emails={len(sat_emails)} forum_posts={len(sat_posts)} words={words}")
