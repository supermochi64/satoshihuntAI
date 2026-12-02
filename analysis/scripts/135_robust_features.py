"""Obfuscation-resistant style features, v2 (superset of 133).  Nothing here depends on vocabulary choice, topic or spelling variant.
Families
  FW    closed-class function words
  PUNC  punctuation, contractions, layout (double spacing, dashes, ellipses, quotes, lowercase i ...)
  LEN   word-length and sentence-length bins, paragraph-length bins
  SKEL  syntactic skeleton n-grams: every token is kept if it is a function word or punctuation mark, otherwise replaced by a shape class
        (X, Xs, Ving, Ved, Rly, Nabs, Vize [-ise and -ize merged], Cap, #); the most frequent skeleton 2- and 3-grams are counted.
        This approximates part-of-speech n-grams without a tagger and cannot be changed by a spell-checker or a synonym swap.
  CHOICE habitual either/or choices that survive spell-checking (e-mail/email, web site/website, can not/cannot, OK/ok/okay, i.e./ie,
        1,000/1000, 10 MB/10MB, %/percent, *emphasis*/CAPS, till/until, though/although, maybe/perhaps, kinda, gonna, ...)
Profiles are keyed by (source, author, slot) where slot is an era or a genre.
usage:
  xz -dc slashdot.json.xz | head -n 400000 | python 135_robust_features.py vocab        (once: builds the skeleton n-gram vocabulary)
  xz -dc slashdot.json.xz | python 135_robust_features.py slashdot
  python 135_robust_features.py lists          (mailing-list corpora on disk: messages.jsonl + gmane JSONL; eras as below)
  python 135_robust_features.py named          (Satoshi by channel, candidates by genre and era, BitcoinTalk distractors)
-> analysis/cache/stylefeat2/<name>.npz   (keys, X counts, names, fam)
Eras: 1 = up to 2004, 2 = 2005 .. Oct 2008, 3 = 2009 .. 2011."""
import calendar, glob, html, json, re, sys, time
from collections import Counter
from email.utils import parsedate_tz
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import importlib.util
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "analysis/cache/stylefeat2"
_sp = importlib.util.spec_from_file_location("f133", Path(__file__).parent / "133_style_features.py"); F1 = importlib.util.module_from_spec(_sp); sys.modules["f133"] = F1; _sp.loader.exec_module(F1)
FW, FWI, PRX = F1.FW, F1.FWI, F1.PRX
TOK2 = re.compile(r"[A-Za-z']+|\d[\d.,]*|[.,;:?!()\"]")
CHOICE = [("email", r"\bemails?\b"), ("e-mail", r"\be-mails?\b"), ("website", r"\bwebsites?\b"), ("web site", r"\bweb sites?\b"), ("online", r"\bonline\b"), ("on-line", r"\bon-line\b"),
          ("cannot", r"\bcannot\b"), ("can not", r"\bcan not\b"), ("alot", r"\balot\b"), ("a lot", r"\ba lot\b"), ("ok", r"\bok\b"), ("OK", r"\bOK\b"), ("okay", r"\bokay\b"),
          ("ie.", r"\bi\.e\.?"), ("ie", r"\bie\b"), ("eg.", r"\be\.g\.?"), ("eg", r"\beg\b"), ("etc.", r"\betc\."), ("etc", r"\betc\b(?!\.)"), ("vs", r"\bvs\.?\b"), ("versus", r"\bversus\b"),
          ("pct_sign", r"\d ?%"), ("percent", r"\bpercent\b"), ("thou_sep", r"\b\d{1,3},\d{3}\b"), ("thou_nosep", r"\b\d{4,6}\b"), ("unit_sp", r"\b\d+ (?:MB|GB|KB|kb|mb|gb|ms|kg|km|GHz|MHz)\b"),
          ("unit_nosp", r"\b\d+(?:MB|GB|KB|kb|mb|gb|ms|kg|km|GHz|MHz)\b"), ("dollar", r"\$\d"), ("star_emph", r"\*\w[^*\n]{0,30}\*"), ("under_emph", r"\b_\w[^_\n]{0,30}_\b"),
          ("till", r"\btill\b"), ("until", r"\buntil\b"), ("though", r"\bthough\b"), ("although", r"\balthough\b"), ("maybe", r"\bmaybe\b"), ("perhaps", r"\bperhaps\b"),
          ("kinda", r"\b(?:kinda|sorta)\b"), ("kind of", r"\b(?:kind|sort) of\b"), ("gonna", r"\b(?:gonna|wanna|gotta)\b"), ("going to", r"\bgoing to\b"), ("anyways", r"\banyways\b"),
          ("anyway", r"\banyway\b"), ("in order to", r"\bin order to\b"), ("whether or not", r"\bwhether or not\b"), ("as well", r"\bas well\b"), ("lots of", r"\blots of\b"),
          ("a lot of", r"\ba lot of\b"), ("a bit", r"\ba bit\b"), ("a little", r"\ba little\b"), ("however_init", r"(?:^|[.!?]\s+)However\b"), ("however_mid", r"[a-z,;] however\b"),
          ("which_comma", r", which\b"), ("that_is", r"\bthat is,"), ("for example", r"\bfor example\b"), ("for instance", r"\bfor instance\b"), ("i think", r"\bI think\b"),
          ("i guess", r"\bI guess\b"), ("i believe", r"\bI believe\b"), ("i suppose", r"\bI suppose\b"), ("imo", r"\b(?:IMO|IMHO|imo|imho)\b"), ("btw", r"\b(?:BTW|btw)\b"),
          ("fyi", r"\b(?:FYI|AFAIK|IIRC|afaik|iirc)\b"), ("time_12", r"\b\d{1,2} ?(?:am|pm|AM|PM)\b"), ("time_24", r"\b[012]?\d:[0-5]\d\b"), ("semi_however", r"; however"),
          ("oxford", r"\w+, \w+,? and \w+"), ("oxford_yes", r"\w+, \w+, and \w+"), ("paren_aside", r" \([a-z][^)]{3,60}\)"), ("dash_aside", r"\w ?(?:--|—) ?\w"), ("colon_sent", r"\w: [A-Za-z]"),
          ("q_mark_multi", r"\?\?+|!!+"), ("sent_no_cap", r"[.!?] [a-z]"), ("first_person_pl", r"\b(?:we|We|our|Our|us)\b"), ("second_person", r"\b(?:you|You|your|Your)\b"),
          ("passive", r"\b(?:is|are|was|were|be|been|being) \w+ed\b"), ("modal_would", r"\b(?:would|could|should|might)\b"), ("neg_not", r"\bnot\b"), ("there_is", r"\b[Tt]here (?:is|are|was|were|'s)\b"),
          ("it_is", r"\b[Ii]t(?: is|'s)\b"), ("split_inf", r"\bto \w+ly \w+\b"), ("sent_and", r"(?:^|[.!?]\s+)(?:And|Or|Nor|Yet)\b"), ("sent_also", r"(?:^|[.!?]\s+)Also\b"), ("list_num", r"(?m)^\s*\d+[.)] "),
          ("list_dash", r"(?m)^\s*[-*] "), ("url", r"https?://"), ("quote_marks_single", r"(?:^|\s)'[A-Za-z][^'\n]{1,40}'(?=[\s.,;:!?])"), ("quote_marks_double", r"\"[A-Za-z][^\"\n]{1,60}\"")]
