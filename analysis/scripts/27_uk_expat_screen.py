"""British-expat-in-LA screen over UK / British-culture newsgroups (streaming, 4 processes, low memory).
Per author: words, spelling classes, gotten, double spacing, Pacific Date offsets counted ONLY on non-Google-Groups
posts (Google stamps PST on everyone), LA/California hosts, covad hosts, UK-ISP hosts, first/last dates.
Flags: expat = (non-Google Pacific share >= 0.5 with >= 5 such posts) or LA-host >= 2.
Output analysis/results/usenet/uk_expat_screen.json + ranked printout."""
import sys, gzip, re, json, email
from pathlib import Path
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from email.utils import parseaddr, parsedate_to_datetime
sys.path.insert(0, str(Path(__file__).parent))
import importlib.util
spec = importlib.util.spec_from_file_location("22_msgroups_profile", Path(__file__).parent / "22_msgroups_profile.py")
P = importlib.util.module_from_spec(spec); sys.modules[spec.name] = P; spec.loader.exec_module(P)
sc = P.sc; ROOT = P.ROOT; LA = P.LA; DST = P.DST; clean = P.clean
UKISP = re.compile(r"btinternet|btopenworld|ntl|virgin|blueyonder|demon\.co\.uk|pipex|tiscali|zen\.co\.uk|aaisp|plus\.net|plus\.com|\.co\.uk|\.ac\.uk|bethere|o2\.co|talktalk|orange\.net|easynet", re.I)
GOOG = re.compile(r"google", re.I)


def scan(path):
    acc = defaultdict(lambda: {"name": "", "msgs": 0, "words": 0, "a1": 0, "a2": 0, "b1": 0, "b2": 0, "gotten": 0, "dd": 0, "ds": 0,
                               "pac": 0, "offs": 0, "goog": 0, "la_host": 0, "covad": 0, "uk_host": 0, "first": "9999", "last": "0000",
                               "pac_years": {}, "groups": {}})
    cur = []; pool = []
    grp = Path(path).name.split(".20")[0]
    def flush(lines):
        if not lines:
            return
        try:
            msg = email.message_from_bytes(b"".join(lines))
        except Exception:
            return
        n, a = parseaddr(str(msg.get("From", "")))
        a = (a or n).lower().strip()
        if not a or "nospam" in a or "invalid" == a:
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
        r["groups"][grp] = r["groups"].get(grp, 0) + 1
        a1, a2, b1, b2 = sc.classes(txt); r["a1"] += a1; r["a2"] += a2; r["b1"] += b1; r["b2"] += b2
        r["gotten"] += len(re.findall(r"\bgotten\b", txt, re.I))
        r["dd"] += len(re.findall(r"[a-z\)][.?!]  +[A-Z]", txt)); r["ds"] += len(re.findall(r"[a-z\)][.?!] [A-Z]", txt))
        host = " ".join(str(msg.get(h) or "") for h in ("NNTP-Posting-Host", "X-Trace", "Injection-Info", "Message-ID", "X-Complaints-To"))
        goog = bool(GOOG.search(host)); r["goog"] += goog
        d = str(msg.get("Date") or "").strip()
        try:
            dt = parsedate_to_datetime(d); y = dt.year; md = dt.strftime("%m-%d")
            ds = f"{y}-{md}"; r["first"] = min(r["first"], ds); r["last"] = max(r["last"], ds)
            if y in DST and not goog:
                r["offs"] += 1
                if d[-5:] == ("-0700" if DST[y][0] <= md < DST[y][1] else "-0800"):
                    r["pac"] += 1; r["pac_years"][str(y)] = r["pac_years"].get(str(y), 0) + 1
        except Exception:
            pass
        r["la_host"] += bool(LA.search(host)); r["covad"] += "covad" in host.lower(); r["uk_host"] += bool(UKISP.search(host))
        if "68.164.57." in host or "68-164-57-" in host:
            pool.append({"file": Path(path).name, "author": a, "date": d, "host": host[:200]})
    try:
        with gzip.open(path, "rb") as fh:
            for line in fh:
                if line.startswith(b"From ") and cur:
                    flush(cur); cur = []
                cur.append(line)
        flush(cur)
    except (OSError, EOFError) as e:
        print("WARN", Path(path).name, e, file=sys.stderr)
    import pickle, os
    tmpd = Path(os.environ.get("TMPD", "/tmp")); tmpd.mkdir(parents=True, exist_ok=True)
    outp = tmpd / (Path(path).name + ".pkl")
    acc = {a: r for a, r in acc.items() if r["words"] >= 20}      # drop drive-by posters early
    with open(outp, "wb") as f:
        pickle.dump((acc, pool), f)
    return str(outp)


