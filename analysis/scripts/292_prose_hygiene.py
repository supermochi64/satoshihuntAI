"""Phase 3 of the prose e2e harness, part 1: ONE uniform text-hygiene rule for every account, and the recompute of every row whose text it changes.  (28 Nov 2026)

WHY  140 clean() removes only '>' / '|' quote lines, one-line 'X wrote:' attributions and the text after a '-- ' line; finalize drops paragraphs an author repeats.
     Quoted text in other conventions, forwarded e-mails, PGP blocks, pasted machine text (headers, logs, shell sessions, stack traces), code and
     constructed e-mails stayed in the store and therefore in every verifier / idiolect / habit row - for strangers AND for Satoshi.  The same rule is now
     applied to every unit of the store, to Satoshi's own queries and to every probe query, and every row whose text changes is recomputed with the
     unchanged production code paths (no model is refitted).

THE CLEANER (clean_doc, applied to every document; then clean_row on the author-era row).  Order:
  1 quote blocks       <quote>..</quote>, <blockquote>..</blockquote>, [quote..]..[/quote] (innermost first, nested); an orphan closing tag removes from the
                       start of its paragraph; an orphan opening tag removes to the end of its paragraph                                           -> quote
  2 forwarded mail     a line '--- Forwarded message ---', 'Begin forwarded message:', '-----Forwarded by' cuts the rest of the document      -> forward
  3 embedded e-mail    an Outlook reply header ('----- Original Message -----' or a rule of >= 5 '-'/'_') followed by header lines, or a run of >= 2
                       consecutive header lines (From/To/Cc/Subject/Date/Sent/Newsgroups/Message-ID/Received/... ': value'; folded continuation lines
                       allowed) holding one of From/To/Subject/Date/Sent/Newsgroups/Received/Message-ID, or one line with >= 2 glued headers: when the
                       document already has own text before it (top-posting; pasted or constructed e-mail) the rest of the document is cut; when it
                       has none (bottom-posting under an attribution header whose '>' lines 140 removed) only the header lines and the
                       punctuation-only lines after them are dropped                                                                             -> email
  4 PGP                '-----BEGIN PGP SIGNED MESSAGE-----' and its 'Hash:' line; every BEGIN PGP SIGNATURE / PUBLIC KEY / MESSAGE .. END block (an
                       unterminated block runs to the end of the document)                                                                         -> pgp
  5 quote lines        lines starting (after blanks) with '>', '|', '&gt;', or 'XY>' initials (1-4 letters); runs of >= 2 lines starting with ']' or '}';
                       attributions: 'On <date>, X wrote' (with or without colon, also when the colon/'wrote:' wrapped onto the next line), 'In article
                       <..> X wrote', a one-clause line of <= 20 words ending in 'wrote:' / 'writes:' / 'said:' (no '. ' inside: a prose sentence that
                       introduces a quote stays), 'X wrote in message' + its 'news:..' line, 'In article <id>', 'Quoting X:'                     -> quote
  6 machine text       mail / news transport headers on their own (Received, Return-Path, Message-ID, Content-*, MIME-Version, X-*, NNTP-*, Xref, Path,
                       Delivered-To); HTTP request / status lines and HTTP header lines; SMTP dialogue; telnet 'Trying a.b.c.d' / 'Connected to' /
                       'Escape character'; log lines starting with an ISO or syslog timestamp; IRC lines '[hh:mm] <nick>' / '<nick> '; shell prompts
                       ('$ cmd', '% cmd', '# cmd', '>>> ', 'user@host:path$ ', 'C:\\dir> '); stack traces ('at a.b(..)', 'Traceback', 'File "..", line n',
                       'Exception in thread', 'x.y.FooException:', 'Caused by:', '... n more', gdb '#n 0x.. in')                                -> machine
  7 code lines         224's CODELINE rule (regex read verbatim from 224) AND either a preprocessor line or >= 6 % of the line's non-blank characters
                       being code punctuation ;{}()=<>*&|[] (12 % on lines longer than 120 characters, i.e. unwrapped forum paragraphs), so a prose
                       line that mentions foo(), a::b or 'A -> B' stays (thresholds fixed after the validation samples, 28 Nov 16:15)            -> code
  8 signature          a line that is exactly '--' or '-- ' cuts the rest of the document when own text precedes it, else only that line goes   -> signature
  row level            finalize's repeated-paragraph rule (140: a paragraph of >= 6 words in >= 3 documents and >= 4 % of the row's documents is
                       removed everywhere), then documents shorter than 60 characters are dropped (finalize's threshold)                          -> signature
  Every removal is counted in words per category.  Nothing is keyed to venue, author or era: the same function runs on every row.

PRE-REGISTRATION (written 28 Nov 2026 ~16:20, before the cleaner was run on the full store and before any phase-3 probe was scored)
  A  rows   The row set is FIXED: no row enters or leaves any pool, cohort or universe; a row whose cleaned text falls below a pipeline's minimum keeps its
            place with its cleaned vector (counts reported); a row with no text left is unavailable (avail = False) in the verifier pools.  A row is
            "changed" when any document differs after cleaning; unchanged rows keep their vectors.  Changed rows are recomputed with the unchanged code:
            141 (+ production stats.npz) and the production projection (265 base_proj: per-group mean/sd as 142, LDA P) -> backend Y / nv / n;
            LUAR-CRUD canon_ne windows of 266 (same seed rule) -> the U view (realnap k10 and group centring as 269, centring means recomputed);
            224 rows (CAP sampling seed and CODELINE as 224) -> idiolect matrices (df / idf recomputed by 291's idio code); 163 count() on the cleaned
            row text -> habit counts.  The production models (141 stats, LDA/PLDA, realnap, 224 forms) are NOT refitted.
            Probe queries: the de-duplicated query slots (e2e291q / g / g4) are cleaned by the same rule; the round-1 shingle de-duplication is not
            redone (dropped documents stay dropped).  Probes left with < 5,000 words after cleaning are dropped (counted).  The disguise (268 btpt,
            seed rule unchanged) is redone on the CLEANED G and G4 query text (G4 had no disguised variant before).
            Satoshi's queries are his store rows (named SATOSHI|email / SATOSHI|forum, crypto satoshi-list, btalk satoshi), cleaned by the same rule.
  Runtime   estimated before the recompute; if it exceeds ~24 h of box time the recompute is not started.
  Scoring, channels, the combined statistic and the gates: 293_prose_phase3.py docstring (same date, same pre-registration).

STAGES (box; work dir ~/satoshis_ssd/e2e292; cleaned changed rows -> /mnt/usb/satoshis_data/claude_ml/store_p3{u,s}/<venue>/)
  sample N SEED    clean N random documents per venue (no writing to the store) -> snippets (before / removed / after) in WD/sample_<SEED>.txt
  scan             every row of the USB store (backend venues, probe venues) and the SSD store (224 venues): per-row word counts by category, changed
                   flag, 163 counts of the cleaned row; changed rows written to store_p3u / store_p3s       -> WD/scan/<root>_<venue>.npz, WD/scan_summary.json
  estimate         runtime estimate of the recompute from the changed-row counts and measured throughputs -> WD/estimate.json
  embed            141 on the changed backend rows + production projection -> WD/views_p3/backend_minch5.pt (+ symlinks of every other views file);
                   control: 40 unchanged backend rows re-embedded through the same path must give cos >= 0.9999
  luar             LUAR-CRUD canon_ne on the changed backend rows -> WD/pu_p3/luar/LUAR-CRUD_canon_ne.full.npy (copy of production + replaced rows)
  idio224          224 features of the changed 224 rows -> WD/variant_p3/profiles.npz, rows.json (same row order), cands.pkl symlink
  probes           cleaned probe-query venues e2e292q / e2e292g / e2e292g4 (USB store dir, own data), then 291 embed path and LUAR for them
usage: python 292_prose_hygiene.py STAGE [args]"""
import collections, glob, html, importlib.util, json, os, random, re, sys, time, zlib
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; SSD = Path(os.path.expanduser("~/satoshis_ssd")); WD = SSD / "e2e292"
USB = Path("/mnt/usb/satoshis_data/claude_ml"); USTORE = USB / "store"; SSTORE = SSD / "store"; P3U = USB / "store_p3u"; P3S = USB / "store_p3s"
CATS = ("quote", "forward", "email", "pgp", "machine", "code", "signature")
U_VENUES = ["slashdot", "reddit", "reddit2", "hn", "hn2", "usenet", "usenet2", "lists", "lists2", "crypto", "so", "btalk", "named"]     # backend (141 store)
S_VENUES = ["slashdot", "reddit", "hn", "usenet", "lists", "btalk", "reddit2", "hn2", "usenet2", "lists2", "named"]                  # 224 store (SSD)
Q_VENUES = ["e2e291q", "e2e291g", "e2e291g4"]                                                                                         # probe query slots


