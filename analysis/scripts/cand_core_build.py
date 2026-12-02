"""Build docs.jsonl for the four core cypherpunk candidates from raw downloads.

Run: .venv/bin/python -I analysis/scripts/cand_core_build.py
Reads only local raw/ files (no network).  Writes corpus/candidates/<slug>/docs.jsonl,
docs_probable.jsonl (unverified-attribution material, NOT for primary analysis) and stats.json.

Text policy: author's own words only.  Quoted lines, attribution lines, PGP armour, list footers,
forwarded blocks and signatures removed.  Messages that embed forwarded articles (header blocks in body)
are dropped entirely.  Whitespace inside lines is preserved (double spaces after periods are kept);
HTML '&nbsp;' becomes a plain space.
"""
import datetime as dt
import glob
import hashlib
import html as htmlmod
import json
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cand_core_mbox import read_text, split_mbox, parse_date, strip_quotes_and_sig, words  # noqa: E402

from bs4 import BeautifulSoup, NavigableString, Comment, MarkupResemblesLocatorWarning  # noqa: E402
import warnings  # noqa: E402
warnings.filterwarnings("ignore", category=MarkupResemblesLocatorWarning)

ROOT = str(__import__('pathlib').Path(__file__).resolve().parents[2] / "corpus/candidates")
SH = f"{ROOT}/_shared/raw"
SNI = "/tmp/satoshi_scratch/sni/server/content/library"
CUTOFF = "2015-12-31"

NAMES = {"nick_szabo": "Nick Szabo", "hal_finney": "Hal Finney", "adam_back": "Adam Back", "wei_dai": "Wei Dai"}

# Verified From-address patterns (whole From header is matched; remailer/'nobody' senders excluded)
FROM_PATTERNS = {
    "hal_finney": re.compile(r"(<|^|\s)(hfinney@shell\.portal\.com|74076\.1041@compuserve\.com|hal@rain\.org|"
                             r"ghsvax!hal@uunet\.uu\.net|hal@alumni\.cco\.caltech\.edu|hal@finney\.org|"
                             r"hal\.finney@gmail\.com|hfinney@gmail\.com)(>|$|\s)", re.I),
    "adam_back": re.compile(r"(<|^|\s)(aba@dcs\.ex\.ac\.uk|aba@dcs\.exeter\.ac\.uk|aba@atlas\.ex\.ac\.uk|"
                            r"aba@exe\.ex\.ac\.uk|a\.back@exeter\.ac\.uk|adam@cypherspace\.org|"
                            r"adam@cypherspace\.net)(>|$|\s)", re.I),
    "nick_szabo": re.compile(r"(<|^|\s)(szabo@netcom\.com|szabo@techbook\.com|szabo@best\.com|"
                             r"szabo@law\.gwu\.edu|nszabo@law\.gwu\.edu)(>|$|\s)", re.I),
    "wei_dai": re.compile(r"(<|^|\s)(weidai@eskimo\.com|weidai@weidai\.com|wei\.dai@gmail\.com|"
                          r"weidai@gmail\.com)(>|$|\s)", re.I),
}
# Expected display name fragments for extra safety (if a display name is present it must not contradict)
NAME_OK = {
    "hal_finney": re.compile(r"hal|finney", re.I),
    "adam_back": re.compile(r"adam|back", re.I),
    "nick_szabo": re.compile(r"nick|szabo", re.I),
    "wei_dai": re.compile(r"wei|dai", re.I),
}
SIGNOFF = {
    "hal_finney": r"(Hal|Hal Finney|Hal F\.?|HF|hal@finney\.org|hfinney@shell\.portal\.com)",
    "adam_back": r"(Adam|Adam Back|Dr Adam Back|aba|adam@cypherspace\.org)",
    "nick_szabo": r"(Nick|Nick Szabo|Nick Szabo\s+szabo@\S+|szabo@\S+|N\.?S\.?)",
    "wei_dai": r"(Wei|Wei Dai|weidai@\S+)",
}


def attribute(from_hdr):
    if not from_hdr:
        return None
    f = from_hdr.strip()
    if re.match(r"^\s*(nobody|anonymous|anon|remailer)", f, re.I) or f.count("@") != 1:
        return None
    hits = [slug for slug, p in FROM_PATTERNS.items() if p.search(f)]
    if len(hits) != 1:
        return None
    slug = hits[0]
    # display name (if any) must be consistent
    disp = re.sub(r"<[^>]*>", "", f)
    disp = re.sub(r"\S+@\S+", "", disp).strip(' "()')
    if disp and not NAME_OK[slug].search(disp):
        return None
    return slug


def strip_signoff(slug, text):
    lines = text.rstrip().split("\n")
    pat = re.compile(r"^\s*[-~=]*\s*(" + SIGNOFF[slug] + r"\s*[.,!]?|\[EMAIL PROTECTED\]|<?[\w.+-]+@[\w.-]+>?|"
                     r"<?https?://\S+>?|PGP\b.{0,80}|([0-9A-F]{4}\s+){4,}[0-9A-F]{4}.*)\s*$", re.I)
    changed = True
    while lines and changed:
        changed = False
        while lines and not lines[-1].strip():
            lines.pop()
        if lines and pat.match(lines[-1]):
            lines.pop()
            changed = True
    return "\n".join(lines).rstrip()


