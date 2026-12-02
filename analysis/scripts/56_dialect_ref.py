"""Reference dialect corpora from regional Usenet (runs on the box).  Per file -> per author: dialect feature counts
(dialect_features.extract on prose()-cleaned, per-author-deduplicated own text), words, and timezone evidence
(Date offset + DST season) from NON-Google-Groups posts only (Google stamps Pacific time on everyone).
Modes:  --files f1.mbox.gz ...      |  --tar  (tar stream of .mbox.gz on stdin)  |  --urls plan.tsv (url<TAB>name; download->process->delete)
Output: analysis/cache/dialect/<file>.pkl  = {"group": <name>, "authors": {addr: {...}}}"""
import email, email.parser, gzip, os, pickle, re, sys, tarfile, tempfile, subprocess
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
from datetime import datetime, timezone, timedelta
from email.utils import parseaddr, parsedate_tz
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import dialect_features as DF

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "analysis/cache/dialect"; OUT.mkdir(parents=True, exist_ok=True)
TMP = Path("/dev/shm/dialect_tmp"); TMP.mkdir(parents=True, exist_ok=True)
GG = re.compile(rb"googlegroups\.com|groups\.google|User-Agent: G2/|X-HTTP-UserAgent|webnews|forumz|newsgroups\.derkeiler|Posted via|mcse\.ms|pcbanter|tech-archive", re.I)


def body(m):
    p = m if not m.is_multipart() else next((x for x in m.walk() if x.get_content_type() == "text/plain"), None)
    if p is None: return ""
    raw = p.get_payload(decode=True) or b""
    try: return raw.decode(p.get_content_charset() or "latin-1", "replace")
    except (LookupError, TypeError): return raw.decode("latin-1", "replace")


def own(t):
    t = re.sub(r"(?s)\n-- ?\n.*$", "", t)
    return "\n".join(l for l in t.split("\n") if not l.lstrip().startswith((">", "|", ":")) and not re.match(r"^.{0,90}(wrote|writes|said):\s*$", l))


CAPW = int(os.environ.get("CAPW", "30000")); MAXMSG = int(os.environ.get("MAXMSG", "80000"))     # per author per file: stop extracting text after this many words (speed)
HP = email.parser.BytesHeaderParser()


def scan(path, name, fileobj=None):
    A = {}; cur = []
    def flush(lines):
        raw = b"".join(lines)
        cut = raw.find(b"\n\n"); hdr = raw[:cut] if cut > 0 else raw[:3000]
        m = HP.parsebytes(hdr + b"\n\n")
        addr = (parseaddr(str(m.get("From", "")))[1] or "").lower()
        if not addr or "googlegroups" in addr: return
        ds = str(m.get("Date") or ""); t = parsedate_tz(ds)
        if not t: return
        try: dt = datetime(*t[:6], tzinfo=timezone(timedelta(seconds=t[9] or 0))).astimezone(timezone.utc)
        except Exception: return
        if not 1995 <= dt.year <= 2012: return
        e = A.get(addr)
        if e is None: e = A[addr] = {"c": Counter(), "n": 0, "zones": Counter(), "gg": 0, "y0": 9999, "y1": 0, "seen": set(), "groups": Counter()}
        if e["c"]["words"] >= CAPW: return
        if m.get("Content-Transfer-Encoding") or "multipart" in str(m.get("Content-Type") or "").lower(): bt = body(email.message_from_bytes(raw))
        else:
            cs = re.search(r"charset=\"?([\w-]+)", str(m.get("Content-Type") or ""), re.I)
            try: bt = raw[cut + 2:].decode(cs.group(1) if cs else "latin-1", "replace")
            except LookupError: bt = raw[cut + 2:].decode("latin-1", "replace")
        txt = DF.prose(own(bt), e["seen"])
        if len(txt.split()) < 15: return
        e["c"].update(DF.extract(txt)); e["n"] += 1; e["y0"] = min(e["y0"], dt.year); e["y1"] = max(e["y1"], dt.year)
        if GG.search(hdr): e["gg"] += 1
        elif t[9] is not None and re.search(r"[+-]\d{4}\s*(\(|$)", ds.strip()):
            summer = 4 <= dt.month <= 10
            e["zones"][(t[9] // 60, summer)] += 1
        ng = str(m.get("Newsgroups") or "").split(",")[0].strip()
        if ng: e["groups"][ng.split(".")[0]] += 1
    try:
        with gzip.open(fileobj if fileobj is not None else path, "rb") as fh:
            nmsg = 0
            for line in fh:
                if line.startswith(b"From ") and cur:
                    flush(cur); cur = []; nmsg += 1
                    if nmsg >= MAXMSG: break
                cur.append(line)
            if cur: flush(cur)
    except (OSError, EOFError) as ex: print(name, "read error", ex, flush=True)
    for e in A.values(): del e["seen"]
    with open(OUT / (name + ".pkl"), "wb") as f: pickle.dump({"group": name, "authors": A}, f)
    return name, len(A)


def run_local(path, name, delete=False):
    try: return scan(path, name)
    finally:
        if delete: os.remove(path)


def run_url(url, name):
    """stream: curl stdout -> gzip reader (no disk)"""
    pr = subprocess.Popen(["curl", "-sfL", "--retry", "5", "-A", "satoshi-research/1.0", url], stdout=subprocess.PIPE)
    try: res = scan(None, name, fileobj=pr.stdout)
    finally: pr.stdout.close(); pr.wait()
    return res


if __name__ == "__main__":
    mode = sys.argv[1]; done = {p.stem for p in OUT.glob("*.pkl")}
    with ProcessPoolExecutor(int(os.environ.get("NPROC", "12"))) as ex:
        futs = set()
        def submit(fn, *a):
            global futs
            while len(futs) >= int(os.environ.get("NPROC", "12")) + 1:
                d, futs = wait(futs, return_when=FIRST_COMPLETED)
                for f in d: print(f.result(), flush=True)
            futs.add(ex.submit(fn, *a))
        if mode == "--files":
            for p in sys.argv[2:]:
                n = Path(p).name
                if n not in done: submit(run_local, p, n)
        elif mode == "--urls":
            for l in open(sys.argv[2]):
                url, n = l.rstrip("\n").split("\t")[:2]
                if n not in done: submit(run_url, url, n)
        elif mode == "--tar":
            with tarfile.open(fileobj=sys.stdin.buffer, mode="r|") as tf:
                for mem in tf:
                    if not mem.isfile() or not mem.name.endswith(".mbox.gz"): continue
                    n = Path(mem.name).name
                    if n in done: continue
                    p = TMP / n
                    with open(p, "wb") as f: f.write(tf.extractfile(mem).read())
                    submit(run_local, str(p), n, True)
        for f in futs: print(f.result(), flush=True)
    print("DONE", flush=True)
