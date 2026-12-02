"""Automatic idiolect-variant profiles: the calibrated successor of 221 (23 Nov 2026, deobfuscation).
Why: 221 scored 17 low-awareness habits hand-picked from Satoshi's own text, so his own score is flattered and a stranger's score has no calibrated meaning.
Here the same KIND of habit is extracted automatically for every author-era, so any profile can be a query and known same-person pairs give the calibration.
  group forms   one word written several ways: joined / hyphenated / spaced ('doubleclick' 'double-click' 'double click'; 'per-se' 'per se'; 'e-mail' 'email';
                'moreso' 'more so'), apostrophe dropped ('dont' "don't", only where the bare form is no dictionary word).  A form counts when it is not the
                form most author-eras use.  Kinds: join, hyph, space, apos.
  near-words    forms the 2008 spell checker (OpenOffice 2.4 en_US + en_GB, unmunched) rejects that are a regular derivation of a dictionary word or one edit
                from one ('uncompressible' 'unportable' 'broadcasted' 'bandwidthwise' 'inited', repeated typos), written lower-case by most of their users (drops
                names).  Kinds: pre, suf, ed1.  Jargon, names and foreign words are not near-words and drop out.
Dictionary-sanctioned spelling variants (colour/color, -ise/-ize, resizeable/resizable) are left out on purpose: they are the layer a disguise or a checker controls.
Every author-era is capped at CAP words (seeded document sampling) so a 1.4-million-word archive does not become a hub.
Score of candidate C for query Q: sum over forms present in both of w(form, length band of C):  idf = -log10(share of author-eras in C's band using the form),
lr = log10(p_keep(band) / share), p_keep = how often a query's form recurs in the same person's other profile (train identities).
Calibration: same person across genres (named candidates), across sites (same distinctive handle on Slashdot / Reddit / HN / BitcoinTalk), across Usenet and lists
(same address) and across eras inside a venue; every query searched among ALL author-eras of the store.  Adds names only (obfuscation rule).
Code lines are dropped before tokenising, and forms that are identifiers in >= 15 of 4,000 early C/C++ programs (GitHub before 2011, SourceForge solo projects)
are excluded ('const', 'printf', 'lookup', 'shutdown'): register, not idiolect.  Forms over-used in Bitcoin-era text (BitcoinTalk + named people after Oct 2008) are
reported with and without a topic mask.
  phases  vocab   -> VDIR/vocab.pkl          author-era document frequency of every word type
          codevocab -> VDIR/codevocab.pkl    identifiers of real C/C++ programs
          define  -> VDIR/cands.pkl          groups and near-words (needs VDIR/words_en_US.txt, words_en_GB.txt: unmunch of the OOo 2.4 dictionaries)
          extract -> VDIR/profiles.npz, VDIR/rows.json
          eval    -> analysis/results/deobf/variant_profile.json
usage: python3 224_variant_profile.py vocab|define|extract|eval   (STORE=~/satoshis_ssd/store VDIR=~/satoshis_ssd/variant MINW=1500 CAP=40000
       LIMIT=n reads only the first n parquet files, for timing)"""
import glob, json, os, pickle, random, re, sys, time, zlib
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
ROOT = Path(__file__).resolve().parents[2]
STORE = Path(os.environ.get("STORE", os.path.expanduser("~/satoshis_ssd/store"))); VDIR = Path(os.environ.get("VDIR", os.path.expanduser("~/satoshis_ssd/variant")))
MINW = int(os.environ.get("MINW", "1500")); CAP = int(os.environ.get("CAP", "40000")); NP = int(os.environ.get("NPROC", "12")); LIMIT = int(os.environ.get("LIMIT", "0"))
VENUES = ["slashdot", "reddit", "hn", "usenet", "lists", "btalk", "reddit2", "hn2", "usenet2", "lists2", "named"]
HANDLE_V = {"slashdot", "reddit", "hn", "btalk", "reddit2", "hn2"}; MAILISH = {"usenet", "lists", "usenet2", "lists2"}
NOISE = re.compile(r"\S*(?:[/@\\_=<>{}\[\]#$%^&*|~`0-9]|[A-Za-z]\.[A-Za-z])\S*")          # URLs, paths, addresses, code, numbers: blanked (they also break bigrams)
TOK = re.compile(r"[A-Za-z]+(?:['-][A-Za-z]+)*|[^A-Za-z\s]+")                               # words with inner ' or -, or a run of other characters (a bigram breaker)
BANDS = [(0, 3000), (3000, 6000), (6000, 15000), (15000, 10 ** 9)]
PRE = ("un", "non", "re", "pre", "de", "dis", "mis", "in", "im", "over", "under", "sub", "super", "multi", "anti", "co", "inter", "semi", "auto")
SUF = ("eable", "able", "ible", "ed", "d", "ing", "ly", "ness", "ment", "er", "ers", "s", "es", "wise", "ize", "ise", "ized", "ised", "izing", "ising", "ful", "less",
       "ity", "ism", "ist", "ish", "ally")
