"""Uniform, de-duplicated per-author text store on the external drive: built once, read by every feature / neural experiment.
Phase A (ingest VENUE): parse a raw corpus with all cores; every document becomes (author, yyyymm, cleaned own text) and is appended to one of 64
        shard files by hash(author).  Workers parse, clean and compress; the parent only appends compressed blobs (bounded queue, no RAM build-up).
Phase B (finalize VENUE): per shard in parallel: group by author, drop cross-post duplicates, drop paragraphs the author repeats (signatures, jokes,
        disclaimers), split into eras, cap each author-era at CAP words by random document sampling, write Parquet (zstd).
Eras: 1 = up to Dec 2004, 2 = Jan 2005 .. Oct 2008, 3 = Nov 2008 .. Dec 2012.  Bitcoin-topic documents are dropped (no quoting of Satoshi in the pools).
Store: /mnt/usb/satoshis_data/claude_ml/store/<venue>/part-NN.parquet  columns: author, era, n_words, n_docs, ym_min, ym_max, docs (list<string>)
usage: python 140_text_store.py ingest slashdot|reddit|hn|usenet|lists|named   |   finalize VENUE   |   stats"""
import glob, gzip, hashlib, html, json, os, random, re, subprocess, sys, time, zlib
from collections import Counter, defaultdict
from email.utils import parsedate_tz
from pathlib import Path
import multiprocessing as mp
ROOT = Path(__file__).resolve().parents[2]; USB = Path("/mnt/usb/satoshis_data/claude_ml"); STORE = USB / "store"; TMP = Path(os.environ.get("STORE_TMP", str(USB / "store_tmp")))      # ntfs-3g on the USB drive writes at only ~5-10 MB/s: use /dev/shm for the shuffle when it fits
NS = 64; CAP = 40_000; MINW = 800
SKIP = re.compile(r"(?i)bitcoin|satoshi|nakamoto|block ?chain")
QUOTE = re.compile(r"^.{0,90}(wrote|writes|said)\b.{0,20}:\s*$")
MONTHS = {m: i + 1 for i, m in enumerate("January February March April May June July August September October November December".split())}
HDR = re.compile(rb"^(From|Date|Content-Transfer-Encoding|Message-ID|Newsgroups):[ \t]*(.*)$", re.M | re.I)
BADADDR = re.compile(r"^(nobody|anonymous|noreply|no-reply|invalid|nospam|spam|none|me@privacy|abuse|postmaster)|@(example|invalid|nospam|nowhere|localhost)")


def clean(t):
    out = []
    for l in html.unescape(t).replace("\r", "").split("\n"):
        s = l.lstrip()
        if s.startswith((">", "|", "&gt;")) or QUOTE.match(l): continue
        out.append(l.rstrip())
    t = "\n".join(out); t = re.split(r"\n-- ?\n", t)[0]
    return t.strip()


def shard_of(a): return zlib.crc32(a.encode("utf-8", "replace")) % NS


class Out:
    """per-worker buffers -> compressed blobs handed to the parent"""
    def __init__(self, q): self.q = q; self.b = defaultdict(list); self.n = 0
    def add(self, a, ym, t):
        if len(t) < 60 or SKIP.search(t): return
        self.b[shard_of(a)].append(json.dumps([a, ym, t])); self.n += len(t)
        if self.n > 24_000_000: self.flush()
    def flush(self):
        if self.b: self.q.put({s: gzip.compress(("\n".join(v) + "\n").encode(), 1) for s, v in self.b.items()})
        self.b = defaultdict(list); self.n = 0


