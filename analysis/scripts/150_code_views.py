"""Obfuscation-robust code-style views (formatter-, naming- and linter-proof), for comparing programmers.

Why: the old 12-convention test (code_idiolect.py) scores brace style, indentation, pointer-star placement, space after `if` (all rewritten by any
formatter; Allman + 4 spaces is simply the Visual Studio default) and Hungarian-style prefixes (dictated by a style guide).  If the author formatted or
linted his code, or followed a guide, those say nothing about him.  This script parses C/C++ with tree-sitter and keeps only what survives:

  robust families (no whitespace, no identifier names anywhere)
    P  production rules          node type -> ordered child types/operators            (i++ vs ++i, several declarators per line, for-init style ...)
    T  tree paths                parent>child and grandparent>parent>child node types  (what nests in what)
    S  statement sequences       bigrams/trigrams of statement kinds inside a block    (early return, declare-then-use, guard clauses ...)
    X  expression/literal habits operator + operand kinds (x == NULL vs !x, 0 == x), cast style, literal classes, printf format specifiers
    V  library preferences       which standard / STL / Win32 names are used (curated list; project identifiers never enter)
    M  function shape            statements, nesting depth, parameters, returns per function (binned)
    C  comment habits            // vs /* */, own-line vs trailing, capitalisation, final period, markers, function-word n-grams of the comment text
  P, T, S exist in two strictness levels:
    1 = formatter- and rename-proof
    2 = additionally linter-proof: braces around single statements, redundant parentheses and const placement are normalised away
  non-robust families, kept only as baselines:  N naming shapes (prefixes, case style, length)   Y layout (whitespace/brace/spacing character n-grams)

Calibration: Google Code Jam 2008-2010 C/C++ (same author, different problems; public dataset github.com/Jur1cek/gcj-dataset).  The query half of every
test author can be rewritten before feature extraction: clang-format with a random base style + InsertBraces + QualifierAlignment + RemoveParentheses,
and every project identifier renamed into another convention.  So the reported accuracy is accuracy under obfuscation.

usage: python 150_code_views.py extract gcj            parse + features for all GCJ documents (plain + obfuscated variant)  -> analysis/cache/codeviews/gcj.npz
       python 150_code_views.py bench                  retrieval benchmark per family set, plain and obfuscated queries (GPU)
       python 150_code_views.py extract dir LABEL DIR  features for a source tree (one profile; unit = file)                -> codeviews/LABEL.npz
Everything heavy is parallel over 15 processes; scoring is on the GPU."""
import csv, glob, hashlib, json, math, os, random, re, subprocess, sys, time, zlib
from collections import Counter, defaultdict
from pathlib import Path
import multiprocessing as mp
import numpy as np

ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "analysis/cache/codeviews"; D = 1 << 14
FAMS = ["P1", "T1", "S1", "P2", "T2", "S2", "X", "V", "M", "C", "N", "Y"]; FI = {f: i for i, f in enumerate(FAMS)}
FUSE = {"robust (P2 T2 S2 X V)": {"productions P2": 1, "tree paths T2": 1, "statement sequences S2": 1, "expressions X": 1, "library V": 1},
        "robust + shape + comments": {"productions P2": 1, "tree paths T2": 1, "statement sequences S2": 1, "expressions X": 1, "library V": 1, "function shape M": 0.5, "comments C": 0.5},
        "robust without library V": {"productions P2": 1, "tree paths T2": 1, "statement sequences S2": 1, "expressions X": 1, "function shape M": 0.5, "comments C": 0.5},
        "layout+naming+robust (no obfuscation assumed)": {"layout Y": 1, "naming N": 1, "productions P2": 1, "tree paths T2": 1, "statement sequences S2": 1, "expressions X": 1, "library V": 1}}
SETS = {"layout Y": ["Y"], "naming N": ["N"], "layout+naming": ["Y", "N"], "robust-1 (formatter/rename-proof)": ["P1", "T1", "S1", "X", "V", "M", "C"],
        "robust-2 (also linter-proof)": ["P2", "T2", "S2", "X", "V", "M", "C"], "robust-2 without comments": ["P2", "T2", "S2", "X", "V", "M"],
        "structure only (P2+T2+S2)": ["P2", "T2", "S2"], "productions P2": ["P2"], "tree paths T2": ["T2"], "statement sequences S2": ["S2"], "expressions X": ["X"], "library V": ["V"], "function shape M": ["M"], "comments C": ["C"]}
LIB = set("""printf sprintf snprintf fprintf scanf sscanf fscanf puts gets fgets fputs putchar getchar fopen fclose fread fwrite fseek ftell fflush freopen stdin stdout stderr
malloc calloc realloc free memcpy memmove memset memcmp strlen strcpy strncpy strcat strncat strcmp strncmp strchr strrchr strstr strtok strdup atoi atol atof strtol strtoul
abs fabs sqrt pow floor ceil exp log sin cos tan rand srand time clock exit abort assert qsort bsearch isdigit isalpha isspace toupper tolower min max swap sort stable_sort
unique reverse find find_if count count_if lower_bound upper_bound binary_search next_permutation accumulate fill copy transform for_each make_pair pair first second
vector string map set multiset multimap list deque queue stack priority_queue bitset hash_map unordered_map unordered_set iterator const_iterator reverse_iterator
begin end rbegin rend size empty clear push_back pop_back push_front pop_front push pop top front back insert erase resize reserve length substr c_str append at
cin cout cerr endl istream ostream ifstream ofstream stringstream istringstream ostringstream getline ios sync_with_stdio setprecision fixed std boost
NULL nullptr TRUE FALSE BOOL DWORD WORD BYTE HANDLE HWND LPCSTR LPSTR LPCTSTR CString size_t int64 uint64 __int64 int64_t uint64_t int32_t uint32_t uint8_t uint16_t
new delete sizeof static_cast dynamic_cast const_cast reinterpret_cast typeid this main argc argv INT_MAX INT_MIN EOF RAND_MAX
foreach BOOST_FOREACH shared_ptr auto_ptr scoped_ptr bind function tuple array lexical_cast runtime_error exception what throw try catch
CreateThread CloseHandle Sleep GetLastError GetTickCount MessageBox EnterCriticalSection LeaveCriticalSection WaitForSingleObject CreateFile ReadFile WriteFile
socket connect bind listen accept send recv closesocket select htons htonl ntohs ntohl inet_addr gethostbyname WSAStartup WSAGetLastError pthread_create pthread_mutex_lock
wxString wxT wxMessageBox wxWindow wxFrame wxDialog _T TEXT L""".split())
FW = None
def fw():
    global FW
    if FW is None:
        for p in ("/dev/shm/sat_views/vocab500.json", "/mnt/usb/satoshis_data/claude_ml/views_v5/vocab500.json"):
            if os.path.exists(p): FW = set(json.load(open(p))); break
        else: FW = set("the a an of to in is it that this for and or not if we you be are was with on as by at from but so then when which what there here can will would should could may might must do does did have has had no yes all any some more most only also just than too very".split())
    return FW

