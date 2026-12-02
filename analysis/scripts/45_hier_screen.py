"""[45: copy of 37 for corpus/usenet/raw_hier, two-pass: KEEP=<file of authors> stores texts only for those]
Screen BritishExpats.com-gateway authors (and all other authors) in the visa/immigration/independent-dev dumps.
Per author: words, spelling classes (A = share of -ise among -ise/-ize; B = share of British forms), 'gotten',
double spacing, UTC-hour histogram (r vs Satoshi; gateway Date is server-set so UTC hours are valid),
counts of LA/SoCal and software mentions.  Saves own text of every author with >=3000 words for stylometry.
Output: analysis/results/usenet/hier_screen.json ; texts -> analysis/cache/hier_texts/<slug>.jsonl"""
import gzip, json, os, pickle, re, sys, email
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone, timedelta
from email.utils import parseaddr, parsedate_tz
from pathlib import Path
import importlib.util
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
spec = importlib.util.spec_from_file_location("22_msgroups_profile", Path(__file__).parent / "22_msgroups_profile.py")
P = importlib.util.module_from_spec(spec); sys.modules[spec.name] = P; spec.loader.exec_module(P)
sc = P.sc; clean = P.clean
ROOT = Path(__file__).resolve().parents[2]
TMP = ROOT / "analysis/cache/hier_pkl"; TMP.mkdir(parents=True, exist_ok=True)
TXT = ROOT / "analysis/cache/hier_texts"; TXT.mkdir(parents=True, exist_ok=True)
KEEP = set(open(os.environ["KEEP"]).read().split()) if os.environ.get("KEEP") else set()
SAT = np.array(json.load(open(ROOT / "analysis/results/temporal/temporal_results.json"))["utc_hour_hist"], float)
LA = re.compile(r"\b(los angeles|l\.a\.|san fernando|van nuys|burbank|glendale|pasadena|santa monica|sherman oaks|encino|torrance|long beach|orange county|irvine|thousand oaks|culver city|hollywood|socal|southern california|woodland hills|northridge|studio city|calabasas)\b", re.I)
DEV = re.compile(r"\b(software|programmer|programming|c\+\+|developer|coder|code)\b", re.I)


def body(m):
    p = m if not m.is_multipart() else next((x for x in m.walk() if x.get_content_type() == "text/plain"), None)
    if p is None: return ""
    raw = p.get_payload(decode=True) or b""
    try: return raw.decode(p.get_content_charset() or "latin-1", "replace")
    except (LookupError, TypeError): return raw.decode("latin-1", "replace")


def scan(path):
    acc = {}; cur = []
    def flush(lines):
        if not lines: return
        m = email.message_from_bytes(b"".join(lines))
        a = (parseaddr(m.get("From", ""))[1] or "").lower()
        if not a: return
        t = parsedate_tz(str(m.get("Date") or ""))
        if not t or t[9] is None: return
        try: dt = datetime(*t[:6], tzinfo=timezone(timedelta(seconds=t[9]))).astimezone(timezone.utc)
        except Exception: return
        if not 2000 <= dt.year <= 2010: return
        txt = clean(body(m))
        txt = re.sub(r"\n\s*--\s*\n.*?(Posted via|britishexpats).*$", "", txt, flags=re.S | re.I)
        txt = re.sub(r"(?im)^\s*(Originally posted by .*|\[QUOTE.*?\].*?\[/QUOTE\])$", "", txt)
        w = len(txt.split())
        if w < 3: return
        e = acc.setdefault(a, {"name": str(m.get("From", ""))[:60], "n": 0, "w": 0, "a1": 0, "a2": 0, "b1": 0, "b2": 0, "got": 0, "dd": 0, "ds": 0,
                                "h": np.zeros(24, np.int32), "la": 0, "dev": 0, "y0": 9999, "y1": 0, "docs": []})
        e["n"] += 1; e["w"] += w
        a1, a2, b1, b2 = sc.classes(txt); e["a1"] += a1; e["a2"] += a2; e["b1"] += b1; e["b2"] += b2
        e["got"] += len(re.findall(r"\bgotten\b", txt, re.I))
        e["dd"] += len(re.findall(r"[a-z\)][.?!]  +[A-Z]", txt)); e["ds"] += len(re.findall(r"[a-z\)][.?!] [A-Z]", txt))
        e["h"][dt.hour] += 1; e["la"] += bool(LA.search(txt)); e["dev"] += bool(DEV.search(txt))
        e["y0"] = min(e["y0"], dt.year); e["y1"] = max(e["y1"], dt.year)
        if a in KEEP: e["docs"].append({"author": a, "date": dt.date().isoformat(), "datetime_utc": dt.isoformat(), "date_offset": str(m.get("Date"))[-5:],
                          "genre": "forum", "groups": Path(path).name.split(".20")[0], "source_url": "usenet:" + str(m.get("Message-ID")), "text": txt, "words": w})
    try:
        with gzip.open(path, "rb") as fh:
            for line in fh:
                if line.startswith(b"From ") and cur: flush(cur); cur = []
                cur.append(line)
            flush(cur)
    except (OSError, EOFError): pass
    out = TMP / (Path(path).name + ".pkl")
    with open(out, "wb") as f: pickle.dump(acc, f)
    return str(out)