# ---------------- readers (run inside workers) ----------------
def w_lines(args):
    kind, lines, q = args; o = Out(q)
    for line in lines:
        try: d = json.loads(line)
        except Exception: continue
        if kind == "slashdot":
            a = d.get("author") or []
            if len(a) < 2 or not a[1]: continue
            tp = (d.get("time") or "").split(" ")
            try: ym = int(tp[3]) * 100 + MONTHS[tp[1]]
            except Exception: continue
            o.add(f"{a[1]}:{a[0]}", ym, clean(d.get("text") or ""))
        elif kind == "so":                                      # Stack Overflow posts to Dec 2012: prose only (code blocks and block quotes removed)
            dt = d.get("datetime_utc") or ""; u = d.get("user_id")
            if not u or not dt or dt[:4] > "2012": continue
            o.add("so:" + str(u), int(dt[:4]) * 100 + int(dt[5:7]), clean(so_text(d.get("text") or "")))
        else:                                                   # reddit (pushshift)
            a = d.get("author")
            if not a or a == "[deleted]": continue
            tm = time.gmtime(int(d.get("created_utc", 0))); o.add(a, tm.tm_year * 100 + tm.tm_mon, clean(d.get("body") or ""))
    o.flush(); return len(lines)


SO_BLOCK = re.compile(r"(?is)<pre\b.*?</pre>|<blockquote\b.*?</blockquote>")
def so_text(t):
    """rendered Stack Overflow HTML -> the prose the user typed: no code blocks, no quotes, list items as '* ', tags dropped (paragraph breaks and spacing are kept as in the source)"""
    t = SO_BLOCK.sub("\n", t); t = re.sub(r"(?i)<li>", "* ", t); t = re.sub(r"(?i)<br\s*/?>", "\n", t); return re.sub(r"<[^>]+>", "", t)


PGP = re.compile(r"(?s)-----BEGIN PGP SIGNATURE-----.*?-----END PGP SIGNATURE-----|-----BEGIN PGP SIGNED MESSAGE-----\n(?:Hash:[^\n]*\n)?|-----BEGIN PGP PUBLIC KEY BLOCK-----.*?-----END PGP PUBLIC KEY BLOCK-----|-----BEGIN PGP MESSAGE-----.*?-----END PGP MESSAGE-----")
def crypto_docs():
    """Satoshi's own venue: the metzdowd cryptography list 2001 - Sep 2008 (pipermail monthly files) and the cypherpunks list 1992 onwards (Zenodo 7924881), authors keyed by
    e-mail address.  Satoshi's public list e-mails are entered as the ordinary member 'satoshi-list' so that he goes through exactly the same processing and normalisation."""
    import csv
    from email.utils import parseaddr
    A = "/mnt/usb/satoshis_data/algorithm_data_expansion/"
    for f in sorted(glob.glob(A + "cryptography_mbox/*.txt.gz")) + sorted(glob.glob("/mnt/usb/satoshis_data/claude_ml/cryptography_late/*.txt.gz")):      # second glob: Oct 2008 - Dec 2010, the months in which Satoshi himself posted (his contemporaries; Bitcoin-topic text kept)
        raw = gzip.open(f, "rt", errors="replace").read(); late = "cryptography_late" in f
        for m in re.split(r"(?m)^From \S+ at \S+ +\w{3} \w{3} [ \d]\d [\d:]{8} \d{4}\n", raw)[1:]:
            sep = m.find("\n\n")
            if sep < 0 or len(m) - sep > 60_000: continue
            h = dict(re.findall(r"(?m)^(From|Date): *(.*)$", m[:sep])); pd = parsedate_tz(h.get("Date", "")); fr = re.match(r"(\S+) at (\S+)", h.get("From", ""))
            if pd and fr and 1990 <= pd[0] <= 2012 and not fr[1].lower().startswith("satoshi") and (late or not SKIP.search(m[sep:])): yield (fr[1] + "@" + fr[2]).lower(), pd[0] * 100 + pd[1], PGP.sub("", m[sep + 2:])
    csv.field_size_limit(1 << 30)
    for d in csv.DictReader(open(A + "cypherpunks_zenodo/allmails_data_time_parsed_utc.csv", errors="replace", newline="")):
        addr = parseaddr(d.get("From") or "")[1].lower(); m = re.match(r"(\d{4})-(\d\d)", d.get("parsed_dates_uct") or ""); b = d.get("Body") or ""
        if "@" in addr and m and 1990 <= int(m[1]) <= 2012 and len(b) < 60_000 and not BADADDR.search(addr) and not re.search(r"remailer|mixmaster|anon|nobody|cypherpunks@", addr) and not SKIP.search(b): yield addr, int(m[1]) * 100 + int(m[2]), PGP.sub("", b)
    for l in open(ROOT / "corpus/satoshi/emails.jsonl"):
        d = json.loads(l); m = re.match(r"(\d{4})-(\d\d)", str(d.get("date") or ""))
        if m: yield "satoshi-list", int(m[1]) * 100 + int(m[2]), d.get("clean") or d.get("raw") or ""