BOUND_A = set(PRE) | {"ex", "bi", "tri", "mid", "post", "self"}; BOUND_B = set(SUF) | {"ward", "wards", "like", "ship", "hood", "dom", "ism", "ty", "y", "en"}


def band(n):
    for i, (a, b) in enumerate(BANDS):
        if a <= n < b: return i
    return len(BANDS) - 1


def files():
    return [f for v in VENUES for f in sorted(glob.glob(str(STORE / v / "part-*.parquet")))[:None if v == "named" else (LIMIT or None)]]   # LIMIT: first n files of every venue but 'named'


def rows_of(f):
    v = Path(f).parent.name; t = pq.read_table(f, columns=["author", "era", "n_words", "docs"]).to_pydict()
    for a, e, n, docs in zip(t["author"], t["era"], t["n_words"], t["docs"]):
        if n < (800 if v == "named" else MINW): continue
        if n > CAP:                                                                     # seeded document sampling down to CAP words
            docs = list(docs); random.Random(zlib.crc32(f"{v}|{a}|{e}".encode())).shuffle(docs); keep, w = [], 0
            for d in docs:
                keep.append(d); w += len(d.split())
                if w >= CAP: break
            docs, n = keep, w
        yield v, a, int(e), int(n), "\n".join(docs)


CODELINE = re.compile(r"^\s*(?:#\s*(?:include|define|if|endif|ifdef|ifndef|pragma)\b|[{}]\s*$)|[;{}]\s*$|==|!=|->|::|&&|\|\||\w\s*\(\s*\)"
                      r"|\b(?:int|void|char|bool|unsigned|const|static|struct|class|typedef|uint\d*|int64)\s+\*?\w+\s*[;=(,)]")


def toks(text):
    text = "\n".join(l for l in text.split("\n") if not CODELINE.search(l))                 # code lines and patches are not prose
    return TOK.findall(NOISE.sub(" | ", text.replace("’", "'").replace("‐", "-")))


# ---------------------------------------------------------------- code vocabulary: identifiers used in real C/C++ programs (excluded as forms)
CODE_EXT = (".c", ".cc", ".cpp", ".cxx", ".h", ".hpp", ".hh", ".inl")
STRIP = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'', re.S); IDENT = re.compile(r"\b[A-Za-z]+\b")


def code_proj(d):
    s = set()
    for root, _, fs in os.walk(d):
        for f in fs:
            if f.lower().endswith(CODE_EXT):
                try: t = open(os.path.join(root, f), encoding="latin-1").read(2_000_000)
                except Exception: continue
                s.update(w.lower() for w in IDENT.findall(STRIP.sub(" ", t)))
    return s


def codevocab():
    base = Path(os.path.expanduser("~/satoshis_ssd")); ds = []
    for pop, k in (("ghearly", 3000), ("sfsolo", 1000)):
        p = sorted(glob.glob(str(base / pop / "src" / "*"))); random.Random(7).shuffle(p); ds += p[:k]
    df = Counter()
    with Pool(NP) as pl:
        for s in pl.imap_unordered(code_proj, ds, chunksize=8): df.update(s)
    cv = {w for w, c in df.items() if c >= 15}
    pickle.dump(cv, open(VDIR / "codevocab.pkl", "wb")); print(f"code vocabulary: {len(ds)} projects, {len(cv)} identifiers in >= 15 of them", flush=True)


# ---------------------------------------------------------------- pass 1: vocabulary
def vocab_part(f):
    dfa, dfl, nr = Counter(), Counter(), 0
    for v, a, e, n, txt in rows_of(f):
        w = [x for x in toks(txt) if x[0].isalpha()]
        dfa.update({x.lower() for x in w}); dfl.update({x.lower() for x in w if x[0].islower()}); nr += 1
    return dfa, dfl, nr


