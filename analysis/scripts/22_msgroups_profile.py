"""Profile screen over ALL authors of the Microsoft developer newsgroups (Giganews mbox.gz), streaming.
Per author we accumulate only counts (no text kept): words, spelling classes A (-ise/-ize) and B (-our/-ll-/grey…),
'gotten', double vs single spacing, US-Pacific Date offsets, and posting hosts in LA/California (covad lsanca, verizon
lsan, socal, 'lsanca', 'lax', 'snmo', 'irvn', 'pasd', 'snfc' etc.).  4 processes (one per file), counts merged.
Output: analysis/results/usenet/msgroups_profile.json and a ranked list of authors with >= 4 of 5 text traits."""
import sys, gzip, re, json, email
from pathlib import Path
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from email.utils import parseaddr, parsedate_to_datetime
sys.path.insert(0, str(Path(__file__).parent))
import importlib.util
spec = importlib.util.spec_from_file_location("20_spelling_classes", Path(__file__).parent / "20_spelling_classes.py")
sc = importlib.util.module_from_spec(spec); sys.modules[spec.name] = sc; spec.loader.exec_module(sc)
ROOT = Path(__file__).resolve().parents[2]
LA = re.compile(r"lsanca|lsan0|lsan\d|\.lax|socal|irvnca|snmoca|pasdca|lgbhca|snanca|tustca|crtnca|glndca|sndgca|ontrca|rvsdca|\.la\.ca|losangeles", re.I)
CA = re.compile(r"(?:[a-z]{4}ca\d*|ca\.(?:rr|comcast|charter|cox))\.", re.I)
DST = {y: (a, b) for y, a, b in [(2003,'04-06','10-26'),(2004,'04-04','10-31'),(2005,'04-03','10-30'),(2006,'04-02','10-29'),(2007,'03-11','11-04'),(2008,'03-09','11-02'),(2009,'03-08','11-01'),(2010,'03-14','11-07'),(2011,'03-13','11-06'),(2012,'03-11','11-04')]}


def clean(body):
    out = []
    for line in body.splitlines():
        s = line.strip()
        if s.startswith(">") or re.search(r"wrote( in message)?[^\n]{0,80}:\s*$", s):
            continue
        if s in ("--", "-- "):
            break
        out.append(line.replace("\xa0", " "))
    return "\n".join(out)


def scan(path):
    acc = defaultdict(lambda: {"name": "", "msgs": 0, "words": 0, "a1": 0, "a2": 0, "b1": 0, "b2": 0, "gotten": 0, "dd": 0, "ds": 0,
                               "pac": 0, "offs": 0, "la_host": 0, "ca_host": 0, "first": "9999", "last": "0000"})
    cur = []
    pool_hits = []
    def flush(lines):
        if not lines:
            return
        try:
            msg = email.message_from_bytes(b"".join(lines))
        except Exception:
            return
        n, a = parseaddr(msg.get("From", ""))
        a = (a or n).lower().strip()
        if not a or "nospam.nospam" in a or a.startswith("nospam@"):
            return
        part = msg
        if msg.is_multipart():
            part = next((p for p in msg.walk() if p.get_content_type() == "text/plain"), None)
            if part is None:
                return
        try:
            txt = clean((part.get_payload(decode=True) or b"").decode(part.get_content_charset() or "latin-1", "replace"))
        except Exception:
            return
        r = acc[a]; r["name"] = r["name"] or n; r["msgs"] += 1; r["words"] += len(txt.split())
        a1, a2, b1, b2 = sc.classes(txt); r["a1"] += a1; r["a2"] += a2; r["b1"] += b1; r["b2"] += b2
        r["gotten"] += len(re.findall(r"\bgotten\b", txt, re.I))
        r["dd"] += len(re.findall(r"[a-z\)][.?!]  +[A-Z]", txt)); r["ds"] += len(re.findall(r"[a-z\)][.?!] [A-Z]", txt))
        d = (msg.get("Date") or "").strip()
        try:
            dt = parsedate_to_datetime(d); y = dt.year; md = dt.strftime("%m-%d")
            ds = f"{y}-{md}"; r["first"] = min(r["first"], ds); r["last"] = max(r["last"], ds)
            off = d[-5:]
            if y in DST:
                r["offs"] += 1; r["pac"] += off == ("-0700" if DST[y][0] <= md < DST[y][1] else "-0800")
        except Exception:
            pass
        host = " ".join(str(msg.get(h) or "") for h in ("NNTP-Posting-Host", "X-Trace", "Injection-Info"))
        r["la_host"] += bool(LA.search(host)); r["ca_host"] += bool(CA.search(host))
        if "68.164.57." in host or "68-164-57-" in host:
            pool_hits.append({"file": Path(path).name, "author": a, "date": d, "host": host[:160], "subject": str(msg.get("Subject"))[:100]})
    try:
        with gzip.open(path, "rb") as fh:
            for line in fh:
                if line.startswith(b"From ") and cur:
                    flush(cur); cur = []
                cur.append(line)
        flush(cur)
    except (OSError, EOFError) as e:          # corrupt / truncated / HTML-error download: keep what was read
        print("WARN unreadable:", Path(path).name, e, file=sys.stderr)
    return dict(acc), pool_hits


