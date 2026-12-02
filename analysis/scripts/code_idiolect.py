"""Shared code-idiolect features (Satoshi C++ fingerprint).  Used by 74 (Usenet scan) and 75 (aggregate/rank).
Two layers:
  SPECIFIC  : Satoshi-only identifiers/macros (weighted) - near-proof if several co-occur in pre-2009 code.
  CONV      : coding-convention counters (persona-independent habits) -> 12 binary conventions in conventions().
Calibrated on Bitcoin v0.1.0 own files (wxFormBuilder-generated uibase.* excluded)."""
import re

SPECIFIC = {"vch": (r"\bvch[A-Z]\w*", 5), "CRITICAL_BLOCK": (r"\b(?:TRY_)?CRITICAL_BLOCK\s*\(|\bCCriticalBlock\b", 8),
            "loop_macro": (r"#define\s+loop\s+for", 8), "loop_use": (r"^\s*loop\s*$", 4), "BEGIN_END": (r"#define\s+U?(?:BEGIN|END)\s*\(", 8),
            "strprintf": (r"\bstrprintf\s*\(", 6), "PAIRTYPE": (r"\bPAIRTYPE\s*\(", 8), "SERIALIZE": (r"\bIMPLEMENT_SERIALIZE\b|\bREADWRITE\s*\(", 8),
            "CDataStream": (r"\bCDataStream\b|\bCAutoFile\b", 8), "HexStr": (r"\b(?:ParseHex|HexStr|i64tostr|ATOI64)\s*\(", 6),
            "OutputDebugStringF": (r"\bOutputDebugStringF\b|\bmyclosesocket\b|\bmy_snprintf\b", 8), "RANDOMIZE_STACK": (r"\bIMPLEMENT_RANDOMIZE_STACK\b", 8),
            "CATCH_PRINT": (r"\bCATCH_PRINT_EXCEPTION\b|\bPrintException\s*\(", 6), "for_once_lock": (r"for\s*\(\s*bool\s+f\w*once\b", 8),
            "pindex": (r"\bpindex[A-Z]?\w*", 3), "int64_n": (r"\bint64\s+n[A-Z]\w*", 4), "foreach_def": (r"#define\s+foreach\s+BOOST_FOREACH", 5),
            "vf": (r"\bvector<bool>\s+vf[A-Z]", 5), "ss_stream": (r"\bCDataStream\s+ss\b|\bss\s*<<\s*\w+;\s*$", 2)}
SRX = {k: re.compile(v[0], re.M) for k, v in SPECIFIC.items()}
CONV = {"m_": r"\bm_[a-zA-Z]", "bool_f": r"\bbool\s+f[A-Z]", "bool_b": r"\b(?:bool|BOOL)\s+b[A-Z]", "BOOL": r"\bBOOL\b|\bTRUE\b|\bFALSE\b",
        "true": r"\btrue\b|\bfalse\b", "dw_lp": r"\b(?:dw|lp|lpsz|sz|w|by)[A-Z]\w*", "psz_pch": r"\b(?:psz|pch)[A-Z]\w*",
        "int_n": r"\b(?:unsigned )?(?:int|int64|long|size_t|short)\s+n[A-Z]", "int_i": r"\b(?:unsigned )?(?:int|long|size_t|short)\s+(?:i|c|cb|ul|l)[A-Z]",
        "str_str": r"\b(?:string|CString|std::string|wxString)\s+str[A-Z]", "str_other": r"\b(?:string|CString|std::string|wxString)\s+(?!str[A-Z])[a-z]\w*",
        "stl_vmap": r"\b(?:vector|std::vector)<[^;()]{1,60}>\s+v[A-Z]|\b(?:map|std::map)<[^;()]{1,80}>\s+map[A-Z]",
        "stl_other": r"\b(?:vector|std::vector)<[^;()]{1,60}>\s+(?!v[A-Z])[a-z]\w*|\b(?:map|std::map)<[^;()]{1,80}>\s+(?!map[A-Z])[a-z]\w*",
        "star_type": r"\b[A-Za-z_]\w*\* [a-zA-Z_]", "star_var": r"\b[A-Za-z_]\w* \*[a-zA-Z_]", "if_sp": r"\b(?:if|for|while) \(", "if_nosp": r"\b(?:if|for|while)\(",
        "allman": r"\)\s*\n[ \t]*\{[ \t]*$", "kr": r"\)[ \t]*\{[ \t]*$", "tab": r"^\t+\S", "sp4": r"^(?:    )+\S", "sp2": r"^  (?:  )*\S(?<!    \S)",
        "std_q": r"\bstd::", "cclass": r"\bclass\s+C[A-Z][a-z]\w*", "class_other": r"\bclass\s+(?!C[A-Z])[A-Z]\w*"}
CRX = {k: re.compile(v, re.M) for k, v in CONV.items()}
CODE_LINE = re.compile(r"(?:[;{}]\s*(?://.*)?$)|^\s*#\s*(?:include|define|if|endif|pragma)\b|^\s*(?:if|for|while|return|else|switch|case|class|struct|template|typedef)\b")


def code_text(body):
    """keep code-looking lines of an unquoted message body (and short brace/blank context)."""
    out = []
    for l in body.split("\n"):
        s = l.rstrip()
        if s.lstrip().startswith((">", "|")): continue
        if CODE_LINE.search(s) and not re.search(r"[a-z]{3,} [a-z]{3,} [a-z]{3,} [a-z]{3,} [a-z]{3,}", s.split("//")[0]): out.append(s)
    return out


def specific(text):
    return {k: n for k, r in SRX.items() if (n := len(r.findall(text)))}


def conv(text):
    return {k: n for k, r in CRX.items() if (n := len(r.findall(text)))}


def spec_score(h):
    return sum(SPECIFIC[k][1] * min(v, 3) for k, v in h.items()), sum(1 for k in h if SPECIFIC[k][1] >= 4)


def conventions(c, lines):
    """Satoshi's 12 conventions -> (matched, testable). A convention is testable only when the author shows enough instances."""
    g = lambda k: c.get(k, 0); res = {}
    def t(name, ok, n): res[name] = (bool(ok) if n else None)
    t("no_m_", g("m_") <= 0.002 * lines, lines >= 100)
    t("f_bools", g("bool_f") > g("bool_b"), g("bool_f") + g("bool_b") >= 2)
    t("lower_bool", g("true") > 3 * g("BOOL"), g("true") + g("BOOL") >= 3)
    t("no_dw_lp", g("dw_lp") <= 0.01 * lines, lines >= 100)
    t("psz_pch", g("psz_pch") >= 1, lines >= 200)
    t("n_ints", g("int_n") > g("int_i"), g("int_n") + g("int_i") >= 3)
    t("str_strings", g("str_str") > g("str_other"), g("str_str") + g("str_other") >= 2)
    t("v_map_stl", g("stl_vmap") > g("stl_other"), g("stl_vmap") + g("stl_other") >= 2)
    t("star_type", g("star_type") >= 0.8 * (g("star_type") + g("star_var")), g("star_type") + g("star_var") >= 5)
    t("if_space", g("if_sp") >= 0.9 * (g("if_sp") + g("if_nosp")), g("if_sp") + g("if_nosp") >= 5)
    t("allman", g("allman") >= 0.8 * (g("allman") + g("kr")), g("allman") + g("kr") >= 4)
    t("spaces4_notabs", g("sp4") > 2 * g("tab") and g("sp4") > g("sp2"), g("sp4") + g("tab") + g("sp2") >= 10)
    m = sum(1 for v in res.values() if v); n = sum(1 for v in res.values() if v is not None)
    return m, n, res