def vocab():
    t0 = time.time(); dfa, dfl, nr = Counter(), Counter(), 0; fs = files()
    with Pool(NP) as p:
        for i, (a, l, r) in enumerate(p.imap_unordered(vocab_part, fs)):
            dfa.update(a); dfl.update(l); nr += r
            if i % 50 == 0: print(f"vocab {i + 1}/{len(fs)} files | rows {nr} | types {len(dfa)} | {time.time() - t0:.0f}s", flush=True)
    dfa = {k: c for k, c in dfa.items() if c >= 2}; dfl = {k: dfl.get(k, 0) for k in dfa}
    pickle.dump({"dfa": dfa, "dfl": dfl, "rows": nr}, open(VDIR / "vocab.pkl", "wb"))
    print(f"vocab done: rows {nr}, types with df>=2 {len(dfa)}, {time.time() - t0:.0f}s", flush=True)


# ---------------------------------------------------------------- define candidate forms
def load_dict():
    D = set()
    for L in ("en_US", "en_GB"):
        for w in open(VDIR / f"words_{L}.txt", encoding="utf-8", errors="ignore"):
            w = w.strip().split("/")[0].lower()
            if w: D.add(w)
    return D


def define():
    voc = pickle.load(open(VDIR / "vocab.pkl", "rb")); dfa, dfl = voc["dfa"], voc["dfl"]; D = load_dict(); print("dictionary forms", len(D), "| types", len(dfa), flush=True)
    groups = defaultdict(set)
    for t in dfa:
        if "'" in t:
            b = t.replace("'", "")
            if "-" not in t and b not in D and t.count("'") == 1: groups[("'", b)].update({t, b})
        elif t.count("-") == 1:
            a, b = t.split("-")
            if len(b) >= 2: groups[(a, b)].update({t, a + b, a + " " + b})
        elif "-" not in t and len(t) >= 5:
            ind = t in D
            for i in range(1, len(t) - 1):
                a, b = t[:i], t[i:]
                if a in BOUND_A or b in BOUND_B: continue                                  # 'un'+'portable', 'broadcast'+'ed', 'bandwidth'+'wise' are derivations (near-words), not two words
                if a in D and b in D and len(b) >= 2 and ((not ind and (len(a) >= 2 or a == "a")) or (len(a) >= 3 and len(b) >= 3)):
                    groups[(a, b)].update({t, a + "-" + b, a + " " + b})
    # delete index of the dictionary for one-edit neighbours
    Dl = [w for w in D if len(w) >= 4 and w.isalpha()]; DEL = set(); DELP = set()
    for w in Dl:
        for i in range(len(w)): s = w[:i] + w[i + 1:]; DEL.add(s); DELP.add((s, i))
    Ds = set(Dl)
    def ed1(t):
        if t in DEL: return True                                                       # t lacks one letter of a dictionary word
        for i in range(len(t)):
            s = t[:i] + t[i + 1:]
            if s in Ds or (s, i) in DELP: return True                                   # t has one extra letter / one substituted letter
        for i in range(len(t) - 1):
            if t[:i] + t[i + 1] + t[i] + t[i + 2:] in Ds: return True                  # two adjacent letters swapped
        return False
    near = {}
    for t, c in dfa.items():
        if not t.isalpha() or len(t) < 5 or t in D: continue
        if dfl.get(t, 0) < 0.5 * c and not t.endswith("wise"): continue                    # mostly capitalised by its users: a name (sentence-initial '-wise' coinages excepted)
        k = None
        if any(t.startswith(p) and t[len(p):] in D and len(t) - len(p) >= 4 for p in PRE): k = "pre"
        elif any(t.endswith(s) and len(t) - len(s) >= 3 and (t[:-len(s)] in D or t[:-len(s)] + "e" in D) for s in SUF): k = "suf"
        elif ed1(t): k = "ed1"
        if k: near[t] = k
    U, B, kind, gl = {}, {}, [], []
    def fid(f):
        if " " in f:
            if f not in B: B[f] = len(kind); kind.append("space")
            return B[f]
        if f not in U: U[f] = len(kind); kind.append("hyph" if "-" in f else ("apos" if "'" in f else "join"))
        return U[f]
    for key, fs in groups.items():
        ids = [fid(f) for f in sorted(fs)]
        if key[0] == "'":                                                               # the bare form of an apostrophe group is the 'apos' variant
            kind[U[key[1]]] = "apos"
        gl.append(ids)
    for t, k in near.items():
        if t not in U: U[t] = len(kind); kind.append(k)
    nearid = {U[t]: k for t, k in near.items()}                                         # a near-word may also be a group form ('broadcasted' = 'broad'+'casted'): it counts either way
    FIRST = {f.split(" ")[0] for f in B}
    cv = pickle.load(open(VDIR / "codevocab.pkl", "rb")) if (VDIR / "codevocab.pkl").exists() else set(); code = {i for f, i in U.items() if f in cv}   # identifiers ('const', 'printf', 'lookup', 'shutdown')
    pickle.dump({"U": U, "B": B, "FIRST": FIRST, "kind": kind, "near": nearid, "groups": gl, "code": code}, open(VDIR / "cands.pkl", "wb"))
    print("groups", len(gl), "| unigram forms", len(U), "| bigram forms", len(B), "| kinds", Counter(kind), "| near-words", Counter(nearid.values()), "| code identifiers among forms", len(code), flush=True)
    for w in ("per-se", "moreso", "allright", "doubleclick", "uncompressible", "unportable", "broadcasted", "inited", "bandwidthwise", "e-mail", "resizeable", "dont", "alot"):
        print(f"  {w:16s} {('U ' + kind[U[w]] + (' near ' + nearid[U[w]] if U[w] in nearid else '')) if w in U else '-'}", flush=True)


