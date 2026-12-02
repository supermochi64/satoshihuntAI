"""Problem-echo screen: who wrote about the exact rare library features Satoshi started using, in the days just before he started using them?  (24 Nov 2026)
Idea: a working developer meets problems before he commits the fix; if Satoshi asked or searched publicly under another name, the question sits shortly before his
commit.  This timing is hard to fake and hard to avoid.  It can only ADD names (obfuscation rule); a null says nothing against anyone.
  sigs   all 252 SVN revisions (226 extraction, DIR/files/r<rev>/...): identifiers of library families (wx, Boost, OpenSSL, Berkeley DB, Win32, POSIX, Mac, UPnP,
         build flags, package and distro names) on added lines; baseline = v0.1.0 source + everything in the tree before; a first use counts only in a Satoshi
         revision (third-party trees cryptopp/, json/, locale/, xpm/, rc/ skipped)                -> OUT/sigs.json, OUT/terms.txt (for grep -F)
  hits   (after the grep pass) parse grep output of Stack Overflow posts+comments and scan the held lists and the wx forum   -> OUT/hits.jsonl
  stats  per term: mentions in the window before first use vs the term's own rate; per author: distinct terms matched in the window, against a null that moves
         all of Satoshi's dates together by whole weeks (30-400 days either way)               -> analysis/results/deobf/problem_echo.json
usage: python3 231_problem_echo.py sigs SVN_OUT_DIR OUT | hits OUT | stats OUT"""
import collections, glob, gzip, json, math, os, random, re, sys
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
FAM = {
    "wx": r"\bwx[A-Z][A-Za-z0-9_]{2,}\b|\bEVT_[A-Z0-9_]{3,}\b|\b__WX[A-Z]+__\b",
    "boost": r"\bboost::[a-z_0-9]+(?:::[a-z_0-9]+)*|\bBOOST_[A-Z0-9_]{3,}\b",
    "openssl": r"\b(?:BN|EC|ECDSA|EVP|RAND|SSL|CRYPTO|SHA256|SHA1|RIPEMD160|EC_KEY|EC_GROUP|EC_POINT|i2d|d2i|o2i|i2o|BIO|PEM|ERR|OBJ|NID)_[A-Za-z0-9_]+\b",
    "bdb": r"\bDB_[A-Z_]{3,}\b|\bDb(?:Env|Txn|Exception|Cursor|_cxx)\b|\b(?:set_lk_\w+|set_lg_\w+|txn_checkpoint|lsn_reset|log_archive|txn_begin)\b",
    "win32": r"\b(?:WSA[A-Z]\w+|SH[A-Z][a-z]\w+|Reg[A-Z][a-z]\w+|CoInitialize\w*|CoCreateInstance|IShellLink\w*|IPersistFile|CLSID_\w+|IID_\w+|CSIDL_\w+|CreateMutex\w*|"
             r"_beginthread\w*|MoveFileEx\w*|SetThreadPriority|GetCurrentProcess\w*|QueryPerformance\w+|ShellExecute\w*|GetModuleFileName\w*|FormatMessage\w*|SHGetFolderPath\w*)\b",
    "posix": r"\b(?:pthread_[a-z_]+|getifaddrs|freeifaddrs|SIOCGIF\w+|O_NONBLOCK|F_SETFL|F_GETFL|EINPROGRESS|EWOULDBLOCK|SO_REUSEADDR|SO_NOSIGPIPE|MSG_NOSIGNAL|SIGPIPE|SIGHUP|"
             r"SIG_IGN|_SC_\w+|clock_gettime|getpwuid|statvfs|inet_pton|inet_ntop|getaddrinfo|freeaddrinfo|INADDR_\w+|IPPROTO_\w+|setsockopt|ioctlsocket)\b",
    "mac": r"\b(?:__APPLE__|__WXMAC__|__WXOSX__|CFBundle\w+|NSApplication\w*|MacPorts|macports|xcodebuild)\b",
    "misc": r"\b(?:UPNP_\w+|upnpDiscover|UPNPUrls|IGDdatas|miniupnpc|json_spirit::\w+|CryptoPP::\w+)\b",
    "build": r"(?<![\w-])(?:-mthreads|-Wl,-Bstatic|-Wl,-Bdynamic|-fno-strict-aliasing|-fomit-frame-pointer|--enable-unicode|--disable-shared|--with-gtk|--enable-debug|"
             r"-isysroot|wx-config|lib[a-z0-9+._-]+-dev|libdb[\w.+-]*|libboost_[\w.-]+|libwx_[\w.-]+)",
    "distro": r"\b(?:Ubuntu \d+\.\d+|Karmic|Jaunty|Lucid|Snow Leopard|Fedora \d+|[Gg][Cc][Cc] ?4\.\d(?:\.\d)?|g\+\+ ?4\.\d(?:\.\d)?)\b",
}
FRX = {k: re.compile(v) for k, v in FAM.items()}
SKIPDIR = ("cryptopp/", "json/", "locale/", "xpm/", "rc/")
BIN = (".bmp", ".ico", ".png", ".mo", ".exe", ".dll", ".lib", ".a", ".zip", ".gz")
WIN = int(os.environ.get("WIN", "21"))


