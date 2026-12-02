"""Usenet (Giganews mbox.gz on archive.org), no word minimum: rare Satoshi 5-grams (89) + idea-precursor topic hits (92) per poster.
Text dated before 2008-11-01, own (unquoted) lines only.  Dumps are streamed (curl | gzip -dc), nothing is stored but a small pickle per dump.
usage: python 93_usenet_rare5_topic.py scan PLAN.tsv      (lines: item<TAB>file<TAB>size, or url<TAB>file...)   NPROC env (default 4)
       python 93_usenet_rare5_topic.py local FILE.mbox.gz [...]
       python 93_usenet_rare5_topic.py merge LABEL   -> analysis/results/rare5/<LABEL>.json + analysis/results/precursors/<LABEL>.json"""
import glob, importlib.util, json, math, os, pickle, quopri, re, subprocess, sys, time, urllib.parse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from email.utils import parseaddr, parsedate_tz, mktime_tz
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
def _imp(n, f):
    sp = importlib.util.spec_from_file_location(n, Path(__file__).parent / f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
R5 = _imp("r5", "89_rare5_population.py"); P92 = _imp("p92", "92_idea_precursors.py")
CACHE = ROOT / "analysis/cache/r5usenet"
HDR = re.compile(rb"^(From|Date|Content-Transfer-Encoding|Message-ID):[ \t]*(.*)$", re.M | re.I)


def handle(raw, A, P, st, fname):
    sep = raw.find(b"\n\n")
    if sep < 0: return
    hd, body = raw[:sep], raw[sep + 2:]
    if len(body) > 200_000: return
    h = {}
    for m in HDR.finditer(hd): h.setdefault(m.group(1).decode().lower(), m.group(2).decode("latin-1", "replace").strip())
    p = parsedate_tz(h.get("date", ""))
    if not p: return
    try: ts = mktime_tz(p)
    except Exception: return
    if not (788918400 <= ts < R5.CUT_TS): return
    name, addr = parseaddr(h.get("from", "")); key = (addr or name or "?").lower()[:120]
    if (h.get("content-transfer-encoding") or "").lower() == "quoted-printable":
        try: body = quopri.decodestring(body)
        except Exception: pass
    text = body.decode("utf-8", "replace")
    own = "\n".join(l for l in text.split("\n") if not l.lstrip().startswith((">", "|", ":")) and not re.match(r"^.{0,90}(wrote|writes|said)\b.{0,12}:\s*$", l))
    own = re.split(r"\n-- ?\n", own)[0]
    nw, hits = R5.hits_of(own); st[0] += nw; st[1] += 1
    r = A.get(key)
    if r is None: r = A[key] = [0, 0, set(), name[:50]]
    r[0] += nw; r[1] += 1; r[2] |= hits
    g = P92.test(own)
    if g: P.append((key, name[:50], time.strftime("%Y-%m-%d %H:%M", time.gmtime(ts)), g, own[:1500], fname, h.get("message-id", "")[:120]))


def scan_one(job):
    src, fname = job; out = CACHE / (fname + ".pkl")
    if out.exists(): return fname, "cached"
    A, P, st = {}, [], [0, 0]
    cmd = f"unzip -p {src!r} 2>/dev/null" if src.endswith(".zip") else f"gzip -dc -f {src!r} 2>/dev/null" if os.path.exists(src) else f"curl -s -L --retry 3 -A satoshi-research/1.0 {src!r} | gzip -dc 2>/dev/null"
    pr = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, bufsize=1 << 20); buf = []
    for line in pr.stdout:
        if line.startswith(b"From ") and buf:
            try: handle(b"".join(buf), A, P, st, fname)
            except Exception: pass
            buf = []
        buf.append(line)
        if len(buf) > 20000: buf = buf[:200]
    if buf:
        try: handle(b"".join(buf), A, P, st, fname)
        except Exception: pass
    pr.wait()
    authors = len(A); A = {k: v for k, v in A.items() if v[2]}
    pickle.dump({"file": fname, "words": st[0], "posts": st[1], "authors": authors, "A": A, "P": P}, open(out, "wb"))
    return fname, f"posts={st[1]} words={st[0] / 1e6:.1f}M authors={authors} topic={len(P)}"