FWD_HDR = re.compile(r"^\s*>?\s*(From|Newsgroups|Path|Message-ID|Subject|Date|To|Organization|Sender|Received|Lines|Reply-To):\s",
                     re.I | re.M)


def looks_forwarded(body):
    """True if the body embeds header blocks of another message/article (forward/repost)."""
    hdr_lines = FWD_HDR.findall(body)
    if len(hdr_lines) >= 3:
        return True
    if re.search(r"(Forwarded message|Begin forwarded message|Original Message|forwarded by|"
                 r"cut here|Reprinted|reproduced with permission|from the \w+ (newsletter|digest))", body, re.I):
        return True
    return False


def iso(u):
    return u.strftime("%Y-%m-%dT%H:%M:%SZ") if u else None


def mid_time(mid):
    """Recover a timestamp from a Message-ID.  Returns (utc datetime, kind) or (None, None).

    * sendmail '<YYYYMMDDHHMM.xxx@host>' / '<YYMMDDHHMM.xxx@host>': GMT (verified against Date headers)
    * Exeter/MMDF '<pid.YYMMDDHHMM@*.exeter.ac.uk>' and '<pid.YYYYMMDDHHMM@olib>' (Adam Back): GMT
      (verified: 64/72 messages with trustworthy Date headers agree to the hour)
    * Pine '<Pine.OS.ver.YYMMDDhhmmss.pid@eskimo.com>' (Wei Dai): local time of the eskimo.com host
      (Seattle, America/Los_Angeles); Pine stamps the id when composition starts, i.e. minutes
      before sending (verified on messages with trustworthy Date headers).
    """
    mid = mid or ""
    for rx, fmt12, fmt10 in ((r"<(\d{12})\.", "%Y%m%d%H%M", None), (r"<(\d{10})\.", None, "%y%m%d%H%M")):
        m = re.match(rx, mid)
        if m:
            try:
                return dt.datetime.strptime(m.group(1), fmt12 or fmt10).replace(tzinfo=dt.timezone.utc), "message_id_sendmail_gmt"
            except ValueError:
                return None, None
    m = re.match(r"<\d+\.(\d{10}|\d{12})@([^>]*(exeter\.ac\.uk|ex\.ac\.uk|olib))>", mid)
    if m:
        f = "%Y%m%d%H%M" if len(m.group(1)) == 12 else "%y%m%d%H%M"
        try:
            return dt.datetime.strptime(m.group(1), f).replace(tzinfo=dt.timezone.utc), "message_id_exeter_gmt"
        except ValueError:
            return None, None
    m = re.match(r"<Pine\.[A-Za-z0-9]+\.[\d.]+\.(\d{12})\.[^@]*@eskimo\.com>", mid)
    if m:
        from zoneinfo import ZoneInfo
        try:
            loc = dt.datetime.strptime(m.group(1), "%y%m%d%H%M%S").replace(tzinfo=ZoneInfo("America/Los_Angeles"))
            return loc.astimezone(dt.timezone.utc), "message_id_pine_compose_start_pacific"
        except ValueError:
            return None, None
    return None, None


def tz_offset_minutes(date_hdr):
    m = re.search(r"([+-])(\d{2})(\d{2})\s*(\(.*\))?\s*$", date_hdr or "")
    if m:
        v = int(m.group(2)) * 60 + int(m.group(3))
        return v if m.group(1) == "+" else -v
    m = re.search(r"\b([A-Z]{2,4})\)?\s*$", date_hdr or "")
    from cand_core_mbox import TZ_ABBR
    if m and m.group(1) in TZ_ABBR:
        return TZ_ABBR[m.group(1)] * 60
    return None


# --------------------------------------------------------------------------------------------- docs
DOCS = defaultdict(list)
PROBABLE = defaultdict(list)
DROPPED = Counter()


def add(slug, *, id, title, date, datetime_utc, genre, source_url, text, source, extra=None, probable=False):
    text = text.replace("\u00a0", " ")
    text = re.sub(r"[ \t]+\n", "\n", text)            # trailing spaces at line end only
    text = re.sub(r"\n{3,}", "\n\n", text).strip("\n")
    w = words(text)
    if w < 5:
        DROPPED[(slug, source, "too_short")] += 1
        return
    if date and date > CUTOFF:
        DROPPED[(slug, source, "after_cutoff")] += 1
        return
    rec = {"id": id, "author": NAMES[slug], "title": title, "date": date, "datetime_utc": datetime_utc,
           "genre": genre, "source_url": source_url, "text": text, "words": w, "source": source}
    if extra:
        rec.update(extra)
    (PROBABLE if probable else DOCS)[slug].append(rec)