def mod(name, file):
    if name in sys.modules: return sys.modules[name]
    sp = importlib.util.spec_from_file_location(name, HERE / file); m = importlib.util.module_from_spec(sp); sys.modules[name] = m; sp.loader.exec_module(m); return m


def log(*a): print(time.strftime("%H:%M:%S"), *a, flush=True)


# ---------------------------------------------------------------- the cleaner
_CODELINE = None
def codeline():
    """224's CODELINE regex, read from 224 without importing it (224 imports pyarrow and reads env at import time; the regex text is copied verbatim)"""
    global _CODELINE
    if _CODELINE is None:
        src = open(HERE / "224_variant_profile.py").read(); m = re.search(r'CODELINE = re\.compile\((r".*?")\s*\n\s*(r".*?")\)', src, re.S)
        _CODELINE = re.compile(eval(m.group(1)) + eval(m.group(2)))
    return _CODELINE


QBLOCK = re.compile(r"(?is)<(quote|blockquote)\b[^>]*>(?:(?!<\1\b).)*?</\1\s*>|\[quote\b[^\]]*\](?:(?!\[quote\b).)*?\[/quote\]")
QOPEN = re.compile(r"(?i)<(?:quote|blockquote)\b[^>]*>|\[quote\b[^\]]*\]"); QCLOSE = re.compile(r"(?i)</(?:quote|blockquote)\s*>|\[/quote\]")
FWD = re.compile(r"(?i)^\s*(?:-{2,}\s*(?:forwarded message|forwarded by|begin forwarded message)\b|begin forwarded message\s*:)")       # always cut the rest
ORIG = re.compile(r"(?i)^\s*(?:-{2,}\s*original message\s*-*\s*$|[-_]{5,}\s*$)")                                                     # Outlook reply header
HNAMES = ("from|to|cc|bcc|subject|date|sent|reply-to|newsgroups|organi[sz]ation|message-id|references|in-reply-to|path|lines|received|return-path|content-type|"
          "content-transfer-encoding|mime-version|x-[a-z0-9-]+|delivered-to|sender|precedence|list-[a-z-]+|errors-to|importance|thread-topic|thread-index|"
          "nntp-posting-host|nntp-posting-date|xref|user-agent|mailing-list|approved|followup-to|distribution|keywords|summary|envelope-to")
def alt(items):
    """one regex from alternatives; a leading (?i) becomes a scoped (?i:...) group"""
    return re.compile("|".join(f"(?i:{x[4:]})" if x.startswith("(?i)") else f"(?:{x})" for x in items))