KEEPF = Path("/dev/shm/keep_handles.json"); _KEEP = None
def keep():
    """lower-cased handles of BitcoinTalk members: the 2011-14 Reddit / HN dumps are read only for these people (forum <-> comment-site pairs)"""
    global _KEEP
    if _KEEP is None: _KEEP = set(json.load(open(KEEPF)))
    return _KEEP


AUTH = re.compile(rb'"author":"([^"]+)"')
def w_rfile(args):
    """one Reddit monthly dump per worker: zstd stream, cheap bytes pre-filter on the author field, JSON only for kept authors"""
    f, q = args; o = Out(q); K = keep(); n = 0
    pr = subprocess.Popen(["zstd", "-dc", "--long=31", f], stdout=subprocess.PIPE, bufsize=1 << 22)
    for line in pr.stdout:
        n += 1; m = AUTH.search(line)
        if not m or m.group(1).decode("utf-8", "replace").lower() not in K: continue
        try: d = json.loads(line)
        except Exception: continue
        tm = time.gmtime(int(d.get("created_utc", 0))); o.add(d["author"], tm.tm_year * 100 + tm.tm_mon, clean(d.get("body") or ""))
    o.flush(); return n


def w_hn(args):
    f, q = args; import pyarrow.parquet as pq
    o = Out(q); n = 0; K = keep() if "2011_2014" in f else None
    for d in pq.read_table(f, columns=["by", "time", "text"]).to_pylist():
        if not d["by"] or not d["text"] or (K is not None and d["by"].lower() not in K): continue
        o.add(d["by"], d["time"].year * 100 + d["time"].month, clean(re.sub(r"<p>", "\n\n", d["text"]).replace("<i>", "").replace("</i>", "") if "<" in d["text"] else d["text"])); n += 1
    o.flush(); return n


def w_usenet(args):
    (src, fname), q = args; import quopri
    from email.utils import parseaddr
    cmd = (f"unzip -p {src!r}" if src.endswith(".zip") else f"gzip -dc -f {src!r}") + " 2>/dev/null" if os.path.exists(src) else f"curl -s -L --retry 3 -A satoshi-research/1.0 {src!r} | gzip -dc 2>/dev/null"
    pr = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, bufsize=1 << 20); o = Out(q); n = 0; seen = set()
    def handle(raw):
        nonlocal n
        sep = raw.find(b"\n\n")
        if sep < 0 or len(raw) - sep > 60_000: return
        h = {}
        for m in HDR.finditer(raw[:sep]): h.setdefault(m.group(1).decode().lower(), m.group(2).decode("latin-1", "replace").strip())
        p = parsedate_tz(h.get("date", ""))
        if not p or not (1990 <= p[0] <= 2012): return
        name, addr = parseaddr(h.get("from", "")); who = (addr or name or "").lower()[:100]
        if not who or BADADDR.search(who): return
        body = raw[sep + 2:]
        if (h.get("content-transfer-encoding") or "").lower() == "quoted-printable":
            try: body = quopri.decodestring(body)
            except Exception: pass
        o.add(who, p[0] * 100 + p[1], clean(body.decode("utf-8", "replace"))); n += 1
    buf = []
    for line in pr.stdout:
        if line.startswith(b"From ") and buf:
            handle(b"".join(buf)); buf = []
        buf.append(line)
        if len(buf) > 5000: buf = buf[:100]
    if buf: handle(b"".join(buf))
    pr.wait(); o.flush(); return n