# ------------------------------------------------------------------------------- mailing lists
def mail_doc(slug, h, body, *, source, url, id_prefix, date_policy):
    if looks_forwarded(body):
        DROPPED[(slug, source, "forwarded_content")] += 1
        return
    text = strip_quotes_and_sig(body)
    # isolated header-style attribution lines ("From: X" introducing a removed quote) are not prose
    text = "\n".join(l for l in text.split("\n")
                     if not re.match(r"^\s*(From|To|Cc|Subject|Date|Reply-To|Message-ID|Newsgroups|Sender):\s", l))
    text = strip_signoff(slug, text)
    dhdr = h.get("date", "")
    u, ok = parse_date(dhdr)
    mt, mkind = mid_time(h.get("message-id"))
    dsrc, dutc, recv = None, None, None
    off = tz_offset_minutes(dhdr)
    if date_policy == "venona" and re.search(r"\+0800\s*$", dhdr.strip()):
        # 1995-1998 venona dumps rewrote many Date headers to the archive's delivery time (+0800);
        # recover compose time from a sendmail Message-ID timestamp when consistent.
        recv = u
        off = None
        if mt and u and dt.timedelta(minutes=-5) <= (u - mt) <= dt.timedelta(hours=72):
            dutc, dsrc = mt, mkind
        else:
            dutc, dsrc = None, "archive_delivery_time_only"
    elif u and ok:
        dutc, dsrc = u, "date_header"
        if date_policy == "venona" and re.search(r"(PST|PDT)\)?\s*$", dhdr.strip()):
            # toad.com-era dumps: Pacific-time Date headers may be list-server rewrites (seen on UK
            # senders), so the author's own UTC offset is unknown; the instant itself agrees with
            # Message-ID timestamps to within the hour in >90% of checkable cases.
            off = None
            dsrc = "date_header_pacific_possibly_rewritten"
            if mt and "pine" not in mkind and dt.timedelta(minutes=15) < (u - mt) <= dt.timedelta(hours=72):
                dutc, dsrc = mt, mkind + "_header_delayed"
    elif u:
        dutc, dsrc = None, "date_header_tz_unknown"
    date = (dutc or u or recv).strftime("%Y-%m-%d") if (dutc or u or recv) else None
    mid = h.get("message-id", "").strip()
    hid = hashlib.sha1((mid or (h.get("date", "") + h.get("subject", ""))).encode()).hexdigest()[:12]
    extra = {"datetime_source": dsrc, "tz_offset_minutes": off, "date_header": dhdr,
             "from_header": h.get("from"), "message_id": mid or None}
    if recv:
        extra["archive_delivery_utc"] = iso(recv)
    add(slug, id=f"{id_prefix}-{hid}", title=h.get("subject"), date=date, datetime_utc=iso(dutc),
        genre="email", source_url=url, text=text, source=source, extra=extra)


def do_venona():
    for y in range(1992, 1999):
        path = f"{SH}/cypherpunks/cyp-{y}.txt"
        seen = set()
        for h, body in split_mbox(read_text(path)):
            slug = attribute(h.get("from"))
            if not slug:
                continue
            mid = h.get("message-id", "")
            key = mid or (h.get("date"), h.get("subject"))
            if key in seen:
                DROPPED[(slug, "cypherpunks", "dup_message_id")] += 1
                continue
            seen.add(key)
            mail_doc(slug, h, body, source="cypherpunks (venona dump)",
                     url=f"https://cypherpunks.venona.com/raw/cyp-{y}.txt", id_prefix=f"cpunks{y}",
                     date_policy="venona")


def do_pipermail(dirname, listname, base_url, id_prefix):
    for path in sorted(glob.glob(f"{SH}/{dirname}/*.txt*")):
        month = os.path.basename(path).split(".")[0]
        for h, body in split_mbox(read_text(path)):
            slug = attribute(h.get("from"))
            if not slug:
                continue
            mail_doc(slug, h, body, source=listname, url=f"{base_url}{month}/", id_prefix=id_prefix,
                     date_policy="header")


def do_bitcoin_dev():
    path = f"{ROOT}/adam_back/raw/bitcoin_dev/adam_cypherspace.mbox.gz"
    for h, body in split_mbox(read_text(path)):
        slug = attribute(h.get("from"))
        if slug != "adam_back":
            continue
        ctype = h.get("content-type", "")
        if "multipart" in ctype.lower() or "quoted-printable" in h.get("content-transfer-encoding", "").lower() \
                or "base64" in h.get("content-transfer-encoding", "").lower():
            import email
            from email import policy
            raw = "\n".join(f"{k}: {v}" for k, v in h.items()) + "\n\n" + body
            msg = email.message_from_string(raw, policy=policy.default)
            part = msg.get_body(preferencelist=("plain",))
            if part is None:
                DROPPED[(slug, "bitcoin-dev", "no_text_part")] += 1
                continue
            body = part.get_content()
        mid = h.get("message-id", "").strip("<> ")
        mail_doc(slug, h, body, source="bitcoin-dev / bitcoin-development mailing list",
                 url=f"https://gnusha.org/pi/bitcoindev/{mid}/", id_prefix="btcdev", date_policy="header")


def hypermail_body_to_text(page):
    m = re.search(r"<!-- body=\"start\" -->(.*?)<!-- body=\"end\" -->", page, re.S)
    if not m:
        return None
    b = m.group(1)
    b = re.sub(r"(?i)\n?(</em>|</i>)?<br\s*/?>\n?", "\n", b)
    b = re.sub(r"(?i)\n?<p>\n?", "\n\n", b)
    b = re.sub(r"(?i)</?(pre|tt|i|em|b|strong|a|font|ul|li|hr|p)[^>]*>", "", b)
    b = re.sub(r"<[^>]+>", "", b)
    b = htmlmod.unescape(b)
    return b