_P = None
def parser():
    global _P
    if _P is None:
        from tree_sitter import Language, Parser
        import tree_sitter_cpp
        _P = Parser(Language(tree_sitter_cpp.language()))
    return _P

PUNCT = {"(", ")", "{", "}", ";", ",", "[", "]"}
BODY_PARENTS = {"if_statement", "for_statement", "while_statement", "do_statement", "else_clause", "for_range_loop"}
BLOCKS = {"compound_statement", "translation_unit", "declaration_list", "field_declaration_list", "case_statement"}
def bin_(n, edges=(0, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89)):
    for i, e in enumerate(edges):
        if n <= e: return i
    return len(edges)
def numclass(t):
    s = t.lower().replace("'", ""); suf = re.search(r"[ulf]+$", s) if not s.startswith("0x") else re.search(r"[ul]+$", s); sf = suf.group(0) if suf else ""; core = s[:len(s) - len(sf)] if sf else s
    if core.startswith("0x"): return "hex" + sf
    if "." in core or ("e" in core and not core.startswith("0x")): return "float" + sf
    try: v = int(core, 8) if (len(core) > 1 and core[0] == "0") else int(core)
    except Exception: return "num" + sf
    if v <= 2: return str(v) + sf
    if v <= 16: return "small" + sf
    if v & (v - 1) == 0: return "pow2" + sf
    if str(v).strip("0") in ("1", "") and v >= 10: return "pow10" + sf
    return ("mid" if v < 1000 else "big") + sf
def kind(n):
    t = n.type
    if t == "identifier": x = n.text; return "NULL" if x == b"NULL" else ("TF" if x in (b"TRUE", b"FALSE") else "id")
    if t == "number_literal": return "n" + numclass(n.text.decode("latin-1"))
    return {"string_literal": "str", "char_literal": "chr", "true": "tf", "false": "tf", "null": "null", "nullptr": "null", "call_expression": "call", "field_expression": "fld", "subscript_expression": "sub",
            "pointer_expression": "ptr", "unary_expression": "un", "binary_expression": "bin", "parenthesized_expression": "par", "cast_expression": "cast", "sizeof_expression": "sizeof"}.get(t, "o")
def shape(name):
    s = name
    if s.isupper() and len(s) > 1: c = "UPPER"
    elif "_" in s.strip("_"): c = "snake" if s.islower() else "Mixed_snake"
    elif s.islower(): c = "lower"
    elif s[0].isupper(): c = "Pascal"
    else: c = "camel"
    m = re.match(r"^(m_|_+|[a-z]{1,3}(?=[A-Z]))", s); return c, (m.group(1) if m else "-"), bin_(len(s), (1, 2, 3, 5, 8, 12, 18, 26))