def w_lists(args):
    f, q = args; o = Out(q); n = 0
    for l in (gzip.open(f, "rt", errors="replace") if f.endswith(".gz") else open(f, errors="replace")):
        try: d = json.loads(l)
        except Exception: continue
        dt = d.get("datetime_utc") or ""
        if dt: ym = int(dt[:4]) * 100 + int(dt[5:7])
        else:
            p = parsedate_tz(d.get("date") or "")
            if not p: continue
            ym = p[0] * 100 + p[1]
        who = (d.get("author_email") or d.get("addr") or d.get("author_name") or d.get("name") or "").lower()
        if who and not BADADDR.search(who): o.add(who, ym, clean(d.get("text") or "")); n += 1
    o.flush(); return n


def named_docs():
    """Satoshi by channel, his correspondents, candidates by genre, BitcoinTalk 2009-11 authors.  Bitcoin-topic text is KEPT here (SKIP bypassed via ym trick below)."""
    def ymd(s):
        m = re.match(r"(\d{4})-(\d\d)", str(s or "")); return int(m[1]) * 100 + int(m[2]) if m else 0
    for l in open(ROOT / "corpus/satoshi/forum_posts.jsonl"):
        d = json.loads(l); yield "SATOSHI|forum", ymd(d.get("date")), d.get("clean") or ""
    for l in open(ROOT / "corpus/satoshi/emails.jsonl"):
        d = json.loads(l); yield "SATOSHI|email", ymd(d.get("date")), d.get("clean") or d.get("raw") or ""
    for l in open(ROOT / "corpus/satoshi/supplementary/private_emails.jsonl"):
        d = json.loads(l); who = "SATOSHI|email" if d.get("to_or_from") == "from_satoshi" else "corr:" + str(d.get("counterparty")) + "|email"
        yield who, ymd(d.get("date_utc")), d.get("clean") or ""
    cc = ROOT / "corpus/satoshi/supplementary/code_comments.txt"
    if cc.exists(): yield "SATOSHI|codecomment", 200901, cc.read_text(errors="replace")
    for l in open(ROOT / "corpus/distractors/bitcointalk_2009_2011/docs.jsonl"):
        d = json.loads(l); yield "bt:" + d["author"] + "|forum", ymd(d.get("datetime_utc") or d.get("date")), d["text"]
    for f in glob.glob(str(ROOT / "corpus/leads/un7_*/docs.jsonl")):          # out-of-sample lead samples entered as named mail profiles (replication tests)
        slug = Path(f).parent.name
        for l in open(f, errors="replace"):
            d = json.loads(l); y = ymd(d.get("date"))
            if y: yield f"cand:{slug}|{d.get('genre') or 'email'}", y, d.get("text") or ""
    for cdir in glob.glob(str(ROOT / "corpus/candidates/*")):
        c = Path(cdir).name
        for f in glob.glob(cdir + "/*.jsonl"):
            for l in open(f, errors="replace"):
                try: d = json.loads(l)
                except Exception: continue
                y = ymd(d.get("datetime_utc") or d.get("date"))
                if y: yield f"cand:{c}|{d.get('genre') or 'x'}", y, d.get("text") or ""


