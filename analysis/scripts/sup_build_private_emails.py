"""Build supplementary/private_emails.jsonl from downloaded primary/secondary sources.

All inputs live under supplementary/downloads/ (untrusted, read-only). Usage:
  python -I sup_build_private_emails.py SUPPLEMENTARY_DIR

Record schema:
  id, to_or_from ("from_satoshi" | "to_satoshi" | "other"), counterparty, date_utc (ISO or null),
  date_raw, date_basis, date_utc_assumed (only when date_utc is null but a tz can be guessed),
  subject, from, to, cc, satoshi_address, collection, source_url, source_file, raw, clean,
  clean_words, headers (full RFC822 headers when the source has them), notes
"""
import email
import email.utils
import glob
import html
import json
import mailbox
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import bs4

SUP = sys.argv[1]
DL = os.path.join(SUP, "downloads")
LUG = os.path.join(DL, "lugaxker_nakamoto-archive", "src")
WEB = os.path.join(DL, "web")
BOHM = os.path.join(DL, "NicholasBohm_emails")
TRAM = os.path.join(DL, "extracted", "trammell", "Satoshi_Nakamoto", "Email")

SAT_RE = re.compile(r"satoshi|nakamoto", re.I)

# ------------------------------------------------------------------ helpers
def iso(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def local_to_utc(dt_naive, tzname):
    return iso(dt_naive.replace(tzinfo=ZoneInfo(tzname)))


def fix_ligatures(s):
    # PDF text extraction artefacts (Calibri/Thunderbird print): fi/fl/ff ligatures and the 'ti' ligature (U+FFFD)
    return (s.replace("\ufb01", "fi").replace("\ufb02", "fl").replace("\ufb00", "ff")
             .replace("\ufb03", "ffi").replace("\ufb04", "ffl"))


ATTRIB = re.compile(
    r"^\s*(--- ?)?(On .{3,200}wrote:|.{1,120} wrote:|Quoting .{1,120}:|.{1,80} kirjoitti:|"
    r"-{2,} ?(Original Message|Forwarded message|Alkuper\w+ viesti) ?-{2,}|"
    r"-----Original Message-----|Begin forwarded message:|From: .{1,60} \d{4}-\d\d-\d\d \d\d:\d\d)\s*$", re.I)
SIG_START = re.compile(r"^(-- ?|__+)$")
FOOTER = re.compile(r"^\s*(\[Quoted text hidden\]|.*\bat vistomail dot com|satoshi@anonymousspeech\.com)\s*$", re.I)
SIGNOFF_NAMES = r"(Satoshi( Nakamoto)?|-?\s*Martti( Malmi)?|-?\s*Sirius|Hal|Mike|Nicholas|Dustin|Adam|Wei|Gavin|Liberty Standard|-?\s*NewLibertyStandard)"
SIGNOFF = re.compile(r"^\s*" + SIGNOFF_NAMES + r"\s*[.!]?\s*$", re.I)


def clean_text(raw, pdf_wrap=False, cut_bottom_quote=True):
    """Remove text quoted from others (> and | prefixes, attribution lines and everything quoted after them),
    forwarded/original-message blocks, signatures and the final sign-off name line."""
    lines = raw.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out = []
    prev_quoted = False
    for i, l in enumerate(lines):
        s = l.strip()
        if re.match(r"^\s*On .{5,120}$", l) and i + 1 < len(lines) and re.search(r"wrote:\s*$", lines[i + 1]) \
                and not lines[i + 1].lstrip().startswith(">"):
            lines[i + 1] = l.strip() + " " + lines[i + 1].strip()
            continue
        if ATTRIB.match(l):
            rest = [x for x in lines[i + 1:] if x.strip()]
            if re.search(r"Original Message|Forwarded message|Alkuper|Begin forwarded", l, re.I):
                # forwarded block: keep it only if Satoshi himself wrote it (he sometimes re-forwarded his own mail)
                hdr_from = next((x for x in lines[i + 1:i + 10] if re.match(r"^\s*From:", x)), "")
                if SAT_RE.search(hdr_from):
                    j = i + 1
                    while j < len(lines) and (re.match(r"^\s*(Subject|Date|From|To|Cc|CC|References|Reply-To|Sent):", lines[j])
                                              or (lines[j].startswith((" ", "\t")) and lines[j].strip() and j > i + 1)):
                        lines[j] = ""
                        j += 1
                    out.append("")
                    prev_quoted = False
                    continue
                break  # everything after is someone else's (forwarded) text
            if cut_bottom_quote and rest and all(x.lstrip().startswith((">", "|")) for x in rest[:3]) and \
                    (pdf_wrap or all(x.lstrip().startswith((">", "|")) for x in rest)):
                break
            prev_quoted = True
            continue
        if s.startswith(">") or (s.startswith("|") and not s.startswith("||")):
            prev_quoted = True
            continue
        if pdf_wrap and prev_quoted and s:
            continue  # wrapped continuation of a quoted line (PDF reflow)
        prev_quoted = False
        out.append(l)
    # PGP armour blocks (keys / encrypted messages) are not prose: drop from clean
    txt = re.sub(r"-----BEGIN PGP [A-Z ]+-----.*?-----END PGP [A-Z ]+-----", "[PGP block removed]", "\n".join(out), flags=re.S)
    out = txt.split("\n")
    # signature block / mailing-list footer (SourceForge ad footers start with a long dash rule)
    for i, l in enumerate(out):
        if SIG_START.match(l.rstrip()) or re.fullmatch(r"-{30,}", l.strip()):
            out = out[:i]
            break
    out = [l for l in out if not FOOTER.search(l)]
    # strip trailing blank lines and sign-off name line(s)
    while out and not out[-1].strip():
        out.pop()
    for _ in range(2):
        if out and SIGNOFF.match(out[-1]):
            out.pop()
        while out and not out[-1].strip():
            out.pop()
    text = "\n".join(l.rstrip() for l in out)
    text = re.sub(r"\n{3,}", "\n\n", text).strip("\n")
    return text


def direction(frm, to):
    f_sat = bool(SAT_RE.search(frm or ""))
    t_sat = bool(SAT_RE.search(to or ""))
    if f_sat:
        return "from_satoshi"
    if t_sat:
        return "to_satoshi"
    return "other"


def sat_addr(*fields):
    for f in fields:
        m = re.search(r"satoshi[\w.]*@[\w.]+", f or "", re.I)
        if m:
            return m.group(0).lower()
    return None


records = []

VOCAB = set()
for _p in [os.path.join(SUP, "..", "satoshi_all_clean.txt")]:
    try:
        VOCAB |= set(w.lower() for w in re.findall(r"[A-Za-z]+", open(_p, encoding="utf-8").read()))
    except OSError:
        pass
VOCAB |= {"settings", "getting", "better", "http", "matter", "after", "microsoft", "attachment", "attachments",
          "attached"}


def repair_ti(text):
    """Lost Calibri ligature (U+FFFD) in Bohm PDFs stands for 'ti', 'tt', 'tti' or 'ft': choose the candidate that
    forms a known word (vocabulary = Satoshi corpus + a few common words); default 'ti'."""
    def fix(m):
        w = m.group(0)
        for cand in ("ti", "tt", "tti", "ft"):
            if w.replace("\ufffd", cand).lower() in VOCAB:
                return w.replace("\ufffd", cand)
        return w.replace("\ufffd", "ti")
    return re.sub(r"[A-Za-z]*\ufffd[A-Za-z]*", fix, text)


def add(**kw):
    kw.setdefault("cc", None)
    kw.setdefault("headers", None)
    kw.setdefault("notes", None)
    kw.setdefault("date_utc_assumed", None)
    kw["satoshi_address"] = sat_addr(kw.get("from"), kw.get("to"), kw.get("cc"))
    kw["clean_words"] = len(kw["clean"].split())
    kw["also_sent_to_public_list"] = "lists.sourceforge.net" in ((kw.get("to") or "") + (kw.get("cc") or "")) or "[bitcoin-list]" in (kw.get("subject") or "")
    records.append(kw)


# ------------------------------------------------------------------ 1. Martti Malmi (mmalmi.github.io/satoshi)
def malmi():
    p = os.path.join(WEB, "mmalmi_satoshi_index.html")
    soup = bs4.BeautifulSoup(open(p, encoding="utf-8").read(), "html.parser")
    for div in soup.select("div.message"):
        eid = div.get("id")
        hdr = {}
        for h in div.select("div.header > div"):
            k = h.find("strong").get_text().strip()
            v = h.get_text()[len(k) + 1:].lstrip(": ").strip()
            hdr[k] = v
        pre = div.select_one("div.body pre")
        raw = pre.get_text() if pre else div.select_one("div.body").get_text()
        frm, to = hdr.get("From", ""), hdr.get("To", "")
        d = email.utils.parsedate_to_datetime(hdr["Date"]) if hdr.get("Date") else None
        dirn = direction(frm, to)
        if dirn == "from_satoshi":
            cp = re.sub(r"\s*<[^>]+>", "", to) or to
        elif dirn == "to_satoshi":
            cp = re.sub(r"\s*<[^>]+>", "", frm) or frm
        else:
            cp = f"{frm} -> {to}"
        add(id=f"malmi-{eid}", to_or_from=dirn, counterparty=cp.strip(),
            date_utc=iso(d) if d else None, date_raw=hdr.get("Date"), date_basis="RFC822 Date header with offset",
            subject=hdr.get("Subject"), **{"from": frm}, to=to, cc=hdr.get("Cc"),
            collection="martti-malmi", source_url=f"https://mmalmi.github.io/satoshi/#{eid}",
            source_file="downloads/web/mmalmi_satoshi_index.html", raw=raw, clean=clean_text(raw),
            headers=hdr)


# ------------------------------------------------------------------ 2. Mike Hearn (plan99.net Gmail printouts)
def hearn():
    for n in range(1, 6):
        p = os.path.join(WEB, f"plan99_thread{n}.html")
        soup = bs4.BeautifulSoup(open(p, encoding="utf-8").read(), "html.parser")
        subj = soup.find("title").get_text().replace("Gmail - ", "").strip()
        for k, t in enumerate(soup.find_all("table", class_="message")):
            frm = t.find("td").find("font").get_text(" ", strip=True)
            dstr = t.find("td", align="right").find("font").get_text(" ", strip=True)
            rec = t.find(class_="recipient")
            to = rec.get_text(" ", strip=True) if rec else ""
            to = re.sub(r"^To:\s*", "", to)
            body = t.find("div", style=re.compile("overflow"))
            # raw: blockquotes rendered with "> " prefix
            braw = bs4.BeautifulSoup(str(body), "html.parser")
            for bq in braw.find_all("blockquote"):
                txt = bq.get_text()
                bq.replace_with("\n" + "\n".join("> " + x for x in txt.split("\n")) + "\n")
            for br in braw.find_all("br"):
                br.replace_with("\n")
            raw = braw.get_text()
            raw = raw.replace("[Quoted text hidden]", "\n[Quoted text hidden]")
            raw = re.sub(r"\n{3,}", "\n\n", raw).strip("\n")
            try:
                dn = datetime.strptime(dstr, "%a, %b %d, %Y at %I:%M %p")
            except ValueError:
                dn = None
            dirn = direction(frm, to)
            cp = "Mike Hearn"
            clean = clean_text(raw)
            notes = "date_utc_assumed assumes Europe/Zurich (Hearn's residence when the printout was made); LOW confidence"
            dm = re.search(r"^diff -u ", clean, re.M)
            if dm:
                clean = clean[:dm.start()].rstrip()
                notes += "; inline patch attachment (diff) removed from clean, kept in raw"
            add(id=f"hearn-t{n}-m{k + 1}", to_or_from=dirn, counterparty=cp,
                date_utc=None, date_raw=dstr,
                date_basis="Gmail print view (2018) local time of Hearn's account; timezone not stated",
                date_utc_assumed=local_to_utc(dn, "Europe/Zurich") if dn else None,
                subject=subj, **{"from": frm}, to=to, collection="mike-hearn",
                source_url=f"https://plan99.net/~mike/satoshi-emails/thread{n}.html",
                source_file=f"downloads/web/plan99_thread{n}.html", raw=raw, clean=clean, notes=notes)


# ------------------------------------------------------------------ 3. Wei Dai (gwern.net)
def dai():
    p = os.path.join(WEB, "gwern_2008-nakamoto.html")
    soup = bs4.BeautifulSoup(open(p, encoding="utf-8").read(), "html.parser")
    pres = [x.get_text() for x in soup.find_all("pre")][:3]
    meta = [
        ("dai-1", "from_satoshi", "Friday, August 22, 2008 4:38 PM", '"Satoshi Nakamoto" <satoshi@anonymousspeech.com>', '"Wei Dai" <weidai@ibiblio.org>'),
        ("dai-2", "to_satoshi", None, "Wei Dai", "Satoshi Nakamoto"),
        ("dai-3", "from_satoshi", "Saturday, January 10, 2009 11:17 AM", "Satoshi Nakamoto", "weidai@weidai.com"),
    ]
    for (eid, dirn, dstr, frm, to), raw in zip(meta, pres):
        body = raw
        subj = None
        m = re.search(r"^Subject: (.*)$", raw, re.M)
        if m:
            subj = m.group(1).strip()
            body = raw[m.end():]
        dn = datetime.strptime(dstr, "%A, %B %d, %Y %I:%M %p") if dstr else None
        add(id=eid, to_or_from=dirn, counterparty="Wei Dai", date_utc=None, date_raw=dstr,
            date_basis="Outlook 'Sent:' line in Wei Dai's client, no timezone" if dstr else "undated in source",
            date_utc_assumed=local_to_utc(dn, "America/Los_Angeles") if dn else None,
            subject=subj or "Re: Citation of your b-money page", **{"from": frm}, to=to, collection="wei-dai",
            source_url="https://gwern.net/doc/bitcoin/2008-nakamoto", source_file="downloads/web/gwern_2008-nakamoto.html",
            raw=raw, clean=clean_text(body),
            notes="date_utc_assumed assumes US Pacific time (Dai's client); the 2009-01-10 message would then be 19:17Z, "
                  "~30 min after Satoshi's near-identical mail to Adam Back (18:46:45Z). MEDIUM-LOW confidence" if dstr else None)


# ------------------------------------------------------------------ 4. Adam Back (COPA exhibit AB1)
def back():
    p = os.path.join(LUG, "adam-back-exhibit-ab1.pdf")
    txt = subprocess.run(["pdftotext", "-layout", p, "-"], capture_output=True, text=True, check=True).stdout
    txt = txt.replace("\f", "")
    starts = [m.start() for m in re.finditer(r"^From:\s{5,}", txt, re.M)]
    for k, s in enumerate(starts):
        block = txt[s: starts[k + 1] if k + 1 < len(starts) else len(txt)]
        hdr = {}
        lines = block.split("\n")
        i = 0
        while i < len(lines) and re.match(r"^(From|Sent|To|Cc|Subject):\s+", lines[i]):
            kk, vv = re.match(r"^(\w+):\s+(.*)$", lines[i]).groups()
            hdr[kk] = vv.strip()
            i += 1
        body = "\n".join(lines[i:]).strip("\n")
        m = re.match(r"\w+ (\d+/\d+/\d{4}) (\d+:\d\d:\d\d [AP]M) \(UTC([+-]\d\d:\d\d)?\)", hdr["Sent"])
        dn = datetime.strptime(m.group(1) + " " + m.group(2), "%m/%d/%Y %I:%M:%S %p")
        off = m.group(3) or "+00:00"
        sign = 1 if off[0] == "+" else -1
        from datetime import timedelta
        dt = dn.replace(tzinfo=timezone(sign * timedelta(hours=int(off[1:3]), minutes=int(off[4:6]))))
        dirn = direction(hdr.get("From"), hdr.get("To"))
        add(id=f"back-{k + 1}", to_or_from=dirn, counterparty="Adam Back", date_utc=iso(dt), date_raw=hdr["Sent"],
            date_basis="Outlook 'Sent' line with explicit UTC offset (exhibit AB1)",
            subject=hdr.get("Subject"), **{"from": hdr.get("From")}, to=hdr.get("To"), cc=hdr.get("Cc"),
            collection="adam-back",
            source_url="https://s3.documentcloud.org/documents/24439625/adam-back-exhibit-ab1-1.pdf",
            source_file="downloads/lugaxker_nakamoto-archive/src/adam-back-exhibit-ab1.pdf",
            raw=body, clean=clean_text(body, pdf_wrap=True), headers=hdr,
            notes="Text extracted with pdftotext from the court exhibit PDF; long lines were re-wrapped by the PDF.")


# ------------------------------------------------------------------ 5. Hal Finney
def finney():
    # (a) CoinDesk 2020 images, transcribed in nakamoto-archive (full headers)
    for fn, url in [("QEI3NJOWY5FXJOOR7CEMNT7O3U", None), ("WQEY5CWEN5ASLKLCSGSL5ZNXLQ", None), ("66FEUFUEIVC3LOIOA6ESVKGGKM", None)]:
        raw = open(os.path.join(LUG, fn + ".txt"), encoding="utf-8").read()
        head, _, body = raw.partition("\n\n")
        hdr = {}
        for m in re.finditer(r"^(Date|From|To|Subject|Cc|Message-I[Dd]|Received):\s*(.*(?:\n\s+.*)*)", head, re.M):
            hdr.setdefault(m.group(1), m.group(2).strip())
        d = email.utils.parsedate_to_datetime(re.sub(r"\s*\(.*\)$", "", hdr["Date"]))
        dirn = direction(hdr.get("From"), hdr.get("To"))
        add(id=f"finney-coindesk-{fn[:6]}", to_or_from=dirn, counterparty="Hal Finney", date_utc=iso(d),
            date_raw=hdr["Date"], date_basis="RFC822 Date header with offset (OCR transcription of screenshot)",
            subject=hdr.get("Subject"), **{"from": hdr.get("From")}, to=hdr.get("To"), cc=hdr.get("Cc"),
            collection="hal-finney",
            source_url="https://www.coindesk.com/markets/2020/11/26/previously-unpublished-emails-of-satoshi-nakamoto-present-a-new-puzzle/",
            source_file=f"downloads/lugaxker_nakamoto-archive/src/{fn}.txt (transcribed from {fn}.avif)",
            raw=raw, clean=clean_text(body), headers={"raw_header_block": head},
            notes="Header block transcribed from an image by nakamoto-archive (OCR errors visible e.g. '124.217.253.421)'). "
                  "Satoshi's Date header is +0800 while finney.org received it earlier in absolute time (CoinDesk 'puzzle').")
    # (b) WSJ 2014 PDF of emails forwarded by Hal Finney
    p = os.path.join(LUG, "finneynakamotoemails.pdf")
    txt = subprocess.run(["pdftotext", "-layout", p, "-"], capture_output=True, text=True, check=True).stdout.replace("\f", "")
    starts = [m.start() for m in re.finditer(r"^From: Satoshi Nakamoto", txt, re.M)]
    for k, s in enumerate(starts):
        end = starts[k + 1] if k + 1 < len(starts) else len(txt)
        block = txt[s:end]
        block = re.sub(r"\n-{5,} Forwarded message -{5,}\s*$", "\n", block.rstrip())
        lines = block.split("\n")
        hdr = {}
        i = 0
        while i < len(lines) and re.match(r"^(From|Date|Subject|To|Cc):", lines[i]):
            kk, vv = re.match(r"^(\w+):\s*(.*)$", lines[i]).groups()
            hdr[kk] = vv.strip()
            i += 1
        body = "\n".join(lines[i:]).strip("\n")
        try:
            dn = datetime.strptime(hdr["Date"], "%a, %b %d, %Y at %I:%M %p")
        except Exception:
            dn = None
        add(id=f"finney-wsj-{k + 1:02d}", to_or_from="from_satoshi", counterparty="Hal Finney", date_utc=None,
            date_raw=hdr.get("Date"), date_basis="Gmail forward header in Hal Finney's account; timezone not stated",
            date_utc_assumed=local_to_utc(dn, "America/Los_Angeles") if dn else None,
            subject=hdr.get("Subject"), **{"from": hdr.get("From")}, to=hdr.get("To"), collection="hal-finney",
            source_url="https://online.wsj.com/public/resources/documents/finneynakamotoemails.pdf",
            source_file="downloads/lugaxker_nakamoto-archive/src/finneynakamotoemails.pdf",
            raw=body, clean=clean_text(body, pdf_wrap=True), headers=hdr,
            notes="date_utc_assumed assumes US Pacific (Finney lived in Santa Barbara, CA). MEDIUM confidence.")


# ------------------------------------------------------------------ 6. Dustin Trammell (mbox files with full headers)
def trammell():
    seen = set()
    files = sorted(glob.glob(os.path.join(TRAM, "*.mbox")))
    files = [f for f in files if not f.endswith("Archive.mbox")] + [f for f in files if f.endswith("Archive.mbox")]
    for f in files:
        for msg in mailbox.mbox(f):
            mid = msg.get("Message-ID") or msg.get("Message-Id")
            key = mid or (msg.get("Date"), msg.get("Subject"))
            if key in seen:
                continue
            seen.add(key)
            if msg.is_multipart():
                parts = [p for p in msg.walk() if p.get_content_type() == "text/plain"]
                payload = parts[0].get_payload(decode=True) if parts else b""
                attachments = [p.get_filename() for p in msg.walk() if p.get_filename()]
            else:
                payload = msg.get_payload(decode=True) or b""
                attachments = []
            raw = payload.decode(msg.get_content_charset() or "utf-8", errors="replace")
            d = email.utils.parsedate_to_datetime(msg["Date"])
            frm, to = str(msg.get("From", "")), str(msg.get("To", ""))
            dirn = direction(frm, to)
            hdrs = [(k, str(v)) for k, v in msg.items()]
            add(id=f"trammell-{len([r for r in records if r['collection'] == 'dustin-trammell']) + 1:02d}",
                to_or_from=dirn, counterparty="Dustin Trammell", date_utc=iso(d), date_raw=msg["Date"],
                date_basis="RFC822 Date header with offset (original mbox)", subject=str(msg.get("Subject")),
                **{"from": frm}, to=to, cc=str(msg.get("Cc")) if msg.get("Cc") else None,
                collection="dustin-trammell", source_url="https://www.dustintrammell.com/s/Satoshi_Nakamoto.zip",
                source_file="downloads/extracted/trammell/Satoshi_Nakamoto/Email/" + os.path.basename(f),
                raw=raw, clean=clean_text(raw), headers=hdrs,
                notes=("attachments: " + ", ".join(attachments)) if attachments else None)


# ------------------------------------------------------------------ 7. Nicholas Bohm (COPA exhibit NB1, Thunderbird PDF printouts)
def bohm():
    pdfs = sorted(glob.glob(os.path.join(BOHM, "*.pdf")), key=lambda x: os.path.basename(x))
    pdfs = [p for p in pdfs if re.match(r"^[\d.]+ (\d+ )?s?\d{8}-", os.path.basename(p))]
    for p in pdfs:
        bb = subprocess.run(["pdftotext", "-bbox-layout", p, "-"], capture_output=True, text=True, check=True).stdout
        lines = []
        for m in re.finditer(r'<line xMin="([\d.]+)" yMin="([\d.]+)"[^>]*>(.*?)</line>', bb, re.S):
            x, y = float(m.group(1)), float(m.group(2))
            words = [html.unescape(w) for w in re.findall(r">([^<]*)</word>", m.group(3))]
            if y < 15 or y > 775:
                continue  # page header/footer of the print
            lines.append((x, y, fix_ligatures(" ".join(words))))
        # reconstruct with blank lines from vertical gaps; quote depth from indentation
        base = min(x for x, _, _ in lines)
        hdr, body_raw, body_clean = {}, [], []
        prev_y = None
        for x, y, t in lines:
            m = re.match(r"^(Subject|From|Date|To|CC|Cc):\s*(.*)$", t)
            if m and not body_raw and abs(x - base) < 1 and m.group(1) not in hdr:
                hdr[m.group(1)] = m.group(2)
                prev_y = y
                continue
            depth = max(0, round((x - base) / 7.4))
            if prev_y is not None and y - prev_y > 20 and body_raw:
                body_raw.append("")
                body_clean.append("")
            prev_y = y
            body_raw.append(("> " * depth) + t)
            if depth == 0:
                body_clean.append(t)
        raw = "\n".join(body_raw).strip("\n")
        clean = repair_ti(clean_text("\n".join(body_clean)))
        frm, to = hdr.get("From", ""), hdr.get("To", "")
        dirn = direction(frm, to)
        try:
            dn = datetime.strptime(hdr["Date"], "%d/%m/%Y, %H:%M")
        except Exception:
            dn = None
        add(id="bohm-" + os.path.basename(p).split(" ")[0], to_or_from=dirn, counterparty="Nicholas Bohm",
            date_utc=local_to_utc(dn, "Europe/London") if dn else None, date_raw=hdr.get("Date"),
            date_basis="Thunderbird print header in Bohm's local time; converted assuming Europe/London (Bohm is a UK solicitor; BST applied in summer)",
            subject=hdr.get("Subject"), **{"from": frm}, to=to, cc=hdr.get("CC") or hdr.get("Cc"),
            collection="nicholas-bohm", source_url="https://github.com/NicholasBohm/emails (COPA v Wright exhibit NB1)",
            source_file="downloads/NicholasBohm_emails/" + os.path.basename(p), raw=raw, clean=clean,
            notes="Extracted from PDF printouts via pdftotext -bbox; quote depth inferred from indentation; "
                  "the 'ti' ligature is lost in the PDF text layer (shown as U+FFFD).")


# ------------------------------------------------------------------ 8. single emails
def singles():
    # Jon Matonis (posted by Matonis on bitcoinfoundation.org forum 2012)
    raw = open(os.path.join(LUG, "email-to-jon-matonis.txt"), encoding="utf-8").read()
    i = raw.find("From: Satoshi Nakamoto")
    j = raw.find("\n\n", raw.find("Date:", i))
    hdr = dict(re.findall(r"^(From|Subject|To|Date): (.*)$", raw[i:j], re.M))
    body = raw[j:].strip("\n")
    add(id="matonis-1", to_or_from="from_satoshi", counterparty="Jon Matonis", date_utc=None,
        date_raw="Thu, 3/4/10 ... Thursday, March 4, 2010, 9:55 PM",
        date_basis="Yahoo Mail quote header in Matonis's local time; timezone not stated",
        date_utc_assumed=local_to_utc(datetime(2010, 3, 4, 21, 55), "America/New_York"),
        subject=hdr.get("Subject"), **{"from": hdr.get("From")}, to=hdr.get("To"), collection="jon-matonis",
        source_url="https://web.archive.org/web/20140511100607/https://bitcoinfoundation.org/forum/index.php?/topic/54-my-first-message-to-satoshi/#entry514",
        source_file="downloads/lugaxker_nakamoto-archive/src/email-to-jon-matonis.txt", raw=raw, clean=clean_text(body),
        notes="Only Satoshi's last email survives (Matonis purged the rest). date_utc_assumed assumes US Eastern; LOW confidence.")
    # Laszlo Hanyecz (via Nathaniel Popper, reddit 2015)
    raw = open(os.path.join(LUG, "email-to-laszlo-hanyecz.txt"), encoding="utf-8").read()
    a = raw.find("A big attraction")
    b = raw.find("Thanks to Laszlo for sharing")
    add(id="hanyecz-1", to_or_from="from_satoshi", counterparty="Laszlo Hanyecz", date_utc=None, date_raw=None,
        date_basis="undated in source (spring 2010 per Popper's context)", subject=None,
        **{"from": "Satoshi Nakamoto"}, to="Laszlo Hanyecz", collection="laszlo-hanyecz",
        source_url="https://www.reddit.com/r/Bitcoin/comments/36vnmr/heres_what_satoshi_wrote_to_the_man_responsible/",
        source_file="downloads/lugaxker_nakamoto-archive/src/email-to-laszlo-hanyecz.txt", raw=raw,
        clean=raw[a:b].strip(),
        notes="Body only, as quoted by Nathaniel Popper; paragraph breaks may have been altered by reddit formatting.")
    # Gavin Andresen (last email, 2011-04-26)
    raw = open(os.path.join(LUG, "email-to-gavin-andresen.txt"), encoding="utf-8").read()
    a = raw.find("I wish you wouldn")
    b = raw.find("My reply:")
    add(id="andresen-1", to_or_from="from_satoshi", counterparty="Gavin Andresen", date_utc="2011-04-26T08:29:00Z",
        date_raw="26 Apr 2011, 10:29 / reply quotes 'Tue, Apr 26, 2011 at 4:29 AM'",
        date_basis="Gavin's quote header 4:29 AM US Eastern (EDT, UTC-4) => 08:29Z; consistent with 10:29 CEST",
        subject="alert key", **{"from": "Satoshi Nakamoto <satoshin@gmx.com>"}, to="Gavin Andresen",
        collection="gavin-andresen",
        source_url="http://gavinandresen.ninja/eleven-years-ago-today",
        source_file="downloads/lugaxker_nakamoto-archive/src/email-to-gavin-andresen.txt", raw=raw,
        clean=raw[a:b].strip(), notes="Gavin's reply in the same source is not Satoshi's text and is excluded from clean.")
    rep = raw[b:]
    k = rep.find("You must")
    add(id="andresen-2", to_or_from="to_satoshi", counterparty="Gavin Andresen", date_utc=None, date_raw=None,
        date_basis="undated reply", subject="Re: alert key", **{"from": "Gavin Andresen"}, to="Satoshi Nakamoto",
        collection="gavin-andresen", source_url="http://gavinandresen.ninja/eleven-years-ago-today",
        source_file="downloads/lugaxker_nakamoto-archive/src/email-to-gavin-andresen.txt", raw=rep,
        clean=rep[k:].strip())


malmi()
hearn()
dai()
back()
finney()
trammell()
bohm()
singles()

out = os.path.join(SUP, "private_emails.jsonl")
with open(out, "w") as f:
    for r in records:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")

from collections import Counter, defaultdict
c = Counter((r["collection"], r["to_or_from"]) for r in records)
w = defaultdict(int)
for r in records:
    if r["to_or_from"] == "from_satoshi":
        w[r["collection"]] += r["clean_words"]
for k in sorted(set(k for k, _ in c)):
    print(f"{k:18s} from_sat={c[(k, 'from_satoshi')]:4d} to_sat={c[(k, 'to_satoshi')]:4d} other={c[(k, 'other')]:3d} sat_words={w[k]}")
print("total records", len(records), "satoshi messages", sum(1 for r in records if r["to_or_from"] == "from_satoshi"),
      "satoshi clean words", sum(w.values()))