def ids(text):
    out = {}
    for fam, rx in FRX.items():
        for m in rx.finditer(text): out.setdefault(m.group(0), fam)
    return out


def sigs(svn, out):
    svn, out = Path(svn), Path(out); out.mkdir(parents=True, exist_ok=True)
    revs = {r["rev"]: r for r in json.load(open(svn / "revs.json"))}
    seen = set()
    for f in glob.glob(str(ROOT / "corpus/satoshi/supplementary/code/v0.1.0_2009-01-08/src/*")):
        if os.path.isfile(f) and not f.endswith(BIN): seen |= set(ids(open(f, errors="replace").read()))
    first = {}
    for r in sorted(revs):
        d = svn / "files" / f"r{r}"
        if not d.is_dir(): continue
        added = {}
        for f in sorted(d.rglob("*")):
            if not f.is_file() or f.name.endswith(".diff") or f.name.lower().endswith(BIN): continue
            rel = str(f.relative_to(d))
            if any(s in rel for s in SKIPDIR): continue
            df = Path(str(f) + ".diff")
            if df.exists(): txt = "\n".join(l[1:] for l in open(df, errors="replace") if l.startswith("+") and not l.startswith("+++"))
            else: txt = open(f, errors="replace").read()
            for k, fam in ids(txt).items(): added.setdefault(k, (fam, rel))
        for k, (fam, rel) in added.items():
            if k in seen: continue
            seen.add(k)
            if revs[r]["author"] == "s_nakamoto":
                first[k] = {"family": fam, "rev": r, "date": revs[r]["date"][:19], "file": rel, "log": (revs[r]["log"] or "")[:160]}
    json.dump(first, open(out / "sigs.json", "w"), indent=1)
    (out / "terms.txt").write_text("\n".join(sorted(first)) + "\n")
    print(f"first uses in Satoshi revisions: {len(first)} | by family {dict(collections.Counter(v['family'] for v in first.values()))}", flush=True)


def tdate(s):
    s = str(s or "")
    try: return datetime.fromisoformat(s.replace("Z", "+00:00")[:19]).replace(tzinfo=timezone.utc)
    except Exception:
        try: return parsedate_to_datetime(s).astimezone(timezone.utc)
        except Exception: return None