def do_extropians(dirname="extropians_lucifer", base_url="http://extropians.weidai.com",
                  source="extropians mailing list (hypermail, extropians.weidai.com)", id_prefix="exi"):
    for path in sorted(glob.glob(f"{SH}/{dirname}/msgs/*/**/*.html", recursive=True)):
        page = open(path, encoding="latin-1").read()
        g = lambda k: (re.search(r'<!-- %s="(.*?)" -->' % k, page) or [None, None])[1]
        name, email_, sent, mid, subj = g("name"), g("email"), g("sent"), g("id"), g("subject")
        if not email_:
            continue
        slug = attribute(f"{name or ''} <{email_}>" if name and "@" not in name else f"<{email_}>")
        if not slug:
            DROPPED[("?", source, "unverified_sender:" + (email_ or ""))] += 1
            continue
        body = hypermail_body_to_text(page)
        if body is None:
            continue
        h = {"from": f"{name} <{email_}>", "date": htmlmod.unescape(sent or ""), "subject": htmlmod.unescape(subj or ""),
             "message-id": f"<{mid}>" if mid else ""}
        rel = path.split("/msgs/")[1]
        mail_doc(slug, h, body, source=source, url=f"{base_url}/{rel}", id_prefix=id_prefix, date_policy="header")


def cf_decode(h):
    k = int(h[:2], 16)
    return "".join(chr(int(h[i:i + 2], 16) ^ k) for i in range(2, len(h), 2))


MA_NAMES = {"Nick Szabo": "nick_szabo", "Wei Dai": "wei_dai", "Hal Finney": "hal_finney", "Adam Back": "adam_back"}
MA_DOMAINS = {"nick_szabo": r"best\.com|szabo|gwu\.edu", "wei_dai": r"eskimo\.com|weidai",
              "hal_finney": r"finney\.org|rain\.org|portal\.com", "adam_back": r"cypherspace|exeter|ex\.ac\.uk"}
MA_MODERATED = {"cryptography@c2.net", "cryptography@wasabisystems.com"}


def do_mail_archive():
    for path in sorted(glob.glob(f"{SH}/mail_archive_com/*/msg*.html")):
        lst = path.split("/")[-2]
        page = open(path, encoding="utf-8", errors="replace").read()
        name = re.search(r'<span itemprop="author"[^>]*><span itemprop="name">(.*?)</span>', page)
        nm = htmlmod.unescape(name.group(1)).strip().strip('"').strip() if name else ""
        if nm not in MA_NAMES:
            continue
        slug = MA_NAMES[nm]
        subj = re.search(r'<span class="subject">.*?<span itemprop="name">(.*?)</span>', page, re.S)
        date = re.search(r'<span class="date"><a [^>]*>(.*?)</a>', page)
        mids = [cf_decode(h) for h in re.findall(r'data-cfemail="([0-9a-f]+)"', page)]
        mid = next((m for m in mids if "@" in m), "")
        dom_ok = bool(re.search(MA_DOMAINS[slug], mid.split("@")[-1] if mid else "", re.I))
        if lst not in MA_MODERATED and not dom_ok:
            DROPPED[(slug, "mail-archive " + lst, "unverified_sender_domain")] += 1
            continue
        m = re.search(r"<!--X-Body-of-Message-->(.*?)(<!--X-Body-of-Message-End-->|</div>)", page, re.S)
        if not m:
            continue
        body = m.group(1)
        body = re.sub(r"(?i)<br\s*/?>", "\n", body)
        body = re.sub(r"(?i)</?p>", "\n", body)
        body = re.sub(r"<[^>]+>", "", body)
        body = htmlmod.unescape(body)
        dhdr = htmlmod.unescape(date.group(1)) if date else ""
        h = {"from": nm, "date": dhdr, "subject": htmlmod.unescape(subj.group(1)) if subj else "",
             "message-id": f"<{mid}>" if mid else ""}
        n0 = len(DOCS[slug])
        mail_doc(slug, h, body, source="mail-archive.com " + lst, url=f"https://www.mail-archive.com/{lst}/{os.path.basename(path)}",
                 id_prefix="mailarch", date_policy="header")
        if len(DOCS[slug]) > n0:
            d = DOCS[slug][-1]
            # Perry Metzger's moderated lists re-sent messages hours later; Date shown by mail-archive may be the
            # moderator's re-send time (checked: a Szabo 1999 Eudora Message-ID stamp is ~7h earlier) -> no datetime.
            # mail-archive's displayed Date is often a delayed relay/moderation time (Hal: +1..+214 min vs his
            # Message-ID; Szabo 1999: ~7 h).  Use Message-ID stamps whose convention was calibrated on the same
            # hosts in archives with original Date headers: finney.org 14-digit ids = UTC (454/454 exact),
            # eskimo.com 14-digit (mutt) ids = America/Los_Angeles local time (61/61 at -7/-8 h).
            # Adam Back's cake.off.net / cypherspace.org 14-digit ids = UTC (160/162 exact).
            d["datetime_utc"] = None
            d["datetime_source"] = "list_date_unreliable"
            d["tz_offset_minutes"] = None
            mm = re.match(r"<(\d{14})\.[A-Za-z0-9]+@([^>]+)>", d.get("message_id") or "")
            if mm:
                t0 = dt.datetime.strptime(mm.group(1), "%Y%m%d%H%M%S")
                if re.search(r"(finney\.org|cake\.off\.net|cypherspace\.org)$", mm.group(2)):
                    # finney.org 454/454, adam's cake.off.net 61/63 and cypherspace.org 99/99 exact vs Date headers
                    d["datetime_utc"] = iso(t0.replace(tzinfo=dt.timezone.utc))
                    d["datetime_source"] = "message_id_postfix_utc_calibrated"
                elif mm.group(2).endswith("eskimo.com"):
                    from zoneinfo import ZoneInfo
                    loc = t0.replace(tzinfo=ZoneInfo("America/Los_Angeles"))
                    d["datetime_utc"] = iso(loc.astimezone(dt.timezone.utc))
                    d["datetime_source"] = "message_id_mutt_local_pacific_calibrated"
                    d["tz_offset_minutes"] = int(loc.utcoffset().total_seconds() // 60)
                if d["datetime_utc"]:
                    d["date"] = d["datetime_utc"][:10]
            d["attribution"] = ("display name '%s'; Message-ID domain %s" % (nm, "matches" if dom_ok else "not checkable/unknown")) \
                + ("; moderated list" if lst in MA_MODERATED else "")


# ------------------------------------------------------------------------------------ HTML text
BLOCK = {"p", "div", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6", "table", "tr", "pre", "blockquote",
         "hr", "dl", "dt", "dd"}


def html_to_text(h, remove_selectors=("blockquote",), newline_is_space=True):
    soup = BeautifulSoup(h, "lxml")
    for sel in remove_selectors:
        for q in soup.select(sel):
            q.decompose()
    for c in soup.find_all(string=lambda s: isinstance(s, Comment)):
        c.extract()
    for t in soup(["script", "style"]):
        t.decompose()
    out = []

    def walk(node, in_pre=False):
        for ch in node.children:
            if isinstance(ch, NavigableString):
                s = str(ch)
                if not in_pre and newline_is_space:
                    s = s.replace("\r", "").replace("\n", " ")
                out.append(s)
            elif ch.name == "br":
                out.append("\n")
            elif ch.name == "img":
                continue
            else:
                blk = ch.name in BLOCK
                if blk:
                    out.append("\n\n" if ch.name not in ("li", "tr", "dt", "dd") else "\n")
                walk(ch, in_pre or ch.name == "pre")
                if blk:
                    out.append("\n\n" if ch.name not in ("li", "tr", "dt", "dd") else "\n")

    walk(soup.body or soup)
    t = "".join(out).replace("\u00a0", " ")
    # strip leading spaces on lines that come from HTML source indentation (not rendered),
    # but keep internal runs of spaces (incl. &nbsp;-produced double spaces)
    t = "\n".join(l.strip(" \t") if not l.startswith("    ") else l.rstrip() for l in t.split("\n"))
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


# ------------------------------------------------------------------------------------ bitcointalk
MONTHS = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                       "September", "October", "November", "December"], 1)}


