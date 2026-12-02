#!/usr/bin/env python3
"""234_btalk_addresses.py - every Bitcoin address posted on BitcoinTalk 2009-2012 (public figshare
dump, quotes removed by the publisher), validated with Base58Check, with poster handle, id and date.

Usage (box): .venv/bin/python analysis/scripts/234_btalk_addresses.py POSTS_DIR OUT_DIR

Writes OUT_DIR/btalk_addr_mentions.jsonl.gz  one row per (post, address):
  addr, ver, h160 (hex), handle, author_id, dt, thread_id, title, ctx (<=160 chars around the address),
  own (1 if the context reads as the poster's own address: "my address", "donat", "send ... to me", "tip",
  sig-like line; 0 otherwise - a rough flag for later weighting, never used to name anyone by itself)
and OUT_DIR/btalk_addr_summary.json (counts).
No private data is collected: only the public handle, numeric forum id, post date and address.
"""
import gzip, hashlib, json, os, re, sys
from collections import Counter, defaultdict

B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
B58I = {c: i for i, c in enumerate(B58)}
CAND = re.compile(r"(?<![1-9A-HJ-NP-Za-km-z])[13][1-9A-HJ-NP-Za-km-z]{25,34}(?![1-9A-HJ-NP-Za-km-z])")
OWN = re.compile(r"\b(my|mine|me|donat\w*|tip\w*|send\w* (?:\w+ ){0,4}to|address(?:es)? (?:is|are)|btc:|bitcoin:|pay\w*)\b", re.I)


def b58check(s):
    n = 0
    for c in s:
        n = n * 58 + B58I[c]
    if n.bit_length() > 200:
        return None
    raw = n.to_bytes(25, "big")
    pad = len(s) - len(s.lstrip("1"))
    if pad != len(raw) - len(raw.lstrip(b"\x00")):   # leading '1's must equal leading zero bytes
        return None
    body, chk = raw[:21], raw[21:]
    if hashlib.sha256(hashlib.sha256(body).digest()).digest()[:4] != chk:
        return None
    if body[0] not in (0, 5):
        return None
    return body[0], body[1:]


def main():
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    fo = gzip.open(os.path.join(out, "btalk_addr_mentions.jsonl.gz"), "wt")
    stats = Counter()
    per_addr_handles = defaultdict(set)
    for y in (2009, 2010, 2011, 2012):
        fn = os.path.join(src, "posts_%d.jsonl.gz" % y)
        with gzip.open(fn, "rt") as f:
            for line in f:
                d = json.loads(line)
                stats["posts"] += 1
                txt = d.get("text") or ""
                seen = set()
                for m in CAND.finditer(txt):
                    s = m.group()
                    stats["candidates"] += 1
                    r = b58check(s)
                    if r is None:
                        stats["bad_checksum"] += 1
                        continue
                    if s in seen:
                        continue
                    seen.add(s)
                    ver, h160 = r
                    ctx = txt[max(0, m.start() - 110):m.end() + 50].replace("\n", " ")
                    own = 1 if OWN.search(txt[max(0, m.start() - 110):m.start()]) else 0
                    handle = d.get("author_handle")
                    per_addr_handles[s].add(handle)
                    fo.write(json.dumps({"addr": s, "ver": ver, "h160": h160.hex(), "handle": handle,
                                         "author_id": d.get("author_id"), "dt": d.get("datetime_source"),
                                         "thread_id": d.get("thread_id"), "title": (d.get("title") or "")[:120],
                                         "ctx": ctx[:220], "own": own}) + "\n")
                    stats["valid_mentions"] += 1
                    stats["year_%d" % y] += 1
    fo.close()
    nh = Counter(len(v) for v in per_addr_handles.values())
    summ = dict(stats)
    summ["distinct_addresses"] = len(per_addr_handles)
    summ["distinct_posters"] = len({h for v in per_addr_handles.values() for h in v})
    summ["addresses_by_n_posters"] = {str(k): v for k, v in sorted(nh.items())[:20]}
    json.dump(summ, open(os.path.join(out, "btalk_addr_summary.json"), "w"), indent=1)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
