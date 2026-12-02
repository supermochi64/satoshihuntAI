"""2010-11 BitcoinTalk (bitcoin.org/smf) topic pages from the Wayback Machine -> (poster, address, where: signature | post, topic, capture date).
The bulk text dump lacks signatures, where early traders showed their addresses; this recovers them from archived pages (one capture per topic,
Jul 2010 - Apr 2011, fetched politely from the laptop into corpus/population/wayback_smf_2010/).  Base58Check is validated.
usage: python3 231c_smf_signatures.py DIR OUT.jsonl"""
import glob, hashlib, html, json, os, re, sys
B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
ADDR = re.compile(r"(?<![A-Za-z0-9])1[1-9A-HJ-NP-Za-km-z]{25,33}(?![A-Za-z0-9])")


def ok(a):
    n = 0
    for ch in a: n = n * 58 + B58.index(ch)
    raw = n.to_bytes(25, "big") if n.bit_length() <= 200 else None
    if raw is None: return False
    pad = len(a) - len(a.lstrip("1")); raw = b"\x00" * pad + raw.lstrip(b"\x00")
    if len(raw) != 25: return False
    return hashlib.sha256(hashlib.sha256(raw[:21]).digest()).digest()[:4] == raw[21:]


def main(d, out):
    rows = []
    for f in sorted(glob.glob(os.path.join(d, "t*_*.html"))):
        topic, cap = re.match(r"t(\d+)_(\d+)\.html", os.path.basename(f)).groups()
        t = open(f, errors="replace").read()
        # SMF 1.1 / 2.0 layouts: each post block has the poster's profile link, the post body and an optional signature div
        for blk in re.split(r'(?=<td class="poster|<div class="poster|<td valign="top" width="16%" rowspan="2" style="overflow: hidden;")', t)[1:]:
            m = re.search(r'title="View the profile of ([^"]+)"', blk) or re.search(r'action=profile;u=\d+"[^>]*>([^<]+)</a>', blk)
            poster = html.unescape(m.group(1)) if m else None
            sig = re.search(r'<div class="signature"[^>]*>(.*?)</div>', blk, re.S)
            sigtext = sig.group(1) if sig else ""
            body = blk.replace(sigtext, "")
            for where, txt in (("signature", sigtext), ("post", body)):
                for a in set(ADDR.findall(html.unescape(re.sub(r"<[^>]+>", " ", txt)))):
                    if ok(a): rows.append({"addr": a, "poster": poster, "where": where, "topic": int(topic), "capture": cap})
    with open(out, "w") as w:
        for r in rows: w.write(json.dumps(r) + "\n")
    sig = {(r["poster"], r["addr"]) for r in rows if r["where"] == "signature"}
    print(f"pages {len(glob.glob(os.path.join(d, 't*_*.html')))}, address rows {len(rows)}, distinct signature (poster, address) {len(sig)}, posters with a signature address {len({p for p, _ in sig})}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
