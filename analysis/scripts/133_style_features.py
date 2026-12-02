"""Spelling-agnostic, topic-poor style features per author and era (for a cross-decade authorship test calibrated on real people).
Features (rates): closed-class function words, contractions, punctuation and layout habits (double spacing, dashes, ellipses, parentheses,
quotes, lowercase 'i', sentence-initial conjunctions), word-length and sentence-length bins.  No content words, no spelling variants.
usage: xz -dc slashdot.json.xz | python 133_style_features.py slashdot   -> analysis/cache/stylefeat/slashdot.npz (keys, eras, counts)
       python 133_style_features.py text NAME FILE.txt                   -> prints nothing, writes analysis/cache/stylefeat/NAME.npy (one vector)
Eras: 1 = up to 2004, 2 = 2005 .. Oct 2008, 3 = 2009 .. 2011."""
import calendar, html, json, re, sys, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "analysis/cache/stylefeat"
FW = """the of and to a in is that it for was on are as with be this by at have not or from an but they which you we there his her their has had were been
one all would will can if more when no out so what up about who them than into its some could only other do did does then time these two may also any my your our me him
she he i us after before because between both each few most much many over under such very just even still again too now here where why how while during against without within
through although though unless until since whether either neither nor yet however therefore thus hence indeed perhaps maybe rather quite almost always never often sometimes
usually really actually basically probably certainly simply already ever every another same own those am being should must might shall cannot need want like get got make
made go going know think see say said use used well way thing things something anything nothing everything someone anyone everyone lot bit kind sort of course instead anyway
otherwise besides further once twice first second last next off down back around away above below along across upon per via etc""".split()
FW = sorted(set(FW)); FWI = {w: i for i, w in enumerate(FW)}
PUNC = [("comma", r","), ("semi", r";"), ("colon", r":(?!//|[)(DP])"), ("excl", r"!"), ("quest", r"\?"), ("lpar", r"\("), ("dquote", r"\""), ("apos_s", r"\w's\b"), ("nt", r"n't\b"),
        ("ll", r"'ll\b"), ("ve", r"'ve\b"), ("re", r"'re\b"), ("d", r"'d\b"), ("im", r"\bI'm\b"), ("ddash", r" -- |--"), ("sdash", r" - "), ("ellip", r"\.\.\."), ("slash", r"\w/\w"),
        ("star", r"\*\w"), ("pct", r"%"), ("amp", r"&"), ("digit", r"\b\d[\d,.]*\b"), ("caps", r"\b[A-Z]{3,}\b"), ("lower_i", r"(?:^|\s)i(?:\s|')"), ("smiley", r"[:;]-?[)(DP]"),
        ("eg", r"\be\.g\."), ("ie", r"\bi\.e\."), ("etc", r"\betc\b"), ("init_and", r"(?:^|[.!?]\s+)And\b"), ("init_but", r"(?:^|[.!?]\s+)But\b"), ("init_so", r"(?:^|[.!?]\s+)So\b"),
        ("init_i", r"(?:^|[.!?]\s+)I\b"), ("dbl", r"[a-z\)][.?!]  +[A-Z]"), ("sgl", r"[a-z\)][.?!] [A-Z]"), ("sp_punct", r"\w [,;:!?]"), ("nl2", r"\n\s*\n"), ("paren_sent", r"\([A-Z][^)]{20,}\)"),
        ("colon_list", r":\s*\n"), ("quote_single", r"(?:^|\s)'\w"), ("hyph", r"\b\w+-\w+\b"), ("num_word", r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten)\b")]
PRX = [(n, re.compile(p, re.M)) for n, p in PUNC]
TOK = re.compile(r"[A-Za-z']+")
NF = len(FW) + len(PUNC) + 12 + 8 + 2          # + word-length bins + sentence-length bins + [words, sentences]
SKIP = re.compile(r"(?i)bitcoin|satoshi|nakamoto")
NAMES = FW + [n for n, _ in PUNC] + [f"wl{i}" for i in range(1, 13)] + [f"sl{i}" for i in range(8)] + ["WORDS", "SENTS"]


def feats(t):
    v = np.zeros(NF, np.int32); w = TOK.findall(t)
    if len(w) < 5: return None
    for x in w:
        j = FWI.get(x.lower())
        if j is not None: v[j] += 1
        v[len(FW) + len(PUNC) + min(len(x), 12) - 1] += 1
    for k, (_, r) in enumerate(PRX): v[len(FW) + k] = len(r.findall(t))
    ss = [len(s.split()) for s in re.split(r"(?<=[.!?])\s+", t) if s.strip()]
    for n in ss: v[len(FW) + len(PUNC) + 12 + min(n // 5, 7)] += 1
    v[-2] = len(w); v[-1] = len(ss); return v


def era(y, m):
    if y <= 2004: return 1
    if y < 2008 or (y == 2008 and m <= 10): return 2
    if 2009 <= y <= 2011: return 3
    return 0


def chunk(lines):
    acc = {}
    for line in lines:
        try: d = json.loads(line)
        except Exception: continue
        a = d.get("author") or []
        if len(a) < 2 or not a[1]: continue
        try: tm = time.strptime(d.get("time") or "", "%A %B %d %Y %I:%M%p")
        except Exception: continue
        e = era(tm.tm_year, tm.tm_mon); t = d.get("text") or ""
        if not e or SKIP.search(t): continue
        t = "\n".join(l for l in html.unescape(t).split("\n") if not l.lstrip().startswith(">"))
        v = feats(t)
        if v is None: continue
        k = (str(a[1]), e)
        if k in acc: acc[k] += v
        else: acc[k] = v
    return acc


def stdin_chunks(n=30000):
    buf = []
    for line in sys.stdin.buffer:
        buf.append(line)
        if len(buf) >= n: yield buf; buf = []
    if buf: yield buf


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "text":
        raw = open(sys.argv[3], errors="replace").read()
        parts = re.split(r"\n\s*\n", raw); v = np.zeros(NF, np.int64)
        for p in parts:
            f = feats(p)
            if f is not None: v += f
        np.save(OUT / f"{sys.argv[2]}.npy", v); print(sys.argv[2], "words", int(v[-2]))
    else:
        import multiprocessing as mp
        A = {}
        with mp.Pool(12) as pool:
            for acc in pool.imap_unordered(chunk, stdin_chunks()):
                for k, v in acc.items():
                    if k in A: A[k] += v
                    else: A[k] = v
        keys = [k for k, v in A.items() if v[-2] >= 1500]
        np.savez_compressed(OUT / f"{sys.argv[1]}.npz", uid=np.array([k[0] for k in keys]), era=np.array([k[1] for k in keys]), X=np.stack([A[k] for k in keys]), names=np.array(NAMES))
        print(sys.argv[1], "author-eras with >= 1500 words:", len(keys), "of", len(A))
