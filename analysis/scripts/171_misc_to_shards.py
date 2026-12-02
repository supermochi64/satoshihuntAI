"""Small collections of the 19 Nov 2026 acquisition round -> ingest shards for the small-sample screen (163) (venue `misc`, author keys prefixed by source).
Sources: corpus/population/gmane4/*.jsonl (key = gmane address or name), corpus/population/blog_comments/*.jsonl (key = blog:name), corpus/population/wxforum_live/posts.jsonl
(key = wxforum:member; code blocks are not included here), corpus/wayback/devforums parsed by 172 into corpus/population/devforums/*.jsonl (plus jos_warc.jsonl from 174),
IETF list archive mboxes in satoshis_ssd/ietf (key = sender address).
usage: python 171_misc_to_shards.py   -> ~/satoshis_ssd/store_tmp/misc/shard-<nn>.jsonl.gz  (rewritten from scratch each run)"""
import glob, gzip, json, re, sys, zlib
from email.utils import parsedate_tz
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; OUT = Path(__import__('os').path.expanduser('~') + "/satoshis_ssd/store_tmp/misc"); MON = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}


def ym_of(d):
    d = d or ""; m = re.match(r"(\d{4})-(\d\d)", d)
    if m: return int(m.group(1)) * 100 + int(m.group(2))
    p = parsedate_tz(d)
    if p and 1985 <= p[0] <= 2026: return p[0] * 100 + p[1]
    m = re.search(r"([A-Za-z]{3})[a-z]*\.?\s+\d{1,2},?\s+(\d{4})", d) or re.search(r"\d{1,2}\s+([A-Za-z]{3})[a-z]*\s+(\d{4})", d)
    return int(m.group(2)) * 100 + MON.get(m.group(1).lower(), 1) if m and m.group(1).lower() in MON else 0


def clean(t):
    out = []
    for line in (t or "").split("\n"):
        s = line.strip()
        if s.startswith(">") or re.search(r"(wrote|writes|said):\s*$", s): continue
        if s in ("--", "-- "): break
        out.append(line)
    return "\n".join(out).strip()


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True); W = [gzip.open(OUT / f"shard-{i:02d}.jsonl.gz", "wt", compresslevel=4, encoding="utf-8") for i in range(64)]; cnt = {}
    def add(src, a, ym, t):
        t = clean(t)
        if not a or len(t) < 60 or not ym: return
        a = a.strip().lower(); W[zlib.crc32(a.encode("utf-8", "replace")) % 64].write(json.dumps([a, ym, t[:60000]]) + "\n"); cnt[src] = cnt.get(src, 0) + 1
    for f in sorted(glob.glob(str(ROOT / "corpus/population/gmane4/*.jsonl"))):
        for l in open(f, errors="replace"):
            try: d = json.loads(l)
            except Exception: continue
            add("gmane4", d.get("addr") or d.get("name"), ym_of(d.get("date")), d.get("text"))
    for f in sorted(glob.glob(str(ROOT / "corpus/population/blog_comments/*.jsonl"))) + sorted(glob.glob(str(ROOT / "corpus/population/devforums/*.jsonl"))):
        tag = Path(f).stem
        for l in open(f, errors="replace"):
            try: d = json.loads(l)
            except Exception: continue
            if d.get("author") and not d["author"].startswith("POST:") and d["author"].lower() not in ("anonymous", "anon", "guest", ""): add(tag, f"{tag}:{d['author']}", ym_of(d.get("date")), d.get("text"))
    f = ROOT / "corpus/population/wxforum_live/posts.jsonl"
    if f.exists():
        for l in open(f, errors="replace"):
            try: d = json.loads(l)
            except Exception: continue
            add("wxforum", f"wxforum:{d['author']}", ym_of(d.get("date")), d.get("text"))
    import email, email.policy
    from email.utils import parseaddr
    for f in sorted(glob.glob(__import__('os').path.expanduser('~') + "/satoshis_ssd/ietf/*/*.mail")):               # IETF list archive (rsync.ietf.org::mailman-archive), mbox per list and month, <= 2010
        try: raw = open(f, "rb").read()
        except Exception: continue
        for m in re.split(rb"(?m)^From [^\n]*\d{4}\n(?=[A-Za-z\-]+: )", raw):
            if len(m) < 80 or len(m) > 400000: continue
            try:
                e = email.message_from_bytes(m); a = parseaddr(str(e.get("From", "")))[1] or str(e.get("From", "")); b = e
                while b.is_multipart(): b = b.get_payload(0)
                if b.get_content_type() != "text/plain": continue
                t = b.get_payload(decode=True).decode(b.get_content_charset() or "utf-8", "replace")
            except Exception: continue
            add("ietf", a, ym_of(str(e.get("Date", ""))), t)
    for w in W: w.close()
    print(cnt)