# ---------------------------------------------------------------- pass 2: per author-era forms
G = {}
def extract_part(f):
    U, B, FIRST = G["U"], G["B"], G["FIRST"]; out = []
    for v, a, e, n, txt in rows_of(f):
        lw = [x.lower() if x[0].isalpha() else None for x in toks(txt)]; c = Counter()
        for w, k in Counter(x for x in lw if x).items():
            i = U.get(w)
            if i is not None: c[i] += k
        for x, y in zip(lw, lw[1:]):
            if x is not None and y is not None and x in FIRST:
                i = B.get(x + " " + y)
                if i is not None: c[i] += 1
        out.append((v, a, e, n, np.fromiter(c.keys(), np.uint32, len(c)), np.fromiter((min(x, 65535) for x in c.values()), np.uint16, len(c))))
    return out


def extract():
    t0 = time.time(); G.update(pickle.load(open(VDIR / "cands.pkl", "rb"))); fs = files(); meta, ind, dat, ptr = [], [], [], [0]
    with Pool(NP) as p:
        for i, rows in enumerate(p.imap_unordered(extract_part, fs)):
            for v, a, e, n, ii, cc in rows: meta.append((v, a, e, n)); ind.append(ii); dat.append(cc); ptr.append(ptr[-1] + len(ii))
            if i % 50 == 0: print(f"extract {i + 1}/{len(fs)} | rows {len(meta)} | {time.time() - t0:.0f}s", flush=True)
    np.savez(VDIR / "profiles.npz", indptr=np.array(ptr, np.int64), indices=np.concatenate(ind), data=np.concatenate(dat), nfeat=len(G["kind"]))
    json.dump(meta, open(VDIR / "rows.json", "w")); print(f"extract done: rows {len(meta)}, entries {ptr[-1]}, {time.time() - t0:.0f}s", flush=True)


# ---------------------------------------------------------------- evaluation
def handle_ok(h):
    h = h.lower(); return len(h) >= 6 and (len(h) >= 9 or bool(re.search(r"[\d_\-]", h))) and not re.match(r"^(anonymous|unknown|deleted|nobody)", h)


def ikey(v, a):
    if v == "named":
        nm = a.split("|")[0]
        return ("sat",) if nm == "SATOSHI" else ("n", nm)
    if v == "btalk" and a.lower() == "satoshi": return ("sat",)
    if v in HANDLE_V:
        h = a.split(":", 1)[1] if v == "slashdot" and ":" in a else a
        return ("h", h.lower()) if handle_ok(h) else (v, a)
    if v in MAILISH: return ("m", a.lower()) if "@" in a else (v, a)
    return (v, a)