HDR = re.compile(rf"(?i)^\s*(?:{HNAMES})\s*:\s*\S"); HKEY = re.compile(r"(?i)^\s*(from|to|subject|date|sent|newsgroups|received|message-id)\s*:")
HGLUE = re.compile(r"(?i)(?:^|\S)(?:from|to|subject|date|sent|cc)\s*:\s*\S")
MACHINE = alt([
    r"(?i)^\s*(?:received|return-path|message-id|content-type|content-transfer-encoding|content-disposition|mime-version|x-[a-z0-9-]+|nntp-posting-[a-z]+|xref|path|delivered-to|envelope-to|dkim-signature|authentication-results)\s*:\s*\S",
    r"^\s*(?:HTTP/\d\.\d\s+\d{3}\b|(?:GET|POST|HEAD|PUT|DELETE|OPTIONS|CONNECT|TRACE)\s+\S+\s+HTTP/\d)",
    r"(?i)^\s*(?:host|accept|accept-[a-z]+|connection|cookie|set-cookie|server|location|last-modified|etag|cache-control|content-length|content-encoding|transfer-encoding|keep-alive|referer|pragma|expires|vary|authorization|www-authenticate|user-agent|if-modified-since|x-powered-by)\s*:\s*\S.{0,200}$",
    r"(?i)^\s*(?:HELO|EHLO)\s+\S+\s*$|^\s*(?:MAIL FROM|RCPT TO)\s*:|^\s*(?:DATA|QUIT|RSET)\s*$|^\s*[2345]\d\d[ -]\S.{0,120}(?:ESMTP|SMTP|\bok\b|bye|closing|ready|accepted|queued)",
    r"^\s*Trying \d+\.\d+\.\d+\.\d+|^\s*Connected to \S+\s*$|^\s*Escape character is",
    r"^\s*\[?\d{4}[-/.]\d\d[-/.]\d\d[ T]\d\d:\d\d(?::\d\d)?",
    r"^\s*\[?(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) [ \d]\d \d\d:\d\d:\d\d\b",
    r"^\s*\[\d\d:\d\d(?::\d\d)?\]\s*(?:<[^>\s]{1,24}>|\*\s*\S)|^\s*<[@+%]?[\w\[\]|^`{}\\-]{1,20}>\s+\S",
    r"^\s*(?:(?:\$|%|#)\s+|>>>\s*)(?:sudo\s+)?(?:\./|~/|/)?[a-z][\w.+-]*(?:\s|$)(?!(?:is|are|of|the|and|was|i|a|it)\b)",
    r"^\s*[\w.-]+@[\w.-]+:\S*\s*[$#%]\s|^\s*\[[\w.-]+@[\w.-]+[^\]]*\]\s*[$#%]\s|^\s*[A-Za-z]:\\[^>\n]{0,80}>\s*\S",
    r"^\s*at\s+[\w$.<>/]+\(.*\)\s*$|^\s*at\s+\S+:\d+\s*$|^\s*\(gdb\)|^\s*Program received signal |^\s*Traceback \(most recent call last\)|^\s*File \".+\", line \d+|^\s*Exception in thread \"|^\s*(?:[\w$]+\.)+[\w$]*(?:Exception|Error)\b(?::|\s*$)|^\s*Caused by: |^\s*\.\.\. \d+ more\s*$|^\s*#\d+\s+0x[0-9a-fA-F]+ in ",
])
QLINE = re.compile(r"^\s*(?:>|\||&gt;|[A-Za-z]{1,4}>(?=\s|>|$))"); QWEAK = re.compile(r"^\s*[\]}]")
ATTR = alt([
    r"(?i)^\s*on\b.{4,250}\b(?:wrote|writes|schrieb|a écrit|escribió|skrev)\b.{0,60}$",
    r"(?i)^\s*in (?:article|message|<).{0,250}\b(?:wrote|writes)\b.{0,40}$",
    r"(?i)^(?!.*[.?!]\s)(?=(?:\S+\s+){0,19}\S+\s*$).{0,250}\b(?:wrote|writes|said)\s*:\s*$",
    r"(?i)\bwrote in (?:message|news:)", r"^\s*In article <[^>\s]+>,?\s*$", r"(?i)^\s*quoting .{1,120}:\s*$", r"(?i)^\s*(?:wrote|writes)\s*:\s*$",
])
ONDATE = re.compile(r"(?i)^\s*on\b.{0,120}\d.{0,200}$"); NEWS = re.compile(r"(?i)^\s*news:\S+")
PGPB = re.compile(r"^\s*-----BEGIN PGP (SIGNATURE|PUBLIC KEY BLOCK|PRIVATE KEY BLOCK|MESSAGE|SIGNED MESSAGE)-----"); PGPE = re.compile(r"^\s*-----END PGP [A-Z ]+-----")
SIG = re.compile(r"^-- ?$"); CPP = re.compile(r"^\s*#\s*(?:include|define|if|endif|ifdef|ifndef|pragma)\b"); CODEP = re.compile(r"[;{}()=<>*&|\[\]]")
PARA = re.compile(r"\n\s*\n"); norm = lambda s: re.sub(r"\W+", " ", s.lower()).strip()
nw = lambda s: len(s.split())


def _block_quotes(t, rem):
    """step 1: nested quote blocks, orphan tags"""
    for _ in range(20):
        m = QBLOCK.search(t)
        if not m: break
        rem["quote"] += nw(re.sub(r"<[^>]+>|\[/?quote[^\]]*\]", " ", m.group(0))); t = t[:m.start()] + "\n" + t[m.end():]
    while True:
        m = QCLOSE.search(t)
        if not m: break
        a = t.rfind("\n\n", 0, m.start()); a = 0 if a < 0 else a; rem["quote"] += nw(re.sub(r"<[^>]+>|\[/?quote[^\]]*\]", " ", t[a:m.end()])); t = t[:a] + "\n" + t[m.end():]
    while True:
        m = QOPEN.search(t)
        if not m: break
        b = t.find("\n\n", m.end()); b = len(t) if b < 0 else b; rem["quote"] += nw(re.sub(r"<[^>]+>|\[/?quote[^\]]*\]", " ", t[m.start():b])); t = t[:m.start()] + t[b:]
    return t


def clean_doc(t, rem=None, trace=None):
    """one document -> cleaned text; rem: Counter of removed words per category; trace: list of (category, removed text) for inspection"""
    rem = rem if rem is not None else collections.Counter(); CL = codeline()
    def drop(cat, s):
        k = nw(s)
        if k: rem[cat] += k
        if trace is not None and s.strip(): trace.append((cat, s))
    t = (t or "").replace("\r", "")
    if "<" in t or "[" in t:
        r0 = rem["quote"]; t2 = _block_quotes(t, rem)
        if trace is not None and t2 != t: trace.append(("quote", f"[quote blocks, {rem['quote'] - r0} words]"))
        t = t2
    L = t.split("\n"); out = []; i = 0; n = len(L)
    while i < n:
        l = L[i]; s = l.strip()
        if not s: out.append(l); i += 1; continue
        if FWD.match(l): drop("forward", "\n".join(L[i:])); break
        # Outlook reply header / embedded e-mail: marker and / or >= 2 consecutive header lines with a key header, or glued headers on one line.
        # Own text before it (top-posting, a pasted or constructed mail): cut the rest.  Nothing before it (bottom-posting under an attribution
        # header whose '>' lines 140 already removed): drop the header lines and the punctuation-only lines after them, keep what follows.
        j = i + 1 if ORIG.match(l) else i; mk = j > i; key = False
        while j < n and (HDR.match(L[j]) or (j > i and L[j][:1] in (" ", "\t") and L[j].strip() and HDR.match(L[j - 1] if not mk or j > i + 1 else ""))):
            key |= bool(HKEY.match(L[j])); j += 1
        hdrs = sum(1 for x in L[i:j] if HDR.match(x)); glued = HKEY.match(l) and len(HGLUE.findall(l)) >= 2 and len(l) < 400
        if (hdrs >= 2 and key) or (mk and hdrs >= 1 and key) or (mk and re.search(r"(?i)original message", l)) or glued:
            if glued: j = i + 1
            if any(re.search(r"[A-Za-z]{2}", x) for x in out): drop("email", "\n".join(L[i:])); break
            while j < n and not re.search(r"[A-Za-z0-9]", L[j]): j += 1
            drop("email", "\n".join(L[i:j])); i = j; continue
        if PGPB.match(l):
            kind = PGPB.match(l).group(1)
            if kind == "SIGNED MESSAGE":
                j = i + 1
                while j < n and re.match(r"(?i)^\s*hash:\s*\S|^\s*$", L[j]) and j < i + 3: j += 1
                drop("pgp", "\n".join(L[i:j])); i = j; continue
            j = i + 1
            while j < n and not PGPE.match(L[j]): j += 1
            drop("pgp", "\n".join(L[i:j + 1])); i = j + 1; continue
        if PGPE.match(l): drop("pgp", l); i += 1; continue
        if QLINE.match(l): drop("quote", l); i += 1; continue
        if QWEAK.match(l) and ((i + 1 < n and QWEAK.match(L[i + 1])) or (out and QWEAK.match(out[-1] if out else ""))): drop("quote", l); i += 1; continue
        if ATTR.search(l) and len(l) <= 300:
            drop("quote", l); i += 1
            if i < n and NEWS.match(L[i]): drop("quote", L[i]); i += 1
            continue
        if i + 1 < n and ONDATE.match(l) and len(l) <= 250 and re.match(r"(?i)^\s*\S.{0,120}\b(?:wrote|writes)\b.{0,40}$", L[i + 1]) and len(L[i + 1]) <= 200:
            drop("quote", l + "\n" + L[i + 1]); i += 2; continue
        if MACHINE.search(l): drop("machine", l); i += 1; continue
        if CL.search(l) and (CPP.match(l) or len(CODEP.findall(l)) >= (0.06 if len(l.strip()) <= 120 else 0.12) * len(l.strip())): drop("code", l); i += 1; continue
        if SIG.match(l):
            if any(re.search(r"[A-Za-z]{2}", x) for x in out): drop("signature", "\n".join(L[i:])); break
            drop("signature", l); i += 1; continue
        out.append(l); i += 1
    t = "\n".join(out); t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


