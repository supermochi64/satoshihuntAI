"""Harvest pre-2009 articles from the public Digital Mars NNTP server (news.digitalmars.com, anonymous read access).
Population: C/C++/D programmers 2001-2008, many Windows developers; includes Walter Bright (Hal Finney's Caltech classmate).
One connection, pipelined BODY batches, honest client.  Raw whitespace kept (double-space test).
Output corpus/digitalmars/<group>.jsonl  (resumable: skips article numbers already saved)"""
import json, re, socket, sys, time
from datetime import datetime, timezone
from email.header import decode_header, make_header
from email.utils import parseaddr, parsedate_tz, mktime_tz
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "corpus/digitalmars"; OUT.mkdir(parents=True, exist_ok=True)
SKIP = re.compile(r"turkish|D\.bugs|^dip\.|digitalmars\.dip")
CUT = datetime(2009, 1, 1, tzinfo=timezone.utc)


class NNTP:
    def __init__(self):
        self.s = socket.create_connection(("news.digitalmars.com", 119), timeout=120); self.f = self.s.makefile("rwb")
        self.f.readline(); self.cmd("MODE READER")

    def cmd(self, c):
        self.f.write(c.encode() + b"\r\n"); self.f.flush(); return self.f.readline().decode("latin-1").strip()

    def multi(self):
        out = []
        while True:
            l = self.f.readline()
            if l in (b".\r\n", b".\n", b""): return out
            if l.startswith(b".."): l = l[1:]
            out.append(l)


def dec(h):
    try: return str(make_header(decode_header(h)))
    except Exception: return h


def utc(d):
    t = parsedate_tz(d)
    if not t: return None, None
    try: return datetime.fromtimestamp(mktime_tz(t), timezone.utc), (d.strip()[-5:] if re.search(r"[+-]\d{4}$", d.strip()) else None)
    except Exception: return None, None


def harvest(n, g, lo, hi):
    fn = OUT / f"{g}.jsonl"
    have = {json.loads(l)["n"] for l in open(fn)} if fn.exists() else set()
    r = n.cmd(f"GROUP {g}")
    if not r.startswith("211"): print(g, r); return
    want, late = [], 0
    for a in range(lo, hi + 1, 2000):
        r = n.cmd(f"XOVER {a}-{min(a + 1999, hi)}")
        if not r.startswith("224"): continue
        rows = n.multi(); nl = 0
        for l in rows:
            p = l.decode("latin-1").rstrip("\r\n").split("\t")
            if len(p) < 6: continue
            dt, off = utc(p[3])
            if dt is None: continue
            if dt >= CUT: nl += 1; continue
            if int(p[0]) not in have: want.append((int(p[0]), p, dt, off))
        late = late + 1 if rows and nl > 0.95 * len(rows) else 0
        if late >= 3: break            # articles are chronological; stop well after 2008
    print(g, "pre-2009 to fetch:", len(want), "already:", len(have), flush=True)
    with open(fn, "a") as f:
        for i in range(0, len(want), 50):
            B = want[i:i + 50]
            n.f.write(b"".join(f"BODY {x[0]}\r\n".encode() for x in B)); n.f.flush()
            for num, p, dt, off in B:
                st = n.f.readline().decode("latin-1")
                if not st.startswith("222"): continue
                body = b"".join(n.multi()).decode("utf-8", "replace").replace("\r\n", "\n")
                name, addr = parseaddr(dec(p[2]))
                refs = p[5].split()
                f.write(json.dumps({"n": num, "group": g, "msg_id": p[4].strip("<>"), "in_reply_to": refs[-1].strip("<>") if refs else None,
                                    "subject": dec(p[1]), "author_name": name, "author_email": addr.lower(), "date": p[3],
                                    "date_offset": off, "datetime_utc": dt.isoformat(), "text": body}) + "\n")
            time.sleep(0.2)
            if i % 2000 == 0: print(g, i, "/", len(want), flush=True)


if __name__ == "__main__":
    n = NNTP()
    n.f.write(b"LIST ACTIVE\r\n"); n.f.flush(); n.f.readline()
    groups = []
    for l in n.multi():
        g, hi, lo, _ = l.decode().split()
        if not SKIP.search(g): groups.append((int(hi) - int(lo), g, int(lo), int(hi)))
    for _, g, lo, hi in sorted(groups):
        for attempt in range(5):
            try: harvest(n, g, lo, hi); break
            except (OSError, socket.timeout) as e:
                print(g, "retry", e, flush=True); time.sleep(30); n = NNTP()
    print("DONE")