if __name__ == "__main__":
    files = sys.argv[1:]
    tot = {}
    allpool = []
    with ProcessPoolExecutor(4) as ex:
        for acc, ph in ex.map(scan, files):
            allpool += ph
            for a, r in acc.items():
                t = tot.setdefault(a, dict(r, first="9999", last="0000", name=r["name"]))
                if t is not r:
                    for k in r:
                        if k in ("name",):
                            continue
                        if k == "first": t[k] = min(t[k], r[k])
                        elif k == "last": t[k] = max(t[k], r[k])
                        else: t[k] = t.get(k, 0) + r[k]
                t["first"] = min(t["first"], r["first"]); t["last"] = max(t["last"], r["last"])
    rows = []
    for a, r in tot.items():
        if r["words"] < 5000:
            continue
        A = r["a1"] / (r["a1"] + r["a2"]) if r["a1"] + r["a2"] >= 5 else None
        B = r["b1"] / (r["b1"] + r["b2"]) if r["b1"] + r["b2"] >= 5 else None
        dbl = r["dd"] / (r["dd"] + r["ds"]) if r["dd"] + r["ds"] >= 30 else None
        pac = r["pac"] / r["offs"] if r["offs"] >= 10 else None
        t = {"ize": A is not None and A < 0.5, "britB": B is not None and B >= 0.5, "gotten": r["gotten"] > 0,
             "dbl": dbl is not None and dbl >= 0.7, "pacific_or_LA": (pac is not None and pac >= 0.5) or r["la_host"] >= 3}
        rows.append({"author": a, **r, "A": A, "B": B, "dbl": dbl, "pacific": pac, "traits": t, "k": sum(t.values())})
    out = ROOT / "analysis/results/usenet"; out.mkdir(parents=True, exist_ok=True)
    tag = sys.argv[0] and (Path(files[0]).name.split(".")[0] if len(files) == 1 else "all")
    json.dump(rows, open(out / "usenet_profile_all.json", "w"), indent=1)
    json.dump(allpool, open(out / "pool_68_164_57_hits.json", "w"), indent=1)
    print("POSTS FROM 68.164.57.x (Satoshi's pool):", len(allpool))
    for h in allpool[:30]: print("   ", h)
    import numpy as np
    base = {k: float(np.mean([r["traits"][k] for r in rows])) for k in rows[0]["traits"]}
    print("authors >=5000 words:", len(rows), "base rates:", {k: round(v, 3) for k, v in base.items()})
    print("5/5:", sum(r["k"] == 5 for r in rows), " 4/5:", sum(r["k"] == 4 for r in rows))
    for r in sorted(rows, key=lambda r: (-r["k"], -r["words"]))[:40]:
        if r["k"] < 4: break
        print(f"{r['k']}/5 {r['author'][:36]:36s} {r['name'][:22]:22s} w={r['words']:7d} A={None if r['A'] is None else round(r['A'],2)} B={None if r['B'] is None else round(r['B'],2)} "
              f"gotten={r['gotten']:3d} dbl={None if r['dbl'] is None else round(r['dbl'],2)} pac={None if r['pacific'] is None else round(r['pacific'],2)} LAhost={r['la_host']} {r['first']}..{r['last']} missing={[k for k,v in r['traits'].items() if not v]}")