def clean_row(docs, trace=None):
    """all documents of one author-era row -> (cleaned docs, removed-word Counter, changed flag); finalize's repeated-paragraph rule on the cleaned docs"""
    rem = collections.Counter(); cd = []
    for d in docs:
        tr = [] if trace is not None else None; c = clean_doc(d, rem, tr); cd.append(c)
        if trace is not None: trace.append(tr)
    pc = collections.Counter()
    for t in cd:
        for p in {norm(p) for p in PARA.split(t) if len(p.split()) >= 6}: pc[p] += 1
    rep = {p for p, c in pc.items() if c >= 3 and c >= 0.04 * len(cd)}
    if rep:
        nd = []
        for t in cd:
            ps = PARA.split(t); keep = [p for p in ps if norm(p) not in rep]; rem["signature"] += sum(nw(p) for p in ps if norm(p) in rep); nd.append("\n\n".join(keep))
        cd = nd
    out = []
    for t in cd:
        if len(t) >= 60: out.append(t)
        else: rem["signature"] += nw(t)
    changed = len(out) != len(docs) or any(a != b for a, b in zip(out, docs))
    return out, rem, changed


# ---------------------------------------------------------------- stage: sample (validation on a hand-checkable sample)
def sample():
    import pyarrow.parquet as pq
    N = int(sys.argv[2]) if len(sys.argv) > 2 else 30; seed = int(sys.argv[3]) if len(sys.argv) > 3 else 0; rng = random.Random(seed); WD.mkdir(parents=True, exist_ok=True)
    venues = os.environ.get("VENUES", ",".join(U_VENUES)).split(","); pool = []; tot = collections.Counter(); totw = collections.Counter()
    for v in venues:
        fs = sorted(glob.glob(str(USTORE / v / "*.parquet")))
        if not fs: continue
        f = rng.choice(fs); t = pq.read_table(f, columns=["author", "docs"]).to_pydict(); idx = rng.sample(range(len(t["author"])), min(40, len(t["author"])))
        for j in idx:
            docs = t["docs"][j]; tr = []; cd, rem, ch = clean_row(docs, tr); tot[v] += sum(rem.values()); totw[v] += sum(nw(d) for d in docs)
            for d, trd in zip(docs, tr):
                for cat, s in trd: pool.append((v, t["author"][j][:3] + "...", cat, s, d))
    rng.shuffle(pool); by = collections.defaultdict(list)
    for x in pool: by[x[2]].append(x)
    pick = []; cats = [c for c in CATS if by.get(c)]
    while len(pick) < N and any(by[c] for c in cats):
        for c in cats:
            if by[c] and len(pick) < N: pick.append(by[c].pop())
    with open(WD / f"sample_{seed}.txt", "w") as fo:
        fo.write(f"share of words removed in the sampled rows: " + ", ".join(f"{v} {tot[v] / max(totw[v], 1):.3f}" for v in venues if totw[v]) + "\n\n")
        for k, (v, a, cat, s, d) in enumerate(pick):
            p = d.find(s.split("\n")[0][:60]); ctx = d[max(0, p - 300): p + len(s) + 300] if p >= 0 else d[:600]
            fo.write(f"===== #{k + 1} venue {v} | category {cat}\n--- REMOVED:\n{s[:900]}\n--- CONTEXT (original, +-300 chars):\n{ctx[:1500]}\n--- CLEANED DOC (first 600 chars):\n{clean_doc(d)[:600]}\n\n")
    log("sample written", WD / f"sample_{seed}.txt", "| removed share by venue", {v: round(tot[v] / max(totw[v], 1), 4) for v in venues if totw[v]})


# ---------------------------------------------------------------- stage: scan (every row of every store venue)
_S163 = None
def s163():
    global _S163
    if _S163 is None: _S163 = mod("s163", "163_small_screen.py")
    return _S163


def scan_job(args):
    import pyarrow as pa, pyarrow.parquet as pq
    tag, ven, f = args; part = Path(f).stem; of = WD / "scan" / f"{tag}_{ven}_{part}.npz"
    if of.exists(): return tag, ven, 0
    t = pq.read_table(f).to_pydict(); n = len(t["author"]); w0 = np.zeros(n, np.int64); w1 = np.zeros(n, np.int64); R = np.zeros((n, len(CATS)), np.int64)
    ch = np.zeros(n, bool); nd1 = np.zeros(n, np.int32); H = None; S = s163() if tag == "u" else None; rows = {k: [] for k in ("author", "era", "n_words", "n_docs", "ym_min", "ym_max", "docs")}
    if S is not None: H = np.zeros((n, S.K), np.int32)
    for j in range(n):
        docs = t["docs"][j]; cd, rem, c = clean_row(docs); w0[j] = sum(nw(d) for d in docs); w1[j] = sum(nw(d) for d in cd); R[j] = [rem[k] for k in CATS]; ch[j] = c; nd1[j] = len(cd)
        if H is not None: H[j] = S.count("\n\n".join(cd))
        if c:
            for k in ("author", "era", "ym_min", "ym_max"): rows[k].append(t[k][j])
            rows["n_words"].append(int(w1[j])); rows["n_docs"].append(len(cd)); rows["docs"].append(cd)
    if rows["author"]:
        od = (P3U if tag == "u" else P3S) / ven; od.mkdir(parents=True, exist_ok=True); tmp = od / f"{part}.parquet.tmp"
        pq.write_table(pa.table(rows), tmp, compression="zstd"); os.replace(tmp, od / f"{part}.parquet")
    kw = dict(author=np.array(t["author"], dtype=object), era=np.array(t["era"], np.int16), w0=w0, w1=w1, rem=R, changed=ch, ndocs1=nd1)
    if H is not None: kw["habit"] = H
    tmp = str(of) + ".tmp.npz"; np.savez(tmp, **kw); os.replace(tmp, of); return tag, ven, n


