"""Satoshi-toolchain population from Gmane NNTP (public mailing-list archives).
Lists = the exact stack of Bitcoin 0.1 (MinGW, OpenSSL, Boost, wxWidgets) + pokersource (poker-eval; 0.1 had a poker UI stub).

  31_gmane_toolchain.py over            XOVER every group (fast, headers only) -> analysis/results/toolchain/over_<group>.json
  31_gmane_toolchain.py bodies <group> [ids_file]   fetch bodies (all, or article numbers listed in ids_file)
                                         -> corpus/population/toolchain/<group>.jsonl (append, resumable)
One NNTP connection per group, groups in parallel (4 threads)."""
import codecs, json, os, re, socket, sys, time
from concurrent.futures import ThreadPoolExecutor
from email import message_from_bytes
from email.utils import parsedate_to_datetime, parseaddr
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
import os as _os
RES = ROOT / _os.environ.get("RESDIR", "analysis/results/toolchain"); RES.mkdir(parents=True, exist_ok=True)
COR = ROOT / _os.environ.get("CORDIR", "corpus/population/toolchain"); COR.mkdir(parents=True, exist_ok=True)
HOST = "news.gmane.io"
import os
GROUPS = os.environ["GMANE_GROUPS"].split(",") if os.environ.get("GMANE_GROUPS") else ["gmane.comp.games.pokersource.user", "gmane.comp.gnu.mingw.user", "gmane.comp.encryption.openssl.user",
          "gmane.comp.lib.boost.user", "gmane.comp.lib.wxwidgets.devel"]


class NNTP:
    def __init__(self):
        self.s = socket.create_connection((HOST, 119), timeout=180); self.f = self.s.makefile("rwb"); self.f.readline()

    def cmd(self, c):
        self.f.write((c + "\r\n").encode()); self.f.flush(); return self.f.readline().decode("latin-1").strip()

    def ml(self):
        out = []
        while True:
            l = self.f.readline()
            if not l: raise ConnectionError("eof")
            if l in (b".\r\n", b".\n"): return out
            out.append(l[1:] if l.startswith(b"..") else l)


def over(group):
    n = NNTP(); r = n.cmd(f"GROUP {group}").split(); lo, hi = int(r[2]), int(r[3]); rows = []
    for a in range(lo, hi + 1, 2000):
        if not n.cmd(f"XOVER {a}-{min(hi, a + 1999)}").startswith("224"): continue
        for l in n.ml():
            p = l.decode("latin-1").rstrip("\r\n").split("\t")
            if len(p) >= 7: rows.append({"n": int(p[0]), "subj": p[1], "from": p[2], "date": p[3], "mid": p[4], "bytes": p[6]})
    json.dump(rows, open(RES / f"over_{group}.json", "w")); return group, len(rows)


def clean(body):
    out = []
    for line in body.splitlines():
        s = line.strip()
        if s.startswith(">") or re.match(r"^(On .*|.*) (wrote|writes):\s*$", s): continue
        if s in ("--", "-- ") or s.startswith("_____"): break
        out.append(line)
    return "\n".join(out).strip()


def decode_payload(part):
    """Decode old list mail without aborting a resumable crawl on bogus MIME labels."""
    payload = part.get_payload(decode=True)
    if payload is None:
        raw = part.get_payload()
        return raw if isinstance(raw, str) else ""
    charset = part.get_content_charset() or "latin-1"
    aliases = {
        "0": "latin-1",
        "default_charset": "latin-1",
        "unknown-8bit": "latin-1",
        "x-mac-roman": "mac_roman",
    }
    charset = aliases.get(charset.lower(), charset)
    try:
        codecs.lookup(charset)
    except (LookupError, TypeError):
        charset = "latin-1"
    return payload.decode(charset, "replace")


def bodies(group, ids):
    outp = COR / f"{group}.jsonl"
    unavailablep = COR / f"{group}.unavailable.txt"
    done = set()
    if outp.exists():
        for l in open(outp, errors="replace"):
            try: done.add(json.loads(l)["n"])
            except (json.JSONDecodeError, KeyError): pass
    unavailable = {int(x) for x in unavailablep.read_text().split()} if unavailablep.exists() else set()
    n = NNTP(); n.cmd(f"GROUP {group}"); k = 0
    delay = float(os.environ.get("GMANE_DELAY", "0.02"))
    with open(outp, "a") as fo:
        for i in ids:
            if i in done or i in unavailable: continue
            for attempt in range(4):
                try:
                    r = n.cmd(f"ARTICLE {i}")
                    break
                except (OSError, ConnectionError):
                    if attempt == 3: raise
                    time.sleep(2 ** attempt)
                    n = NNTP(); n.cmd(f"GROUP {group}")
            if not r.startswith("220"):
                # Preserve every terminal server response so planned IDs cannot
                # disappear silently from the completeness accounting.
                with open(unavailablep, "a") as fu: fu.write(f"{i}\n")
                with open(COR / f"{group}.unavailable.jsonl", "a") as fs:
                    fs.write(json.dumps({"n": i, "response": r}) + "\n")
                unavailable.add(i)
                continue
            m = message_from_bytes(b"".join(n.ml()))
            part = next((p for p in m.walk() if p.get_content_type() == "text/plain"), None) if m.is_multipart() else m
            if part is None and m.is_multipart():
                part = next((p for p in m.walk() if p.get_content_maintype() == "text"), None)
            if part is None: part = m
            txt = clean(decode_payload(part))
            name, addr = parseaddr(m.get("From", ""))
            fo.write(json.dumps({"n": i, "group": group, "name": name, "addr": addr, "date": str(m.get("Date", "")),
                                 "agent": str(m.get("User-Agent") or m.get("X-Mailer") or ""),
                                 "xip": str(m.get("X-Originating-IP") or ""),
                                 "received": [str(x)[:160] for x in (m.get_all("Received") or [])][-2:], "text": txt}) + "\n")
            fo.flush()
            k += 1
            if delay: time.sleep(delay)
    return group, k


if __name__ == "__main__":
    if sys.argv[1] == "over":
        with ThreadPoolExecutor(4) as ex:
            for g, c in ex.map(over, GROUPS): print(g, c, flush=True)
    else:
        g = sys.argv[2]
        ids = [int(x) for x in open(sys.argv[3])] if len(sys.argv) > 3 else [r["n"] for r in json.load(open(RES / f"over_{g}.json"))]
        print(bodies(g, ids))