def btalk_docs():
    """BitcoinTalk 2009-2012 posts from the public figshare dataset 26305093 (Codex export on the USB drive).  Quotes were removed by the publisher and whitespace is
    as rendered (double spaces collapsed), so every forum author - Satoshi included (handle 'satoshi') - has gone through the same processing.  Bitcoin-topic text is kept."""
    import gzip
    for f in sorted(glob.glob("/mnt/usb/satoshis_data/bitcointalk_bulk/early_posts/posts_*.jsonl.gz")) + sorted(glob.glob("/mnt/usb/satoshis_data/algorithm_data_expansion/bitcointalk_2013_2014/posts_*.jsonl.gz")):
        for l in gzip.open(f, "rt", errors="replace"):
            try: d = json.loads(l)
            except Exception: continue
            m = re.match(r"(\d{4})-(\d\d)", d.get("datetime_source") or ""); h = d.get("author_handle")
            if m and h: yield str(h), int(m[1]) * 100 + int(m[2]), d.get("text") or ""


def drain(q, files, done):
    """append blobs to the shard files; buffer >= 16 MB per shard so the slow FUSE drive sees few, large sequential writes"""
    n = 0; buf = [[] for _ in files]; size = [0] * len(files)
    def put(s, blob):
        buf[s].append(blob); size[s] += len(blob)
        if size[s] >= 16_000_000: files[s].write(b"".join(buf[s])); buf[s] = []; size[s] = 0
    while True:
        try: m = q.get(timeout=0.5)
        except Exception:
            if done():
                if q.empty(): break
            continue
        for s, blob in m.items(): put(s, blob)
        n += 1
    for s in range(len(files)):
        if buf[s]: files[s].write(b"".join(buf[s]))
    return n