def scan():
    from multiprocessing import Pool
    (WD / "scan").mkdir(parents=True, exist_ok=True); jobs = []
    for v in U_VENUES + Q_VENUES: jobs += [("u", v, f) for f in sorted(glob.glob(str(USTORE / v / "*.parquet")))]
    import hashlib
    same = {}
    for v in S_VENUES:                                         # SSD parts byte-identical to the USB part are not scanned twice (s lookups fall back to u)
        for f in sorted(glob.glob(str(SSTORE / v / "*.parquet"))):
            g = USTORE / v / Path(f).name; eq = g.exists() and os.path.getsize(g) == os.path.getsize(f) and hashlib.md5(open(f, "rb").read()).digest() == hashlib.md5(open(g, "rb").read()).digest()
            same[f"{v}/{Path(f).name}"] = bool(eq)
            if not eq: jobs.append(("s", v, f))
    json.dump(same, open(WD / "scan_s_same_as_u.json", "w")); log("SSD parts identical to USB:", sum(same.values()), "of", len(same))
    jobs.sort(key=lambda j: -os.path.getsize(j[2])); t0 = time.time(); done = 0; rows = 0
    with Pool(int(os.environ.get("NPROC", "12")), maxtasksperchild=20) as p:
        for tag, ven, n in p.imap_unordered(scan_job, jobs):
            done += 1; rows += n
            if done % 25 == 0 or done == len(jobs): log(f"scan {done}/{len(jobs)} parts | rows {rows} | {time.time() - t0:.0f}s")
    summarise()


def summarise():
    out = {}
    for f in sorted(glob.glob(str(WD / "scan" / "*.npz"))):
        if f.endswith(".tmp.npz"): continue
        tag, rest = Path(f).stem.split("_", 1); ven = rest.rsplit("_part-", 1)[0]; z = np.load(f, allow_pickle=True); o = out.setdefault(f"{tag}/{ven}", {"rows": 0, "changed": 0, "w0": 0, "w1": 0, "rem": np.zeros(len(CATS), np.int64), "empty": 0, "lt5000": 0, "lt5000_before": 0})
        o["rows"] += len(z["w0"]); o["changed"] += int(z["changed"].sum()); o["w0"] += int(z["w0"].sum()); o["w1"] += int(z["w1"].sum()); o["rem"] += z["rem"].sum(0); o["empty"] += int((z["w1"] == 0).sum())
        o["lt5000"] += int(((z["w0"] >= 5000) & (z["w1"] < 5000)).sum()); o["lt5000_before"] += int((z["w0"] >= 5000).sum())
    res = {}
    for k, o in out.items():
        res[k] = {"rows": o["rows"], "rows_changed": o["changed"], "share_rows_changed": o["changed"] / max(o["rows"], 1), "words_before": o["w0"], "words_after": o["w1"],
                  "share_words_removed": 1 - o["w1"] / max(o["w0"], 1), "share_removed_by_category": {c: float(o["rem"][i] / max(o["w0"], 1)) for i, c in enumerate(CATS)},
                  "rows_emptied": o["empty"], "rows_>=5000_words_before_falling_below": o["lt5000"], "rows_>=5000_words_before": o["lt5000_before"]}
        log(f"{k:14s} rows {o['rows']:7d} changed {res[k]['share_rows_changed']:.3f} words removed {res[k]['share_words_removed']:.4f} | " + " ".join(f"{c} {res[k]['share_removed_by_category'][c]:.4f}" for c in CATS))
    json.dump(res, open(WD / "scan_summary.json", "w"), indent=1); return res


# ---------------------------------------------------------------- recompute helpers
SV = Path(os.environ.get("VIEWS_DIR_PROD", str(SSD / "sat_views"))); PU0 = SSD / "prose_upgrade"; VDIR0 = SSD / "variant"
VP3 = WD / "views_p3"; PUP3 = WD / "pu_p3"; VDP3 = WD / "variant_p3"


def scan_rows(tag):
    """{(venue, author, era): (changed, words_after)} for every scanned row of root `tag` ('s' falls back to the identical 'u' part)"""
    out = {}; same = json.load(open(WD / "scan_s_same_as_u.json")) if tag == "s" else {}
    for f in sorted(glob.glob(str(WD / "scan" / f"{tag}_*.npz"))):
        if f.endswith(".tmp.npz"): continue
        ven = Path(f).stem.split("_", 1)[1].rsplit("_part-", 1)[0]; z = np.load(f, allow_pickle=True)
        for a, e, c, w in zip(z["author"], z["era"], z["changed"], z["w1"]): out[(ven, str(a), int(e))] = (bool(c), int(w))
    if tag == "s":
        for k, eq in same.items():
            if not eq: continue
            ven, part = k.split("/"); z = np.load(WD / "scan" / f"u_{ven}_{Path(part).stem}.npz", allow_pickle=True)
            for a, e, c, w in zip(z["author"], z["era"], z["changed"], z["w1"]): out[(ven, str(a), int(e))] = (bool(c), int(w))
    return out


def p3_docs(tag, want):
    """cleaned docs of the changed rows `want` = {venue: set((author, era))} from store_p3u / store_p3s (identical s parts read from u)"""
    import pyarrow.parquet as pq
    same = json.load(open(WD / "scan_s_same_as_u.json")) if tag == "s" else {}; out = {}
    for ven, w in want.items():
        base = P3U if tag == "u" else P3S; files = sorted(glob.glob(str(base / ven / "*.parquet")))
        if tag == "s": files = sorted(set(files) | {str(P3U / ven / Path(k).name) for k, eq in same.items() if eq and k.startswith(ven + "/") and (P3U / ven / Path(k).name).exists()})
        for f in files:
            t = pq.read_table(f, columns=["author", "era"]).to_pydict(); rr = [i for i, (a, e) in enumerate(zip(t["author"], t["era"])) if (a, int(e)) in w]
            if rr:
                d = pq.read_table(f, columns=["author", "era", "docs"]).take(rr).to_pydict()
                for a, e, dd in zip(d["author"], d["era"], d["docs"]): out[(ven, a, int(e))] = list(dd)
    return out


def p3_iter(tag, ven, w):
    """as p3_docs for one venue, one source part at a time (memory): yields {(venue, author, era): docs}"""
    import pyarrow.parquet as pq
    same = json.load(open(WD / "scan_s_same_as_u.json")) if tag == "s" else {}; base = P3U if tag == "u" else P3S; files = sorted(glob.glob(str(base / ven / "*.parquet")))
    if tag == "s": files = sorted(set(files) | {str(P3U / ven / Path(k).name) for k, eq in same.items() if eq and k.startswith(ven + "/") and (P3U / ven / Path(k).name).exists()})
    for f in files:
        t = pq.read_table(f, columns=["author", "era"]).to_pydict(); rr = [i for i, (a, e) in enumerate(zip(t["author"], t["era"])) if (a, int(e)) in w]
        if rr:
            d = pq.read_table(f, columns=["author", "era", "docs"]).take(rr).to_pydict(); yield {(ven, a, int(e)): list(dd) for a, e, dd in zip(d["author"], d["era"], d["docs"])}


