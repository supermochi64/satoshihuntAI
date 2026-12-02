"""Naming-dialect and toolkit screen over whole-program code populations (GitHub early, SourceForge solo Windows C++).
The code view (150) compares syntax; this counts the conscious-but-habitual choices listed in the handover (section fingerprint): bare Apps-Hungarian on STL types
(bool fX, int nX, string strX, vector vX / vchX, map mapX, psz/pch), no m_ members, no BOOL/dw/lp, Allman braces, `if (`, star on the type, 4-space indent, plus his
own toolkit (loop macro, CRITICAL_BLOCK, PAIRTYPE, strprintf, IMPLEMENT_SERIALIZE) and the VC6-generation workarounds (#pragma warning(disable:4786), _WIN32_WINNT 0x0400).
One row per project; score = number of dialect points that agree with Bitcoin v0.1 (same rule on Bitcoin's own source as a check).  Bitcoin derivatives are flagged.
usage: python 164_idiom_screen.py LABEL=DIR [...]   -> analysis/results/code_views/idiom_screen.json   (CPU, one process per core)"""
import json, multiprocessing as mp, os, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; EXT = (".cpp", ".h", ".hpp", ".cc", ".cxx", ".c", ".hxx")
RX = {k: re.compile(v, re.M) for k, v in {
    "bool_f": r"\bbool\s+f[A-Z]\w*", "bool_other": r"\bbool\s+(?!f[A-Z])[a-z_]\w*\s*[;=,)]", "int_n": r"\b(?:int|unsigned int|int64|long)\s+n[A-Z]\w*", "int_other": r"\b(?:int|unsigned int|long)\s+(?!n[A-Z])[a-z_]\w{2,}\s*[;=,)]",
    "str_str": r"\bstring&?\s+str[A-Z]\w*", "str_other": r"\bstring&?\s+(?!str[A-Z])[a-z_]\w{2,}\s*[;=,)]", "vch": r"\bvch[A-Z]\w*", "vec_v": r"\bvector<[^;\n]{1,60}>&?\s+v[A-Z]\w*", "vec_other": r"\bvector<[^;\n]{1,60}>&?\s+(?!v[A-Z]|vch)[a-z_]\w{2,}\s*[;=,)]",
    "map_map": r"\bmap<[^;\n]{1,80}>&?\s+map[A-Z]\w*", "map_other": r"\bmap<[^;\n]{1,80}>&?\s+(?!map[A-Z])[a-z_]\w{2,}\s*[;=,)]", "psz_pch": r"\b(?:psz|pch)[A-Z]?\w*", "m_": r"\bm_\w+", "BOOL_dw_lp": r"\bBOOL\b|\b(?:dw|lp)[A-Z]\w*",
    "if_sp": r"\bif \(", "if_nosp": r"\bif\(", "allman": r"^[ \t]*(?:if|for|while)\b[^\n{;]*\)[ \t]*\n[ \t]*\{", "kr": r"^[ \t]*(?:if|for|while)\b[^\n{;]*\)[ \t]*\{", "star_type": r"\b\w+\* \w", "star_var": r"\b\w+ \*\w",
    "tab_indent": r"^\t", "sp4_indent": r"^    \S", "loop_macro": r"#\s*define\s+loop\s+for\s*\(\s*;\s*;\s*\)", "critical_block": r"\bCRITICAL_BLOCK\b|\bCCriticalBlock\b", "pairtype": r"\bPAIRTYPE\b", "strprintf": r"\bstrprintf\b",
    "impl_serialize": r"\bIMPLEMENT_SERIALIZE\b", "w4786": r"#\s*pragma\s+warning\s*\(\s*disable\s*:\s*4786", "winnt0400": r"_WIN32_WINNT\s+0x0400", "foreach_boost": r"#\s*define\s+foreach\s+BOOST_FOREACH", "banner": r"^/{60,}\n//\n// ",
    "w_bool_f": r"\b(?:bool|BOOL|boolean|BOOLEAN|Boolean)\s+f[A-Z]\w*", "w_bool_b": r"\b(?:bool|BOOL|boolean|BOOLEAN|Boolean)\s+(?:b|is|has)[A-Z]\w*",
    "w_int_n": r"\b(?:int|long|short|UINT|DWORD|ULONG|LONG|size_t|unsigned|int64|__int64)\s+n[A-Z]\w*", "w_int_o": r"\b(?:int|long|short|UINT|DWORD|ULONG|LONG|size_t|unsigned|__int64)\s+(?:i|dw|u|ul|l|c|cb|w)[A-Z]\w*",
    "w_str_str": r"\b(?:CString|CStringA|CStringW|string|wstring|tstring|wxString|AnsiString|QString|String)&?\s+str[A-Z]\w*", "w_str_o": r"\b(?:CString|CStringA|CStringW|string|wstring|tstring|wxString|AnsiString|QString|String)&?\s+(?:s|sz|cs|ws|m_s|m_str|m_cs)[A-Z]\w*",
    "w_psz": r"\b(?:char|TCHAR|WCHAR|wchar_t|unsigned char|BYTE)\s*\*\s*(?:psz|pch)[A-Z]?\w*|\bLPC?T?W?STR\s+(?:psz|pch)[A-Z]?\w*", "w_psz_o": r"\b(?:char|TCHAR|WCHAR|wchar_t)\s*\*\s*(?:sz|lpsz|lp|s|str|buf)[A-Z]\w*|\bLPC?T?W?STR\s+(?:sz|lpsz|lp|s|str)[A-Z]\w*",
    "err_fn_colon": r'"[A-Za-z_:~]{3,60}\(\) : ', "slash4": r"^[ \t]*//// ?\S", "slash3_note": r"^[ \t]*/// ?(?:todo|debug|temp|hack|test)\b", "return_error": r"\breturn error\(", "debug_print": r"//+ ?debug print",
    "bitcoin": r"\bCTransaction\b|\bCBlockIndex\b|\buint256\b", "wx": r"\bwx[A-Z]\w+", "boost": r"\bboost::", "openssl": r"\bEVP_|\bSHA256\b|\bECDSA\b|\bBN_", "bdb": r"\bDbEnv\b|\bDb\s*\*|db_cxx\.h", "winsock": r"\bWSAStartup\b|\bSOCKET\b"}.items()}