def merge(t, r):
    for k, v in r.items():
        if k == "name": t[k] = t[k] or v
        elif k == "first": t[k] = min(t[k], v)
        elif k == "last": t[k] = max(t[k], v)
        elif isinstance(v, dict):
            for kk, vv in v.items(): t[k][kk] = t[k].get(kk, 0) + vv
        else: t[k] += v


if __name__ == "__main__":
    files = sorted(sys.argv[1:], key=lambda f: -Path(f).stat().st_size)
    tot, pool = {}, []
    import pickle, os
    from concurrent.futures import as_completed
    with ProcessPoolExecutor(4, max_tasks_per_child=8) as ex:
        futs = [ex.submit(scan, f) for f in files]
        for fu in as_completed(futs):
            pp = fu.result()
            with open(pp, "rb") as f:
                acc, ph = pickle.load(f)
            os.remove(pp)
            pool += ph
            for a, r in acc.items():
                if a in tot: merge(tot[a], r)
                else: tot[a] = r
    rows = []
    for a, r in tot.items():
        if r["words"] < 1500:
            continue
        A = r["a1"] / (r["a1"] + r["a2"]) if r["a1"] + r["a2"] >= 3 else None
        B = r["b1"] / (r["b1"] + r["b2"]) if r["b1"] + r["b2"] >= 3 else None
        dbl = r["dd"] / (r["dd"] + r["ds"]) if r["dd"] + r["ds"] >= 20 else None
        pac = r["pac"] / r["offs"] if r["offs"] >= 5 else None
        expat = (pac is not None and pac >= 0.5) or r["la_host"] >= 2 or r["covad"] >= 1
        t = {"expat_LA": expat, "ize": A is not None and A < 0.5, "britB": B is not None and B >= 0.5,
             "gotten": r["gotten"] > 0, "dbl": dbl is not None and dbl >= 0.7}
        rows.append({"author": a, **r, "A": A, "B": B, "dbl": dbl, "pacific": pac, "traits": t, "k": sum(t.values())})
    out = ROOT / "analysis/results/usenet"
    json.dump(rows, open(out / (__import__("os").environ.get("OUT","uk_expat_screen") + ".json"), "w"), indent=1)
    json.dump(pool, open(out / (__import__("os").environ.get("OUT","uk_expat_screen") + "_pool.json"), "w"), indent=1)
    print("authors >=1500 words:", len(rows), " expat_LA:", sum(r["traits"]["expat_LA"] for r in rows), " pool hits:", len(pool))
    for h in pool[:20]: print("  POOL", h)
    E = sorted([r for r in rows if r["traits"]["expat_LA"]], key=lambda r: (-r["k"], -r["words"]))
    for r in E[:60]:
        print(f"{r['k']}/5 {r['author'][:34]:34s} {r['name'][:20]:20s} w={r['words']:7d} A={r['A'] if r['A'] is None else round(r['A'],2)} "
              f"B={r['B'] if r['B'] is None else round(r['B'],2)} got={r['gotten']} dbl={r['dbl'] if r['dbl'] is None else round(r['dbl'],2)} "
              f"pac={r['pacific'] if r['pacific'] is None else round(r['pacific'],2)}({r['offs']}) LA={r['la_host']} cov={r['covad']} UK={r['uk_host']} "
              f"{r['first']}..{r['last']} yrs={r['pac_years']} grp={sorted(r['groups'], key=lambda g:-r['groups'][g])[:3]}")
