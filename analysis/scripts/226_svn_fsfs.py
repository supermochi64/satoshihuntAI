"""Read the public Bitcoin Subversion repository (SourceForge rsync copy, FSFS format 3) without Subversion tools.  (23 Nov 2026, edit archaeology)
Why: the local commit list (corpus/satoshi/supplementary/commits.jsonl) came from the trunk git mirror; the SVN repository also holds the branches and tags.
Satoshi's own commits r29-r31 (4 Nov 2009, branches/multiplatform: first build-unix.txt, xpm icons, first Linux compile fixes) and the release tags r50 / r98
exist only here.  Revision properties are plain hash dumps; file texts are svndiff0/1 deltas chained to earlier representations.
  fetch   (box) rsync -a svn.code.sf.net::p/bitcoin/code/ ~/satoshis_ssd/svn_bitcoin/repo/   (SourceForge's documented backup method; 4.9 MB)
  output  OUT/revs.json: per revision author, svn:date, log, changed paths;  OUT/files/r<rev>/<path>: every file text written in that revision, plus
          OUT/files/r<rev>/<path>.diff against the previous text of the same node (unified diff)
usage: python3 226_svn_fsfs.py REPO_DIR OUT_DIR [REV ...]   (default revisions: all by s_nakamoto that are missing from commits.jsonl)"""
import difflib, json, os, re, sys, zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def kv(b):
    out = {}; i = 0
    while i < len(b):
        if b.startswith(b"END", i): break
        m = re.compile(rb"K (\d+)\n").match(b, i)
        if not m: break
        n = int(m.group(1)); k = b[m.end(): m.end() + n].decode(); i = m.end() + n + 1
        m = re.compile(rb"V (\d+)\n").match(b, i); n = int(m.group(1)); v = b[m.end(): m.end() + n].decode("utf-8", "replace"); i = m.end() + n + 1; out[k] = v
    return out


class Repo:
    def __init__(self, d):
        self.d = Path(d) / "db"; self.cache = {}

    def rev(self, r): return open(self.d / "revs" / str(r // 1000) / str(r), "rb").read()

    def props(self, r): return kv(open(self.d / "revprops" / str(r // 1000) / str(r), "rb").read())

    def changes(self, r):
        b = self.rev(r); last = b.rstrip(b"\n").split(b"\n")[-1].split(); out = []
        for l in b[int(last[1]):].split(b"\n"):
            m = re.match(rb"^(\S+) (add|delete|modify|replace) (true|false) (true|false) (.*)$", l)
            if m: out.append({"id": m.group(1).decode(), "action": m.group(2).decode(), "text_mod": m.group(3) == b"true", "path": m.group(5).decode("utf-8", "replace")})
        return out

    def noderevs(self, r):
        """all node-rev headers in revision r (they start with 'id: ' and end at a blank line)"""
        b = self.rev(r); out = []
        for m in re.finditer(rb"(?m)^id: ([^\n]+)\n((?:[a-z\-]+: [^\n]*\n)+)\n", b):
            h = {"id": m.group(1).decode()}
            for l in m.group(2).decode("utf-8", "replace").split("\n"):
                if ": " in l: k, v = l.split(": ", 1); h[k] = v
            out.append(h)
        return out

    def rep(self, r, off):
        key = (r, off)
        if key in self.cache: return self.cache[key]
        b = self.rev(r); nl = b.index(b"\n", off); hdr = b[off:nl].split(); body = nl + 1
        end = b.index(b"ENDREP\n", body)
        if hdr[0] == b"PLAIN": out = b[body:end]
        else:
            src = self.rep(int(hdr[1]), int(hdr[2])) if len(hdr) >= 3 else b""
            out = svndiff(b[body:end], src)
        self.cache[key] = out; return out

    def text_of(self, node):
        t = node.get("text")
        if not t: return None
        f = t.split(); return self.rep(int(f[0]), int(f[1]))


def varint(b, i):
    n = 0
    while True:
        c = b[i]; i += 1; n = (n << 7) | (c & 0x7F)
        if not c & 0x80: return n, i


def svndiff(d, src):
    assert d[:3] == b"SVN", d[:8]; ver = d[3]; i = 4; out = bytearray()
    while i < len(d):
        so, i = varint(d, i); sl, i = varint(d, i); tl, i = varint(d, i); il, i = varint(d, i); nl, i = varint(d, i)
        ins = d[i:i + il]; i += il; new = d[i:i + nl]; i += nl
        if ver >= 1:                                                       # svndiff1: each section = original length varint + zlib data (or raw if not smaller)
            def unz(s):
                n, j = varint(s, 0); body = s[j:]; return body if len(body) == n else zlib.decompress(body)
            ins, new = unz(ins), unz(new)
        sview = src[so:so + sl]; t = bytearray(); j = 0; npos = 0
        while j < len(ins):
            c = ins[j]; j += 1; op = c >> 6; ln = c & 0x3F
            if ln == 0: ln, j = varint(ins, j)
            if op == 0: o, j = varint(ins, j); t += sview[o:o + ln]
            elif op == 1:
                o, j = varint(ins, j)
                for k in range(ln): t.append(t[o + k])                    # may overlap: byte by byte
            else: t += new[npos:npos + ln]; npos += ln
        assert len(t) == tl, (len(t), tl); out += t
    return bytes(out)


def main(repo, outdir, revs):
    R = Repo(repo); out = Path(outdir); (out / "files").mkdir(parents=True, exist_ok=True); n = len(list((R.d / "revs" / "0").iterdir()))
    meta = []
    for r in range(n):
        p = R.props(r); meta.append({"rev": r, "author": p.get("svn:author"), "date": p.get("svn:date"), "log": p.get("svn:log"), "props": sorted(p),
                                     "changes": [f"{c['action'][0].upper()} {c['path']}" for c in R.changes(r)], **({"sync": p} if r == 0 else {})})
    json.dump(meta, open(out / "revs.json", "w"), indent=1)
    if not revs:
        have = {int(json.loads(l).get("svn_rev") or -1) for l in open(ROOT / "corpus/satoshi/supplementary/commits.jsonl")}
        revs = [m["rev"] for m in meta if m["author"] == "s_nakamoto" and m["rev"] not in have]
    for r in revs:
        for node in R.noderevs(r):
            if node.get("type") != "file" or not node.get("text") or int(node["text"].split()[0]) != r: continue
            path = node.get("cpath", "?").lstrip("/"); txt = R.text_of(node); dst = out / "files" / f"r{r}" / path; dst.parent.mkdir(parents=True, exist_ok=True); open(dst, "wb").write(txt)
            pred = node.get("pred")                                        # previous node-rev of the same node: "<node>.<copy>.r<rev>/<offset>"
            if pred:
                pr, po = re.search(r"r(\d+)/(\d+)$", pred).groups(); prevnodes = [x for x in R.noderevs(int(pr)) if x["id"] == pred]
                if prevnodes and prevnodes[0].get("text"):
                    old = R.text_of(prevnodes[0]).decode("latin-1").splitlines(keepends=True); new = txt.decode("latin-1").splitlines(keepends=True)
                    open(str(dst) + ".diff", "w", encoding="latin-1").writelines(difflib.unified_diff(old, new, f"{path}@{pr}", f"{path}@{r}", n=2))
            print(f"r{r} {path} {len(txt)} bytes{' (diff written)' if pred else ''}", flush=True)
    print(f"{n} revisions; extracted revisions {revs}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[3:]])
