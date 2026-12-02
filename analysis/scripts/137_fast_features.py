"""Obfuscation-resistant style features, v3: same five families as 135 but computed from ONE tokenisation pass and vectorised numpy
(about 10x faster than the 125-regex version; all 16 cores; nothing is re-read).  Text parsing is CPU work; the GPU is used later for training/scoring.
Design: a single regex splits text into words / numbers / punctuation / whitespace classes.  Every distinct token is mapped once (memoised) to a packed
integer (skeleton id, lexicon id, kind, word-length bin, flags).  All features are then boolean patterns over shifted token arrays, counted per author with bincount.
Families: FW function words · PUNC punctuation, contractions, layout · LEN word/sentence/paragraph length bins · SKEL skeleton n-grams (content words -> shape
classes, -ise/-ize merged) · CHOICE habitual either/or choices a spell-checker accepts both ways.
usage:  xz -dc slashdot.json.xz | python 137_fast_features.py slashdot
        python 137_fast_features.py lists | named | selftest FILE.jsonl
-> analysis/cache/stylefeat3/<name>.npz (keys, X, names, fam);  skeleton vocabulary from analysis/cache/stylefeat2/skeleton_vocab.json
Eras: 1 = up to 2004, 2 = 2005 .. Oct 2008, 3 = 2009 .. 2011."""
import glob, html, json, os, re, sys, time
from email.utils import parsedate_tz
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "analysis/cache/stylefeat3"; VFILE = ROOT / "analysis/cache/stylefeat2/skeleton_vocab.json"
FW = sorted(set("""the of and to a in is that it for was on are as with be this by at have not or from an but they which you we there his her their has had were been
one all would will can if more when no out so what up about who them than into its some could only other do did does then time these two may also any my your our me him
she he i us after before because between both each few most much many over under such very just even still again too now here where why how while during against without within
through although though unless until since whether either neither nor yet however therefore thus hence indeed perhaps maybe rather quite almost always never often sometimes
usually really actually basically probably certainly simply already ever every another same own those am being should must might shall cannot need want like get got make
made go going know think see say said use used well way thing things something anything nothing everything someone anyone everyone lot bit kind sort of course instead anyway
otherwise besides further once twice first second last next off down back around away above below along across upon per via etc""".split()))
NFW = len(FW); SHAPES = ["X", "Xs", "Ving", "Ved", "Rly", "Nabs", "Vize", "Cap", "#"] + list(".,;:?!()") + ['"']
SKID = {w: i for i, w in enumerate(FW)}; SKID.update({s: NFW + i for i, s in enumerate(SHAPES)}); SK_OTHER = len(SKID); NB = 512
PUNCT = list(".,;:?!()\"'-*_%$&/")
LEXW = """email emails mail website websites web site sites online on line cannot can not alot a lot ok okay ie eg etc vs versus percent till until though although maybe perhaps
kinda sorta kind sort of gonna wanna gotta going to anyways anyway in order whether or as well lots bit little however which that is for example instance i think guess believe
suppose imo imho btw fyi afaik iirc am pm and we our us you your would could should might there are was were be been being it it's also nor yet so but e g one two three four five
six seven eight nine ten http https www mb gb kb ms kg km ghz mhz""".split()
LEXCS = ["OK", "However", "And", "But", "So", "Also", "I", "Or", "Nor", "Yet", "IMO", "IMHO", "BTW", "FYI", "AFAIK", "IIRC", "AM", "PM", "MB", "GB", "KB", "GHz", "MHz"]
LEX = {}
for w in PUNCT + LEXCS + sorted(set(LEXW)): LEX.setdefault(w, len(LEX) + 3)          # 0 none, 1 any word, 2 other punct
K_WORD, K_NUM, K_PUNCT, K_SP, K_DSP, K_NL, K_PARA, K_DOC = range(8)
TOKRX = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?|\d[\d.,:]*\d|\d|\n[ \t]*\n\s*|\n|  +| |[^\sA-Za-z\d]")
F_CAP, F_ALLCAPS, F_LOWI, F_ED, F_LY, F_NT, F_S, F_LL, F_VE, F_RE, F_D, F_IM, F_THOU, F_NOSEP, F_T24, F_SEND, F_LOWER = [1 << (36 + i) for i in range(17)]