def orig_docs(root, want):
    import pyarrow.parquet as pq
    out = {}
    for ven, w in want.items():
        for f in sorted(glob.glob(str(root / ven / "*.parquet"))):
            t = pq.read_table(f, columns=["author", "era"]).to_pydict(); rr = [i for i, (a, e) in enumerate(zip(t["author"], t["era"])) if (a, int(e)) in w]
            if rr:
                d = pq.read_table(f, columns=["author", "era", "docs"]).take(rr).to_pydict()
                for a, e, dd in zip(d["author"], d["era"], d["docs"]): out[(ven, a, int(e))] = list(dd)
    return out


def write_venue(name, recs, part=0):
    """recs [(author, era, docs)] -> USB store venue `name` (own data), part `part`"""
    import pyarrow as pa, pyarrow.parquet as pq
    rows = {k: [] for k in ("author", "era", "n_words", "n_docs", "ym_min", "ym_max", "docs")}
    for a, e, docs in recs:
        for k, x in (("author", a), ("era", int(e)), ("n_words", sum(nw(d) for d in docs)), ("n_docs", len(docs)), ("ym_min", 0), ("ym_max", 0), ("docs", list(docs))): rows[k].append(x)
    od = USTORE / name; od.mkdir(parents=True, exist_ok=True); pq.write_table(pa.table(rows), od / f"part-{part:02d}.parquet", compression="zstd")


def group_of(v, a):
    """142's normalisation group (base_proj stats key) of a backend row"""
    if v == "hn2": return "hn"
    if v == "named":
        if a.startswith("cand:un7_sd_"): return "slashdot"
        if a.startswith("cand:un7_rd_"): return "reddit"
        return "btalk" if a.split("|")[-1] in ("forum", "comment") else "lists"
    return v


def link_all(src, dst, skip=()):
    dst.mkdir(parents=True, exist_ok=True)
    for p in src.iterdir():
        if p.name in skip or (dst / p.name).exists() or (dst / p.name).is_symlink(): continue
        os.symlink(p, dst / p.name)


def embed141(venues, vd):
    """unchanged 141 embed of store venues into views dir vd (stats / vocab of production)"""
    import subprocess
    vd.mkdir(parents=True, exist_ok=True)
    for f in ("stats.npz", "vocab500.json"):
        if not (vd / f).exists(): os.symlink(SV / f, vd / f)
    r = subprocess.run([sys.executable, str(HERE / "141_views.py"), "embed", *venues], env=dict(os.environ, VIEWS_DIR=str(vd), NWORK=os.environ.get("NWORK", "10"))); assert r.returncode == 0


def project(vd, venue, groups):
    """slot vectors of an embedded venue -> production projection (per-group mean / sd of 265 base_proj, LDA P); groups: per slot"""
    import torch
    bp = torch.load(PU0 / "base_proj.pt", weights_only=False); meta = json.load(open(vd / venue / "slots.json")); n = np.load(vd / venue / "n_chunks.npy").astype(np.float32); Y = {}
    for k in "SL":
        X = torch.from_numpy(np.load(vd / venue / f"{k}_slot.npy").astype(np.float32)); P = bp["P"][k]; out = torch.empty(len(meta), P.shape[1])
        for j in range(len(meta)): mu, sd = bp["stats"][k][groups[j]]; out[j] = ((X[j] - mu) / sd) @ P
        Y[k] = out
    return meta, n, Y


# ---------------------------------------------------------------- stage: embed (changed backend rows)
def embed():
    import torch
    Z = torch.load(SV / "backend_minch5.pt", weights_only=False); V = np.asarray(Z["venue"]).astype(str); A = list(Z["author"]); E = np.asarray(Z["era"]).astype(int)
    sc = scan_rows("u"); ch = [i for i in range(len(V)) if sc.get((V[i], A[i], int(E[i])), (False, 0))[0]]; log(f"backend rows {len(V)} | changed {len(ch)} | not scanned {sum(1 for i in range(len(V)) if (V[i], A[i], int(E[i])) not in sc)}")
    want = collections.defaultdict(set)
    for i in ch: want[V[i]].add((A[i], int(E[i])))
    rng = random.Random(292); unch = [i for i in range(len(V)) if V[i] != "named" and not sc.get((V[i], A[i], int(E[i])), (True, 0))[0]]; ctl = sorted(rng.sample(unch, 40))
    cw = collections.defaultdict(set)
    for i in ctl: cw[V[i]].add((A[i], int(E[i])))
    od = orig_docs(USTORE, cw); vens = []; empty = []
    import shutil
    found = set()
    for v in sorted(set(V[ch])):                                   # one source part at a time (all cleaned docs at once need > 20 GB)
        if (USTORE / f"p3_{v}").exists(): shutil.rmtree(USTORE / f"p3_{v}")      # own venue from the killed first attempt
        part = 0
        for docs in p3_iter("u", v, want[v]):
            recs = [(a, e, dd) for (_, a, e), dd in docs.items() if dd]; found |= {k for k, dd in docs.items() if dd}
            if recs: write_venue(f"p3_{v}", recs, part); part += 1
            del docs, recs
        if part: vens.append(f"p3_{v}")
        log(f"venue {v}: {part} parts written")
    empty = [i for i in ch if (V[i], A[i], int(E[i])) not in found]
    log("emptied rows", len(empty))
    write_venue("p3_ctl", [(f"{V[i]}\t{A[i]}", int(E[i]), od[(V[i], A[i], int(E[i]))]) for i in ctl]); vens.append("p3_ctl")
    vd = WD / "views_emb"; t0 = time.time(); embed141(vens, vd); log(f"141 embed of {len(vens)} venues ({time.time() - t0:.0f}s)")
    row = {(V[i], A[i], int(E[i])): i for i in range(len(V))}; Yn = {k: Z["Y"][k].clone() for k in "SL"}; nv = {k: np.asarray(Z["nv"][k], np.float32).copy() for k in "SL"}; n = np.asarray(Z["n"], np.float32).copy(); done = set()
    for ven in vens:
        if ven == "p3_ctl": continue
        v = ven[3:]; meta = json.load(open(vd / ven / "slots.json")); meta, nch, Y = project(vd, ven, [group_of(v, a) for a, _, _ in meta])
        idx = [row[(v, a, int(e))] for a, e, _ in meta]
        for k in "SL": Yn[k][idx] = Y[k].to(Yn[k].dtype); nv[k][idx] = nch
        n[idx] = nch; done |= set(idx)
    meta, nch, Y = project(vd, "p3_ctl", [group_of(*json.load(open(vd / "p3_ctl" / "slots.json"))[j][0].split("\t", 1)) for j in range(40)])
    cres = []
    for j, (a, e, _) in enumerate(meta):
        v, a0 = a.split("\t", 1); i = row[(v, a0, int(e))]
        cres.append({"venue": v, **{f"cos_{k}": float(torch.nn.functional.cosine_similarity(Y[k][j], Z["Y"][k][i].float(), dim=0)) for k in "SL"}, "n_backend": float(Z["n"][i]), "n_reembed": float(nch[j])})
    unav = np.array(sorted(set(empty) | (set(ch) - done)), np.int64); Zn = dict(Z); Zn["Y"] = Yn; Zn["nv"] = nv; Zn["n"] = n
    VP3.mkdir(parents=True, exist_ok=True); torch.save(Zn, VP3 / "backend_minch5.pt"); np.save(VP3 / "unavail_p3.npy", unav); link_all(SV, VP3, skip=("backend_minch5.pt",))
    js = {"backend_rows": len(V), "changed": len(ch), "replaced": len(done), "unavailable_after_cleaning": int(len(unav)), "below_5_chunks_after": int(((n < 5) & (np.asarray(Z["n"]) >= 5)).sum()),
          "control_unchanged_rows": {k: [round(float(np.quantile([c[k] for c in cres], q)), 6) for q in (0, .5, 1)] for k in ("cos_S", "cos_L")}, "control_rows": cres}
    json.dump(js, open(WD / "embed_p3.json", "w"), indent=1); log("embed p3", {k: v for k, v in js.items() if k != "control_rows"})