def hits(out):
    out = Path(out); terms = sorted(json.load(open(out / "sigs.json")), key=len, reverse=True)
    rx = re.compile("|".join(r"(?<![A-Za-z0-9_])" + re.escape(t) + r"(?![A-Za-z0-9_])" for t in terms))
    btc = re.compile(r"bitcoin|satoshi", re.I); n = collections.Counter()
    with open(out / "hits.jsonl", "w") as w:
        def emit(venue, author, when, pid, text):
            if not when or btc.search(text): return
            found = sorted(set(m.group(0) for m in rx.finditer(text)))
            if found:
                w.write(json.dumps({"v": venue, "a": author, "t": when.strftime("%Y-%m-%dT%H:%M"), "id": pid, "terms": found}) + "\n"); n[venue] += 1
        for f in ("so_posts.grep", "so_comments.grep"):                       # grep -F prefiltered Stack Overflow lines
            p = out / f
            if not p.exists(): continue
            for l in open(p, errors="replace"):
                try: d = json.loads(l)
                except Exception: continue
                emit("so", "so:" + str(d.get("user_id")), tdate(d.get("datetime_utc")), d.get("id"), (d.get("text") or "") + " " + (d.get("title") or ""))
        for d in ("toolchain", "gmane2", "gmane4"):
            for f in glob.glob(str(ROOT / f"corpus/population/{d}/*.jsonl")):
                g = Path(f).stem.replace("gmane.comp.", "")
                for l in open(f, errors="replace"):
                    try: x = json.loads(l)
                    except Exception: continue
                    emit("list:" + g, "mail:" + str(x.get("addr") or x.get("name")).lower(), tdate(x.get("date")), x.get("n"), x.get("text") or "")
        for l in open(ROOT / "corpus/population/wxforum_live/posts.jsonl", errors="replace"):
            try: x = json.loads(l)
            except Exception: continue
            emit("wxforum", "wxf:" + str(x.get("author")), tdate(x.get("date")), x.get("p"), (x.get("title") or "") + " " + (x.get("text") or ""))
    print("hits by venue:", dict(n), flush=True)


def stats(out):
    out = Path(out); S = json.load(open(out / "sigs.json")); H = [json.loads(l) for l in open(out / "hits.jsonl")]
    T0, T1 = datetime(2008, 9, 1, tzinfo=timezone.utc), datetime(2011, 6, 30, tzinfo=timezone.utc); span = (T1 - T0).days
    by_term = collections.defaultdict(list)
    for h in H:
        t = datetime.fromisoformat(h["t"]).replace(tzinfo=timezone.utc)
        if T0 <= t < T1:
            for k in h["terms"]: by_term[k].append((t, h["a"], h["v"], h["id"]))
    MAXDF = int(os.environ.get("MAXDF", "600")); use = {k: v for k, v in S.items() if 1 <= len(by_term.get(k, [])) <= MAXDF}
    first = {k: datetime.fromisoformat(v["date"]).replace(tzinfo=timezone.utc) for k, v in use.items()}
    def matched(shift_days):
        A = collections.defaultdict(set)
        for k, d0 in first.items():
            d = d0 + timedelta(days=shift_days); a0, a1 = d - timedelta(days=WIN), d + timedelta(days=1)
            for t, a, v, i in by_term[k]:
                if a0 <= t < a1: A[a].add(k)
        return A
    obs = matched(0); shifts = [s for s in range(-400, 401, 7) if abs(s) >= 30]
    null = {s: matched(s) for s in shifts}
    rows = []
    for a, ks in obs.items():
        if len(ks) < 2: continue
        p = sum(1 for s in shifts if len(null[s].get(a, ())) >= len(ks)) / len(shifts)
        rows.append({"author": a, "terms": sorted(ks), "n": len(ks), "p_shift": round(p, 3), "null_mean": round(sum(len(null[s].get(a, ())) for s in shifts) / len(shifts), 2)})
    rows.sort(key=lambda r: (r["p_shift"], -r["n"]))
    glob_obs = (max((len(v) for v in obs.values()), default=0), sum(1 for v in obs.values() if len(v) >= 2), sum(1 for v in obs.values() if len(v) >= 3))
    glob_null = [(max((len(v) for v in null[s].values()), default=0), sum(1 for v in null[s].values() if len(v) >= 2), sum(1 for v in null[s].values() if len(v) >= 3)) for s in shifts]
    burst = []
    for k, d0 in first.items():
        L = by_term[k]; rate = len(L) / span; inw = [x for x in L if d0 - timedelta(days=WIN) <= x[0] < d0 + timedelta(days=1)]; exp = rate * (WIN + 1)
        pk = 1 - sum(math.exp(-exp) * exp ** i / math.factorial(i) for i in range(len(inw))) if inw else 1.0
        burst.append({"term": k, "family": S[k]["family"], "first_use": S[k]["date"][:10], "rev": S[k]["rev"], "mentions_2008_11": len(L), "in_window": len(inw), "expected": round(exp, 2),
                      "p_burst": round(pk, 4), "window_authors": sorted({x[1] for x in inw})[:12]})
    burst.sort(key=lambda b: b["p_burst"])
    res = {"window_days": WIN, "terms_first_used": len(S), "terms_tested": len(use), "maxdf": MAXDF, "hits": len(H),
           "global": {"observed": {"max_terms_one_author": glob_obs[0], "authors_ge2": glob_obs[1], "authors_ge3": glob_obs[2]},
                      "null_p_max": round(sum(1 for g in glob_null if g[0] >= glob_obs[0]) / len(glob_null), 3),
                      "null_p_ge2": round(sum(1 for g in glob_null if g[1] >= glob_obs[1]) / len(glob_null), 3),
                      "null_mean_ge2": round(sum(g[1] for g in glob_null) / len(glob_null), 2)},
           "authors": rows[:60], "bursts": burst[:60]}
    o = ROOT / f"analysis/results/deobf/problem_echo_w{WIN}.json"; json.dump(res, open(o, "w"), indent=1)
    print(json.dumps({k: res[k] for k in ("window_days", "terms_first_used", "terms_tested", "hits", "global")}), flush=True)
    for r in rows[:15]: print("  AUTHOR", r, flush=True)
    for b in burst[:15]: print("  BURST", {k: b[k] for k in ("term", "first_use", "mentions_2008_11", "in_window", "expected", "p_burst", "window_authors")}, flush=True)