def features(src):
    """one source text -> {family: Counter of feature strings}"""
    if isinstance(src, str): src = src.encode("utf-8", "replace")
    tree = parser().parse(src); F = {f: Counter() for f in FAMS}; root = tree.root_node; lines_with_code = set()
    def eff(node, strict):
        out = []
        for c in node.children:
            t = c.type
            if t == "comment" or t in PUNCT: continue
            if strict:
                if t == "parenthesized_expression":
                    out += [x for x in eff(c, strict)]; continue
                if t == "type_qualifier": continue
                if t == "compound_statement" and node.type in BODY_PARENTS:
                    inner = [x for x in c.children if x.is_named and x.type != "comment"]
                    if len(inner) == 1: out.append(inner[0]); continue
            out.append(c)
        return out
    def desc(c):
        t = c.type
        if t == "primitive_type": return c.text.decode("latin-1")
        if t == "number_literal": return "num"
        return t
    def sdesc(c):
        t = c.type
        if t == "expression_statement":
            k = [x for x in c.children if x.is_named]; return "expr:" + (k[0].type if k else "empty")
        if t == "declaration":
            nd = sum(1 for x in c.children if x.type in ("init_declarator", "identifier", "pointer_declarator", "array_declarator", "reference_declarator", "function_declarator")); return "decl" + (":init" if any(x.type == "init_declarator" for x in c.children) else "") + (":multi" if nd > 1 else "")
        if t == "if_statement": return "if" + (":else" if any(x.type == "else_clause" for x in c.children) else "")
        if t == "return_statement":
            k = [x for x in c.children if x.is_named]; return "return:" + (kind(k[0]) if k else "void")
        return t
    for strict, sfx in ((False, "1"), (True, "2")):
        P, T, S = F["P" + sfx], F["T" + sfx], F["S" + sfx]; stack = [(root, "", "")]
        while stack:
            node, pt, gt = stack.pop(); t = node.type
            if not node.is_named or t == "comment": continue
            ch = eff(node, strict)
            if ch:
                P[t + ">" + ",".join(desc(c) for c in ch[:8])] += 1
                if strict and any(c.type == "type_qualifier" for c in node.children): P[t + ":qualified"] += 1
            if pt:
                T[pt + ">" + t] += 1
                if gt: T[gt + ">" + pt + ">" + t] += 1
            if t in BLOCKS:
                seq = ["^"] + [sdesc(c) for c in ch if c.is_named and not c.type.startswith("preproc_include")][:300] + ["$"]
                for i in range(len(seq) - 1): S[seq[i] + "|" + seq[i + 1]] += 1
                for i in range(len(seq) - 2): S[seq[i] + "|" + seq[i + 1] + "|" + seq[i + 2]] += 1
            for c in ch:
                if c.is_named: stack.append((c, t, pt))
    # ---- X, V, M, C, N in one pass over the raw tree
    X, V, M, C, N = F["X"], F["V"], F["M"], F["C"], F["N"]; stack = [(root, None)]; ncom = 0; nfun = 0; W = fw()
    while stack:
        node, par = stack.pop(); t = node.type
        if t == "comment":
            ncom += 1; txt = node.text.decode("utf-8", "replace"); line = txt.startswith("//"); body = txt.lstrip("/").lstrip("*").strip() if line else txt[2:-2].strip()
            C["kind:" + ("line" if line else "block")] += 1; C["slashes:" + str(min(len(txt) - len(txt.lstrip("/")), 5))] += 1
            C["trailing" if node.start_point[0] in lines_with_code or (node.prev_sibling is not None and node.prev_sibling.end_point[0] == node.start_point[0]) else "ownline"] += 1
            if body:
                C["first:" + ("up" if body[0].isupper() else "low" if body[0].islower() else "other")] += 1; C["end:" + (body[-1] if body[-1] in ".!?:;)" else "none")] += 1
                C["space_after:" + str(txt[2:3] == " ")] += 1; C["len:" + str(bin_(len(body.split())))] += 1
                if re.search(r"(?i)\b(todo|fixme|xxx|hack|debug|note|bug|temp)\b", body): C["marker:" + re.search(r"(?i)\b(todo|fixme|xxx|hack|debug|note|bug|temp)\b", body).group(1).lower()] += 1
                if re.search(r"[;{}]\s*$", body) or re.match(r"\s*(if|for|while|return|printf|int|//)\b", body): C["commented_code"] += 1
                else:
                    ws = ["^"] + [w if w in W else "w" for w in re.findall(r"[a-z']+", body.lower())][:40] + ["$"]
                    for i in range(len(ws) - 1): C["w:" + ws[i] + " " + ws[i + 1]] += 1
                    for w in ws[1:-1]:
                        if w != "w": C["w:" + w] += 1
            continue
        if t == "binary_expression":
            ch = node.children
            if len(ch) >= 3: X["bin:" + ch[1].type + ":" + kind(ch[0]) + ":" + kind(ch[2])] += 1; X["binop:" + ch[1].type] += 1
        elif t == "unary_expression" and node.children: X["un:" + node.children[0].type + ":" + kind(node.children[-1])] += 1
        elif t == "update_expression" and node.children:
            pre = not node.children[0].is_named; X["upd:" + ("pre" if pre else "post") + ":" + (node.children[0].type if pre else node.children[-1].type) + ":" + (par.type if par is not None else "")] += 1
        elif t == "assignment_expression" and len(node.children) >= 3: X["asg:" + node.children[1].type + ":" + kind(node.children[2])] += 1
        elif t == "cast_expression": X["cast:c"] += 1
        elif t == "call_expression" and node.children:
            f0 = node.children[0]; args = node.children[-1]; X["call:" + f0.type + ":" + str(min(sum(1 for a in args.children if a.is_named), 6))] += 1
            if f0.type == "identifier" and f0.text.decode("latin-1") in LIB: V["call:" + f0.text.decode("latin-1")] += 1
        elif t == "number_literal": X["lit:" + numclass(node.text.decode("latin-1"))] += 1
        elif t == "string_literal":
            s = node.text.decode("utf-8", "replace"); X["str:" + ("nl" if s.endswith('\\n"') else "plain")] += 1
            for m in re.findall(r"%[-+ 0#]*\d*(?:\.\d+)?(?:hh|h|ll|l|L|I64|z)?[diuoxXfFeEgGcsp]", s): X["fmt:" + re.sub(r"\d+", "9", m)] += 1
        elif t in ("conditional_expression", "sizeof_expression", "lambda_expression", "new_expression", "delete_expression", "throw_statement", "try_statement", "goto_statement", "continue_statement", "break_statement",
                   "do_statement", "switch_statement", "for_range_loop", "template_declaration", "namespace_definition", "using_declaration", "preproc_def", "preproc_function_def", "preproc_ifdef", "preproc_if",
                   "enum_specifier", "union_specifier", "struct_specifier", "class_specifier", "type_definition", "static_assert_declaration", "field_initializer_list", "operator_cast", "friend_declaration"): X["has:" + t] += 1
        elif t == "field_expression" and len(node.children) >= 2: X["fld:" + node.children[1].type] += 1
        elif t == "pointer_expression" and node.children: X["ptr:" + node.children[0].type] += 1
        elif t == "for_statement":
            ini = [c for c in node.children if c.is_named]; X["for:init:" + (ini[0].type if ini else "none")] += 1
        elif t == "while_statement":
            cc = [c for c in node.children if c.type == "condition_clause"]; k = [x for x in cc[0].children if x.is_named] if cc else []; X["while:" + (kind(k[0]) if k else "o")] += 1
        elif t == "function_definition":
            nfun += 1; nst = 0; depth = 0; nret = 0; st2 = [(node, 0)]
            while st2:
                n2, d2 = st2.pop(); tt = n2.type
                if tt.endswith("_statement") or tt == "declaration": nst += 1
                if tt == "return_statement": nret += 1
                dd = d2 + (1 if tt in ("if_statement", "for_statement", "while_statement", "do_statement", "switch_statement", "for_range_loop") else 0); depth = max(depth, dd)
                for c in n2.children:
                    if c.is_named: st2.append((c, dd))
            pl = [c for c in node.children if c.type == "function_declarator"]; npar = sum(1 for c in (pl[0].children[-1].children if pl and pl[0].children else []) if c.type in ("parameter_declaration", "optional_parameter_declaration")) if pl else 0
            M["stmts:" + str(bin_(nst))] += 1; M["depth:" + str(min(depth, 7))] += 1; M["params:" + str(min(npar, 7))] += 1; M["returns:" + str(min(nret, 5))] += 1; M["stmts_depth:" + str(bin_(nst)) + ":" + str(min(depth, 5))] += 1
        if t in ("identifier", "type_identifier", "field_identifier", "namespace_identifier"):
            s = node.text.decode("latin-1")
            if not s: pass                                                # zero-length identifier inserted by error recovery
            elif s in LIB: V["id:" + s] += 1
            elif par is not None:
                c, pfx, ln = shape(s); role = {"function_declarator": "func", "init_declarator": "var", "declaration": "var", "parameter_declaration": "param", "field_declaration": "field", "preproc_def": "macro", "preproc_function_def": "macro",
                                                 "class_specifier": "type", "struct_specifier": "type", "type_definition": "type"}.get(par.type, "use")
                N["case:" + role + ":" + c] += 1; N["pfx:" + role + ":" + pfx] += 1; N["len:" + role + ":" + str(ln)] += 1
        if not node.children and t != "comment": lines_with_code.add(node.start_point[0])
        for c in reversed(node.children): stack.append((c, node))
    M["functions:" + str(bin_(nfun))] += 1; C["density:" + str(bin_(int(100 * ncom / max(len(lines_with_code), 1)), (0, 1, 2, 4, 7, 11, 16, 25, 40, 60)))] += 1
    # ---- Y layout: character-class 4-grams of the raw text (letters -> a, digits -> 0, everything else kept)
    txt = re.sub(r"[A-Za-z_]+", "a", re.sub(r"\d+", "0", re.sub(r'"(?:\\.|[^"\\])*"', '"', src.decode("latin-1")))); Y = F["Y"]
    for i in range(0, max(len(txt) - 3, 0)): Y[txt[i:i + 4]] += 1
    return F