def do_bitcointalk(slug, uid):
    seen = set()
    for path in sorted(glob.glob(f"{ROOT}/{slug}/raw/bitcointalk/showposts_*.html")):
        page = open(path, encoding="latin-1").read()
        # each post: header row with topic link + 'on: <date>' then <div class="post">...</div>
        for m in re.finditer(
                r'<a href="(https://bitcointalk\.org/index\.php\?topic=(\d+)\.msg(\d+)#msg\d+)">(.*?)</a>\s*</td>\s*'
                r'<td class="middletext"[^>]*>\s*on: ([^<]+?)\s*</td>.*?<div class="post">(.*?)</div>\s*</td>\s*</tr>',
                page, re.S):
            url, topic, msgid, title, when, body = m.groups()
            if msgid in seen:
                continue
            seen.add(msgid)
            wm = re.match(r"(\w+) (\d+), (\d{4}), (\d+):(\d+):(\d+) (AM|PM)", when.strip())
            if not wm:
                DROPPED[(slug, "bitcointalk", "bad_date")] += 1
                continue
            mo, d, y, hh, mi, ss, ap = wm.groups()
            hh = int(hh) % 12 + (12 if ap == "PM" else 0)
            u = dt.datetime(int(y), MONTHS[mo], int(d), hh, int(mi), int(ss), tzinfo=dt.timezone.utc)
            # decode as cp1252/latin-1 -> bitcointalk serves ISO-8859-1 with HTML entities for the rest
            text = html_to_text(body, remove_selectors=("div.quoteheader", "div.quote", "blockquote"))
            text = strip_signoff(slug, text)
            add(slug, id=f"btt-{msgid}", title=htmlmod.unescape(re.sub(r"<[^>]+>", "", title)),
                date=u.strftime("%Y-%m-%d"), datetime_utc=iso(u), genre="forum", source_url=url, text=text,
                source="bitcointalk.org", extra={"datetime_source": "bitcointalk_guest_view_utc",
                                                 "forum_user_id": uid})