if __name__ == "__main__":
    CACHE.mkdir(parents=True, exist_ok=True); mode = sys.argv[1]
    if mode in ("scan", "local"):
        jobs = []
        if mode == "local": jobs = [(f, os.path.basename(f)) for f in sys.argv[2:]]
        else:
            for l in open(sys.argv[2]):
                c = l.split()
                if len(c) < 2: continue
                jobs.append((c[0] if c[0].startswith("http") else f"https://archive.org/download/{c[0]}/" + urllib.parse.quote(c[1]), c[1]))
        with ProcessPoolExecutor(int(os.environ.get("NPROC", "4"))) as ex:
            for fname, msg in ex.map(scan_one, jobs): print(fname, msg, flush=True)
        print("SCAN DONE", flush=True)
    else:
        label = sys.argv[2]; AUTH = {}; P = []; words = posts = nauth = 0
        for f in glob.glob(str(CACHE / "*.pkl")):
            d = pickle.load(open(f, "rb")); words += d["words"]; posts += d["posts"]; nauth += d["authors"]; P += d["P"]
            for k, (nw, n, h, name) in d["A"].items():
                r = AUTH.get(k)
                if r is None: r = AUTH[k] = [0, 0, set(), name]
                r[0] += nw; r[1] += n; r[2] |= h
        hw, hh = R5.hits_of(R5.HOLD); df = Counter()
        for r in AUTH.values(): df.update(r[2])
        names = sorted(R5.IDX, key=R5.IDX.get); rmax = 3
        lam = sum(sum(1 for j in r[2] if df[j] <= rmax) for r in AUTH.values()) / max(words, 1)
        rows = []
        for k, (nw, n, h, name) in AUTH.items():
            hs = [j for j in h if df[j] <= rmax]
            if len(hs) < 3: continue
            mu = max(lam * nw, 1e-9); kk = len(hs); tail = -(kk * math.log(kk / mu) - (kk - mu)) / math.log(10) if kk > mu else 0.0
            rows.append({"author": k, "name": name, "words": nw, "posts": n, "rare": kk, "per10k": round(kk / max(nw, 1) * 1e4, 2), "log10p": round(tail, 2), "grams": [names[j] for j in sorted(hs)][:60]})
        hold = [j for j in hh if j in R5.IN_A and df[j] < rmax]
        rows.sort(key=lambda r: r["log10p"])
        (ROOT / "analysis/results/rare5").mkdir(parents=True, exist_ok=True); (ROOT / "analysis/results/precursors").mkdir(parents=True, exist_ok=True)
        json.dump({"label": label, "dumps": len(glob.glob(str(CACHE / '*.pkl'))), "posts": posts, "words": words, "author_keys": nauth, "holdout_rare": len(hold), "holdout_per10k": round(len(hold) / hw * 1e4, 1),
                   "lambda_per10k": round(lam * 1e4, 4), "rows": rows[:500]}, open(ROOT / f"analysis/results/rare5/{label}.json", "w"), indent=1)
        print(f"{label}: posts={posts} words={words / 1e6:.0f}M author_keys={nauth} holdout={len(hold)} ({len(hold) / hw * 1e4:.0f}/10k) lambda/10k={lam * 1e4:.3f}")
        for r in rows[:30]: print(f"  {r['log10p']:7.2f} rare={r['rare']:3d} words={r['words']:8d} per10k={r['per10k']:7.2f} {r['name'][:22]} <{r['author'][:40]}> {r['grams'][:3]}")
        B = {}
        for key, name, date, g, txt, fname, mid in P:
            b = B.setdefault(key, {"author": key, "name": name, "n": 0, "groups": set(), "items": []}); b["n"] += 1; b["groups"] |= set(g)
            b["items"].append({"date": date, "groups": g, "file": fname, "mid": mid, "text": txt})
        prow = sorted(B.values(), key=lambda b: (-len(b["groups"]), -b["n"]))
        for b in prow: b["groups"] = sorted(b["groups"]); b["items"] = sorted(b["items"], key=lambda x: (-len(x["groups"]), x["date"]))[:12]
        json.dump({"label": label, "comments": len(P), "authors": len(prow), "rows": prow}, open(ROOT / f"analysis/results/precursors/{label}.json", "w"), indent=1)
        print(f"precursors: posts={len(P)} authors={len(prow)}")
        for b in prow[:40]:
            x = b["items"][0]; print(f"  g={len(b['groups'])} n={b['n']:3d} {b['name'][:20]:20s} <{b['author'][:34]}> {x['date']} {x['file'][:38]} | " + re.sub(r"\s+", " ", x["text"])[:150])
