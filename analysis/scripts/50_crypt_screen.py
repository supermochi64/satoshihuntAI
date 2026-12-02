"""Screen sci.crypt (+ .research, .random-numbers) and other crypto/PGP Usenet groups, 1988 - Oct 2008.
Never screened before (13 Nov 2026).  Population = public cryptography discussants; includes Hal Finney's
professional circle (Colin Plumb, Will Price, PGP developers, remailer operators).
Per author: words, A_ise, B_brit, dbl (double space after full stop), gotten, UTC-hour r vs Satoshi, Date-offset clock shares.
Leads (corpus/leads_usenet/sc_<slug>, symlinked into corpus/leads) for authors with >=4000 own words and
(dbl>=0.5 or B_brit>=0.3 or pacific>=0.5 or uk>=0.5 or NAMED).
Usage: 50_crypt_screen.py <mbox.gz files...>     Output analysis/results/usenet/crypt_screen.json"""
import email, gzip, json, os, pickle, re, sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from email.utils import parseaddr, parsedate_tz
from pathlib import Path
import importlib.util
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
spec = importlib.util.spec_from_file_location("22_msgroups_profile", Path(__file__).parent / "22_msgroups_profile.py")
P = importlib.util.module_from_spec(spec); sys.modules[spec.name] = P; spec.loader.exec_module(P)
sc = P.sc; clean = P.clean
ROOT = Path(__file__).resolve().parents[2]
TMP = ROOT / "analysis/cache/crypt_pkl"; TMP.mkdir(parents=True, exist_ok=True)
SAT = np.array(json.load(open(ROOT / "analysis/results/temporal/temporal_results.json"))["utc_hour_hist"], float)
CUT = datetime(2008, 11, 1, tzinfo=timezone.utc)
NAMED = re.compile(r"colin plumb|colin@nyx|will price|wprice|elkins|walter bright|jon callas|callas|mark elrod|brett thomas|glenn hightower|"
                   r"hal finney|hfinney|74076\.1041|nick szabo|szabo|wei dai|weidai|adam back|aba@|dillinger|bear@sonic|zooko|"
                   r"len sassaman|sassaman|lance cottrell|loki@|ian grigg|iang@|james donald|jamesd@|tim may|tcmay|perry metzger|perry@", re.I)


def body(m):
    p = m if not m.is_multipart() else next((x for x in m.walk() if x.get_content_type() == "text/plain"), None)
    if p is None: return ""
    raw = p.get_payload(decode=True) or b""
    try: return raw.decode(p.get_content_charset() or "latin-1", "replace")
    except (LookupError, TypeError): return raw.decode("latin-1", "replace")


def scan(path):
    acc = {}; cur = []; seen = set()
    def flush(lines):
        m = email.message_from_bytes(b"".join(lines))
        mid = str(m.get("Message-ID") or "")
        if mid in seen: return
        seen.add(mid)
        name, a = parseaddr(str(m.get("From", ""))); a = (a or "").lower()
        if not a: return
        ds = str(m.get("Date") or ""); t = parsedate_tz(ds)
        if not t or t[9] is None: return
        try: dt = datetime(*t[:6], tzinfo=timezone(timedelta(seconds=t[9]))).astimezone(timezone.utc)
        except Exception: return
        if not (1988 <= dt.year and dt < CUT): return
        txt = clean(body(m)); w = len(txt.split())
        if w < 3: return
        off = t[9] // 3600
        e = acc.setdefault(a, {"name": name or str(m.get("From", ""))[:60], "n": 0, "w": 0, "a1": 0, "a2": 0, "b1": 0, "b2": 0, "got": 0, "dd": 0, "ds": 0,
                               "h": np.zeros(24, np.int32), "pac": 0, "uk": 0, "y0": 9999, "y1": 0, "docs": []})
        e["n"] += 1; e["w"] += w
        a1, a2, b1, b2 = sc.classes(txt); e["a1"] += a1; e["a2"] += a2; e["b1"] += b1; e["b2"] += b2
        e["got"] += len(re.findall(r"\bgotten\b", txt, re.I))
        e["dd"] += len(re.findall(r"[a-z\)][.?!]  +[A-Z]", txt)); e["ds"] += len(re.findall(r"[a-z\)][.?!] [A-Z]", txt))
        e["h"][dt.hour] += 1; e["pac"] += off in (-8, -7); e["uk"] += off in (0, 1)
        e["y0"] = min(e["y0"], dt.year); e["y1"] = max(e["y1"], dt.year)
        if len(e["docs"]) < 1500 and w >= 10:
            e["docs"].append({"author": a, "date": dt.date().isoformat(), "datetime_utc": dt.isoformat(), "date_offset": ds.strip()[-5:],
                              "genre": "forum", "groups": Path(path).name.split(".20")[0], "source_url": "usenet:" + mid, "text": txt, "words": w})
    try:
        with gzip.open(path, "rb") as fh:          # gzip module handles multi-member files
            for line in fh:
                if line.startswith(b"From ") and cur: flush(cur); cur = []
                cur.append(line)
            if cur: flush(cur)
    except (OSError, EOFError) as ex: print(path, "read error", ex, flush=True)
    out = TMP / (Path(path).name + ".pkl")
    with open(out, "wb") as f: pickle.dump(acc, f)
    return str(out)