# ------------------------------------------------------------------------------------ lesswrong
def do_lesswrong(slug, uid):
    seen = set()
    files = sorted(glob.glob(f"{ROOT}/{slug}/raw/lesswrong/comments*.json"))
    for path in files:
        d = json.load(open(path))
        for c in ((d.get("data") or {}).get("comments") or {}).get("results") or []:
            if c["_id"] in seen or c.get("userId") != uid:
                continue
            seen.add(c["_id"])
            h = (c.get("contents") or {}).get("html") or ""
            text = html_to_text(h)
            u = dt.datetime.fromisoformat(c["postedAt"].replace("Z", "+00:00"))
            imported = c["postedAt"].endswith(".000Z") and u.year < 2009
            add(slug, id=f"lw-c-{c['_id']}", title="Comment on: " + ((c.get("post") or {}).get("title") or ""),
                date=u.strftime("%Y-%m-%d"), datetime_utc=iso(u), genre="comment", source_url=c.get("pageUrl"),
                text=text, source="LessWrong" + (" (imported Overcoming Bias comment)" if imported else ""),
                extra={"datetime_source": "lesswrong_api" + ("_ob_import_tz_uncertain" if imported else "")})
    for path in sorted(glob.glob(f"{ROOT}/{slug}/raw/lesswrong/posts_*.json")):
        d = json.load(open(path))
        for p in ((d.get("data") or {}).get("posts") or {}).get("results") or []:
            if p["_id"] in seen or p.get("userId") != uid or p.get("draft") or p.get("isEvent"):
                continue
            seen.add(p["_id"])
            text = html_to_text((p.get("contents") or {}).get("html") or "")
            u = dt.datetime.fromisoformat(p["postedAt"].replace("Z", "+00:00"))
            add(slug, id=f"lw-p-{p['_id']}", title=p.get("title"), date=u.strftime("%Y-%m-%d"), datetime_utc=iso(u),
                genre="blog", source_url=p.get("pageUrl"), text=text, source="LessWrong post",
                extra={"datetime_source": "lesswrong_api"})


# ------------------------------------------------------------------------------------ szabo blog
SZABO_PROFILE = "16820399856274245684"


