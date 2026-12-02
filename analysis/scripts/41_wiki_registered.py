"""Registered (logged-in) Wikipedia editors of e-cash / crypto / p2p articles before 2009-01-01 (MediaWiki API, polite).
For each article: all revisions up to 2008-12-31 (user, timestamp, size, comment).  Aggregates editors, keeps those
with >=2 target articles, then pulls each editor's talk-namespace contributions (their own prose, pre-2009) as text
for stylometry.  Output: analysis/results/wiki/registered_editors.json ; corpus/population/wiki_registered/<user>.jsonl"""
import json, re, time, urllib.parse, urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "analysis/results/wiki"; RES.mkdir(parents=True, exist_ok=True)
COR = ROOT / "corpus/population/wiki_registered"; COR.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "satoshi-research/1.0 (stylometry research; polite, 1 req/s)"}
API = "https://en.wikipedia.org/w/api.php?"
ARTICLES = ["Hashcash", "B-money", "Bit gold", "Digital gold currency", "E-gold", "Electronic money", "Digital currency", "Ecash",
            "DigiCash", "Proof-of-work system", "Merkle tree", "Byzantine fault tolerance", "Trusted timestamping", "Linked timestamping",
            "Double-spending", "Blind signature", "Cypherpunk", "Crypto-anarchism", "Elliptic curve cryptography", "SHA-2",
            "Peer-to-peer", "Gnutella", "Freenet", "Tor (anonymity network)", "Distributed hash table", "Kademlia", "BitTorrent",
            "Micropayment", "Electronic cash", "Liberty Dollar", "GoldMoney", "Hal Finney (cypherpunk)", "Nick Szabo", "Wei Dai",
            "Adam Back", "David Chaum", "Smart contract", "Austrian School", "Fiat money", "Gold standard", "Private currency",
            "Digital signature", "Public-key cryptography", "Elliptic Curve DSA", "Mixmaster anonymous remailer", "Anonymous remailer"]


def api(**p):
    p.update(format="json", formatversion="2")
    for i in range(6):
        try:
            time.sleep(1.0)
            return json.load(urllib.request.urlopen(urllib.request.Request(API + urllib.parse.urlencode(p), headers=UA), timeout=60))
        except Exception: time.sleep(10 * (i + 1))
    return {}


def revisions(title):
    out, cont = [], {}
    while True:
        d = api(action="query", prop="revisions", titles=title, rvprop="user|timestamp|size|comment", rvlimit="500",
                rvstart="2008-12-31T23:59:59Z", rvdir="older", **cont)
        for pg in d.get("query", {}).get("pages", []): out += pg.get("revisions", [])
        if "continue" not in d: return out
        cont = d["continue"]


def talk_contribs(user):
    out, cont = [], {}
    while len(out) < 400:
        d = api(action="query", list="usercontribs", ucuser=user, ucnamespace="1|3|4|5", ucend="2001-01-01T00:00:00Z",
                ucstart="2008-12-31T23:59:59Z", uclimit="100", ucprop="ids|title|timestamp|comment|size|sizediff", **cont)
        out += d.get("query", {}).get("usercontribs", [])
        if "continue" not in d: break
        cont = d["continue"]
    return out


def own_text(revid):
    """Diff of one talk edit vs its parent -> only the added lines (the user's own words)."""
    d = api(action="compare", fromrev=revid, torelative="prev", prop="diff")
    h = d.get("compare", {}).get("body", "")
    added = re.findall(r'<td class="diff-addedline[^"]*"><div>(.*?)</div></td>', h, re.S)
    t = "\n".join(re.sub(r"<[^>]+>", "", a) for a in added)
    import html as H
    t = H.unescape(t)
    t = re.sub(r"\[\[User.*?\]\].*?\(UTC\)", "", t)          # signatures
    return t.strip()


if __name__ == "__main__":
    ed = defaultdict(lambda: {"arts": set(), "n": 0, "first": "9999", "comments": []})
    for a in ARTICLES:
        revs = revisions(a)
        for r in revs:
            u = r.get("user")
            if not u or r.get("anon") or re.match(r"^\d+\.\d+\.\d+\.\d+$", u): continue
            e = ed[u]; e["arts"].add(a); e["n"] += 1; e["first"] = min(e["first"], r["timestamp"])
            if len(e["comments"]) < 5 and r.get("comment"): e["comments"].append(r["comment"][:120])
        print(a, len(revs), flush=True)
    rows = [{"user": u, "n_arts": len(e["arts"]), "arts": sorted(e["arts"]), "edits": e["n"], "first": e["first"], "comments": e["comments"]}
            for u, e in ed.items() if not re.search(r"bot\b|Bot$", u)]
    rows.sort(key=lambda r: (-r["n_arts"], -r["edits"]))
    json.dump(rows, open(RES / "registered_editors.json", "w"), indent=1)
    sel = [r for r in rows if r["n_arts"] >= 3][:300]
    print("editors:", len(rows), " with >=3 target articles:", len(sel), flush=True)
    for r in sel:
        fn = COR / (re.sub(r"[^A-Za-z0-9_.-]+", "_", r["user"])[:60] + ".jsonl")
        if fn.exists(): continue
        cs = talk_contribs(r["user"]); docs = []
        for c in cs[:150]:
            t = own_text(c["revid"])
            if len(t.split()) >= 15:
                docs.append({"author": r["user"], "datetime_utc": c["timestamp"], "date": c["timestamp"][:10], "genre": "forum",
                             "source_url": f"https://en.wikipedia.org/w/index.php?diff={c['revid']}", "text": t, "words": len(t.split())})
        with open(fn, "w") as f:
            for d in docs: f.write(json.dumps(d) + "\n")
        print(r["user"], r["n_arts"], len(cs), sum(d["words"] for d in docs), flush=True)