POINTS = ["bool f > other bool", "int n > other int", "string str > other", "vector v/vch > other", "map map > other", "psz/pch used", "vch used", "m_ under 0.2 % of lines", "BOOL/dw/lp under 0.5 % of lines", "if ( >= 90 %", "Allman >= 80 %", "star on type >= 80 %", "4-space indent, no tabs"]


def project(args):
    label, d = args; c = dict.fromkeys(RX, 0); lines = 0; files = 0
    for dp, _, fs in os.walk(d):
        for f in fs:
            if not f.lower().endswith(EXT): continue
            try: t = open(os.path.join(dp, f), encoding="latin-1").read(1_500_000)
            except Exception: continue
            files += 1; lines += t.count("\n")
            for k, r in RX.items(): c[k] += len(r.findall(t))
    if lines < 300: return None
    r = lambda a, b: a / max(a + b, 1)
    pts = [c["bool_f"] >= 3 and c["bool_f"] > c["bool_other"], c["int_n"] >= 5 and c["int_n"] > c["int_other"], c["str_str"] >= 3 and c["str_str"] > c["str_other"], c["vec_v"] + c["vch"] >= 3 and c["vec_v"] + c["vch"] > c["vec_other"],
           c["map_map"] >= 2 and c["map_map"] > c["map_other"], c["psz_pch"] >= 2, c["vch"] >= 2, c["m_"] <= 0.002 * lines, c["BOOL_dw_lp"] <= 0.005 * lines, r(c["if_sp"], c["if_nosp"]) >= 0.9 and c["if_sp"] >= 20,
           r(c["allman"], c["kr"]) >= 0.8 and c["allman"] >= 10, r(c["star_type"], c["star_var"]) >= 0.8 and c["star_type"] >= 10, c["sp4_indent"] >= 50 and c["tab_indent"] <= 0.02 * c["sp4_indent"]]
    wide = [c["w_bool_f"] >= 5 and c["w_bool_f"] > 2 * c["w_bool_b"], c["w_int_n"] >= 8 and c["w_int_n"] > c["w_int_o"], c["w_str_str"] >= 5 and c["w_str_str"] > c["w_str_o"], c["w_psz"] >= 3 and c["w_psz"] > c["w_psz_o"]]
    return {"pop": label, "project": os.path.basename(d), "files": files, "lines": lines, "score": int(sum(pts)), "naming": int(sum(pts[:7])), "wide": int(sum(wide)), "wide_points": [int(x) for x in wide], "micro": int((c["err_fn_colon"] >= 5) + (c["slash4"] >= 3) + (c["slash3_note"] >= 1) + (c["return_error"] >= 3) + (c["debug_print"] >= 1)), "points": [int(x) for x in pts], "counts": {k: v for k, v in c.items() if v},
            "toolkit": [k for k in ("loop_macro", "critical_block", "pairtype", "strprintf", "impl_serialize", "foreach_boost", "w4786", "winnt0400", "banner") if c[k]], "bitcoin_derived": bool(c["critical_block"] and c["bitcoin"] >= 5)}


