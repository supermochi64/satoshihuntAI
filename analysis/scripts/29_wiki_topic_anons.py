"""Anonymous (IP) edits 2006-2011 to e-cash / crypto articles Satoshi cited or would read, across en/de/ja/fr wiki.
Then: IPs in Covad space (68.164.0.0/14, 64.105.0.0/16, 66.166-167, 69.3.0.0/16 ...) or reverse-DNS covad/lsan.
Parallel HTTP via thread pool (I/O bound)."""
import json, re, socket, ipaddress, urllib.request, urllib.parse, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
UA = {"User-Agent": "research-script/1.0 (public-data stylometry project)"}
ARTS = {"en": ["Hashcash", "B-money", "Electronic money", "Digital currency", "Proof of work", "Proof-of-work system", "Byzantine fault tolerance",
               "Byzantine fault", "Trusted timestamping", "Merkle tree", "Hash tree", "Peer-to-peer", "Double-spending", "Ecash", "DigiCash", "E-gold",
               "Cypherpunk", "Electronic cash", "Blind signature", "Bit gold", "Nick Szabo", "Wei Dai", "Adam Back", "Hal Finney", "Reusable proof of work",
               "Elliptic curve cryptography", "Elliptic Curve DSA", "SHA-2", "Micropayment", "Gnutella", "BitTorrent", "Distributed hash table",
               "Poisson distribution", "Gambler's ruin", "Random walk", "Timestamp", "Haber", "Cryptographic hash function", "Hashcash (software)",
               "Digital signature", "Public-key cryptography", "Mutual credit", "Fiat money", "Gold standard", "Free banking", "Austrian School",
               "Liberty Dollar", "E-gold Ltd.", "Freenet", "Tor (anonymity network)", "OpenSSL", "Crypto++", "Berkeley DB", "WxWidgets", "Boost (C++ libraries)",
               "Bitcoin", "Satoshi Nakamoto", "Cryptocurrency", "Namecoin", "Fractional-reserve banking", "Inflation", "Deflation", "Fiat currency",
               "Microsoft Visual C++", "MinGW", "Hungarian notation", "Universal Plug and Play", "Internet Relay Chat"],
        "de": ["Hashcash", "Elektronisches Geld", "Bitcoin", "Proof of Work"], "ja": ["ビットコイン", "電子マネー"], "fr": ["Bitcoin", "Monnaie électronique"]}
NETS = [ipaddress.ip_network(n) for n in ["68.164.0.0/14", "64.105.0.0/16", "66.166.0.0/15", "69.3.0.0/16", "66.92.0.0/16", "206.111.0.0/16"]]

def get(url):
    import time
    for i in range(8):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))
        except Exception as e:
            time.sleep(2 * (i + 1))
    print("FAILED", url[:120], file=sys.stderr)
    return {}

def revs(lang, title):
    out, cont = [], {}
    while True:
        q = {"action": "query", "prop": "revisions", "titles": title, "rvprop": "timestamp|user|comment|size", "rvlimit": "500",
             "rvstart": "2006-01-01T00:00:00Z", "rvend": "2011-12-31T23:59:59Z", "rvdir": "newer", "format": "json", "redirects": "1", **cont}
        d = get(f"https://{lang}.wikipedia.org/w/api.php?" + urllib.parse.urlencode(q))
        for p in d.get("query", {}).get("pages", {}).values():
            for r in p.get("revisions", []):
                if "anon" in r or re.fullmatch(r"[\d.]+|[0-9a-fA-F:]+", r.get("user", "")):
                    out.append({"lang": lang, "title": p.get("title"), **r})
        if "continue" in d: cont = d["continue"]
        else: break
    return out

if __name__ == "__main__":
    jobs = [(l, t) for l, ts in ARTS.items() for t in ts]
    cache = ROOT / "analysis/results/wiki/topic_anons_raw.json"
    if cache.exists():
        R = json.load(open(cache))
    else:
        with ThreadPoolExecutor(3) as ex:
            R = [r for rr in ex.map(lambda a: revs(*a), jobs) for r in rr]
        json.dump(R, open(cache, "w"))
    print("anon edits 2006-2011:", len(R), "distinct IPs:", len({r['user'] for r in R}))
    def rdns(ip):
        try: return socket.gethostbyaddr(ip)[0]
        except Exception: return ""
    def isip(x):
        try: return ipaddress.ip_address(x).version == 4
        except ValueError: return False
    ips = sorted({r["user"] for r in R if isip(r["user"])})
    with ThreadPoolExecutor(32) as ex:
        names = dict(zip(ips, ex.map(rdns, ips)))
    hits = []
    for r in R:
        ip = r["user"]; n = names.get(ip, "")
        inn = isip(ip) and any(ipaddress.ip_address(ip) in N for N in NETS)
        if inn or re.search(r"covad|lsan|losangeles|\.la\.|socal", n, re.I):
            hits.append({**r, "rdns": n}); 
    json.dump({"all": R, "rdns": names, "hits": hits}, open(ROOT / "analysis/results/wiki/topic_anons.json", "w"), indent=1)
    for h in sorted(hits, key=lambda h: h["timestamp"]):
        print(h["timestamp"], h["lang"], h["title"][:30], h["user"], h["rdns"][:50], (h.get("comment") or "")[:60])
