"""Build a genre- and era-matched distractor corpus: every non-Satoshi author who posted in the
same 2009-2011 BitcoinTalk/P2PFoundation threads as Satoshi (from the SNI dump).
These are known NOT to be Satoshi (different accounts in the same threads; sock-puppetry is possible
but would bias against finding signal, not for it).  Used for (a) impostor method, (b) empirical
diurnal template, (c) calibration of false-positive rates."""
import json, sys, re, html
from pathlib import Path
from bs4 import BeautifulSoup
sni = Path(sys.argv[1]); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
posts = json.load(open(sni / "forum_posts.json"))
n = 0
with open(out / "docs.jsonl", "w") as f:
    for p in posts:
        if p.get("satoshi_id") or (p.get("poster_name") or "").startswith("Satoshi"):
            continue
        soup = BeautifulSoup(p["text"], "lxml")
        for q in soup.select("div.quote, div.quoteheader, blockquote"): q.decompose()
        for br in soup.find_all("br"): br.replace_with("\n")
        t = re.sub(r"\n{3,}", "\n\n", html.unescape(soup.get_text())).strip()
        if not t: continue
        f.write(json.dumps({"id": p["id"], "author": p["poster_name"], "date": p["date"][:10], "datetime_utc": p["date"],
                            "genre": "forum", "source_url": p["url"], "text": t, "words": len(t.split())}) + "\n"); n += 1
print("docs", n)