if __name__ == "__main__":
    tot = {}
    with ProcessPoolExecutor(4, max_tasks_per_child=4) as ex:
        for fu in as_completed([ex.submit(scan, p) for p in sys.argv[1:]]):
            pp = fu.result(); acc = pickle.load(open(pp, "rb")); os.remove(pp)
            for a, e in acc.items():
                t = tot.get(a)
                if t is None: tot[a] = e; continue
                for k in ("n", "w", "a1", "a2", "b1", "b2", "got", "dd", "ds", "la", "dev"): t[k] += e[k]
                t["h"] += e["h"]; t["docs"] += e["docs"]; t["y0"] = min(t["y0"], e["y0"]); t["y1"] = max(t["y1"], e["y1"])
    S = SAT - SAT.mean(); rows = []
    for a, e in tot.items():
        if e["w"] < 3000: continue
        h = e["h"].astype(float); hc = h - h.mean()
        r = float(hc @ S / (np.linalg.norm(hc) * np.linalg.norm(S) + 1e-9))
        A = e["a1"] / (e["a1"] + e["a2"]) if e["a1"] + e["a2"] >= 3 else None      # share of -ise
        B = e["b1"] / (e["b1"] + e["b2"]) if e["b1"] + e["b2"] >= 3 else None      # share of British forms
        dbl = e["dd"] / (e["dd"] + e["ds"]) if e["dd"] + e["ds"] >= 20 else None
        bx = "british_expats" in a or "britishexpats" in a
        slug = re.sub(r"[^a-z0-9]+", "_", a)[:50]
        if e["docs"]:
          with open(TXT / f"{slug}.jsonl", "w") as f:
            for d in sorted(e["docs"], key=lambda d: d["datetime_utc"]): f.write(json.dumps(d) + "\n")
        rows.append({"author": a, "name": e["name"], "bx": bx, "n": e["n"], "words": e["w"], "years": f"{e['y0']}-{e['y1']}", "r": round(r, 3),
                     "dead07_12": round(float(h[7:12].sum() / h.sum()), 3), "A_ise": A, "B_brit": B, "dbl": dbl, "gotten": e["got"],
                     "la_posts": e["la"], "dev_posts": e["dev"], "slug": slug})
    rows.sort(key=lambda x: -x["r"])
    json.dump(rows, open(ROOT / "analysis/results/usenet/hier_screen.json", "w"), indent=1)
    sel = [x for x in rows if (x["A_ise"] is not None and x["A_ise"] <= 0.35) and (x["B_brit"] is None or x["B_brit"] >= 0.4) and x["r"] >= 0.4]
    print(f"authors>=3000w: {len(rows)}  BritishExpats gateway: {sum(x['bx'] for x in rows)}  -ize(+Brit B) & r>=0.4: {len(sel)}")
    for x in sel[:40]: print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in x.items() if k != "slug"})