def ingest(venue):
    d = TMP / venue; d.mkdir(parents=True, exist_ok=True); files = [open(d / f"shard-{i:02d}.jsonl.gz", "ab") for i in range(NS)]
    mgr = mp.Manager(); q = mgr.Queue(maxsize=48); t0 = time.time()
    if venue in ("named", "btalk", "crypto"):
        o = Out(q); pend = 0
        def flush_now():
            o.flush(); time.sleep(0.05)
            while not q.empty():
                for s, blob in q.get().items(): files[s].write(blob)
        for a, ym, t in (named_docs() if venue == "named" else btalk_docs() if venue == "btalk" else crypto_docs()):
            t = clean(t)
            if len(t) >= 60:
                o.b[shard_of(a)].append(json.dumps([a, ym, t])); pend += len(t)
                if pend > 8_000_000: flush_now(); pend = 0                      # small blobs, written at once: a big blob left in the queue would block
        flush_now(); time.sleep(0.5); flush_now()
    else:
        with mp.Pool(int(os.environ.get("NPROC", "15"))) as pool:      # NPROC=5 for reddit2: every zstd --long=31 stream holds a 2 GB window
            if venue in ("slashdot", "reddit", "so"):
                cmd = "xz -dc /mnt/usb/satoshis_data/public_dataset_cache/slashdot_35m.json.xz" if venue == "slashdot" else "gzip -dc /mnt/usb/satoshis_data/algorithm_data_expansion/stackoverflow_normalized/posts_2008_2014.jsonl.gz" if venue == "so" else f"cat {USB}/raw/reddit/RC_*.zst | zstd -dc --long=31"
                pr = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, bufsize=1 << 22)
                def chunks():
                    buf = []; size = 0
                    for line in pr.stdout:
                        buf.append(line); size += len(line)
                        if size >= 32_000_000: yield (venue, buf, q); buf = []; size = 0
                    if buf: yield (venue, buf, q)
                res = pool.imap_unordered(w_lines, chunks())
            elif venue == "hn": res = pool.imap_unordered(w_hn, [(f, q) for f in sorted(glob.glob(f"{USB}/raw/hn/*.parquet"))])
            elif venue == "hn2": res = pool.imap_unordered(w_hn, [(f, q) for f in sorted(glob.glob("/mnt/usb/satoshis_data/algorithm_data_expansion/hacker_news_2011_2014/*.parquet"))])
            elif venue == "reddit2": res = pool.imap_unordered(w_rfile, [(f, q) for f in sorted(glob.glob("/mnt/usb/satoshis_data/algorithm_data_expansion/reddit_2011_2014/RC_*.zst"), key=os.path.getsize, reverse=True)])
            elif venue == "lists":
                fs = glob.glob(str(ROOT / "corpus/population/*/messages.jsonl")) + glob.glob(str(ROOT / "corpus/population/gmane[23]/*.jsonl")) + glob.glob(str(ROOT / "corpus/population/toolchain/*.jsonl")) + glob.glob("/dev/shm/sat_in/forth/*.jsonl")
                res = pool.imap_unordered(w_lists, [(f, q) for f in fs])
            elif venue == "lists2":                                    # Gmane toolchain / P2P / digital-gold lists fetched by Codex (new messages only)
                res = pool.imap_unordered(w_lists, [(f, q) for f in sorted(glob.glob("/mnt/usb/satoshis_data/algorithm_data_expansion/gmane_pre2009/*/chunk_*.jsonl.gz"))])
            elif venue == "usenet2":                                   # the seven groups not in the first Usenet pass (VC MFC / language / ATL, comp.lang.c, wxwindows, MFC tools, Berkeley DB)
                G = ("microsoft.public.vc.mfc", "microsoft.public.vc.language", "microsoft.public.vc.atl", "comp.lang.c", "comp.soft-sys.wxwindows", "comp.os.ms-windows.programmer.tools.mfc", "comp.databases.berkeley-db")
                fs = [f for f in glob.glob("/mnt/usb/satoshis_data/algorithm_data_expansion/**/*.mbox.*", recursive=True) if not f.endswith(".json") and re.sub(r"(\.\d{8})?\.mbox\.(gz|zip)$", "", os.path.basename(f)) in G]
                res = pool.imap_unordered(w_usenet, [((f, os.path.basename(f)), q) for f in sorted(fs, key=os.path.getsize, reverse=True)])
            elif venue == "usenet3":                                   # every remaining technical / political / regional group of the archive.org Giganews collection (comp, sci, misc, talk, news, microsoft, borland, chosen alt; plan from analysis/cache/usenet3_plan.tsv), streamed
                import urllib.parse
                jobs = [(f"https://archive.org/download/{c[0]}/" + urllib.parse.quote(c[1]), c[1]) for c in (l.rstrip("\n").split("\t") for l in open(ROOT / "usenet3_plan.tsv")) if len(c) >= 2]
                res = pool.imap_unordered(w_usenet, [(j, q) for j in jobs])
            elif venue == "usenet":
                import urllib.parse
                jobs = []
                for l in open(ROOT / "usenet_all_plan.tsv"):
                    c = l.split()
                    if len(c) >= 2: jobs.append((f"https://archive.org/download/{c[0]}/" + urllib.parse.quote(c[1]), c[1]))
                jobs += [(f, os.path.basename(f)) for f in glob.glob(str(ROOT / "corpus/usenet/raw_crypt/*.mbox.gz"))]
                seen = set(); jobs = [j for j in jobs if not (j[1] in seen or seen.add(j[1]))]
                res = pool.imap_unordered(w_usenet, [(j, q) for j in jobs])
            it = iter(res); finished = [False]; total = 0
            import threading
            def consume():
                nonlocal total
                for n in it: total += n
                finished[0] = True
            th = threading.Thread(target=consume); th.start()
            drain(q, files, lambda: finished[0]); th.join()
            print(venue, "documents read:", total, flush=True)
    for f in files: f.close()
    print(f"ingest {venue}: {time.time() - t0:.0f}s, {sum(os.path.getsize(f.name) for f in files) / 1e9:.2f} GB compressed", flush=True)


def era_of(ym):
    if ym <= 200412: return 1
    if ym <= 200810: return 2
    if ym <= 201212: return 3
    if ym <= 201412: return 4                                       # 2013-14: only used to link forum members to their comment-site handle (training pairs)
    return 0
