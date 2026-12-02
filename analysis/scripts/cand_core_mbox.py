"""Shared helpers for parsing mailing-list dumps (venona cypherpunks dumps, pipermail txt.gz).

Imported by the cand_core_* build scripts (same directory). No network access.
"""
import datetime as dt
import gzip
import re
from email.utils import parsedate_tz, mktime_tz

TZ_ABBR = {
    "PST": -8, "PDT": -7, "MST": -7, "MDT": -6, "CST": -6, "CDT": -5, "EST": -5, "EDT": -4,
    "GMT": 0, "UT": 0, "UTC": 0, "BST": 1, "MET": 1, "CET": 1, "MEST": 2, "CEST": 2,
}


def read_text(path):
    if path.endswith(".gz"):
        raw = gzip.open(path, "rb").read()
    else:
        raw = open(path, "rb").read()
    try:
        s = raw.decode("utf-8")
    except UnicodeDecodeError:
        s = raw.decode("latin-1")
    return s.replace("\r\n", "\n")


def split_mbox(s, sep_re=r"^From (\S+|\S+ at \S+) +\w{3} \w{3} +\d+ [\d:]+ \d{4}\s*$"):
    """Split an mbox-ish text into (header_dict, body) pairs.

    Only lines that look like mbox 'From ' separators followed by a header block count.
    """
    pat = re.compile(sep_re, re.M)
    starts = [m.start() for m in pat.finditer(s)]
    starts.append(len(s))
    out = []
    for a, b in zip(starts, starts[1:]):
        chunk = s[a:b]
        nl = chunk.find("\n")
        chunk = chunk[nl + 1:]
        hdr, sep, body = chunk.partition("\n\n")
        headers = {}
        last = None
        for line in hdr.split("\n"):
            if line[:1] in (" ", "\t") and last:
                headers[last] += " " + line.strip()
                continue
            k, c, v = line.partition(":")
            if c:
                last = k.strip().lower()
                headers.setdefault(last, v.strip())
        if "from" in headers:
            headers["from"] = re.sub(r"(\S) at (\S)", r"\1@\2", headers["from"])
        out.append((headers, body))
    return out


def parse_date(d):
    """Return (aware UTC datetime or None, offset_known bool)."""
    if not d:
        return None, False
    d = re.sub(r"\s*\(.*?\)\s*$", "", d.strip())
    t = parsedate_tz(d)
    if not t:
        return None, False
    tz = t[9]
    if tz is None:
        # try abbreviations parsedate_tz does not know
        m = re.search(r"\b([A-Z]{2,4})\s*$", d)
        if m and m.group(1) in TZ_ABBR:
            tz = TZ_ABBR[m.group(1)] * 3600
            t = t[:9] + (tz,)
        else:
            return None, False
    try:
        ts = mktime_tz(t)
    except (OverflowError, ValueError):
        return None, False
    u = dt.datetime.fromtimestamp(ts, dt.timezone.utc)
    if u.year < 1985 or u.year > 2030:
        return None, False
    # parsedate_tz returns 0 offset for unknown zones like 'PPE' -> treat as unknown unless explicit
    if tz == 0 and not re.search(r"(\+0000|-0000|GMT|UTC|\bUT\b|\bZ\b)", d):
        return u, False
    return u, True


SIG_RE = re.compile(r"^(-- ?|--|_{5,}|-{5,}|={5,})\s*$")
QUOTE_RE = re.compile(r"^\s*(>|\|>|\| |[A-Za-z]{1,4}>|:(\s|$))")
ATTRIB_RE = re.compile(r"(wrote|writes|said|says|write|wrote in|writes in|quoting|forwards?|forwarded)\b[^\n]{0,80}:?\s*$|:\s*$", re.I)
FOOTER_RES = [
    re.compile(r"^-{20,}\s*$"),                       # metzdowd footer rule
    re.compile(r"^The Cryptography Mailing List\s*$"),
    re.compile(r"^_{20,}\s*$"),                       # mailman footer rule
    re.compile(r"^-------------- next part --------------"),
    re.compile(r"^-{3,} ?(Original Message|Forwarded message|Begin forwarded message) ?-{3,}", re.I),
]


def strip_quotes_and_sig(body, max_sig_lines=15):
    """Remove quoted lines, attribution lines introducing quotes, PGP armour, list footers,
    forwarded/original-message blocks and the trailing signature.

    Whitespace inside kept lines is preserved exactly (stylometric feature)."""
    lines = body.split("\n")
    # cut at list footers / forwarded blocks (everything after is not the author's own text)
    for i, ln in enumerate(lines):
        if any(r.match(ln) for r in FOOTER_RES):
            # only treat a bare dashed/underscore rule as footer if a list footer follows soon
            if re.match(r"^[-_]{20,}\s*$", ln):
                tail = "\n".join(lines[i + 1:i + 6])
                if not re.search(r"(Cryptography Mailing List|mailing list|Unsubscribe|listinfo|majordomo)", tail, re.I):
                    continue
            lines = lines[:i]
            break
    out = []
    in_pgp_sig = False
    in_pgp_block = False
    for ln in lines:
        st = ln.strip()
        if st.startswith("-----BEGIN PGP SIGNED MESSAGE"):
            continue
        if st.startswith("-----BEGIN PGP SIGNATURE") or st.startswith("-----BEGIN PGP PUBLIC KEY"):
            in_pgp_sig = True
            continue
        if in_pgp_sig:
            if st.startswith("-----END PGP"):
                in_pgp_sig = False
            continue
        if st.startswith("-----BEGIN PGP MESSAGE"):
            in_pgp_block = True
            continue
        if in_pgp_block:
            if st.startswith("-----END PGP"):
                in_pgp_block = False
            continue
        if re.match(r"^Hash: (SHA\d*|MD5|RIPEMD\d*)\s*$", st):
            continue
        if QUOTE_RE.match(ln):
            # drop an attribution line ("X wrote:", "On ..., X wrote:") directly before a quote block
            j = len(out) - 1
            while j >= 0 and (out[j] is None or out[j].strip() == ""):
                if out[j] is None:
                    j = -1  # previous content was already a quote block; nothing to attribute
                    break
                j -= 1
            if j >= 0:
                prev = out[j].strip()
                if len(prev) < 160 and prev.endswith(":") or (
                        len(prev) < 160 and re.search(r"\b(wrote|writes)\b", prev, re.I)):
                    out[j] = None
                    if j > 0 and out[j - 1] is not None and re.match(r"^\s*(On|At|Quoting|In)\b", out[j - 1]) \
                            and len(out[j - 1]) < 100:
                        out[j - 1] = None
            out.append(None)
            continue
        out.append(ln)
    out = [l for l in out if l is not None]
    # dash-escaped lines from PGP clearsign
    out = [l[2:] if l.startswith("- ") and l[2:3] == "-" else l for l in out]
    # 'On <date>, X wrote:' lines possibly wrapped onto two lines before a removed quote were handled above;
    # remove leftover header-ish 'In article <...>' lines
    out = [l for l in out if not re.match(r"^In (article|message) <", l.strip())]
    # signature: cut at last sig separator if the remaining tail is short
    for i in range(len(out) - 1, -1, -1):
        if SIG_RE.match(out[i]) and len(out) - i <= max_sig_lines:
            out = out[:i]
            break
    text = "\n".join(out)
    text = re.sub(r"\n[ \t]*\n([ \t]*\n)+", "\n\n", text).strip("\n")
    return text


def words(text):
    return len(re.findall(r"[A-Za-z0-9']+", text))