# ---------------------------------------------------------------- stage: luar (changed backend rows, LUAR-CRUD canon_ne)
MODEL, VARIANT = "LUAR-CRUD", "canon_ne"
def _luar_job(args):
    E6 = mod("e266", "266_luar_embed.py"); recs = args
    segs = [E6.windows(d, k) for k, d in recs]; return E6.encode(MODEL, segs, [VARIANT])[VARIANT], [len(s) for s in segs]


_LU = {}
def luar_embed(recs, bs=32):
    """recs [(key 'venue|author|era', docs)] -> float16 (n, 512) LUAR-CRUD canon_ne episode embeddings (266 windows / tokenizer / model, unchanged)"""
    import torch
    from multiprocessing import get_context
    E6 = mod("e266", "266_luar_embed.py"); sys.path.insert(0, str(HERE)); import gpu_pick
    out = np.zeros((len(recs), 512), np.float16); jobs = [recs[s:s + bs] for s in range(0, len(recs), bs)]; t0 = time.time()
    if "pool" not in _LU:                                                                         # one pool / model per process; workers forked before CUDA init (as 266)
        _LU["pool"] = get_context("fork").Pool(int(os.environ.get("NWORK_LUAR", "6"))); _LU["dev"] = gpu_pick.pick(2500); _LU["model"] = E6.load_model(MODEL, _LU["dev"])
    pool, dev, model = _LU["pool"], _LU["dev"], _LU["model"]
    with torch.inference_mode():
        for ji, (A_, ns) in enumerate(pool.imap(_luar_job, jobs)):
            A_ = torch.from_numpy(A_.astype(np.int64)); base = ji * bs
            for s in range(0, len(A_), 24):
                ids = A_[s:s + 24].to(dev); msk = (ids != E6.PAD).long(); L = int(msk.sum(-1).max()); ids = ids[..., :max(L, 2)]; msk = msk[..., :max(L, 2)]
                with torch.autocast("cuda", dtype=torch.float16, enabled=(dev == "cuda")): e = model(ids, msk)
                out[base + s: base + s + len(ids)] = e.float().cpu().numpy().astype(np.float16)
            if ji % 50 == 0: log(f"   LUAR {base + len(A_)}/{len(recs)} ({time.time() - t0:.0f}s)")
    return out


def luar():
    import torch
    Z = torch.load(SV / "backend_minch5.pt", weights_only=False); V = np.asarray(Z["venue"]).astype(str); A = list(Z["author"]); E = np.asarray(Z["era"]).astype(int); N = len(V)
    sc = scan_rows("u"); ch = [i for i in range(N) if sc.get((V[i], A[i], int(E[i])), (False, 0))[0]]; want = collections.defaultdict(set)
    for i in ch: want[V[i]].add((A[i], int(E[i])))
    arr = np.load(PU0 / "luar" / f"{MODEL}_{VARIANT}.full.npy"); done = np.load(PU0 / "luar" / f"{MODEL}_done.npy"); vi = E6_variants().index(VARIANT)
    rng = random.Random(2921); unch = [i for i in range(N) if V[i] != "named" and not sc.get((V[i], A[i], int(E[i])), (True, 0))[0] and done[vi, i]]; ctl = sorted(rng.sample(unch, 40)); cw = collections.defaultdict(set)
    for i in ctl: cw[V[i]].add((A[i], int(E[i])))
    od = orig_docs(USTORE, cw); new = arr.copy(); dn = done.copy(); idx_all = []; emp = []; t0 = time.time()
    X = luar_embed([(f"{V[i]}|{A[i]}|{int(E[i])}", od[(V[i], A[i], int(E[i]))]) for i in ctl]); idx = []
    pos = {(V[i], A[i], int(E[i])): i for i in ch}; found = set()
    for v in sorted(want):                                         # one source part at a time (memory)
        for docs in p3_iter("u", v, want[v]):
            iv = [pos[k] for k, dd in docs.items() if dd]; found |= set(iv)
            if iv: new[iv] = luar_embed([(f"{v}|{A[i]}|{int(E[i])}", docs[(v, A[i], int(E[i]))]) for i in iv]); idx_all += iv
            del docs
        log(f"LUAR venue {v} done ({time.time() - t0:.0f}s)")
    emp = [i for i in ch if i not in found]
    c = X.astype(np.float32); p = arr[ctl].astype(np.float32); cos = (c * p).sum(1) / (np.linalg.norm(c, axis=1) * np.linalg.norm(p, axis=1) + 1e-9); idx = idx_all
    new[emp] = 0; dn[:, emp] = False
    od_ = PUP3 / "luar"; od_.mkdir(parents=True, exist_ok=True); link_all(PU0, PUP3, skip=("luar",))
    np.save(od_ / f"{MODEL}_{VARIANT}.full.npy", new); np.save(od_ / f"{MODEL}_{VARIANT}.npy", new[:N]); np.save(od_ / f"{MODEL}_done.npy", dn)
    if not (od_ / "keys.json").exists(): os.symlink(PU0 / "luar" / "keys.json", od_ / "keys.json")
    js = {"changed": len(ch), "replaced": len(idx), "emptied": len(emp), "control_cos_unchanged_rows_q0_q50_q100": [float(x) for x in np.quantile(cos, [0, .5, 1])]}
    json.dump(js, open(WD / "luar_p3.json", "w"), indent=1); log("luar p3", js)