PARA = re.compile(r"\n\s*\n")
norm = lambda s: re.sub(r"\W+", " ", s.lower()).strip()


def finalize_shard(args):
    venue, i = args; f = TMP / venue / f"shard-{i:02d}.jsonl.gz"; out = STORE / venue / f"part-{i:02d}.parquet"
    if out.exists() or not f.exists(): return 0, 0
    import pyarrow as pa, pyarrow.parquet as pq
    A = defaultdict(list)
    with gzip.open(f, "rt", encoding="utf-8", errors="replace") as fh:
        for l in fh:
            try: a, ym, t = json.loads(l)
            except Exception: continue
            A[a].append((ym, t))
    rng = random.Random(i); rows = {"author": [], "era": [], "n_words": [], "n_docs": [], "ym_min": [], "ym_max": [], "docs": []}; kept = 0
    for a, docs in A.items():
        if sum(len(t) for _, t in docs) < MINW * 4: continue
        seen = set(); uniq = []
        for ym, t in docs:                                           # cross-posts / reposts
            h = hash(norm(t[:400]))
            if h not in seen: seen.add(h); uniq.append((ym, t))
        pc = Counter()
        for _, t in uniq:
            for p in {norm(p) for p in PARA.split(t) if len(p.split()) >= 6}: pc[p] += 1
        rep = {p for p, c in pc.items() if c >= 3 and c >= 0.04 * len(uniq)}   # signatures, repeated jokes, disclaimers
        by = defaultdict(list)
        for ym, t in uniq:
            if rep: t = "\n\n".join(p for p in PARA.split(t) if norm(p) not in rep)
            e = (3 if (venue == "crypto" and a == "satoshi-list") else era_of(ym)) if venue != "named" else (era_of(ym) if ym else 3) or 3
            if e and len(t) >= 60: by[e].append((ym, t))
        for e, dd in by.items():
            nw = [len(t.split()) for _, t in dd]; tot = sum(nw)
            if tot < MINW: continue
            if tot > CAP and venue != "named":
                idx = list(range(len(dd))); rng.shuffle(idx); keep = []; s = 0
                for j in idx:
                    if s >= CAP: break
                    keep.append(j); s += nw[j]
                dd = [dd[j] for j in sorted(keep)]; tot = s
            rows["author"].append(a); rows["era"].append(e); rows["n_words"].append(tot); rows["n_docs"].append(len(dd)); rows["ym_min"].append(min(y for y, _ in dd)); rows["ym_max"].append(max(y for y, _ in dd))
            rows["docs"].append([t for _, t in dd]); kept += 1
    out.parent.mkdir(parents=True, exist_ok=True); pq.write_table(pa.table(rows), str(out) + ".tmp", compression="zstd"); os.replace(str(out) + ".tmp", out)
    return len(A), kept


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "ingest": ingest(sys.argv[2])
    elif mode == "finalize":
        t0 = time.time(); v = sys.argv[2]
        with mp.Pool(int(os.environ.get("NPROC", "8"))) as pool: r = pool.map(finalize_shard, [(v, i) for i in range(NS)], chunksize=1)
        print(f"finalize {v}: authors {sum(a for a, _ in r)}, author-era slots kept {sum(k for _, k in r)}, {time.time() - t0:.0f}s", flush=True)
    else:
        import pyarrow.parquet as pq
        for v in sorted(os.listdir(STORE)):
            n = w = 0; e = Counter()
            for f in glob.glob(str(STORE / v / "*.parquet")):
                t = pq.read_table(f, columns=["era", "n_words"]).to_pydict(); n += len(t["era"]); w += sum(t["n_words"]); e.update(t["era"])
            print(f"{v:10s} slots {n:8d} words {w / 1e6:9.1f}M by era {dict(sorted(e.items()))} size {sum(os.path.getsize(f) for f in glob.glob(str(STORE / v / '*.parquet'))) / 1e9:.2f} GB")