def evaluate():
    import scipy.sparse as sp
    t0 = time.time(); C = pickle.load(open(VDIR / "cands.pkl", "rb")); kind0 = np.array(C["kind"]); Z = np.load(VDIR / "profiles.npz"); meta = json.load(open(VDIR / "rows.json"))
    R, F0 = len(meta), int(Z["nfeat"]); ip, ix = Z["indptr"], Z["indices"]
    ven = np.array([m[0] for m in meta]); aut = [m[1] for m in meta]; era = np.array([m[2] for m in meta]); nw = np.array([m[3] for m in meta]); bd = np.array([band(n) for n in nw])
    # ---- document frequencies on the raw entries, then keep only the valid forms (keeps the matrices small)
    ebd = np.repeat(bd, np.diff(ip)); df0 = np.bincount(ix, minlength=F0); dfb0 = np.stack([np.bincount(ix[ebd == b], minlength=F0) for b in range(len(BANDS))]); del ebd
    var = np.zeros(F0, bool); dom = np.zeros(F0, bool)                                   # a group form is a variant only where it is not the most used form of its group
    for g in C["groups"]:
        g = np.array(g); d = df0[g]
        if (d > 0).sum() < 2: continue
        m = d.argmax(); dom[g[m]] = True; var[np.delete(g, m)] = True
    var &= ~dom; nk = np.array([C["near"].get(i, "") for i in range(F0)]); isnear0 = nk != ""; code = np.zeros(F0, bool); code[list(C.get("code", ()))] = True
    keep = (df0 >= 2) & (df0 <= 0.2 * R) & (var | isnear0) & ~code
    MINPRE = int(os.environ.get("MIN_PRE_DF", "0"))                                     # MIN_PRE_DF=k: only forms used by >= k author-eras before Nov 2008 (what a pre-2009 identity can share at all)
    if MINPRE:
        pre = np.repeat(np.array([m[2] <= 2 for m in meta]), np.diff(ip)); keep &= np.bincount(ix[pre], minlength=F0) >= MINPRE; del pre
    old = np.flatnonzero(keep); new = -np.ones(F0, np.int64); new[old] = np.arange(len(old)); F = len(old)
    em = keep[ix]; cs = np.r_[0, np.cumsum(em)]
    X = sp.csr_matrix((Z["data"][em].astype(np.float32), new[ix[em]], cs[ip]), shape=(R, F)); X.sort_indices(); Xb = X.copy(); Xb.data[:] = 1
    kind = np.where(isnear0[old] & ~var[old], nk[old], kind0[old]); df = df0[old]; dfb = dfb0[:, old]; del Z, ix
    oldname = {v: k for k, v in C["U"].items()}; oldname.update({v: k for k, v in C["B"].items()}); name = [oldname[o] for o in old]
    keys = [ikey(v, a) for v, a, _, _ in meta]; kid = {}; ident = np.array([kid.setdefault(k, len(kid)) for k in keys]); split = np.array([zlib.crc32(repr(k).encode()) % 1000 for k in keys])
    genre = np.array([a.split("|")[-1] if v == "named" else ("forum" if v == "btalk" else "comment" if v in HANDLE_V else "mail") for v, a in zip(ven, aut)])
    site = np.array([v.rstrip("2") for v in ven])
    fam_of = {"usenet": "mail", "usenet2": "mail", "lists": "mail", "lists2": "mail", "reddit2": "reddit", "hn2": "hn"}
    gkey = np.array([f"{fam_of.get(v, v)}/{b}" for v, b in zip(ven, bd)]); _, gid = np.unique(gkey, return_inverse=True)   # cohort = venue family x length band
    nb = np.bincount(bd, minlength=len(BANDS)); share = (dfb + 0.5) / (nb[:, None] + 1.0)
    isnear = np.isin(kind, ["pre", "suf", "ed1"]); valid = np.ones(F, bool)
    print(f"rows {R} | forms {F0} | valid {F} by kind {dict(Counter(kind.tolist()))} | entries {X.nnz} | {time.time() - t0:.0f}s", flush=True)
    satrows = [i for i, k in enumerate(keys) if k == ("sat",)]
    # ---- evaluation sets
    rng = np.random.default_rng(0); byid = defaultdict(list)
    for i, k in enumerate(ident): byid[k].append(i)
    sets = defaultdict(list)                                                             # name -> list of (query row, target rows)
    for k, rows in byid.items():
        if len(rows) < 2: continue
        key = keys[rows[0]]
        if key[0] == "sat" or (key[0] == "n" and not key[1].startswith("cand:")): continue       # Satoshi is never part of the calibration
        if key[0] in ("n", "sat"):
            for q in rows:
                t = [r for r in rows if genre[r] != genre[q]]
                if t: sets["named_xgenre"].append((q, t))
                t2 = [r for r in rows if genre[r] == genre[q] and r != q]
                if t2: sets["named_xera"].append((q, t2))
            continue
        sites = sorted(set(site[rows]))
        if len(sites) >= 2:
            a = sites[zlib.crc32(repr(key).encode()) % len(sites)]; qa = [r for r in rows if site[r] == a]; q = max(qa, key=lambda r: nw[r])
            sets["handle_xsite" if key[0] == "h" else "mail_xvenue"].append((q, [r for r in rows if site[r] != a]))
        vs = Counter(ven[rows])
        for v, c in vs.items():
            if c >= 2:
                rr = sorted([r for r in rows if ven[r] == v], key=lambda r: era[r]); sets["era_within"].append((rr[0], rr[1:])); break
    for s in list(sets):
        L = sets[s]; rng.shuffle(L); sets[s] = L
    print({s: len(L) for s, L in sets.items()}, flush=True)
    XbT = Xb.T.tocsr()

    RB = [np.flatnonzero(bd == b) for b in range(len(BANDS))]; XT = [Xb[rb].T.tocsr() for rb in RB]

    def score_q(Q, W):
        S = np.zeros((Q.shape[0], R), np.float32)
        for b, rb in enumerate(RB):                                                    # per candidate band: S[:, rows of band b] = (Q * w_b) . X_b^T
            if len(rb): S[:, rb] = (sp.csr_matrix(Q.multiply(W[b][None, :])) @ XT[b]).toarray()
        return S

    def scores(qrows, W, qmin, feat):
        Q = X[qrows].copy(); Q.data = (Q.data >= qmin).astype(np.float32); Q = sp.csr_matrix(Q.multiply(feat[None, :])); Q.eliminate_zeros()
        return score_q(Q, W)

    def rank_of(S, qrows, targets):
        out = []
        for j, (q, t) in enumerate(zip(qrows, targets)):
            s = S[j]; idm = ident == ident[q]; tb = t[int(np.argmax(s[t]))]; ts = s[tb]; st = s[~idm]
            gt, eq = int((st > ts).sum()), int((st == ts).sum())
            sg = s[(~idm) & (gid == gid[tb])]; pg = (1 + int((sg > ts).sum()) + 0.5 * int((sg == ts).sum())) / (len(sg) + 1)   # percentile inside the target's own cohort
            out.append((1 + gt + 0.5 * eq, float(ts), float(st.max()), int(bd[tb]), str(ven[tb]), pg))
        return out

    def summarise(rk):
        r = np.array([x[0] for x in rk]); return {"n": len(r), "top1": float(np.mean(r <= 1)), "top10": float(np.mean(r <= 10)), "top100": float(np.mean(r <= 100)),
                                                  "top1pct": float(np.mean(r <= 0.01 * R)), "median_rank": float(np.median(r)), "pool": R}
    # p_keep per target band, from train identities
    pk_num, pk_den = np.zeros(len(BANDS)), np.zeros(len(BANDS))
    for s in ("handle_xsite", "mail_xvenue", "era_within"):
        for q, t in sets[s][:4000]:
            if split[q] >= 700: continue
            fq = set(X[q].indices[valid[X[q].indices]])
            if not fq: continue
            for r in t[:1]:
                ft = set(X[r].indices); pk_num[bd[r]] += len(fq & ft); pk_den[bd[r]] += len(fq)
    pk = (pk_num + 1) / (pk_den + 10); print("p_keep by target band", np.round(pk, 3), flush=True)
    W_idf = -np.log10(share); W_lr = np.log10(pk[:, None] / share)
    KS = {"all": valid, "no_space": valid & (kind != "space"), "group": valid & np.isin(kind, ["join", "hyph", "space", "apos"]), "near": valid & isnear,
          "no_space_apos": valid & ~np.isin(kind, ["space", "apos"])}
    # ---- variant grid on dev identities (700 <= hash < 800)
    grid = {}
    for kn, feat in KS.items():
        for wn, W in (("idf", W_idf), ("lr", W_lr)):
            for qmin in (1, 2):
                res = {}
                for s in ("handle_xsite", "mail_xvenue", "era_within"):
                    L = [(q, t) for q, t in sets[s] if 700 <= split[q] < 800][:200]
                    if not L: continue
                    qr = [q for q, _ in L]; S = scores(qr, W, qmin, feat.astype(np.float32)); res[s] = summarise(rank_of(S, qr, [t for _, t in L]))
                grid[f"{kn}|{wn}|q{qmin}"] = res; print(f"dev {kn:14s} {wn:3s} q{qmin}: " + " | ".join(f"{s} top1 {r['top1']:.2f} top100 {r['top100']:.2f} med {r['median_rank']:.0f}" for s, r in res.items()), flush=True)
    best = max(grid, key=lambda g: np.mean([np.log(grid[g][s]["median_rank"]) * -1 + 3 * grid[g][s]["top100"] for s in grid[g]])); kn, wn, qm = best.split("|"); qmin = int(qm[1:])
    W = W_idf if wn == "idf" else W_lr; feat = KS[kn].astype(np.float32); print("chosen on dev:", best, flush=True)
    # topic mask: forms used relatively more by BitcoinTalk members (2009-12) than by everyone else -- these can make Bitcoin people look close for topic reasons
    bt = (ven == "btalk") | ((ven == "named") & (era >= 3) & np.array([a.startswith(("cand:", "bt:")) for a in aut]))   # Bitcoin-era text: BitcoinTalk + named people after Oct 2008 (not Satoshi)
    bt[satrows] = False; rest = (ven != "btalk") & (ven != "named"); dbt = np.asarray(Xb[bt].sum(0)).ravel(); sh_rest = (np.asarray(Xb[rest].sum(0)).ravel() + 0.5) / (rest.sum() + 1)
    topical = (dbt - 2 * np.sqrt(dbt)) / max(bt.sum(), 1) > 3 * sh_rest                  # lower 2-sigma bound of the BitcoinTalk share still 3x the share elsewhere
    print("forms over-used on BitcoinTalk (x3, 2-sigma):", int(topical.sum()), "e.g.", [name[f] for f in np.flatnonzero(topical)[np.argsort(-dbt[topical])][:40]], flush=True)
    # ---- test identities (hash >= 800) and all named people (named also with the topic mask: Bitcoin people's e-mail vs forum is Satoshi's own situation)
    test = {}; detail = {}
    for s, L in list(sets.items()) + [(s + "_topicmasked", L) for s, L in sets.items() if s.startswith("named")]:
        L = [(q, t) for q, t in L if s.startswith("named") or split[q] >= 800][:1500]
        if not L: continue
        qr = [q for q, _ in L]; rk = []; fs = feat * (~topical).astype(np.float32) if s.endswith("_topicmasked") else feat
        for i in range(0, len(qr), 200):
            S = scores(qr[i:i + 200], W, qmin, fs); rk += rank_of(S, qr[i:i + 200], [t for _, t in L[i:i + 200]])
        test[s] = summarise(rk)
        if os.environ.get("IDIO_DUMP"): test[s]["ranks"] = [[x[0], x[3], x[4], x[5]] for x in rk]   # true rank, target band, venue, percentile inside the target's cohort
        test[s]["true_score_q"] = {q: round(float(np.quantile([x[1] for x in rk], q)), 2) for q in (0.25, 0.5, 0.75, 0.9)}
        test[s]["best_stranger_q"] = {q: round(float(np.quantile([x[2] for x in rk], q)), 2) for q in (0.5, 0.9, 0.99)}
        if s.startswith("named"): detail[s] = [{"query": f"{ven[q]}:{aut[q]}:{era[q]}", "rank": x[0], "true": round(x[1], 2), "best_stranger": round(x[2], 2)} for (q, _), x in zip(L, rk)]
        print(f"TEST {s:14s} n {test[s]['n']:5d} top1 {test[s]['top1']:.3f} top10 {test[s]['top10']:.3f} top100 {test[s]['top100']:.3f} top1% {test[s]['top1pct']:.3f} median {test[s]['median_rank']:.0f}", flush=True)
    # ---- Satoshi: each of his profiles as the query, and both merged
    sat = {}
    qdefs = {f"{ven[r]}:{aut[r]}": [r] for r in satrows}
    if len([r for r in satrows if ven[r] == "named"]) > 1: qdefs["merged_email+forum"] = [r for r in satrows if ven[r] == "named"]
    base_feat = feat; idio = {}
    for tm in (False, True):
      feat = base_feat * (~topical).astype(np.float32) if tm else base_feat
      for qn0, rows in qdefs.items():
        qn = qn0 + (" | topic-masked" if tm else ""); q = rows[0]
        if len(rows) > 1:                                                               # merged query: sum the counts of his profiles
            Qm = sp.csr_matrix(X[rows].sum(0)); Qm.data = (Qm.data >= qmin).astype(np.float32); S = score_q(sp.csr_matrix(Qm.multiply(feat[None, :])), W)
        else: S = scores([q], W, qmin, feat)
        s = S[0]; idm = ident == ident[q]; order = np.argsort(-np.where(idm, -1e9, s))
        others = [r for r in satrows if genre[r] not in {genre[x] for x in rows}]; trk = trk_early = None     # his profile in the OTHER genre (the BitcoinTalk copy of his forum text is not one)
        if others:
            ts = s[others].max(); st = s[~idm]; trk = 1 + int((st > ts).sum()) + 0.5 * int((st == ts).sum())
            st2 = s[~idm & (era <= 2)]; trk_early = 1 + int((st2 > ts).sum()) + 0.5 * int((st2 == ts).sum())
        if os.environ.get("IDIO_DUMP") and tm and qn0 in ("named:SATOSHI|forum", "named:SATOSHI|email"):   # every profile in his top 1 % (global rank, ties averaged, his own profiles excluded)
            from scipy.stats import rankdata
            sx = np.where(idm, -np.inf, s); rr = rankdata(-sx, method="average"); pc = np.ones(R)
            for g in np.unique(gid):                                                          # percentile inside each cohort (venue family x length band)
                m = np.flatnonzero((gid == g) & ~idm)
                if len(m): pc[m] = rankdata(-s[m], method="average") / (len(m) + 1)
            keepr = np.flatnonzero(((rr <= 0.01 * R) | (pc <= 0.02)) & ~idm)
            idio.setdefault("rows", {})[qn0] = [[str(ven[r]), aut[r], int(era[r]), float(rr[r]), round(float(s[r]), 2), float(pc[r]), str(gkey[r])] for r in keepr[np.argsort(rr[keepr])]]
        fq = X[rows].sum(0).A1 if len(rows) > 1 else X[q].toarray().ravel(); qf = np.flatnonzero((fq >= qmin) & (feat > 0))
        def card(r): return {"venue": ven[r], "author": aut[r], "era": int(era[r]), "words": int(nw[r]), "score": round(float(s[r]), 2), "shared": [name[f] for f in qf if Xb[r, f]][:25]}
        top = [card(r) for r in order[:40]]; early = [card(r) for r in [r for r in order[:20000] if era[r] <= 2][:40]]
        se = s[~idm & (era <= 2)]
        sat[qn] = {"query_features": len(qf), "features": sorted([(name[f], kind[f], round(float(W[3][f]), 2), int(fq[f])) for f in qf], key=lambda x: -x[2])[:120],
                   "rank_of_his_other_profile": trk, "rank_among_pre_nov2008_only": trk_early, "other_profile_score": round(float(s[others].max()), 2) if others else None,
                   "pre_nov2008_score_quantiles": {str(x): round(float(np.quantile(se, x)), 2) for x in (0.5, 0.9, 0.99, 0.999, 0.9999)} if len(se) else None,
                   "top_strangers": top, "top_strangers_pre_nov2008": early}
        print(f"SATOSHI {qn:44s} features {len(qf):4d} | his other profile: rank {trk} (pre-2008 pool {trk_early}) score {sat[qn]['other_profile_score']} | best strangers: "
              + "; ".join(f"{t['venue']}:{t['author']}:{t['era']} {t['score']}" for t in top[:5]) + " || best pre-Nov-2008: " + "; ".join(f"{t['venue']}:{t['author']}:{t['era']} {t['score']}" for t in early[:8]), flush=True)
    feat = base_feat
    if idio: json.dump({"pool": R, "minpre": MINPRE, "calibration_ranks": {s: v.get("ranks") for s, v in test.items()}, **idio},
                       open(ROOT / f"analysis/results/deobf/variant_idio_ranks{'_minpre' + str(MINPRE) if MINPRE else ''}.json", "w"))
    out = {"rows": R, "features_valid": int(valid.sum()), "p_keep": pk.tolist(), "dev_grid": grid, "chosen": best, "test": test, "named_detail": detail, "satoshi": sat}
    o = ROOT / f"analysis/results/deobf/variant_profile{'_minpre' + str(MINPRE) if MINPRE else ''}.json"; o.parent.mkdir(parents=True, exist_ok=True); json.dump(out, open(o, "w"), indent=1, default=str)
    print(f"done {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    VDIR.mkdir(parents=True, exist_ok=True)
    {"vocab": vocab, "codevocab": codevocab, "define": define, "extract": extract, "eval": evaluate}[sys.argv[1]]()
