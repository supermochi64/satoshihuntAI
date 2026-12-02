"""Detective test for the Hal Finney hypothesis (streaming over all Usenet dumps, 4 processes):
 (1) every post whose From contains 'finney' -> date, From, posting host/IP (which ISPs did Hal use?);
 (2) every Covad host string -> its hub code (e.g. 'lsanca54'), with any self-declared location hints in the
     post (signature lines mentioning a city), to see which hubs served which places (Santa Barbara?)."""
import sys, gzip, re, json
from pathlib import Path
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
ROOT = Path(__file__).resolve().parents[2]
HUB = re.compile(rb"h-\d+-\d+-\d+-\d+\.([a-z]+\d*)\.(?:dynamic\.)?covad\.net", re.I)
CITY = re.compile(rb"(Santa Barbara|Goleta|Montecito|Ventura|Oxnard|Camarillo|Thousand Oaks|Los Angeles|Pasadena|Glendale|Burbank|Long Beach|Torrance|Santa Monica|Irvine|San Diego|Riverside|Bakersfield|San Luis Obispo|Santa Maria|Lompoc|Carpinteria)", re.I)


def scan(path):
    hal, hubs, hubcity = [], Counter(), defaultdict(Counter)
    cur = []
    def flush(lines):
        if not lines:
            return
        raw = b"".join(lines)
        hdr, _, body = raw.partition(b"\n\n")
        low = hdr.lower()
        host = b" ".join(m.group(0) for m in re.finditer(rb"(?im)^(nntp-posting-host|x-trace|injection-info|path):.*$", hdr))
        frm = re.search(rb"(?im)^from:(.*)$", hdr)
        frm = frm.group(1).strip() if frm else b""
        if b"finney" in frm.lower():
            d = re.search(rb"(?im)^date:(.*)$", hdr)
            hal.append({"file": Path(path).name, "from": frm.decode("latin-1"), "date": d.group(1).strip().decode("latin-1") if d else "",
                        "host": host.decode("latin-1")[:300]})
        for m in HUB.finditer(host):
            hub = m.group(1).decode().lower(); hubs[hub] += 1
            for c in CITY.findall(body[-1500:]):          # signature area
                hubcity[hub][c.decode().title()] += 1
    try:
        with gzip.open(path, "rb") as fh:
            for line in fh:
                if line.startswith(b"From ") and cur:
                    flush(cur); cur = []
                cur.append(line)
        flush(cur)
    except (OSError, EOFError):
        pass
    return hal, hubs, {k: dict(v) for k, v in hubcity.items()}


if __name__ == "__main__":
    files = sorted(str(p) for p in (ROOT / "corpus/usenet/raw").glob("*.mbox.gz"))
    H, hubs, hc = [], Counter(), defaultdict(Counter)
    with ProcessPoolExecutor(4) as ex:
        for h, c, cc in ex.map(scan, files, chunksize=4):
            H += h; hubs.update(c)
            for k, v in cc.items(): hc[k].update(v)
    out = ROOT / "analysis/results/usenet"
    json.dump({"hal_posts": H, "covad_hubs": dict(hubs), "hub_city_mentions": {k: dict(v) for k, v in hc.items()}}, open(out / "hal_hosts.json", "w"), indent=1)
    print("posts with 'finney' in From:", len(H))
    ips = Counter()
    for h in H:
        for ip in re.findall(r"\d+\.\d+\.\d+\.\d+", h["host"]): ips[ip] += 1
    print("Hal-post IPs:", ips.most_common(15))
    print("hosts sample:", Counter(re.sub(r"\d", "#", re.sub(r"\s+", " ", h["host"]))[:80] for h in H).most_common(8))
    print("\nCovad hubs seen:", hubs.most_common(30))
    print("\nCity mentions in signatures per hub (lsanca*, santa barbara-ish):")
    for k, v in sorted(hc.items(), key=lambda kv: -sum(kv[1].values()))[:15]:
        print("  ", k, dict(v.most_common(8)))
