"""Problem-echo term lists from v0.1 and size-matched null lists from held unrelated pre-2009 code.  (26 Nov 2026)
Pre-registration: research_notes/New sources screens/problem_echo_poker_cboard.md, section 1.
  (a) procedure P-A: poker identifiers and 2-4 word poker UI strings
  (b) procedure P-B: 231_problem_echo FAM regexes + win32x
  W   workaround patterns (hand-derived from v0.1 comments; exported as regex sources for 249)
Null programs: sfsolo poker projects + pokersource tarballs (poker), sfsolo pre-2009 programs (C++).  Tarballs are read in memory, never extracted.
usage: python3 254_problem_echo_terms.py [OUT_JSON]     (run on the box; default analysis/results/new_sources/problem_echo_terms.json)"""
import collections, importlib.util, json, os, re, sys, tarfile, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
V01 = ROOT / "corpus/satoshi/supplementary/code/v0.1.0_2009-01-08/src"
SFSOLO = Path(os.path.expanduser("~/satoshis_ssd/sfsolo"))
PSRC = Path("/mnt/usb/satoshis_data/sourceforge_pre2009/source_releases/pokersource")
CODE_EXT = (".c", ".cc", ".cpp", ".cxx", ".h", ".hpp", ".hxx", ".py", ".inl")

spec = importlib.util.spec_from_file_location("pe231", ROOT / "analysis/scripts/231_problem_echo.py"); pe = importlib.util.module_from_spec(spec); spec.loader.exec_module(pe)
FRX = dict(pe.FRX)
FRX["win32x"] = re.compile(r"\b(?:HKEY_[A-Z_]{3,}|_heapchk|_HEAPOK|OutputDebugString[AWF]?|DebugBreak|\w*CriticalSection\w*|_mkdir|closesocket|WSA[A-Za-z]+|_beginthread\w*|PRId64|PRIu64)\b|%I64[du]")

POKER = {"poker", "holdem", "table", "tables", "fold", "raise", "call", "deal", "dealer", "seat", "sit", "sitout", "lobby", "card", "cards", "deck", "chip", "chips",
         "blind", "blinds", "player", "players", "flop", "river", "showdown", "ante", "muck", "allin", "shuffle", "preflop", "hand", "hands"}
DROP = ("handl", "callback", "routable", "hashtable", "deallocat")
IDRX = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]{3,}\b")
STRRX = re.compile(r'"((?:[^"\\\n]|\\.){3,60})"|\'((?:[^\'\\\n]|\\.){3,60})\'')


def toks(ident):
    out = []
    for part in ident.split("_"):
        out += re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|[0-9]+", part)
    return out


def is_poker_ident(ident):
    low = ident.lower()
    if len(ident) < 6 or any(d in low for d in DROP): return False
    for t in toks(ident):
        tl = t.lower()
        if tl in POKER: return True
        if t.isupper() and len(t) > 4 and any((tl.startswith(w) or tl.endswith(w)) for w in POKER if len(w) >= 4): return True
    return False


def poker_terms(text):
    ids = {m.group(0) for m in IDRX.finditer(text) if is_poker_ident(m.group(0))}
    strs = set()
    for m in STRRX.finditer(text):
        s = re.sub(r"\s+", " ", (m.group(1) or m.group(2) or "").replace("&", "")).strip().lower()
        w = s.split(" ")
        if 2 <= len(w) <= 4 and all(re.fullmatch(r"[a-z][a-z'\-]*", x) for x in w) and any(x in POKER for x in w): strs.add(s)
    return ids, strs


def tech_terms(text):
    out = {}
    for fam, rx in FRX.items():
        for m in rx.finditer(text): out.setdefault(m.group(0), fam)
    return out


def v01_text():
    keep = []
    for f in sorted(V01.iterdir()):
        if f.is_file() and f.name not in ("sha.cpp", "sha.h", "uiproject.fbp", "license.txt") and (f.suffix in (".cpp", ".h") or f.name.startswith("makefile") or f.name == "readme.txt"):
            keep.append(f.read_text(errors="replace"))
    return "\n".join(keep)