if __name__ == "__main__":
    tot = {}
    with ProcessPoolExecutor(min(6, len(sys.argv) - 1)) as ex:
        for fu in as_completed([ex.submit(scan, p) for p in sys.argv[1:]]):
            pp = fu.result(); acc = pickle.load(open(pp, "rb")); os.remove(pp)
            for a, e in acc.items():
                t = tot.get(a)
                if t is None: tot[a] = e; continue
                for k in ("n", "w", "a1", "a2", "b1", "b2", "got", "dd", "ds", "pac", "uk"): t[k] += e[k]
                t["h"] += e["h"]; t["docs"] += e["docs"]; t["y0"] = min(t["y0"], e["y0"]); t["y1"] = max(t["y1"], e["y1"])
    S = SAT - SAT.mean(); rows = []; nlead = 0
    for a, e in tot.items():
        named = bool(NAMED.search(f"{a} {e['name']}"))
        if e["w"] < 3000 and not (named and e["w"] >= 1500): continue
        h = e["h"].astype(float); hc = h - h.mean()
        r = float(hc @ S / (np.linalg.norm(hc) * np.linalg.norm(S) + 1e-9))
        A = e["a1"] / (e["a1"] + e["a2"]) if e["a1"] + e["a2"] >= 3 else None
        B = e["b1"] / (e["b1"] + e["b2"]) if e["b1"] + e["b2"] >= 3 else None
        dbl = e["dd"] / (e["dd"] + e["ds"]) if e["dd"] + e["ds"] >= 20 else None
        pac, uk = e["pac"] / e["n"], e["uk"] / e["n"]
        row = {"author": a, "name": e["name"], "named": named, "n": e["n"], "words": e["w"], "years": f"{e['y0']}-{e['y1']}", "r": round(r, 3),
               "A_ise": A, "B_brit": B, "dbl": dbl, "gotten": e["got"], "pacific": round(pac, 2), "uk": round(uk, 2)}
        row["lead"] = bool(named or (e["w"] >= 4000 and ((dbl or 0) >= 0.5 or (B or 0) >= 0.3 or pac >= 0.5 or uk >= 0.5)))
        rows.append(row)
        if row["lead"]:
            nlead += 1
            slug = "sc_" + re.sub(r"[^a-z0-9]+", "_", a)[:40]
            d = ROOT / "corpus/leads_usenet" / slug; d.mkdir(parents=True, exist_ok=True)
            with open(d / "docs.jsonl", "w") as f:
                for x in sorted(e["docs"], key=lambda x: x["datetime_utc"]): f.write(json.dumps(x) + "\n")
            (d / "SOURCES.md").write_text(f"Usenet crypto-group posts by {e['name']} <{a}>; screen 50.\n")
            l = ROOT / "corpus/leads" / slug
            if not l.exists(): os.symlink(f"../leads_usenet/{slug}", l)
    rows.sort(key=lambda x: -((x["B_brit"] or 0) + (x["dbl"] or 0) + x["r"] - (x["A_ise"] or 0) * 0.5))
    (ROOT / "analysis/results/usenet").mkdir(parents=True, exist_ok=True)
    json.dump(rows, open(ROOT / "analysis/results/usenet/crypt_screen.json", "w"), indent=1)
    print(f"authors: {len(rows)} leads: {nlead} named: {sum(x['named'] for x in rows)}")
    for x in rows[:50]: print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in x.items()})
    for x in rows:
        if x["named"]: print("NAMED", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in x.items()})