def shape(tok, first):
    lo = tok.lower()
    if lo in SKID and lo.isalpha(): return lo
    if tok[0].isupper() and not first: return "Cap"
    if lo.endswith("ing") and len(lo) > 4: return "Ving"
    if lo.endswith("ed") and len(lo) > 3: return "Ved"
    if lo.endswith("ly") and len(lo) > 3: return "Rly"
    if re.search(r"(?:is|iz)(?:e|es|ed|ing|ation|ations)$", lo): return "Vize"
    if re.search(r"(?:tion|sion|ment|ness|ity|ance|ence)s?$", lo): return "Nabs"
    if lo.endswith("s") and len(lo) > 3: return "Xs"
    return "X"


class Packer(dict):
    def __missing__(self, tok):
        c = tok[0]
        if c == " ": v = (K_DSP if len(tok) > 1 else K_SP) << 28
        elif c == "\n": v = (K_PARA if len(tok) > 1 else K_NL) << 28
        elif c.isdigit():
            v = (K_NUM << 28) | SKID["#"] | (SKID["#"] << 10)
            if re.fullmatch(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?", tok): v |= F_THOU
            elif re.fullmatch(r"\d{4,6}", tok): v |= F_NOSEP
            elif re.fullmatch(r"[012]?\d:[0-5]\d", tok): v |= F_T24
        elif c.isalpha():
            base = tok.split("'")[0]; lo = tok.lower()
            s0 = SKID.get(shape(base, False), SK_OTHER); s1 = SKID.get(shape(base, True), SK_OTHER)
            lex = LEX.get(tok) if tok in LEX else LEX.get(lo, 1)
            n = min(len(tok), 12)
            v = (K_WORD << 28) | s0 | (s1 << 10) | (lex << 20) | (n << 32)
            if c.isupper(): v |= F_CAP
            else: v |= F_LOWER
            if len(tok) >= 3 and tok.isupper(): v |= F_ALLCAPS
            if tok == "i" or tok.startswith("i'"): v |= F_LOWI
            if lo.endswith("ed") and len(lo) > 3: v |= F_ED
            if lo.endswith("ly") and len(lo) > 3: v |= F_LY
            if lo.endswith("n't"): v |= F_NT
            elif lo.endswith("'s"): v |= F_S
            elif lo.endswith("'ll"): v |= F_LL
            elif lo.endswith("'ve"): v |= F_VE
            elif lo.endswith("'re"): v |= F_RE
            elif lo.endswith("'d"): v |= F_D
            elif lo == "i'm": v |= F_IM
        else:
            sk = SKID.get(c, SK_OTHER); v = (K_PUNCT << 28) | sk | (sk << 10) | (LEX.get(c, 2) << 20)
            if c in ".?!": v |= F_SEND
        if len(self) < 4_000_000: self[tok] = v
        return v
PACK = Packer(); DOC = K_DOC << 28
UNITS = [LEX[u] for u in ("mb", "gb", "kb", "ms", "kg", "km", "ghz", "mhz", "MB", "GB", "KB", "GHz", "MHz")]
BE = [LEX[u] for u in ("is", "are", "was", "were", "be", "been", "being")]
L = lambda *ws: [LEX[w] for w in ws]
# ---- feature table: (name, family, pattern).  Pattern = list of elements; element = lexicon id list | predicate name; optional suffix flags handled below.
PAT = [
 ("comma", "PUNC", [L(",")]), ("semi", "PUNC", [L(";")]), ("colon", "PUNC", [L(":")]), ("excl", "PUNC", [L("!")]), ("quest", "PUNC", [L("?")]), ("lpar", "PUNC", [L("(")]),
 ("dquote", "PUNC", [L('"')]), ("apos", "PUNC", [L("'")]), ("ddash", "PUNC", [L("-"), ("ns", L("-"))]), ("sdash", "PUNC", [("sp", L("-")), ("sp", "ANY")]),
 ("ellip", "PUNC", [L("."), ("ns", L(".")), ("ns", L("."))]), ("slash", "PUNC", [L("/")]), ("star", "PUNC", [L("*")]), ("pct", "PUNC", [L("%")]), ("amp", "PUNC", [L("&")]),
 ("digit", "PUNC", ["NUM"]), ("caps", "PUNC", ["ALLCAPS"]), ("lower_i", "PUNC", ["LOWI"]), ("smiley", "PUNC", [L(":", ";"), ("ns", L(")", "("))]),
 ("nt", "PUNC", ["NT"]), ("apos_s", "PUNC", ["S"]), ("ll", "PUNC", ["LL"]), ("ve", "PUNC", ["VE"]), ("re", "PUNC", ["RE"]), ("d", "PUNC", ["D"]), ("im", "PUNC", ["IM"]),
 ("init_and", "PUNC", [("first", L("And"))]), ("init_but", "PUNC", [("first", L("But"))]), ("init_so", "PUNC", [("first", L("So"))]), ("init_i", "PUNC", [("first", L("I"))]),
 ("init_or_nor_yet", "PUNC", [("first", L("Or", "Nor", "Yet"))]), ("init_also", "PUNC", [("first", L("Also"))]),
 ("dbl", "PUNC", ["SEND", ("dsp", "CAP")]), ("sgl", "PUNC", ["SEND", ("sp1", "CAP")]), ("sent_no_cap", "PUNC", ["SEND", ("sp", "LOWER")]),
 ("sp_punct", "PUNC", [("sp", L(",", ";", ":", "!", "?"))]), ("para", "PUNC", ["PARA_BEFORE"]), ("hyph", "PUNC", ["WORD", ("ns", L("-")), ("ns", "WORD")]),
 ("q_multi", "PUNC", [L("?", "!"), ("ns", L("?", "!"))]), ("paren_lower", "PUNC", [L("("), ("ns", "LOWER")]), ("colon_word", "PUNC", [L(":"), ("sp", "WORD")]),
 ("star_emph", "PUNC", [L("*"), ("ns", "WORD"), ("ns", L("*"))]), ("under_emph", "PUNC", [L("_"), ("ns", "WORD"), ("ns", L("_"))]),
 ("list_num", "PUNC", [("nl", "NUM"), ("ns", L(".", ")"))]), ("list_dash", "PUNC", [("nl", L("-", "*")), ("sp", "ANY")]), ("url", "PUNC", [L("http", "https", "www")]),
 ("num_word", "CHOICE", [L("one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")]),
 ("email", "CHOICE", [L("email", "emails")]), ("e-mail", "CHOICE", [L("e"), ("ns", L("-")), ("ns", L("mail"))]), ("website", "CHOICE", [L("website", "websites")]),
 ("web site", "CHOICE", [L("web"), L("site", "sites")]), ("online", "CHOICE", [L("online")]), ("on-line", "CHOICE", [L("on"), ("ns", L("-")), ("ns", L("line"))]),
 ("cannot", "CHOICE", [L("cannot")]), ("can not", "CHOICE", [L("can"), L("not")]), ("alot", "CHOICE", [L("alot")]), ("a lot", "CHOICE", [L("a"), L("lot")]),
 ("a lot of", "CHOICE", [L("a"), L("lot"), L("of")]), ("lots of", "CHOICE", [L("lots"), L("of")]), ("ok", "CHOICE", [L("ok")]), ("OK", "CHOICE", [L("OK")]), ("okay", "CHOICE", [L("okay")]),
 ("i.e.", "CHOICE", [L("i"), ("ns", L(".")), ("ns", L("e"))]), ("ie", "CHOICE", [L("ie")]), ("e.g.", "CHOICE", [L("e"), ("ns", L(".")), ("ns", L("g"))]), ("eg", "CHOICE", [L("eg")]),
 ("etc.", "CHOICE", [L("etc"), ("ns", L("."))]), ("etc", "CHOICE", [L("etc")]), ("vs", "CHOICE", [L("vs")]), ("versus", "CHOICE", [L("versus")]),
 ("pct_sign", "CHOICE", ["NUM", L("%")]), ("percent", "CHOICE", [L("percent")]), ("thou_sep", "CHOICE", ["THOU"]), ("thou_nosep", "CHOICE", ["NOSEP"]),
 ("unit_sp", "CHOICE", ["NUM", ("sp", UNITS)]), ("unit_nosp", "CHOICE", ["NUM", ("ns", UNITS)]), ("dollar", "CHOICE", [L("$"), ("ns", "NUM")]),
 ("till", "CHOICE", [L("till")]), ("until", "CHOICE", [L("until")]), ("though", "CHOICE", [L("though")]), ("although", "CHOICE", [L("although")]), ("maybe", "CHOICE", [L("maybe")]),
 ("perhaps", "CHOICE", [L("perhaps")]), ("kinda", "CHOICE", [L("kinda", "sorta")]), ("kind of", "CHOICE", [L("kind", "sort"), L("of")]), ("gonna", "CHOICE", [L("gonna", "wanna", "gotta")]),
 ("going to", "CHOICE", [L("going"), L("to")]), ("anyways", "CHOICE", [L("anyways")]), ("anyway", "CHOICE", [L("anyway")]), ("in order to", "CHOICE", [L("in"), L("order"), L("to")]),
 ("whether or not", "CHOICE", [L("whether"), L("or"), L("not")]), ("as well", "CHOICE", [L("as"), L("well")]), ("a bit", "CHOICE", [L("a"), L("bit")]), ("a little", "CHOICE", [L("a"), L("little")]),
 ("however_init", "CHOICE", [("first", L("However"))]), ("however_mid", "CHOICE", [L("however")]), ("which_comma", "CHOICE", [L(","), L("which")]), ("that_is,", "CHOICE", [L("that"), L("is"), L(",")]),
 ("for example", "CHOICE", [L("for"), L("example")]), ("for instance", "CHOICE", [L("for"), L("instance")]), ("I think", "CHOICE", [L("I"), L("think")]), ("I guess", "CHOICE", [L("I"), L("guess")]),
 ("I believe", "CHOICE", [L("I"), L("believe")]), ("I suppose", "CHOICE", [L("I"), L("suppose")]), ("imo", "CHOICE", [L("imo", "imho", "IMO", "IMHO")]), ("btw", "CHOICE", [L("btw", "BTW")]),
 ("fyi", "CHOICE", [L("fyi", "afaik", "iirc", "FYI", "AFAIK", "IIRC")]), ("time_12", "CHOICE", ["NUM", L("am", "pm", "AM", "PM")]), ("time_24", "CHOICE", ["T24"]),
 ("semi_however", "CHOICE", [L(";"), L("however")]), ("oxford_yes", "CHOICE", [L(","), "WORD", L(","), L("and")]), ("oxford_no", "CHOICE", [L(","), "WORD", L("and")]),
 ("we_our", "CHOICE", [L("we", "our", "us")]), ("you_your", "CHOICE", [L("you", "your")]), ("passive", "CHOICE", [BE, "ED"]), ("modal", "CHOICE", [L("would", "could", "should", "might")]),
 ("there_is", "CHOICE", [L("there"), BE[:4]]), ("it_is", "CHOICE", [L("it"), L("is")]), ("it's", "CHOICE", [L("it's")]), ("split_inf", "CHOICE", [L("to"), "LY", "WORD"]),
 ("neg_not", "CHOICE", [L("not")]),
]
NAMES = FW + [n for n, _, _ in PAT] + [f"wl{i}" for i in range(1, 13)] + [f"sl{i}" for i in range(8)] + [f"par{i}" for i in range(6)]
FAM = ["FW"] * NFW + [f for _, f, _ in PAT] + ["LEN"] * 26
_V = None; _KEYS = None


def vocab():
    global _V, _KEYS
    if _V is None:
        v = json.load(open(VFILE)); k2, i2, k3, i3 = [], [], [], []; kept = []
        for k in v:
            p = k.split(" ")
            if any(x not in SKID for x in p): continue
            ids = [SKID[x] for x in p]; j = len(kept); kept.append(k)
            if len(ids) == 2: k2.append(ids[0] * NB + ids[1]); i2.append(j)
            else: k3.append((ids[0] * NB + ids[1]) * NB + ids[2]); i3.append(j)
        o2, o3 = np.argsort(k2), np.argsort(k3)
        _V = kept; _KEYS = (np.array(k2, np.int64)[o2], np.array(i2)[o2], np.array(k3, np.int64)[o3], np.array(i3)[o3])
    return _V, _KEYS


def all_names():
    V, _ = vocab(); return NAMES + ["sk:" + k for k in V] + ["WORDS", "SENTS", "PARS", "TOKS"], FAM + ["SKEL"] * len(V) + ["META"] * 4


def featurise(texts, segs, nseg):
    """texts: list of cleaned strings; segs: author-slot index per text.  Returns (seg, feature, count) triplets."""
    V, (K2, I2, K3, I3) = vocab(); NF = len(NAMES) + len(V) + 4
    toks = []; dseg = []
    fa = TOKRX.findall
    for t, s in zip(texts, segs):
        tk = fa(t); toks.extend(tk); toks.append("\x00"); dseg.append((len(tk) + 1, s))
    PACK["\x00"] = DOC
    P = np.fromiter(map(PACK.__getitem__, toks), np.int64, len(toks))
    seg = np.repeat(np.array([s for _, s in dseg], np.int64), np.array([n for n, _ in dseg]))
    kind = (P >> 28) & 15
    ws = (kind >= K_SP) & (kind <= K_PARA)
    # whitespace class immediately before each token (0 none, K_SP, K_DSP, K_NL, K_PARA); DOC start counts as paragraph start
    prev_kind = np.empty_like(kind); prev_kind[0] = K_DOC; prev_kind[1:] = kind[:-1]
    keep = ~ws
    Pk, sg, bef = P[keep], seg[keep], prev_kind[keep]
    kd = (Pk >> 28) & 15; isdoc = kd == K_DOC; n = len(Pk)
    lex = (Pk >> 20) & 255; word = kd == K_WORD; num = kd == K_NUM
    send = (Pk & F_SEND) != 0
    prev_send = np.empty(n, bool); prev_send[0] = True; prev_send[1:] = send[:-1] | isdoc[:-1]
    first = word & (prev_send | (bef == K_PARA) | (bef == K_DOC))
    sk = np.where(first, (Pk >> 10) & 1023, Pk & 1023)
    sp_any = (bef == K_SP) | (bef == K_DSP); nsb = ~np.isin(bef, (K_SP, K_DSP, K_NL, K_PARA))
    PRED = {"ANY": ~isdoc, "WORD": word, "NUM": num, "ALLCAPS": (Pk & F_ALLCAPS) != 0, "LOWI": (Pk & F_LOWI) != 0, "NT": (Pk & F_NT) != 0, "S": (Pk & F_S) != 0, "LL": (Pk & F_LL) != 0,
            "VE": (Pk & F_VE) != 0, "RE": (Pk & F_RE) != 0, "D": (Pk & F_D) != 0, "IM": (Pk & F_IM) != 0, "SEND": send, "CAP": (Pk & F_CAP) != 0, "LOWER": (Pk & F_LOWER) != 0,
            "ED": (Pk & F_ED) != 0, "LY": (Pk & F_LY) != 0, "THOU": (Pk & F_THOU) != 0, "NOSEP": (Pk & F_NOSEP) != 0, "T24": (Pk & F_T24) != 0, "PARA_BEFORE": (bef == K_PARA) & ~isdoc}
    ADJ = {"ns": nsb, "sp": sp_any, "sp1": bef == K_SP, "dsp": bef == K_DSP, "nl": (bef == K_NL) | (bef == K_PARA) | (bef == K_DOC), "first": first}
    lexcache = {}
    def elem(e):
        adj = None
        if isinstance(e, tuple): adj, e = e
        if isinstance(e, str): m = PRED[e]
        else:
            key = tuple(e); m = lexcache.get(key)
            if m is None: m = lexcache[key] = (lex == e[0]) if len(e) == 1 else np.isin(lex, e)
        return m & ADJ[adj] if adj else m
    rows, cols = [], []
    for j, (_, _, pat) in enumerate(PAT):
        m = elem(pat[0])
        if len(pat) > 1:
            m = m.copy()
            for k in range(1, len(pat)):
                e = elem(pat[k]); m[:n - k] &= e[k:]; m[n - k:] = False
        idx = np.flatnonzero(m); rows.append(sg[idx]); cols.append(np.full(len(idx), NFW + j, np.int64))
    # function words (skeleton ids below NFW) and word-length bins
    idx = np.flatnonzero(word & (sk < NFW)); rows.append(sg[idx]); cols.append(sk[idx])
    wl = (Pk >> 32) & 15; idx = np.flatnonzero(word); o_len = NFW + len(PAT); rows.append(sg[idx]); cols.append(o_len + wl[idx] - 1)
    # sentence- and paragraph-length bins: words between boundaries
    cw = np.cumsum(word)
    for bnd, off, div, mx, meta in ((send | isdoc, o_len + 12, 5, 7, 1), (((bef == K_PARA) | (bef == K_DOC)) | isdoc, o_len + 20, 25, 5, 2)):
        b = np.flatnonzero(bnd)
        if len(b):
            cnt = np.diff(np.concatenate([[0], cw[b]])); ok = cnt > 0
            rows.append(sg[b[ok]]); cols.append(off + np.minimum(cnt[ok] // div, mx)); rows.append(sg[b[ok]]); cols.append(np.full(int(ok.sum()), NF - 4 + meta, np.int64))
    # skeleton n-grams (never across documents)
    a = sk; base = len(NAMES)
    if n > 2:
        k2 = a[:-1] * NB + a[1:]; ok2 = ~(isdoc[:-1] | isdoc[1:])
        p2 = np.searchsorted(K2, k2); p2[p2 >= len(K2)] = 0; m = (K2[p2] == k2) & ok2; idx = np.flatnonzero(m); rows.append(sg[idx]); cols.append(base + I2[p2[idx]])
        k3 = k2[:-1] * NB + a[2:]; ok3 = ok2[:-1] & ~isdoc[2:]
        p3 = np.searchsorted(K3, k3); p3[p3 >= len(K3)] = 0; m = (K3[p3] == k3) & ok3; idx = np.flatnonzero(m); rows.append(sg[idx]); cols.append(base + I3[p3[idx]])
    idx = np.flatnonzero(word); rows.append(sg[idx]); cols.append(np.full(len(idx), NF - 4, np.int64))                 # WORDS
    idx = np.flatnonzero(~isdoc); rows.append(sg[idx]); cols.append(np.full(len(idx), NF - 1, np.int64))              # TOKS
    key = np.concatenate(rows) * NF + np.concatenate(cols); u, c = np.unique(key, return_counts=True)
    return u // NF, u % NF, c.astype(np.int32)


def clean(t):
    return "\n".join(l for l in html.unescape(t).split("\n") if not l.lstrip().startswith((">", "|")) and not re.match(r"^.{0,90}(wrote|writes):\s*$", l))


def era_of(y, m):
    if y <= 2004: return 1
    if y < 2008 or (y == 2008 and m <= 10): return 2
    if 2009 <= y <= 2011: return 3
    return 0
SKIP = re.compile(r"(?i)bitcoin|satoshi|nakamoto")
MONTHS = {m: i + 1 for i, m in enumerate("January February March April May June July August September October November December".split())}


def chunk(lines):
    keys = {}; texts = []; segs = []
    for line in lines:
        try: d = json.loads(line)
        except Exception: continue
        a = d.get("author") or []
        if len(a) < 2 or not a[1]: continue
        tp = (d.get("time") or "").split(" ")
        try: e = era_of(int(tp[3]), MONTHS[tp[1]])
        except Exception: continue
        t = d.get("text") or ""
        if not e or len(t) < 20 or SKIP.search(t): continue
        k = (str(a[1]), e); texts.append(clean(t)); segs.append(keys.setdefault(k, len(keys)))
    if not texts: return [], None
    return list(keys), featurise(texts, segs, len(keys))


def stdin_chunks(nbytes=24_000_000):
    buf = []; size = 0
    for line in sys.stdin.buffer:
        buf.append(line); size += len(line)
        if size >= nbytes: yield buf; buf = []; size = 0
    if buf: yield buf


class Acc:
    def __init__(self, rows=650_000):
        self.NF = len(all_names()[0]); self.M = np.zeros((rows, self.NF), np.int32); self.ix = {}
    def add(self, keys, trip):
        if trip is None: return
        r, c, v = trip; loc = np.array([self.ix.setdefault(k, len(self.ix)) for k in keys], np.int64)
        if len(self.ix) > len(self.M): self.M = np.vstack([self.M, np.zeros((200_000, self.NF), np.int32)])
        np.add.at(self.M, (loc[r], c), v)
    def save(self, name, minw=1500):
        names, fam = all_names(); iw = names.index("WORDS"); keys = list(self.ix); n = len(keys); ok = self.M[:n, iw] >= minw
        OUT.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(OUT / f"{name}.npz", keys=np.array(["\t".join(map(str, k)) for k, o in zip(keys, ok) if o]), X=self.M[:n][ok], names=np.array(names), fam=np.array(fam))
        print(name, "profiles with >=", minw, "words:", int(ok.sum()), "of", n, flush=True)


def run_docs(name, it, minw=1500, rows=200_000):
    """it yields (key, text); batches are featurised in-process."""
    A = Acc(rows); keys = {}; texts = []; segs = []; size = 0
    def flush():
        nonlocal keys, texts, segs, size
        if texts: A.add(list(keys), featurise(texts, segs, len(keys)))
        keys = {}; texts = []; segs = []; size = 0
    for k, t in it:
        if len(t) < 20: continue
        texts.append(t); segs.append(keys.setdefault(k, len(keys))); size += len(t)
        if size > 20_000_000: flush()
    flush(); A.save(name, minw)


# ---- Usenet (Giganews mbox.gz streamed from archive.org or local): one small sparse file per dump, merged afterwards
HDR = re.compile(rb"^(From|Date|Content-Transfer-Encoding):[ \t]*(.*)$", re.M | re.I)
UCACHE = ROOT / "analysis/cache/stylefeat3/usenet_parts"


def usenet_one(job):
    import quopri, subprocess, urllib.parse
    from email.utils import parseaddr
    src, fname = job; out = UCACHE / (fname + ".npz")
    if out.exists(): return fname, "cached"
    cmd = (f"unzip -p {src!r}" if src.endswith(".zip") else f"gzip -dc -f {src!r}") + " 2>/dev/null" if os.path.exists(src) else f"curl -s -L --retry 3 -A satoshi-research/1.0 {src!r} | gzip -dc 2>/dev/null"
    pr = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, bufsize=1 << 20)
    keys = {}; texts = []; segs = []; size = 0; R, Cc, Vv = [], [], []; nposts = 0
    def flush():
        nonlocal texts, segs, size
        if texts:
            r, c, v = featurise(texts, segs, len(keys)); R.append(r); Cc.append(c); Vv.append(v)
        texts = []; segs = []; size = 0
    def handle(raw):
        nonlocal size, nposts
        sep = raw.find(b"\n\n")
        if sep < 0 or len(raw) - sep > 60_000: return
        h = {}
        for m in HDR.finditer(raw[:sep]): h.setdefault(m.group(1).decode().lower(), m.group(2).decode("latin-1", "replace").strip())
        p = parsedate_tz(h.get("date", ""))
        if not p: return
        e = era_of(p[0], p[1])
        if not e: return
        name, addr = parseaddr(h.get("from", "")); who = (addr or name or "").lower()[:100]
        if not who: return
        body = raw[sep + 2:]
        if (h.get("content-transfer-encoding") or "").lower() == "quoted-printable":
            try: body = quopri.decodestring(body)
            except Exception: pass
        t = re.split(r"\n-- ?\n", clean(body.decode("utf-8", "replace")))[0]
        if len(t) < 40 or SKIP.search(t): return
        texts.append(t); segs.append(keys.setdefault((who, e), len(keys))); size += len(t); nposts += 1
        if size > 16_000_000: flush()
    buf = []
    for line in pr.stdout:
        if line.startswith(b"From ") and buf:
            handle(b"".join(buf)); buf = []
        buf.append(line)
        if len(buf) > 5000: buf = buf[:100]
    if buf: handle(b"".join(buf))
    flush(); pr.wait()
    NF = len(all_names()[0])
    if R:
        key = np.concatenate(R) * NF + np.concatenate(Cc); u, inv = np.unique(key, return_inverse=True); v = np.bincount(inv, weights=np.concatenate(Vv)).astype(np.int32)
        np.savez_compressed(out, keys=np.array(["\t".join(map(str, k)) for k in keys]), r=(u // NF).astype(np.int32), c=(u % NF).astype(np.int16), v=v)
    else: np.savez_compressed(out, keys=np.array([]), r=np.zeros(0, np.int32), c=np.zeros(0, np.int16), v=np.zeros(0, np.int32))
    return fname, f"posts={nposts} author-slots={len(keys)}"


def usenet_merge(minw=1500):
    names, fam = all_names(); NF = len(names); iw = names.index("WORDS"); words = {}
    files = sorted(glob.glob(str(UCACHE / "*.npz")))
    for f in files:
        z = np.load(f, allow_pickle=True); k = z["keys"]; m = z["c"] == iw
        for i, w in zip(z["r"][m], z["v"][m]): words[k[i]] = words.get(k[i], 0) + int(w)
    sel = {k: j for j, k in enumerate(sorted(k for k, w in words.items() if w >= minw))}; M = np.zeros((len(sel), NF), np.int32)
    for f in files:
        z = np.load(f, allow_pickle=True); k = z["keys"]
        if not len(k): continue
        loc = np.array([sel.get(x, -1) for x in k]); rr = loc[z["r"]]; ok = rr >= 0
        np.add.at(M, (rr[ok], z["c"][ok].astype(np.int64)), z["v"][ok])
    np.savez_compressed(OUT / "usenet.npz", keys=np.array(list(sel)), X=M, names=np.array(names), fam=np.array(fam))
    print("usenet dumps", len(files), "author-slots", len(words), "with >=", minw, "words:", len(sel), flush=True)


if __name__ == "__main__":
    mode = sys.argv[1]; t0 = time.time()
    if mode == "selftest":
        lines = open(sys.argv[2], "rb").read().split(b"\n"); t0 = time.time(); keys, trip = chunk(lines); dt = time.time() - t0
        names, fam = all_names(); r, c, v = trip; tot = np.bincount(c, weights=v, minlength=len(names))
        chars = sum(len(json.loads(l).get("text") or "") for l in lines if l.strip())
        print(f"{len(lines)} comments, {chars / 1e6:.1f} MB text in {dt:.2f}s = {chars / 1e6 / dt:.1f} MB/s per core; author-slots {len(keys)}")
        print({n: int(tot[names.index(n)]) for n in ("WORDS", "SENTS", "PARS", "the", "comma", "dbl", "sgl", "nt", "ellip", "ddash", "e-mail", "email", "can not", "cannot", "a lot", "passive", "oxford_yes", "oxford_no", "sk:X X", "sk:the X", "wl3", "sl2")})
    elif mode == "slashdot":
        import multiprocessing as mp
        A = Acc()
        with mp.Pool(15) as pool:
            for keys, trip in pool.imap_unordered(chunk, stdin_chunks()): A.add(keys, trip)
        A.save("slashdot")
    elif mode == "lists":
        def it():
            for f in glob.glob(str(ROOT / "corpus/population/*/messages.jsonl")) + glob.glob(str(ROOT / "corpus/population/gmane[23]/*.jsonl")) + glob.glob(str(ROOT / "corpus/population/toolchain/*.jsonl")) + glob.glob("/dev/shm/sat_in/forth/*.jsonl"):
                for l in open(f, errors="replace"):
                    try: d = json.loads(l)
                    except Exception: continue
                    dt = d.get("datetime_utc") or ""
                    if dt: y, m = int(dt[:4]), int(dt[5:7])
                    else:
                        p = parsedate_tz(d.get("date") or "")
                        if not p: continue
                        y, m = p[0], p[1]
                    e = era_of(y, m); t = d.get("text") or ""
                    if not e or SKIP.search(t): continue
                    who = (d.get("author_email") or d.get("addr") or d.get("author_name") or d.get("name") or "").lower()
                    if who: yield (who, e), re.split(r"\n-- ?\n", clean(t))[0]
        run_docs("lists", it())
    elif mode == "named":
        def it():
            own = lambda d, ks: clean(next((d[k] for k in ks if d.get(k)), ""))
            for l in open(ROOT / "corpus/satoshi/forum_posts.jsonl"): yield ("SATOSHI", "forum"), own(json.loads(l), ("clean", "text"))
            for l in open(ROOT / "corpus/satoshi/emails.jsonl"): yield ("SATOSHI", "email"), own(json.loads(l), ("clean", "text", "raw"))
            for i, p in enumerate(re.split(r"\n\s*\n", open(ROOT / "corpus/satoshi/satoshi_all_clean.txt", errors="replace").read())):
                yield ("SATOSHI", "all"), p; yield ("SATOSHI", "half%d" % ((i // 30) % 2)), p
            for l in open(ROOT / "corpus/distractors/bitcointalk_2009_2011/docs.jsonl"):
                d = json.loads(l); yield ("bt:" + d["author"], "forum"), clean(d["text"])
            for cdir in glob.glob(str(ROOT / "corpus/candidates/*")):
                c = Path(cdir).name
                for f in glob.glob(cdir + "/*.jsonl"):
                    for l in open(f, errors="replace"):
                        try: d = json.loads(l)
                        except Exception: continue
                        dt = str(d.get("datetime_utc") or d.get("date") or "")
                        if not re.match(r"\d{4}-\d\d", dt): continue
                        e = era_of(int(dt[:4]), int(dt[5:7]))
                        if e: yield ("cand:" + c, f"{d.get('genre') or 'x'}:{e}"), clean(d.get("text") or "")
        run_docs("named", it(), minw=2500)
    elif mode == "usenet":
        import urllib.parse
        from concurrent.futures import ProcessPoolExecutor
        UCACHE.mkdir(parents=True, exist_ok=True); jobs = []
        for a in sys.argv[2:]:
            if a.endswith(".tsv"):
                for l in open(a):
                    c = l.split()
                    if len(c) >= 2: jobs.append((c[0] if c[0].startswith("http") else f"https://archive.org/download/{c[0]}/" + urllib.parse.quote(c[1]), c[1]))
            else: jobs.append((a, os.path.basename(a)))
        with ProcessPoolExecutor(int(os.environ.get("NPROC", "8"))) as ex:
            for fname, msg in ex.map(usenet_one, jobs): print(fname, msg, flush=True)
        usenet_merge()
    print(f"{mode} done in {time.time() - t0:.0f}s", flush=True)