CRX = [(n, re.compile(p, re.M)) for n, p in CHOICE]
SKIP = re.compile(r"(?i)bitcoin|satoshi|nakamoto")
VFILE = OUT / "skeleton_vocab.json"


def shape(tok, first):
    lo = tok.lower()
    if lo in FWI: return lo
    c = tok[0]
    if not c.isalpha():
        return "#" if c.isdigit() else tok
    if c.isupper() and not first: return "Cap"
    if lo.endswith("ing") and len(lo) > 4: return "Ving"
    if lo.endswith("ed") and len(lo) > 3: return "Ved"
    if lo.endswith("ly") and len(lo) > 3: return "Rly"
    if re.search(r"(?:is|iz)(?:e|es|ed|ing|ation|ations)$", lo): return "Vize"
    if re.search(r"(?:tion|sion|ment|ness|ity|ance|ence)s?$", lo): return "Nabs"
    if lo.endswith("s") and len(lo) > 3: return "Xs"
    return "X"


def skeleton(t):
    out = []; first = True
    for tok in TOK2.findall(t):
        out.append(shape(tok, first)); first = tok in ".?!"
    return out


def load_vocab():
    v = json.load(open(VFILE)); return {k: i for i, k in enumerate(v)}


def names_and_fams(V):
    n1 = list(F1.NAMES[:-2])                                  # 133 features without WORDS/SENTS
    fam = ["FW"] * len(FW) + ["PUNC"] * len(F1.PUNC) + ["LEN"] * 20
    names = n1 + [f"par{i}" for i in range(6)] + ["sk:" + k for k in sorted(V, key=V.get)] + ["ch:" + n for n, _ in CHOICE] + ["WORDS", "SENTS", "PARS", "TOKS"]
    fam += ["LEN"] * 6 + ["SKEL"] * len(V) + ["CHOICE"] * len(CHOICE) + ["META"] * 4
    return names, fam