if __name__ == "__main__":
    jobs = []
    for a in sys.argv[1:]:
        label, d = a.split("=", 1); jobs += [(label, os.path.join(d, x)) for x in sorted(os.listdir(d)) if os.path.isdir(os.path.join(d, x))] if not os.environ.get("SINGLE") else [(label, d)]
    with mp.Pool(int(os.environ.get("NPROC", "10"))) as pool: R = [r for r in pool.imap_unordered(project, jobs, chunksize=8) if r]
    R.sort(key=lambda r: (-r["naming"], -r["score"])); out = ROOT / "analysis/results/code_views"; out.mkdir(parents=True, exist_ok=True); json.dump({"points": POINTS, "rows": R}, open(out / f"idiom_screen{os.environ.get('TAG', '')}.json", "w"))
    import collections
    print("projects", len(R), "| naming points histogram (of 7):", sorted(collections.Counter(r["naming"] for r in R).items()), "| all points (of 13):", sorted(collections.Counter(r["score"] for r in R).items()))
    for r in R[:60]: print(f"  {r['pop']:8s} {r['project'][:46]:46s} lines {r['lines']:7d} naming {r['naming']}/7 all {r['score']}/13 {'BITCOIN-DERIVED ' if r['bitcoin_derived'] else ''}| toolkit {r['toolkit']} | wx {r['counts'].get('wx', 0)} boost {r['counts'].get('boost', 0)} openssl {r['counts'].get('openssl', 0)} bdb {r['counts'].get('bdb', 0)} winsock {r['counts'].get('winsock', 0)} | f {r['counts'].get('bool_f', 0)} n {r['counts'].get('int_n', 0)} str {r['counts'].get('str_str', 0)} vch {r['counts'].get('vch', 0)} map {r['counts'].get('map_map', 0)} m_ {r['counts'].get('m_', 0)}")
    print("\ntype-agnostic prefix rule (flag f over b, count n, string str, psz/pch; any bool/string/char type, so MFC/Win32-era code counts): histogram (of 4):", sorted(collections.Counter(r["wide"] for r in R).items()))
    for r in sorted(R, key=lambda r: (-r["wide"], -r["counts"].get("w_bool_f", 0)))[:int(os.environ.get("WIDETOP", "45"))]: print(f"  {r['pop']:8s} {r['project'][:46]:46s} lines {r['lines']:7d} wide {r['wide']}/4 {r['wide_points']} strict {r['naming']}/7 {'BITCOIN-DERIVED ' if r['bitcoin_derived'] else ''}| f {r['counts'].get('w_bool_f', 0)}:b {r['counts'].get('w_bool_b', 0)} n {r['counts'].get('w_int_n', 0)}:{r['counts'].get('w_int_o', 0)} str {r['counts'].get('w_str_str', 0)}:{r['counts'].get('w_str_o', 0)} psz {r['counts'].get('w_psz', 0)}:{r['counts'].get('w_psz_o', 0)} | m_ {r['counts'].get('m_', 0)} wx {r['counts'].get('wx', 0)} winsock {r['counts'].get('winsock', 0)} openssl {r['counts'].get('openssl', 0)}")
    print("\nless conscious habits (error text \"Func() : ...\" >= 5, //// lines >= 3, /// todo|debug, return error( >= 3, 'debug print' comment): histogram (of 5):", sorted(collections.Counter(r["micro"] for r in R).items()))
    for r in sorted(R, key=lambda r: (-r["micro"], -r["counts"].get("err_fn_colon", 0)))[:int(os.environ.get("MICROTOP", "40"))]: print(f"  {r['pop']:8s} {r['project'][:46]:46s} lines {r['lines']:7d} micro {r['micro']}/5 wide {r['wide']}/4 strict {r['naming']}/7 {'BITCOIN-DERIVED ' if r['bitcoin_derived'] else ''}| Func() : {r['counts'].get('err_fn_colon', 0)} //// {r['counts'].get('slash4', 0)} ///note {r['counts'].get('slash3_note', 0)} return error( {r['counts'].get('return_error', 0)} debug print {r['counts'].get('debug_print', 0)}")
    tk = [r for r in R if not r["bitcoin_derived"] and (set(r["toolkit"]) & {"loop_macro", "critical_block", "pairtype", "foreach_boost"})]; print("\nnot Bitcoin-derived but with a toolkit macro:", len(tk))
    for r in tk[:40]: print(f"  {r['pop']:8s} {r['project'][:46]:46s} lines {r['lines']:7d} naming {r['naming']}/7 all {r['score']}/13 | {r['toolkit']}")