def E6_variants(): return ["raw", "canon", "canon_ne", "canon_cw"]


# ---------------------------------------------------------------- stage: idio224 (changed 224 rows)
def _i224_job(args):
    import pickle
    V2 = mod("v224", "224_variant_profile.py"); G = _i224_job.G if hasattr(_i224_job, "G") else None
    if G is None: G = _i224_job.G = pickle.load(open(VDIR0 / "cands.pkl", "rb"))
    out = []
    for j, v, a, e, docs in args:
        n = sum(len(d.split()) for d in docs)
        if n > V2.CAP:
            docs = list(docs); random.Random(zlib.crc32(f"{v}|{a}|{e}".encode())).shuffle(docs); kp, w = [], 0
            for d in docs:
                kp.append(d); w += len(d.split())
                if w >= V2.CAP: break
            docs, n = kp, w
        lw = [x.lower() if x[0].isalpha() else None for x in V2.toks("\n".join(docs))]; c = collections.Counter()
        for w_, k_ in collections.Counter(x for x in lw if x).items():
            i = G["U"].get(w_)
            if i is not None: c[i] += k_
        for x, y in zip(lw, lw[1:]):
            if x is not None and y is not None and x in G["FIRST"]:
                i = G["B"].get(x + " " + y)
                if i is not None: c[i] += 1
        out.append((j, int(n), np.fromiter(c.keys(), np.uint32, len(c)), np.fromiter((min(x, 65535) for x in c.values()), np.uint16, len(c))))
    return out


def idio224():
    from multiprocessing import Pool
    meta = json.load(open(VDIR0 / "rows.json")); Zp = np.load(VDIR0 / "profiles.npz"); ip, ix, dt = Zp["indptr"], Zp["indices"], Zp["data"]; sc = scan_rows("s")
    ch = [j for j, (v, a, e, n) in enumerate(meta) if sc.get((v, a, int(e)), (False, 0))[0]]; miss = sum(1 for (v, a, e, n) in meta if (v, a, int(e)) not in sc); want = collections.defaultdict(set)
    for j in ch: want[meta[j][0]].add((meta[j][1], int(meta[j][2])))
    log(f"224 rows {len(meta)} | changed {len(ch)} | not scanned {miss}"); res = {}; t0 = time.time(); emptied = 0
    pos = {(meta[j][0], meta[j][1], int(meta[j][2])): j for j in ch}
    with Pool(int(os.environ.get("NPROC", "12"))) as p:
        for v in sorted(want):                                     # one source part at a time (memory)
            for docs in p3_iter("s", v, want[v]):
                items = [(pos[k], k[0], k[1], k[2], dd) for k, dd in docs.items()]; del docs
                for r in p.imap_unordered(_i224_job, [items[s_:s_ + 200] for s_ in range(0, len(items), 200)]):
                    for j, n, ii, cc in r: res[j] = (n, ii, cc)
                del items
            log(f"   224 venue {v}: rows {len(res)}/{len(ch)} ({time.time() - t0:.0f}s)")
    for j in ch:
        if j not in res: res[j] = (0, np.zeros(0, np.uint32), np.zeros(0, np.uint16)); emptied += 1
    ind, dat, ptr, meta2 = [], [], [0], []
    for j, m in enumerate(meta):
        if j in res: n, ii, cc = res[j]; meta2.append([m[0], m[1], m[2], n])
        else: ii, cc = ix[ip[j]:ip[j + 1]], dt[ip[j]:ip[j + 1]]; meta2.append(list(m))
        ind.append(ii); dat.append(cc); ptr.append(ptr[-1] + len(ii))
    VDP3.mkdir(parents=True, exist_ok=True); np.savez(VDP3 / "profiles.npz", indptr=np.array(ptr, np.int64), indices=np.concatenate(ind).astype(ix.dtype), data=np.concatenate(dat).astype(dt.dtype), nfeat=Zp["nfeat"])
    json.dump(meta2, open(VDP3 / "rows.json", "w")); link_all(VDIR0, VDP3, skip=("profiles.npz", "rows.json"))
    js = {"rows": len(meta), "changed": len(ch), "emptied": emptied, "below_1500_words_after": sum(1 for j in ch if res[j][0] < 1500),
          "band_changed": sum(1 for j in ch if mod("v224", "224_variant_profile.py").band(res[j][0]) != mod("v224", "224_variant_profile.py").band(meta[j][3]))}
    json.dump(js, open(WD / "idio224_p3.json", "w"), indent=1); log("idio224 p3", js)


# ---------------------------------------------------------------- stage: estimate
def estimate():
    """runtime estimate of the recompute from the scan counts and the throughputs measured in earlier runs (141: ~450 chunks/s with 4 workers,
    291 embed log; LUAR-CRUD: ~44 rows/s, 266 logs; 224: measured here on 400 rows)"""
    import torch
    sc = scan_rows("u"); Z = torch.load(SV / "backend_minch5.pt", weights_only=False); V = np.asarray(Z["venue"]).astype(str); A = list(Z["author"]); E = np.asarray(Z["era"]).astype(int); n = np.asarray(Z["n"])
    ch = np.array([sc.get((V[i], A[i], int(E[i])), (False, 0))[0] for i in range(len(V))]); meta = json.load(open(VDIR0 / "rows.json")); ss = scan_rows("s")
    c224 = [j for j, (v, a, e, _) in enumerate(meta) if ss.get((v, a, int(e)), (False, 0))[0]]; t0 = time.time(); want = collections.defaultdict(set)
    for j in c224[:400]: want[meta[j][0]].add((meta[j][1], int(meta[j][2])))
    d = p3_docs("s", want); _i224_job([(j, meta[j][0], meta[j][1], int(meta[j][2]), d.get((meta[j][0], meta[j][1], int(meta[j][2])), [])) for j in c224[:400]]); r224 = 400 / max(time.time() - t0, 1e-3)
    est = {"backend_rows_changed": int(ch.sum()), "chunks_to_embed": float(n[ch].sum()), "h_141": float(n[ch].sum()) / 450 / 3600, "h_luar": float(ch.sum()) / 44 / 3600,
           "rows224_changed": len(c224), "h_224_12proc": len(c224) / (r224 * 10) / 3600, "h_harness_probes_estimate": 3.0}
    est["total_h"] = est["h_141"] + est["h_luar"] + est["h_224_12proc"] + est["h_harness_probes_estimate"]; est["start_recompute"] = est["total_h"] <= 24
    json.dump(est, open(WD / "estimate.json", "w"), indent=1); log("ESTIMATE", est)


if __name__ == "__main__":
    {"sample": sample, "scan": scan, "summarise": summarise, "embed": embed, "luar": luar, "idio224": idio224, "estimate": estimate}[sys.argv[1]]()