def feats_slow(t, V):
    a = F1.feats(t)
    if a is None: return None
    n1 = len(a) - 2; nV = len(V); v = np.zeros(n1 + 6 + nV + len(CHOICE) + 4, np.int32); v[:n1] = a[:n1]
    pars = [p for p in re.split(r"\n\s*\n", t) if p.strip()]
    for p in pars: v[n1 + min(len(p.split()) // 25, 5)] += 1
    sk = skeleton(t); base = n1 + 6
    for i in range(len(sk) - 1):
        j = V.get(sk[i] + " " + sk[i + 1])
        if j is not None: v[base + j] += 1
        if i + 2 < len(sk):
            j = V.get(sk[i] + " " + sk[i + 1] + " " + sk[i + 2])
            if j is not None: v[base + j] += 1
    for k, (_, r) in enumerate(CRX): v[base + nV + k] = len(r.findall(t))
    v[-4], v[-3], v[-2], v[-1] = a[-2], a[-1], len(pars), len(sk); return v



# ---- fast path: memoised token shapes, integer n-gram keys, numpy counting (same output as feats_slow)
SHAPES = ["X", "Xs", "Ving", "Ved", "Rly", "Nabs", "Vize", "Cap", "#"] + list(".,;:?!()") + ['"']
TID = {w: i for i, w in enumerate(FW)}; TID.update({s_: len(FW) + i for i, s_ in enumerate(SHAPES)}); NB = 512; NFW = len(FW); HASH_ID = TID["#"]; OTHER = len(TID)
_tc = {}; _K = None


def _keys(V):
    k2, i2, k3, i3 = [], [], [], []
    for k, j in V.items():
        p = k.split(" ")
        if any(x not in TID for x in p): continue
        ids = [TID[x] for x in p]
        if len(ids) == 2: k2.append(ids[0] * NB + ids[1]); i2.append(j)
        else: k3.append((ids[0] * NB + ids[1]) * NB + ids[2]); i3.append(j)
    o2, o3 = np.argsort(k2), np.argsort(k3)
    return np.array(k2, np.int64)[o2], np.array(i2)[o2], np.array(k3, np.int64)[o3], np.array(i3)[o3]


def feats(t, V):
    global _K
    if _K is None: _K = _keys(V)
    K2, I2, K3, I3 = _K
    toks = TOK2.findall(t); ids = []; wl = [0] * 12; nw = 0; first = True; ap = ids.append
    for tok in toks:
        c = tok[0]
        if c.isdigit(): ap(HASH_ID); first = False; continue
        if not c.isalpha() and c != "'":
            ap(TID[tok]); first = tok in ".?!"; continue
        r = _tc.get(tok)
        if r is None:
            r = (OTHER, OTHER) if c == "'" else (TID[shape(tok, False)], TID[shape(tok, True)])
            if len(_tc) < 3_000_000: _tc[tok] = r
        ap(r[1] if first else r[0]); first = False
        nw += 1; n = len(tok); wl[(n if n < 12 else 12) - 1] += 1
    if nw < 5: return None
    n1 = len(F1.NAMES) - 2; nV = len(V); v = np.zeros(n1 + 6 + nV + len(CHOICE) + 4, np.int32)
    a = np.array(ids, np.int64)
    v[:NFW] = np.bincount(a[a < NFW], minlength=NFW)
    for k, (_, r) in enumerate(PRX): v[NFW + k] = len(r.findall(t))
    o = NFW + len(PRX); v[o:o + 12] = wl
    ss = [len(x.split()) for x in re.split(r"(?<=[.!?])\s+", t) if x.strip()]
    for n in ss: v[o + 12 + min(n // 5, 7)] += 1
    pars = [p for p in re.split(r"\n\s*\n", t) if p.strip()]
    for p in pars: v[n1 + min(len(p.split()) // 25, 5)] += 1
    base = n1 + 6
    if len(a) > 1:
        k2 = a[:-1] * NB + a[1:]; p2 = np.searchsorted(K2, k2); p2[p2 >= len(K2)] = 0; m = K2[p2] == k2
        np.add.at(v, base + I2[p2[m]], 1)
        if len(a) > 2:
            k3 = k2[:-1] * NB + a[2:]; p3 = np.searchsorted(K3, k3); p3[p3 >= len(K3)] = 0; m = K3[p3] == k3
            np.add.at(v, base + I3[p3[m]], 1)
    for k, (_, r) in enumerate(CRX): v[base + nV + k] = len(r.findall(t))
    v[-4], v[-3], v[-2], v[-1] = nw, len(ss), len(pars), len(toks); return v


def clean(t):
    return "\n".join(l for l in html.unescape(t).split("\n") if not l.lstrip().startswith((">", "|")) and not re.match(r"^.{0,90}(wrote|writes):\s*$", l))


def era_of(y, m):
    if y <= 2004: return 1
    if y < 2008 or (y == 2008 and m <= 10): return 2
    if 2009 <= y <= 2011: return 3
    return 0


_V = None
def chunk(lines):
    global _V
    if _V is None: _V = load_vocab()
    acc = {}
    for line in lines:
        try: d = json.loads(line)
        except Exception: continue
        a = d.get("author") or []
        if len(a) < 2 or not a[1]: continue
        try: tm = time.strptime(d.get("time") or "", "%A %B %d %Y %I:%M%p")
        except Exception: continue
        e = era_of(tm.tm_year, tm.tm_mon); t = d.get("text") or ""
        if not e or SKIP.search(t): continue
        v = feats(clean(t), _V)
        if v is None: continue
        k = (str(a[1]), e)
        if k in acc: acc[k] += v
        else: acc[k] = v
    return acc


def stdin_chunks(n=20000):
    buf = []
    for line in sys.stdin.buffer:
        buf.append(line)
        if len(buf) >= n: yield buf; buf = []
    if buf: yield buf


def save(name, A, minw=1500):
    V = load_vocab(); names, fam = names_and_fams(V); keys = [k for k, v in A.items() if v[-4] >= minw]
    np.savez_compressed(OUT / f"{name}.npz", keys=np.array(["\t".join(map(str, k)) for k in keys]), X=np.stack([A[k] for k in keys]) if keys else np.zeros((0, len(names)), np.int32), names=np.array(names), fam=np.array(fam))
    print(name, "profiles with >=", minw, "words:", len(keys), "of", len(A), flush=True)


def add(A, k, v):
    if v is None: return
    if k in A: A[k] += v
    else: A[k] = v.astype(np.int64)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True); mode = sys.argv[1]
    if mode == "selftest":
        V = load_vocab(); T = [clean(json.loads(l).get("text") or "") for l in sys.stdin]; t0 = time.time()
        A = [feats_slow(x, V) for x in T]; t1 = time.time(); B = [feats(x, V) for x in T]; t2 = time.time()
        bad = sum(1 for a, b in zip(A, B) if (a is None) != (b is None) or (a is not None and not np.array_equal(a, b)))
        print(f"comments {len(T)}: slow {t1 - t0:.1f}s  fast {t2 - t1:.1f}s  speed-up x{(t1 - t0) / (t2 - t1):.1f}  mismatching vectors {bad}")
        if bad:
            for a, b in zip(A, B):
                if a is not None and b is not None and not np.array_equal(a, b):
                    V_ = load_vocab(); names, _ = names_and_fams(V_); d = np.where(a != b)[0]; print([(names[i], int(a[i]), int(b[i])) for i in d[:12]]); break
        sys.exit()
    if mode == "vocab":
        c2, c3 = Counter(), Counter()
        for line in sys.stdin:
            try: d = json.loads(line)
            except Exception: continue
            sk = skeleton(clean(d.get("text") or ""))
            c2.update(sk[i] + " " + sk[i + 1] for i in range(len(sk) - 1)); c3.update(sk[i] + " " + sk[i + 1] + " " + sk[i + 2] for i in range(len(sk) - 2))
        v = [k for k, _ in c2.most_common(400)] + [k for k, _ in c3.most_common(800)]
        json.dump(v, open(VFILE, "w")); print("skeleton vocabulary:", len(v), "| examples:", v[:8], v[400:408])
    elif mode == "slashdot":
        import multiprocessing as mp
        A = {}
        with mp.Pool(15) as pool:
            for acc in pool.imap_unordered(chunk, stdin_chunks()):
                for k, v in acc.items(): add(A, k, v)
        save("slashdot", A)
    elif mode == "lists":
        V = load_vocab(); A = {}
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
                t = re.split(r"\n-- ?\n", clean(t))[0]
                who = (d.get("author_email") or d.get("addr") or d.get("author_name") or d.get("name") or "").lower()
                if who: add(A, (who, e), feats(t, V))
        save("lists", A)
    elif mode == "named":
        V = load_vocab(); A = {}
        own = lambda d, keys: clean(next((d[k] for k in keys if d.get(k)), ""))
        for l in open(ROOT / "corpus/satoshi/forum_posts.jsonl"): add(A, ("SATOSHI", "forum"), feats(own(json.loads(l), ("clean", "text")), V))
        for l in open(ROOT / "corpus/satoshi/emails.jsonl"): add(A, ("SATOSHI", "email"), feats(own(json.loads(l), ("clean", "text", "raw")), V))
        for p in re.split(r"\n\s*\n", open(ROOT / "corpus/satoshi/satoshi_all_clean.txt", errors="replace").read()): add(A, ("SATOSHI", "all"), feats(p, V))
        halves = re.split(r"\n\s*\n", open(ROOT / "corpus/satoshi/satoshi_all_clean.txt", errors="replace").read())
        for i, p in enumerate(halves): add(A, ("SATOSHI", "half%d" % ((i // 30) % 2)), feats(p, V))
        for l in open(ROOT / "corpus/distractors/bitcointalk_2009_2011/docs.jsonl"):
            d = json.loads(l); add(A, ("bt:" + d["author"], "forum"), feats(clean(d["text"]), V))
        for cdir in glob.glob(str(ROOT / "corpus/candidates/*")):
            c = Path(cdir).name
            for f in glob.glob(cdir + "/*.jsonl"):
                for l in open(f, errors="replace"):
                    try: d = json.loads(l)
                    except Exception: continue
                    dt = str(d.get("datetime_utc") or d.get("date") or "")
                    if not re.match(r"\d{4}-\d\d", dt): continue
                    e = era_of(int(dt[:4]), int(dt[5:7])); t = d.get("text") or ""
                    if not e: continue
                    add(A, ("cand:" + c, f"{d.get('genre') or 'x'}:{e}"), feats(clean(t), V))
        save("named", A, minw=2500)
