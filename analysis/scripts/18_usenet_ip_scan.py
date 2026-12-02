"""Usenet posting-host scan (Giganews dumps on archive.org).

For every message in the given mbox.gz files, extract only headers (streaming, no full parse):
Date, From, Newsgroups, Message-ID, NNTP-Posting-Host, X-Trace, Injection-Info, X-Originating-IP,
and every IPv4 address / covad hostname found in them.  Report:
  (1) any message from 68.164.57.219 (Satoshi's node on 10 Jan 2009) -- with dates;
  (2) messages from 68.164.0.0/14 (Covad/MegaPath block) or '*.covad.net' / 'lsanca' hosts, 2007-2010;
  (3) per-author counts for those, so posters on Satoshi's ISP pool can be screened stylometrically.
One process per file (4 at a time, memory-light streaming).
Usage: 18_usenet_ip_scan.py file1.mbox.gz [file2 ...]
"""
import sys, gzip, re, json, ipaddress
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from email.utils import parsedate_to_datetime

ROOT = Path(__file__).resolve().parents[2]
IP = re.compile(rb"\b(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})\b")
HOSTH = (b"nntp-posting-host:", b"x-trace:", b"injection-info:", b"x-originating-ip:", b"x-complaints-to:", b"x-posting-host:")
NET = ipaddress.ip_network("68.164.0.0/14")


def scan(path):
    hits, n, inhdr, hdr = [], 0, False, {}
    def flush():
        if not hdr:
            return
        ips = set()
        hosttxt = b" ".join(v for k, v in hdr.items() if k in HOSTH)
        for m in IP.findall(hosttxt):
            try:
                a = ipaddress.ip_address(m.decode())
                ips.add(a)
            except ValueError:
                pass
        covad = b"covad" in hosttxt.lower() or b"lsanca" in hosttxt.lower()
        sel = [str(a) for a in ips if a in NET]
        if sel or covad:
            d = hdr.get(b"date:", b"").decode("latin-1").strip()
            try:
                dt = parsedate_to_datetime(d).isoformat()
            except Exception:
                dt = d
            hits.append({"file": Path(path).name, "date": dt, "from": hdr.get(b"from:", b"").decode("latin-1").strip(),
                         "groups": hdr.get(b"newsgroups:", b"").decode("latin-1").strip(),
                         "msgid": hdr.get(b"message-id:", b"").decode("latin-1").strip(),
                         "ips": sel, "host": hosttxt.decode("latin-1")[:200],
                         "subject": hdr.get(b"subject:", b"").decode("latin-1").strip()[:120]})
    last = None
    with gzip.open(path, "rb") as fh:
        for line in fh:
            if line.startswith(b"From ") and not inhdr:
                flush(); hdr = {}; inhdr = True; n += 1; last = None
                continue
            if inhdr:
                if line in (b"\n", b"\r\n"):
                    inhdr = False; continue
                if line[:1] in (b" ", b"\t") and last:
                    hdr[last] += b" " + line.strip(); continue
                k, _, v = line.partition(b":")
                last = k.lower() + b":"
                hdr[last] = v.strip()
    flush()
    return path, n, hits


if __name__ == "__main__":
    files = sys.argv[1:]
    out = ROOT / "analysis/results/usenet"; out.mkdir(parents=True, exist_ok=True)
    allhits = []
    with ProcessPoolExecutor(4) as ex:
        for path, n, hits in ex.map(scan, files):
            print(f"{Path(path).name}: {n} messages, {len(hits)} from 68.164/14 or covad")
            allhits += hits
    json.dump(allhits, open(out / "covad_hits.json", "w"), indent=1)
    exact = [h for h in allhits if "68.164.57.219" in h["ips"]]
    print("\n### EXACT 68.164.57.219:", len(exact))
    for h in exact: print("  ", h["date"], h["from"], h["groups"], h["subject"])
    pool = [h for h in allhits if any(ip.startswith("68.164.57.") for ip in h["ips"])]
    print("\n### same /24 (68.164.57.x):", len(pool))
    for h in sorted(pool, key=lambda h: h["date"]): print("  ", h["date"], h["ips"], h["from"], h["groups"][:60], "|", h["subject"][:60])
    from collections import Counter
    c = Counter(h["from"] for h in allhits if "2007" <= h["date"][:4] <= "2010")
    print("\n### top posters from Covad/68.164 block 2007-2010:")
    for a, k in c.most_common(25): print(f"   {k:4d} {a}")