def tar_text(path):
    parts = []
    with tarfile.open(path) as tf:
        for m in tf.getmembers():
            if m.isfile() and m.name.lower().endswith(CODE_EXT) and m.size < 2_000_000:
                parts.append(tf.extractfile(m).read().decode("latin-1", "replace"))
    return "\n".join(parts)


def tar_newest(path):
    try:
        with tarfile.open(path) as tf: return max((m.mtime for m in tf.getmembers() if m.isfile()), default=0)
    except Exception: return 0


def main(outp):
    vt = v01_text()
    a_ids, a_strs = poker_terms(vt)
    b = tech_terms(vt)
    b = {k: f for k, f in b.items() if k not in a_ids}
    v01 = {"a_id": sorted(a_ids), "a_str": sorted(a_strs), "b": b}
    print(f"v0.1: a_id {len(a_ids)}, a_str {len(a_strs)}, b {len(b)} {dict(collections.Counter(b.values()))}", flush=True)
    # poker null programs
    pk = {}
    for p in ("mspokerpp", "pokerclock", "pokerovernet"):
        d = SFSOLO / "src" / p
        if d.is_dir(): pk["sfsolo:" + p] = "\n".join(f.read_text(errors="replace") for f in sorted(d.iterdir()) if f.is_file())
    import datetime
    cut = datetime.datetime(2009, 1, 1).timestamp()
    for pkg in ("poker-eval", "poker-engine", "poker-network"):
        best = None
        for f in sorted(PSRC.glob("*.tar.gz")):
            nm = f.name.split("_", 1)[1]
            if not re.match(re.escape(pkg) + r"[-_][0-9]", nm): continue
            t = tar_newest(f)
            if 0 < t < cut and (best is None or t > best[0]): best = (t, f)
        if best:
            pk["pokersource:" + best[1].name.split("_", 1)[1]] = tar_text(best[1])
            print(f"  poker null {best[1].name} newest member {datetime.datetime.utcfromtimestamp(best[0]).date()}", flush=True)
    poker_null = {}
    for name, txt in pk.items():
        i, s = poker_terms(txt)
        i -= a_ids; s -= a_strs
        poker_null[name] = {"a_id": sorted(i), "a_str": sorted(s)}
        print(f"  {name}: a_id {len(i)} a_str {len(s)}", flush=True)
    # C++ null programs
    man = [json.loads(l) for l in open(SFSOLO / "manifest.jsonl")]
    cpp_null = {}
    for r in man:
        if r.get("code_files", 0) <= 0 or not r.get("date") or r["date"] >= "2009": continue
        d = SFSOLO / "src" / r["project"]
        if not d.is_dir() or r["project"] in ("mspokerpp", "pokerclock", "pokerovernet"): continue
        txt = "\n".join(f.read_text(errors="replace") for f in sorted(d.iterdir()) if f.is_file() and f.stat().st_size < 3_000_000)
        t = {k: f for k, f in tech_terms(txt).items() if k not in b}
        if t: cpp_null[r["project"]] = t
    fams = collections.Counter(f for t in cpp_null.values() for f in t.values())
    print(f"  C++ null programs with any b-term: {len(cpp_null)}; pooled terms by family {dict(fams)}", flush=True)
    res = {"v01": v01, "v01_counts": {"a_id": len(a_ids), "a_str": len(a_strs), "b": dict(collections.Counter(b.values()))},
           "poker_null": poker_null, "cpp_null": cpp_null, "cpp_null_dates": {r["project"]: r["date"] for r in man if r["project"] in cpp_null}}
    Path(outp).parent.mkdir(parents=True, exist_ok=True)
    json.dump(res, open(outp, "w"), indent=0)
    print("wrote", outp, flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "analysis/results/new_sources/problem_echo_terms.json"))