def pack(F):
    out = {}
    for f, c in F.items():
        if not c: out[f] = (np.zeros(0, np.uint16), np.zeros(0, np.uint16)); continue
        h = np.fromiter((zlib.crc32(k.encode("utf-8", "replace")) % D for k in c), np.int64, len(c)); v = np.fromiter(c.values(), np.int64, len(c)); u, inv = np.unique(h, return_inverse=True)
        out[f] = (u.astype(np.uint16), np.minimum(np.bincount(inv, weights=v), 65535).astype(np.uint16))
    return out


STYLES = ["LLVM", "Google", "Mozilla", "WebKit", "Microsoft", "GNU", "Chromium"]
KEYW = set("if else for while do switch case default break continue return goto int long short char float double void unsigned signed bool const static struct class union enum typedef sizeof namespace using template typename public private protected virtual inline extern volatile register auto true false operator friend explicit mutable".split())
def obfuscate(src, seed):
    """what a determined author could do with tools: rename every project identifier into another convention, then reformat with a random style and let the
    formatter insert braces, move const and strip parentheses around return values"""
    rnd = random.Random(seed); b = src.encode("utf-8", "replace"); tree = parser().parse(b); spans = []; stack = [tree.root_node]
    while stack:
        n = stack.pop()
        if n.type in ("identifier", "type_identifier", "field_identifier") and not n.children:
            s = n.text.decode("latin-1")
            if s not in LIB and s not in KEYW and s != "main" and not (s.isupper() and len(s) > 2): spans.append((n.start_byte, n.end_byte, s))
        stack += n.children
    conv = rnd.choice(["snake", "camel", "pascal"]); mp_ = {}
    def ren(s):
        if s not in mp_:
            core = re.sub(r"^(m_|_+|[a-z]{1,3}(?=[A-Z]))", "", s) or s; parts = [p.lower() for p in re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+", core)] or [core.lower()]
            n_ = "_".join(parts) if conv == "snake" else parts[0] + "".join(p.capitalize() for p in parts[1:]) if conv == "camel" else "".join(p.capitalize() for p in parts)
            if n_ in KEYW or n_ in LIB or n_ in mp_.values() or not re.match(r"[A-Za-z_]", n_): n_ = n_ + "_" + str(len(mp_))
            mp_[s] = n_
        return mp_[s]
    out = bytearray(b)
    for a, e, s in sorted(spans, reverse=True): out[a:e] = ren(s).encode()
    style = "{BasedOnStyle: %s, InsertBraces: true, QualifierAlignment: %s, RemoveParentheses: ReturnStatement, SortIncludes: true, PointerAlignment: %s, UseTab: %s, IndentWidth: %d, ColumnLimit: %d}" % (
        rnd.choice(STYLES), rnd.choice(["Left", "Right"]), rnd.choice(["Left", "Right", "Middle"]), rnd.choice(["Never", "Always"]), rnd.choice([2, 3, 4, 8]), rnd.choice([80, 100, 120, 0]))
    try: r = subprocess.run(["clang-format", "--assume-filename=a.cpp", "-style=" + style], input=bytes(out), capture_output=True, timeout=20); return r.stdout.decode("utf-8", "replace") if r.returncode == 0 and r.stdout else bytes(out).decode("utf-8", "replace")
    except Exception: return bytes(out).decode("utf-8", "replace")


def human_attack(src, seed):
    """structural disguise modelled on what programmers actually changed when hiding their style (Simko, Zettlemoyer, Kohno, PoPETs 2018: variable names,
    libraries imported, macros added or removed, declaration placement, equivalent API calls) and on the transformations of Quiring et al. 2019.
    Applied BEFORE the rename + reformat of obfuscate(), so the result is what a careful author would hand over.  Every binary choice gets a random
    target per document; edits that would need type information are left out.  Semantics are kept where cheap, but the test is about style, not running code."""
    rnd = random.Random(seed ^ 0x5A17); t = src.replace("\r\n", "\n")
    # 1. macros and typedefs: expand simple ones and drop the definitions (the GCJ "template" header goes away)
    defs = {}; keep = []
    for line in t.split("\n"):
        m = re.match(r"\s*#\s*define\s+(\w+)\(([^)]*)\)\s+(.+)$", line); m2 = re.match(r"\s*#\s*define\s+(\w+)\s+(.+)$", line); m3 = re.match(r"\s*typedef\s+([\w:<>, ]+?)\s+(\w+)\s*;\s*$", line)
        if m: defs[m.group(1)] = ([a.strip() for a in m.group(2).split(",") if a.strip()], m.group(3)); continue
        if m2 and not m2.group(1).startswith("_"): defs[m2.group(1)] = (None, m2.group(2)); continue
        if m3: defs[m3.group(2)] = (None, m3.group(1)); continue
        if re.match(r"\s*#\s*include|\s*using\s+namespace", line): continue
        keep.append(line)
    t = "\n".join(keep)
    for _ in range(3):
        for name, (args, body) in defs.items():
            if args is None: t = re.sub(r"\b%s\b" % re.escape(name), body, t); continue
            out = []; i = 0
            for m in re.finditer(r"\b%s\s*\(" % re.escape(name), t):
                if m.start() < i: continue
                j = m.end(); depth = 1; cur = []; parts = []
                while j < len(t) and depth:
                    c = t[j]
                    if c == "(": depth += 1
                    elif c == ")": depth -= 1
                    if depth == 1 and c == ",": parts.append("".join(cur)); cur = []
                    elif depth: cur.append(c)
                    j += 1
                parts.append("".join(cur)); b = body
                for a, v in zip(args, parts): b = re.sub(r"\b%s\b" % re.escape(a), v.strip(), b)
                out.append(t[i:m.start()]); out.append(b); i = j
            out.append(t[i:]); t = "".join(out)
    hdr = rnd.choice([["#include <cstdio>", "#include <cstring>", "#include <algorithm>"], ["#include <iostream>", "#include <vector>", "#include <string>", "using namespace std;"], ["#include <bits/stdc++.h>", "using namespace std;"], ["#include <stdio.h>", "#include <stdlib.h>", "#include <math.h>"]])
    t = "\n".join(hdr) + "\n" + t
    # 2. increments: pick post or pre for the whole document
    if rnd.random() < 0.5: t = re.sub(r"(?<![\w+])\+\+(\w+)\b", r"\1++", t)
    else: t = re.sub(r"\b(\w+)\+\+(?!\+)", r"++\1", t)
    if rnd.random() < 0.5: t = re.sub(r"(?m)^(\s*)(?:\+\+(\w+)|(\w+)\+\+)\s*;", lambda m: f"{m.group(1)}{m.group(2) or m.group(3)} += 1;", t)
    # 3. zero / null tests: pick one spelling for the document
    if rnd.random() < 0.5:
        t = re.sub(r"\(\s*(\w+)\s*==\s*(?:0|NULL|nullptr)\s*\)", r"(!\1)", t); t = re.sub(r"\(\s*(\w+)\s*!=\s*(?:0|NULL|nullptr)\s*\)", r"(\1)", t)
    else:
        t = re.sub(r"\(\s*!\s*(\w+)\s*\)", r"(\1 == 0)", t)
    # 4. compound assignment, both directions
    if rnd.random() < 0.5: t = re.sub(r"\b(\w+)\s*=\s*\1\s*([-+*/%])\s*([^;]+);", r"\1 \2= \3;", t)
    else: t = re.sub(r"\b(\w+)\s*([-+*/%])=\s*([^;]+);", r"\1 = \1 \2 (\3);", t)
    # 5. several declarators in one statement -> one declaration each (or the reverse is not attempted: needs types)
    if rnd.random() < 0.7:
        def split(m):
            ty, rest = m.group(1), m.group(2); parts = [p.strip() for p in rest.split(",")]
            return "; ".join(f"{ty} {p}" for p in parts) + ";"
        t = re.sub(r"\b((?:unsigned\s+|long\s+|const\s+)*(?:int|long|double|float|char|bool|short|size_t|ll|string))\s+((?:\w+(?:\s*=\s*[\w.\-]+)?\s*,\s*)+\w+(?:\s*=\s*[\w.\-]+)?)\s*;", split, t)
    # 6. for -> while for simple loops whose body has no continue
    if rnd.random() < 0.5:
        out = []; i = 0
        for m in re.finditer(r"\bfor\s*\(([^;()]*);([^;()]*);([^;()]*)\)\s*\{", t):
            if m.start() < i: continue
            j = m.end(); depth = 1
            while j < len(t) and depth:
                depth += (t[j] == "{") - (t[j] == "}"); j += 1
            body = t[m.end():j - 1]
            if "continue" in body or not m.group(1).strip(): continue
            out.append(t[i:m.start()]); out.append("{ %s; while (%s) {%s %s; } }" % (m.group(1).strip(), m.group(2).strip() or "1", body, m.group(3).strip())); i = j
        out.append(t[i:]); t = "".join(out)
    # 7. I/O: choose C or C++ streams for simple whole-line reads
    if rnd.random() < 0.5: t = re.sub(r"(?m)^(\s*)(?:std::)?cin\s*>>\s*(\w+)\s*;", r'\1scanf("%d", &\2);', t)
    else: t = re.sub(r'(?m)^(\s*)scanf\s*\(\s*"%d"\s*,\s*&(\w+)\s*\)\s*;', r"\1cin >> \2;", t)
    return t


def work(batch):
    res = []
    for key, text, variant in batch:
        try:
            if len(text) > 400_000: continue
            res.append((key, 0, pack(features(text))))
            if variant:
                sd = zlib.crc32(repr(key).encode()); q = human_attack(text, sd) if os.environ.get("ATTACK") else text   # ATTACK=1: structural human-style disguise before rename + reformat
                res.append((key, 1, pack(features(obfuscate(q, sd)))))
        except Exception as e: pass
    return res


def gcj_docs():
    """one document per (author, problem): the last submitted solution, so the two halves of an author never share a file"""
    csv.field_size_limit(10 ** 9); best = {}
    for f in sorted(glob.glob(str(ROOT / "corpus/code_population/gcj/gcj20*.csv"))):
        for r in csv.DictReader(open(f, newline="", errors="replace")):
            ext = r["file"].rsplit(".", 1)[-1].lower() if "." in r["file"] else ""
            if ext not in ("cpp", "cc", "c", "cxx") or len(r["flines"]) < 300: continue
            k = (r["username"], r["year"] + ":" + r["task"]); s = int(r["solution"] or 0)
            if k not in best or s >= best[k][0]: best[k] = (s, r["flines"])
    na = Counter(a for a, _ in best); return [((a, t), v[1]) for (a, t), v in best.items() if na[a] >= 8]


def store_part(args):
    """code lines of every author-era slot of one text-store part (Usenet / list posts): the pre-2009 population of people who posted C/C++"""
    f, venue, minlines = args; import pyarrow.parquet as pq, gzip as gz
    sys.path.insert(0, str(Path(__file__).parent)); import code_idiolect as ci
    out = []
    for r in pq.read_table(f, columns=["author", "era", "docs"]).to_pylist():
        d = r["docs"]; d = json.loads(gz.decompress(d)) if isinstance(d, bytes) else d; lines = []
        for x in (d if isinstance(d, list) else [str(d)]):
            cl = ci.code_text(x)
            if len(cl) >= 3: lines += cl + [""]
        n = sum(1 for l in lines if l.strip())
        if n >= minlines and sum(1 for l in lines if re.search(r"[;{}]\s*$", l)) >= 0.5 * n:
            try: out.append(((venue + "|" + r["author"], int(r["era"]), n), pack(features("\n".join(lines)))))
            except Exception: pass
    return out


def extract_store(label, venues, minlines=60):
    OUT.mkdir(parents=True, exist_ok=True); t0 = time.time(); jobs = [(f, v, minlines) for v in venues for f in sorted(glob.glob(f"/mnt/usb/satoshis_data/claude_ml/store/{v}/part-*.parquet"))]
    keys = []; rows = {f: [] for f in FAMS}; cols = {f: [] for f in FAMS}; vals = {f: [] for f in FAMS}
    with mp.Pool(int(os.environ.get("NPROC", "8"))) as pool:
        for res in pool.imap_unordered(store_part, jobs):
            for key, pk in res:
                i = len(keys); keys.append(key)
                for f in FAMS:
                    idx, cnt = pk[f]; rows[f].append(np.full(len(idx), i, np.int32)); cols[f].append(idx); vals[f].append(cnt)
    sv = {"keys": np.array([json.dumps(k) for k in keys]), "variant": np.zeros(len(keys), np.int8)}
    for f in FAMS: sv["r_" + f] = np.concatenate(rows[f]) if rows[f] else np.zeros(0, np.int32); sv["c_" + f] = np.concatenate(cols[f]) if cols[f] else np.zeros(0, np.uint16); sv["v_" + f] = np.concatenate(vals[f]) if vals[f] else np.zeros(0, np.uint16)
    np.savez(OUT / f"{label}.npz", **sv); print(f"{label}: {len(keys)} author-era code profiles (>= {minlines} code lines) from {len(jobs)} parts in {time.time() - t0:.0f}s", flush=True)


def extract(label, docs, variant_fn):
    OUT.mkdir(parents=True, exist_ok=True); t0 = time.time(); jobs = [(k, t, variant_fn(k)) for k, t in docs]; batches = [jobs[i:i + 40] for i in range(0, len(jobs), 40)]
    keys = []; var = []; rows = {f: [] for f in FAMS}; cols = {f: [] for f in FAMS}; vals = {f: [] for f in FAMS}
    with mp.Pool(15) as pool:
        for res in pool.imap_unordered(work, batches, chunksize=2):
            for key, v, pk in res:
                i = len(keys); keys.append(key); var.append(v)
                for f in FAMS:
                    idx, cnt = pk[f]; rows[f].append(np.full(len(idx), i, np.int32)); cols[f].append(idx); vals[f].append(cnt)
    sv = {"keys": np.array([json.dumps(k) for k in keys]), "variant": np.array(var, np.int8)}
    for f in FAMS: sv["r_" + f] = np.concatenate(rows[f]) if rows[f] else np.zeros(0, np.int32); sv["c_" + f] = np.concatenate(cols[f]) if cols[f] else np.zeros(0, np.uint16); sv["v_" + f] = np.concatenate(vals[f]) if vals[f] else np.zeros(0, np.uint16)
    np.savez(OUT / f"{label}.npz", **sv); print(f"{label}: {len(docs)} documents -> {len(keys)} feature rows in {time.time() - t0:.0f}s", flush=True)


def load(label):
    import torch
    z = np.load(OUT / f"{label}.npz"); keys = [tuple(json.loads(k)) for k in z["keys"]]; n = len(keys); M = {}
    for f in FAMS: M[f] = torch.sparse_coo_tensor(np.stack([z["r_" + f].astype(np.int64), z["c_" + f].astype(np.int64)]), z["v_" + f].astype(np.float32), (n, D)).coalesce()
    return keys, z["variant"], M


def bench():
    import torch
    dev = "cuda" if torch.cuda.is_available() and torch.cuda.mem_get_info()[0] > 2.5e9 else "cpu"; print("device", dev, flush=True)
    keys, variant, M = load(os.environ.get("GCJLABEL", "gcj")); auth = sorted({k[0] for k in keys}); ai = {a: i for i, a in enumerate(auth)}; A = len(auth)
    half = np.array([zlib.crc32((k[0] + "|" + k[1]).encode()) & 1 for k in keys]); a_of = np.array([ai[k[0]] for k in keys]); split = np.array([zlib.crc32(a.encode()) % 10 for a in auth])   # authors: 0-6 train, 7-9 test
    test = np.flatnonzero(split >= 7); train = np.flatnonzero(split < 7); print(f"authors {A} (train {len(train)}, test {len(test)}) | documents {int((variant == 0).sum())} | obfuscated query copies {int((variant == 1).sum())}", flush=True)
    def profiles(fam, mask):
        """sum the document rows of every author under mask -> (A, D) dense, then Hellinger"""
        idx = torch.from_numpy(np.flatnonzero(mask)); sel = torch.zeros(len(keys), dtype=torch.bool); sel[idx] = True
        m = M[fam]; r, c = m.indices(); keep = sel[r]; P = torch.zeros(A, D, device=dev); P.index_put_((torch.from_numpy(a_of)[r[keep]].to(dev), c[keep].to(dev)), m.values()[keep].to(dev), accumulate=True)
        return torch.sqrt(P / P.sum(1, keepdim=True).clamp(min=1))
    res = {}; keep = {}
    for name, fams in SETS.items():
        QA = []; QO = []; PB = []
        for f in fams:
            a0 = profiles(f, (variant == 0) & (half == 0)); a1 = profiles(f, (variant == 1) & (half == 0)); b0 = profiles(f, (variant == 0) & (half == 1))
            tr = torch.from_numpy(train).to(dev); mu = torch.cat([a0[tr], b0[tr]]).mean(0); within = ((a0[tr] - b0[tr]) ** 2).mean(0) / 2; between = ((a0[tr] + b0[tr]) / 2).var(0)
            top = torch.argsort(between / (within + 1e-9) * (between > 1e-10), descending=True)[:3000]; sd = torch.sqrt(within[top] + 1e-8)
            for L, x in ((QA, a0), (QO, a1), (PB, b0)): L.append((x[:, top] - mu[top]) / sd / math.sqrt(len(top)))
        qa, qo, pb = torch.cat(QA, 1), torch.cat(QO, 1), torch.cat(PB, 1); tr = torch.from_numpy(train).to(dev)
        # LDA on train authors (two halves each): whiten by the within-author scatter in a PCA subspace
        Xtr = torch.cat([qa[tr], pb[tr]]); U, Sg, Vh = torch.linalg.svd(Xtr - Xtr.mean(0), full_matrices=False); k = min(400, Vh.shape[0]); Pm = Vh[:k].T
        ya, yb = qa[tr] @ Pm, pb[tr] @ Pm; Wc = ((ya - yb).T @ (ya - yb)) / (2 * len(tr)) + 1e-4 * torch.eye(k, device=dev); Bc = torch.cov(((ya + yb) / 2).T)
        Lc = torch.linalg.cholesky(Wc); Li = torch.linalg.inv(Lc); ev, Ub = torch.linalg.eigh(Li @ Bc @ Li.T); P2 = Li.T @ Ub[:, torch.argsort(ev, descending=True)[:min(200, k)]]
        proj = lambda x: torch.nn.functional.normalize(x @ Pm @ P2, dim=1)
        te = torch.from_numpy(test).to(dev); pool = proj(pb); out = {}; keep[name] = {}
        for lab, q in (("plain", qa), ("obfuscated", qo)):
            S = proj(q)[te] @ pool.T; keep[name][lab] = (S - S.mean(1, keepdim=True)) / S.std(1, keepdim=True); own = S[torch.arange(len(te)), te]; r = (S > own[:, None]).sum(1) + 1
            out[lab] = (float((r <= 1).float().mean()), float((r <= 10).float().mean()), int(r.median()))
        res[name] = out; print(f"{name:38s} plain: top-1 {out['plain'][0] * 100:5.1f} % top-10 {out['plain'][1] * 100:5.1f} % | obfuscated query: top-1 {out['obfuscated'][0] * 100:5.1f} % top-10 {out['obfuscated'][1] * 100:5.1f} % (median rank {out['obfuscated'][2]}) | pool {A}", flush=True)
    # ---- score-level fusion: every family gets its own discriminant space; the per-query z-scored similarity matrices are added
    te = torch.from_numpy(test).to(dev)
    for name, parts in FUSE.items():
        out = {}
        for lab in ("plain", "obfuscated"):
            S = sum(w * keep[p][lab] for p, w in parts.items()); own = S[torch.arange(len(te)), te]; r = (S > own[:, None]).sum(1) + 1; S2 = S.clone(); S2[torch.arange(len(te)), te] = -1e9
            out[lab] = (float((r <= 1).float().mean()), float((r <= 10).float().mean()), int(r.median()), float(((r <= 1) & (own > S2.max(1).values + 1.0)).float().mean()))
        res["FUSION " + name] = out; print(f"FUSION {name:31s} plain: top-1 {out['plain'][0] * 100:5.1f} % top-10 {out['plain'][1] * 100:5.1f} % | obfuscated query: top-1 {out['obfuscated'][0] * 100:5.1f} % top-10 {out['obfuscated'][1] * 100:5.1f} % (median rank {out['obfuscated'][2]})", flush=True)
    (ROOT / "analysis/results/code_views").mkdir(parents=True, exist_ok=True); json.dump(res, open(ROOT / f"analysis/results/code_views/bench_{os.environ.get('GCJLABEL', 'gcj')}.json", "w"), indent=1)


ROBUST = {"P2": 1.0, "T2": 1.0, "S2": 1.0, "X": 1.0, "V": 1.0, "M": 0.5}
if os.environ.get("FAMSET"): ROBUST = {f: 1.0 for f in os.environ["FAMSET"].split(",")}        # e.g. FAMSET=P2,T2,S2,X  (no library names: removes the "same platform" effect)
def rank(pop_label, named_labels):
    """pre-2009 population of posted code (author-era profiles) + named code bases.  Per robust family: Hellinger -> F-ratio selection -> LDA trained on authors with
    code in two periods -> cosine; families fused by per-query z-scores.  Prints the in-genre benchmark, each named profile's top matches and an empirical null."""
    import torch
    dev = "cuda" if torch.cuda.is_available() and torch.cuda.mem_get_info()[0] > 2.5e9 else "cpu"
    keys, _, M = load(pop_label); n0 = len(keys); auth = np.array([k[0] for k in keys]); era = np.array([k[1] for k in keys]); nl = np.array([k[2] for k in keys])
    named = []; NM = {f: [] for f in ROBUST}
    for lab in named_labels:                                         # a named code base = one profile (all its files summed)
        k2, _, M2 = load(lab); named.append(lab)
        for f in ROBUST: NM[f].append(torch.sparse.sum(M2[f], 0).to_dense())
    by = defaultdict(list)
    for i, a in enumerate(auth): by[a].append(i)
    split = {a: zlib.crc32(a.encode()) % 10 for a in by}; pairs = [(max(r, key=lambda i: era[i]), min(r, key=lambda i: era[i])) for a, r in by.items() if len(r) >= 2]
    trp = [(q, t) for q, t in pairs if split[auth[q]] < 7]; tep = [(q, t) for q, t in pairs if split[auth[q]] >= 7]
    print(f"population {pop_label}: {n0} author-era code profiles, {len(by)} authors | authors with code in two periods: train {len(trp)}, test {len(tep)} | device {dev}", flush=True)
    Z = {}; ZN = {}
    for f in ROBUST:
        X = torch.sqrt(torch.nn.functional.normalize(M[f].to_dense().to(dev), p=1, dim=1)); XN = torch.sqrt(torch.nn.functional.normalize(torch.stack(NM[f]).to(dev), p=1, dim=1)) if named else None
        qa = X[[q for q, _ in trp]]; pb = X[[t for _, t in trp]]; mu = X.mean(0); within = ((qa - pb) ** 2).mean(0) / 2; between = ((qa + pb) / 2).var(0)
        top = torch.argsort(between / (within + 1e-9) * (between > 1e-10), descending=True)[:3000]; sd = torch.sqrt(within[top] + 1e-8); nrm = lambda x: (x[:, top] - mu[top]) / sd / math.sqrt(len(top))
        Xs = nrm(X); ya0, yb0 = Xs[[q for q, _ in trp]], Xs[[t for _, t in trp]]; U, Sg, Vh = torch.linalg.svd(torch.cat([ya0, yb0]) - torch.cat([ya0, yb0]).mean(0), full_matrices=False); k = min(300, Vh.shape[0]); Pm = Vh[:k].T
        ya, yb = ya0 @ Pm, yb0 @ Pm; Wc = ((ya - yb).T @ (ya - yb)) / (2 * len(trp)) + 1e-3 * torch.eye(k, device=dev); Bc = torch.cov(((ya + yb) / 2).T); Li = torch.linalg.inv(torch.linalg.cholesky(Wc)); ev, Ub = torch.linalg.eigh(Li @ Bc @ Li.T)
        P2 = Li.T @ Ub[:, torch.argsort(ev, descending=True)[:min(150, k)]]; Z[f] = torch.nn.functional.normalize(Xs @ Pm @ P2, dim=1); ZN[f] = torch.nn.functional.normalize(nrm(XN) @ Pm @ P2, dim=1) if named else None
    def fused(Q, P):                                                 # dict family -> (q, d), (p, d)  ->  (q, p) fused per-query z-score
        tot = 0
        for f, w in ROBUST.items(): S = Q[f] @ P[f].T; tot = tot + w * (S - S.mean(1, keepdim=True)) / S.std(1, keepdim=True)
        return tot / sum(ROBUST.values())
    allp = {f: Z[f] for f in ROBUST}; ti = torch.arange(n0, device=dev)
    # in-genre benchmark: later-period code of a held-out author finds his earlier-period code among all profiles
    q = torch.tensor([a for a, _ in tep], device=dev); t = torch.tensor([b for _, b in tep], device=dev); S = fused({f: Z[f][q] for f in ROBUST}, allp); S[torch.arange(len(q)), q] = -1e9
    own = S[torch.arange(len(q)), t]; r = (S > own[:, None]).sum(1) + 1; print(f"benchmark (held-out authors, later period -> own earlier code, pool {n0}): top-1 {float((r <= 1).float().mean()) * 100:.1f} % | top-10 {float((r <= 10).float().mean()) * 100:.1f} % | top-1 % {float((r <= n0 // 100).float().mean()) * 100:.1f} % | median rank {int(r.median())} | true-pair score q10/q50/q90 {[round(float(x), 2) for x in torch.quantile(own, torch.tensor([.1, .5, .9], device=dev))]}", flush=True)
    # null: best stranger for every profile of a held-out author (own author masked)
    te_rows = torch.tensor([i for i in range(n0) if split[auth[i]] >= 7 and nl[i] >= 150], device=dev); pre = torch.from_numpy((era <= 2) | bool(os.environ.get("ALLPRE"))).to(dev); Sn = fused({f: Z[f][te_rows] for f in ROBUST}, allp)
    same = torch.from_numpy(auth[te_rows.cpu().numpy()][:, None] == auth[None, :]).to(dev); Sn[same] = -1e9; Sn[:, ~pre] = -1e9; t2 = torch.topk(Sn, 2, dim=1).values; best = t2[:, 0]; gap = t2[:, 0] - t2[:, 1]
    print(f"null ({len(te_rows)} held-out profiles >= 150 lines vs {int(pre.sum())} pre-Nov-2008 profiles): best-stranger score q50/q90/q95/q99/max {[round(float(x), 2) for x in torch.quantile(best, torch.tensor([.5, .9, .95, .99, 1.0], device=dev))]} | gap q50/q95/q99 {[round(float(x), 2) for x in torch.quantile(gap, torch.tensor([.5, .95, .99], device=dev))]}", flush=True)
    out = {}
    for j, lab in enumerate(named):
        Sq = fused({f: ZN[f][j:j + 1] for f in ROBUST}, allp)[0]
        if os.environ.get("DUMPALL"): json.dump({"scores": [round(float(x), 3) for x in Sq.cpu()], "author": [str(a) for a in auth], "era": [int(e) for e in era], "lines": [int(x) for x in nl], "null_best": [round(float(x), 3) for x in best.cpu()]}, open(ROOT / f"analysis/results/code_views/all_{pop_label}_{lab}.json", "w"))
        Sq[~pre] = -1e9; o = torch.argsort(Sq, descending=True)[:25].cpu().numpy(); b = float(Sq[o[0]]); g = float(Sq[o[0]] - Sq[o[1]])
        print(f"\n{lab} vs {int(pre.sum())} pre-Nov-2008 code profiles: best {b:.2f} (exceeded by {float((best >= b).float().mean()) * 100:.1f} % of null queries) | gap {g:.2f} (exceeded by {float((gap >= g).float().mean()) * 100:.1f} %)", flush=True)
        for i in o[:12]: print(f"     {float(Sq[i]):6.2f}  {auth[i]}  era {era[i]}  {nl[i]} code lines", flush=True)
        if os.environ.get("SHOW") and j == 0:                         # where do the shortlisted accounts' posted-code profiles stand for this query?
            want = set(json.load(open(os.environ["SHOW"]))); Sall = fused({f: ZN[f][j:j + 1] for f in ROBUST}, allp)[0]; show = []
            for i in range(n0):
                if auth[i].split("|", 1)[1] in want: show.append({"author": str(auth[i]), "era": int(era[i]), "lines": int(nl[i]), "score": round(float(Sall[i]), 2), "rank": int((Sall > Sall[i]).sum()) + 1, "of": n0, "pct_null_better": round(float((best >= Sall[i]).float().mean()) * 100, 1)})
            json.dump(show, open(ROOT / f"analysis/results/code_views/shortlist_code_{'_'.join(ROBUST)}.json", "w"), indent=1)
            for r in sorted(show, key=lambda r: r["rank"]): print(f"     SHORTLIST {r['author']:58s} era {r['era']} lines {r['lines']:5d} score {r['score']:6.2f} rank {r['rank']:6d} of {r['of']}", flush=True)
        out[lab] = [{"author": str(auth[i]), "era": int(era[i]), "lines": int(nl[i]), "score": round(float(Sq[i]), 2)} for i in o]
        for j2, lab2 in enumerate(named):
            if j2 != j:
                s2 = sum(w * float((ZN[f][j] @ ZN[f][j2] - (ZN[f][j:j + 1] @ Z[f].T).mean()) / (ZN[f][j:j + 1] @ Z[f].T).std()) for f, w in ROBUST.items()) / sum(ROBUST.values())
                Sall = fused({f: ZN[f][j:j + 1] for f in ROBUST}, allp)[0]; vv = np.array([a.split('|')[0] for a in auth]); print(f"     direct: {lab} vs {lab2}: score {s2:.2f} -> would rank {int((Sall > s2).sum()) + 1} of {n0 + 1}" + " | within venue: " + ", ".join(f"{v} {int((Sall[torch.from_numpy(vv == v).to(dev)] > s2).sum()) + 1}/{int((vv == v).sum())}" for v in sorted(set(vv))), flush=True)
    (ROOT / "analysis/results/code_views").mkdir(parents=True, exist_ok=True); json.dump(out, open(ROOT / f"analysis/results/code_views/rank_{pop_label}.json", "w"), indent=1)


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "extract" and sys.argv[2] == "gcj":
        docs = gcj_docs(); print("GCJ documents (author, problem):", len(docs), "authors", len({k[0] for k, _ in docs}), flush=True)
        extract(os.environ.get("GCJLABEL", "gcj"), docs, lambda k: (zlib.crc32((k[0] + "|" + k[1]).encode()) & 1) == 0 and zlib.crc32(k[0].encode()) % 10 >= 7)
    elif mode == "extract" and sys.argv[2] == "dir":
        label, d = sys.argv[3], sys.argv[4]; docs = []
        for f in sorted(glob.glob(d + "/**/*", recursive=True)):
            if f.lower().endswith((".cpp", ".cc", ".c", ".cxx", ".h", ".hpp")) and os.path.isfile(f) and not re.search(os.environ.get("SKIP_RE", "$^"), os.path.basename(f)):
                txt = open(f, errors="replace").read()
                if os.environ.get("SNIPPET"):                           # same line filter as posted code, so a full code base is comparable with Usenet snippets
                    sys.path.insert(0, str(Path(__file__).parent)); import code_idiolect as ci; txt = "\n".join(ci.code_text(txt))
                docs.append(((label, os.path.relpath(f, d)), txt))
        extract(label, docs, lambda k: False)
    elif mode == "extract" and sys.argv[2] == "store": extract_store(sys.argv[3], sys.argv[4:])
    elif mode == "bench": bench()
    elif mode == "rank": rank(sys.argv[2], sys.argv[3:])