def blogger_time(s):
    u = dt.datetime.fromisoformat(s)
    return u.astimezone(dt.timezone.utc), int(u.utcoffset().total_seconds() // 60)


def do_szabo_blog():
    seen = set()
    for path in sorted(glob.glob(f"{ROOT}/nick_szabo/raw/blog/posts_*.json")):
        for e in json.load(open(path))["feed"].get("entry", []):
            a = e["author"][0]
            if SZABO_PROFILE not in a.get("uri", {}).get("$t", ""):
                DROPPED[("nick_szabo", "blog", "other_author")] += 1
                continue
            if e["id"]["$t"] in seen:
                continue
            seen.add(e["id"]["$t"])
            u, off = blogger_time(e["published"]["$t"])
            link = [l["href"] for l in e["link"] if l["rel"] == "alternate"][0]
            text = html_to_text(e["content"]["$t"])
            add("nick_szabo", id="blog-" + e["id"]["$t"].split("post-")[-1], title=e["title"]["$t"],
                date=u.strftime("%Y-%m-%d"), datetime_utc=iso(u), genre="blog", source_url=link, text=text,
                source="Unenumerated (unenumerated.blogspot.com)",
                extra={"datetime_source": "blogger_published", "tz_offset_minutes": off,
                       "note": "blockquotes removed; long inline quotations without blockquote markup may remain"})
    for path in sorted(glob.glob(f"{ROOT}/nick_szabo/raw/blog/comments_*.json")):
        for e in json.load(open(path))["feed"].get("entry", []):
            a = e["author"][0]
            name, uri = a["name"]["$t"], a.get("uri", {}).get("$t", "")
            verified = SZABO_PROFILE in uri
            probable = (not verified) and name.strip().lower() in ("nick", "nick szabo", "szabo", "nick s.")
            if not (verified or probable):
                continue
            if e["id"]["$t"] in seen:
                continue
            seen.add(e["id"]["$t"])
            u, off = blogger_time(e["published"]["$t"])
            link = [l["href"] for l in e["link"] if l["rel"] == "alternate"][0]
            text = html_to_text(e["content"]["$t"])
            # comments quote others with plain text quotes; drop lines starting with '>' or wrapped in quotes
            text = "\n".join(l for l in text.split("\n") if not l.lstrip().startswith(">"))
            add("nick_szabo", id="blogc-" + e["id"]["$t"].split("post-")[-1], title="Comment on: " + link.split("?")[0],
                date=u.strftime("%Y-%m-%d"), datetime_utc=iso(u), genre="comment", source_url=link, text=text,
                source="Unenumerated blog comments", probable=probable,
                extra={"datetime_source": "blogger_published", "tz_offset_minutes": off,
                       "attribution": "blogger_profile_verified" if verified else
                       f"unauthenticated_name '{name}' on his own blog (probable, unverified)"})


# ------------------------------------------------------------------------------------ SNI library
def md_to_text(md):
    md = re.sub(r"^---\n.*?\n---\n", "", md, flags=re.S)
    md = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", md)
    md = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", md)
    md = re.sub(r"\[\^[^\]]+\]", "", md)
    md = re.sub(r"(?m)^\s{0,3}>.*$", "", md)          # block quotes of other authors
    md = re.sub(r"(?m)^#+\s*", "", md)
    md = re.sub(r"(\*\*|__)(.+?)\1", r"\2", md)
    md = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\1", md)
    md = re.sub(r"(?<![\w_])_(?!\s)(.+?)(?<!\s)_(?![\w_])", r"\1", md)
    md = re.sub(r"<[^>]+>", "", md)
    md = htmlmod.unescape(md)
    return md


def do_sni():
    for path in sorted(glob.glob(f"{SNI}/*.en.md")):
        src = open(path, encoding="utf-8").read()
        fm = re.match(r"^---\n(.*?)\n---\n", src, re.S)
        if not fm:
            continue
        meta = fm.group(1)
        authors = re.findall(r"^\s*-\s*([a-z-]+)\s*$", meta.split("authors:")[1].split("\n", 1)[1], re.M) \
            if "authors:" in meta else []
        # authors list ends at next key; recompute strictly
        am = re.search(r"authors:\n((?:\s+-\s*\S+\n)+)", meta + "\n")
        authors = re.findall(r"-\s*(\S+)", am.group(1)) if am else []
        slugmap = {"nick-szabo": "nick_szabo", "hal-finney": "hal_finney", "adam-back": "adam_back", "wei-dai": "wei_dai"}
        if len(authors) != 1 or authors[0] not in slugmap:
            continue
        slug = slugmap[authors[0]]
        title = re.search(r"^title:\s*(.*)$", meta, re.M).group(1).strip().strip('"')
        date = (re.search(r"^date:\s*(\S+)", meta, re.M) or [None, None])[1]
        doctype = (re.search(r"^doctype:\s*(\S+)", meta, re.M) or [None, ""])[1]
        ext = (re.search(r"^external:\s*(\S+)", meta, re.M) or [None, None])[1]
        isodate = None
        if date and re.match(r"^\d{4}-\d{2}-\d{2}$", date):
            isodate = date
        text = md_to_text(src)
        genre = {"essay": "essay", "article": "essay", "journal": "paper", "email": "email"}.get(doctype, "essay")
        add(slug, id="sni-" + os.path.basename(path).replace(".en.md", ""), title=title, date=isodate,
            datetime_utc=None, genre=genre, source_url=ext or "https://nakamotoinstitute.org/library/" +
            os.path.basename(path).replace(".en.md", "") + "/", text=text, source="Satoshi Nakamoto Institute library",
            extra={"date_approx": date, "datetime_source": None,
                   "note": "markdown transcription by SNI; original whitespace (double spaces) not preserved"})


# ------------------------------------------------------------------------------------ misc pages
def do_weidai_com():
    d = f"{ROOT}/wei_dai/raw/weidai_com"
    dates = {"bmoney.txt": ("1998-11", "b-money"), "pipenet.txt": (None, "PipeNet 1.1"),
             "ssh2-attack.txt": (None, "An attack against SSH2 protocol"),
             "freedom-attacks.txt": (None, "Two attacks against a PipeNet-like protocol (ZKS Freedom)"),
             "monopoly-memory.txt": (None, "monopoly-memory"), "smart-losers.txt": (None, "smart-losers"),
             "qm-interpretation.txt": (None, "qm-interpretation"), "stock-options.txt": (None, "stock-options"),
             "black-holes.txt": (None, "black-holes"), "measuring.txt": (None, "measuring")}
    for fn, (dapprox, title) in dates.items():
        p = f"{d}/{fn}"
        if not os.path.exists(p):
            continue
        text = read_text(p)
        text = re.sub(r"^\[Posted to [^\]]*\]\s*", "", text)
        add("wei_dai", id="weidaicom-" + fn.replace(".txt", ""), title=title, date=None, datetime_utc=None,
            genre="essay", source_url=f"http://www.weidai.com/{fn}", text=text, source="weidai.com",
            extra={"date_approx": dapprox, "datetime_source": None})
    # everything-list announcement (1998-01-15) — page body is Wei's announce message
    p = f"{d}/everything.html"
    if os.path.exists(p):
        t = html_to_text(open(p, encoding="latin-1").read(), newline_is_space=False)
        add("wei_dai", id="weidaicom-everything", title="ANNOUNCE: the \"everything\" mailing list",
            date="1998-01-15", datetime_utc=None, genre="email", source_url="http://www.weidai.com/everything.html",
            text=t, source="weidai.com", extra={"datetime_source": None})


def do_adam_papers():
    d = f"{ROOT}/adam_back/raw/papers"
    for fn, title, date in (("hashcash.flow.txt", "Hashcash - A Denial of Service Counter-Measure", "2002-08-01"),
                            ("amortizable.flow.txt", "Hashcash - Amortizable Publicly Auditable Cost-Functions",
                             "2002-08-01")):
        p = f"{d}/{fn}"
        if not os.path.exists(p):
            continue
        t = read_text(p)
        # drop reference list (other authors' titles)
        t = re.split(r"\n\s*References\s*\n", t)[0]
        add("adam_back", id="paper-" + fn.split(".")[0], title=title, date=date, datetime_utc=None, genre="paper",
            source_url="http://www.hashcash.org/papers/" + fn.replace(".flow.txt", ".pdf"), text=t,
            source="hashcash.org papers (pdftotext)", extra={"datetime_source": None,
                                                            "note": "PDF text extraction; formulas/line breaks noisy"})


def do_rpow():
    d = f"{ROOT}/hal_finney/raw/rpow_net"
    for p in sorted(glob.glob(f"{d}/*.html")):
        fn = os.path.basename(p)
        page = open(p, encoding="latin-1").read()
        title = (re.search(r"<title>(.*?)</title>", page, re.S | re.I) or [None, fn])[1].strip()
        t = html_to_text(page, remove_selectors=('td[width="10%"]',), newline_is_space=True)
        # drop software licence boilerplate (not Hal's prose)
        t = re.split(r"\n[^\n]*(Redistribution and use in source|THIS SOFTWARE IS PROVIDED)", t)[0]
        add("hal_finney", id="rpow-" + fn.replace(".html", ""), title="rpow.net: " + title, date=None,
            datetime_utc=None, genre="essay", source_url=f"http://rpow.net/{fn}", text=t,
            source="rpow.net (Wayback Machine, 2004-2005 captures)",
            extra={"date_approx": "2004/2005", "datetime_source": None,
                   "note": "web documentation for RPOW written by Hal Finney; navigation text may remain"})


# ------------------------------------------------------------------------------------ dedupe & write
def shingles(text, k=8):
    w = re.findall(r"[a-z0-9']+", text.lower())
    return {" ".join(w[i:i + k]) for i in range(max(0, len(w) - k + 1))}


GENRE_PRI = {"email": 0, "forum": 1, "comment": 2, "blog": 3, "paper": 4, "essay": 5, "code_comment": 6}


def dedupe(docs):
    # priority: timestamped informal first, then by genre
    order = sorted(range(len(docs)), key=lambda i: (docs[i]["datetime_utc"] is None,
                                                    GENRE_PRI.get(docs[i]["genre"], 9), docs[i]["date"] or "9999"))
    kept, kept_sh = [], []
    index = defaultdict(set)
    for i in order:
        d = docs[i]
        sh = shingles(d["text"])
        if not sh:
            kept.append(d)
            kept_sh.append(set())
            continue
        cand = Counter()
        for s in list(sh)[:400]:
            for j in index.get(s, ()):
                cand[j] += 1
        dup = None
        for j, _ in cand.most_common(5):
            inter = len(sh & kept_sh[j])
            if inter / len(sh) > 0.8:
                dup = j
                break
        if dup is not None:
            kept[dup].setdefault("duplicates", []).append(d["id"])
            DROPPED[(d["author"], d["source"], "duplicate_text")] += 1
            continue
        k = len(kept)
        kept.append(d)
        kept_sh.append(sh)
        for s in sh:
            index[s].add(k)
    kept.sort(key=lambda d: (d["date"] or "9999", d["datetime_utc"] or "", d["id"]))
    return kept


def main():
    do_venona()
    do_pipermail("metzdowd_cryptography", "cryptography@metzdowd.com", "https://www.metzdowd.com/pipermail/cryptography/", "metzdowd")
    do_pipermail("extropy_chat", "extropy-chat@lists.extropy.org", "https://lists.extropy.org/pipermail/extropy-chat/", "exichat")
    do_extropians()
    do_extropians("sl4", "http://sl4.org", "SL4 mailing list (hypermail, sl4.org/archive)", "sl4")
    do_bitcoin_dev()
    do_mail_archive()
    do_bitcointalk("hal_finney", 2436)
    do_bitcointalk("adam_back", 101601)
    do_lesswrong("hal_finney", "yoBXvu9p4eYkPy7Qi")
    do_lesswrong("wei_dai", "4SHky5j2PNcRwBiZt")
    do_szabo_blog()
    do_sni()
    do_weidai_com()
    do_adam_papers()
    do_rpow()
    stats = {}
    for slug in NAMES:
        docs = dedupe(DOCS[slug])
        # ids must be unique
        c = Counter(d["id"] for d in docs)
        for d in docs:
            if c[d["id"]] > 1:
                d["id"] = d["id"] + "-" + hashlib.sha1(d["text"].encode()).hexdigest()[:6]
        with open(f"{ROOT}/{slug}/docs.jsonl", "w") as f:
            for d in docs:
                f.write(json.dumps(d, ensure_ascii=False) + "\n")
        with open(f"{ROOT}/{slug}/docs_probable.jsonl", "w") as f:
            for d in PROBABLE[slug]:
                f.write(json.dumps(d, ensure_ascii=False) + "\n")
        g = defaultdict(lambda: {"docs": 0, "words": 0, "min_date": None, "max_date": None, "with_datetime": 0})
        for d in docs:
            for key in (d["genre"], "ALL", "source:" + d["source"]):
                s = g[key]
                s["docs"] += 1
                s["words"] += d["words"]
                s["with_datetime"] += d["datetime_utc"] is not None
                if d["date"]:
                    s["min_date"] = min(s["min_date"] or "9999", d["date"])
                    s["max_date"] = max(s["max_date"] or "0000", d["date"])
        dts = Counter(d.get("datetime_source") for d in docs)
        stats[slug] = {"by": dict(g), "datetime_source": dict(dts),
                       "probable_docs": len(PROBABLE[slug]), "probable_words": sum(d["words"] for d in PROBABLE[slug]),
                       "years": dict(sorted(Counter((d["date"] or "????")[:4] for d in docs).items())),
                       "words_by_year": dict(sorted(Counter() .__class__({y: sum(d["words"] for d in docs if (d["date"] or "????")[:4] == y) for y in set((d["date"] or "????")[:4] for d in docs)}).items()))}
        json.dump(stats[slug], open(f"{ROOT}/{slug}/stats.json", "w"), indent=1)
    dropped = {f"{k[0]}|{k[1]}|{k[2]}": v for k, v in DROPPED.items()}
    json.dump(dropped, open(f"{ROOT}/_shared/dropped_counts.json", "w"), indent=1, sort_keys=True)
    for slug in NAMES:
        print(slug, json.dumps({k: (v["docs"], v["words"], v["min_date"], v["max_date"]) for k, v in stats[slug]["by"].items()}, indent=0))
        print("  datetime sources:", stats[slug]["datetime_source"])


if __name__ == "__main__":
    main()