def cousage(out):
    """pre-release variant (v0.1 identifiers, OUT made by hand with the same sigs.json format): authors who wrote, before Nov 2008, about rare identifiers
    of v0.1 from two or more library families (wx, Berkeley DB, OpenSSL, Win32, build paths ...); terms weighted by log(authors / authors using the term)"""
    out = Path(out); S = json.load(open(out / "sigs.json")); A = collections.defaultdict(lambda: collections.defaultdict(list))
    T0, T1 = datetime(2006, 1, 1, tzinfo=timezone.utc), datetime(2008, 11, 1, tzinfo=timezone.utc)
    for l in open(out / "hits.jsonl"):
        h = json.loads(l); t = datetime.fromisoformat(h["t"]).replace(tzinfo=timezone.utc)
        if T0 <= t < T1:
            for k in h["terms"]: A[h["a"]][k].append(h["t"][:10] + " " + h["v"])
    df = collections.Counter(k for a in A.values() for k in a); N = len(A)
    W = {k: math.log((N + 1) / (c + 0.5)) for k, c in df.items()}
    rows = []
    for a, ks in A.items():
        fams = collections.Counter(S[k]["family"] for k in ks if k in S); rare = [k for k in ks if df[k] <= max(3, 0.01 * N)]
        rows.append({"author": a, "score": round(sum(W[k] for k in ks), 2), "families": dict(fams), "n_terms": len(ks), "rare_terms": sorted(rare)[:20],
                     "first": min(min(v) for v in ks.values())[:10], "venues": sorted({x.split(" ", 1)[1] for v in ks.values() for x in v})[:5]})
    rows = [r for r in rows if len(r["families"]) >= 2]; rows.sort(key=lambda r: -r["score"])
    res = {"authors_pre_nov2008": N, "multi_family_authors": len(rows), "top": rows[:50],
           "term_df": {k: df[k] for k in sorted(df, key=lambda k: df[k])[:80]}}
    json.dump(res, open(ROOT / "analysis/results/deobf/problem_echo_v01_cousage.json", "w"), indent=1)
    print(f"authors before Nov 2008 with any v0.1 identifier: {N}; with >= 2 families: {len(rows)}", flush=True)
    for r in rows[:25]: print("  ", r, flush=True)


if __name__ == "__main__":
    {"sigs": lambda: sigs(sys.argv[2], sys.argv[3]), "hits": lambda: hits(sys.argv[2]), "stats": lambda: stats(sys.argv[2]), "cousage": lambda: cousage(sys.argv[2])}[sys.argv[1]]()
