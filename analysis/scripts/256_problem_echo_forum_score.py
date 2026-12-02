"""Problem-echo author scoring for a forum, with the pre-registered held-code null.  (26 Nov 2026)
Pre-registration: research_notes/New sources screens/problem_echo_poker_cboard.md, section 1 (windows, score, null, decision rule).
Inputs : TERMS json from 254_problem_echo_terms.py; POSTS jsonl ({author, date 'YYYY-MM-DD HH:MM', text, code, kind, tid}) e.g. from 255_pokerai_parse.py
Env    : LISTS=ab (poker + C++) or b (C++ only); R=500 replicates; SEED=2611; PREFIX=F (codename prefix); T0=2006-01-01; T1=2008-10-31
Outputs: OUTDIR/problem_echo_<LABEL>.json (codenames only) and OUTDIR/problem_echo_<LABEL>_handles_private.json (codename -> handle; gitignored)
usage: python3 256_problem_echo_forum_score.py TERMS POSTS LABEL OUTDIR"""
import collections, importlib.util, json, math, os, random, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("pe254", ROOT / "analysis/scripts/254_problem_echo_terms.py"); T = importlib.util.module_from_spec(spec); spec.loader.exec_module(T)

VC6 = r"(?:MSVC ?6|VC\+?\+? ?6(?:\.0)?|Visual C\+\+ 6(?:\.0)?|VS ?6|Visual Studio 6)"
VC8 = r"(?:MSVC ?8|VC\+?\+? ?8|VC\+?\+? ?2005|MSVC ?2005|Visual (?:C\+\+|Studio) 2005|VS ?2005)"
NEAR = lambda a, b, n: rf"(?:{a}[\s\S]{{0,{n}}}{b}|{b}[\s\S]{{0,{n}}}{a})"
W = {
    "W1_vc6_template_array": NEAR(VC6, r"(?:partial (?:template )?speciali[sz]ation|template[\s\S]{0,40}array|array[\s\S]{0,40}template)", 300),
    "W2_vc8_copy_ctor": NEAR(VC8, r"copy constructor", 300) + r"|" + NEAR(r"std::allocator", r"copy constructor", 300),
    "W3_vc6_sp6": VC6 + r"\W{0,3}(?:SP ?6|Service Pack 6)\b",
    "W4_wx_utf8_ansi": r"(?=[\s\S]*\bwx)(?=[\s\S]*UTF-?8)(?=[\s\S]*(?:\bANSI\b|non-?unicode|unicode build))",
    "W5_beginthread": r"\b_beginthread(?:ex)?\b",
    "W6_perfdata_entropy": r"HKEY_PERFORMANCE_DATA|" + NEAR(r"(?:perfmon|performance data)", r"(?:entropy|random|seed|RAND_add)", 200),
    "W7_vc2005_sp1_codegen": NEAR(VC8 + r"\W{0,3}SP ?1", r"(?:generat|codegen|code gen|optimi)", 200),
    "W8_vc6_for_scope": r"if\s*\(\s*(?:false|0)\s*\)\s*;?\s*else\s+for\b|" + NEAR(r"for[- ](?:loop )?scop", VC6, 200),
    "W9_wxcs_tryenter": NEAR(r"wxCriticalSection", r"TryEnter", 200),
    "W10_toolbar_mask_alpha": r"(?=[\s\S]*(?:SetMask|wxMask))(?=[\s\S]*(?:toolbar|AddTool))(?=[\s\S]*alpha)",
    "W11_boost135_vc6": NEAR(r"[Bb]oost\W{0,3}1[._]3[5-7]", VC6, 200),
    "W12_openssl_noeverything_mingw": r"mingw32\.bat|e_gmp\.c|ERR_load_RSA_strings|no-rc2[\s\S]{0,40}no-idea|can'?t handle more than 9 parameters",
    "W13_bdb_mingw": r"--enable-mingw|" + NEAR(r"build_unix", r"[Mm]in[Gg][Ww]", 200),
    "W14_heapchk_offsetof_zm": r"\b_heapchk\b|\b_HEAPOK\b|-Wno-invalid-offsetof|/Zm300",
}
WRX = {k: re.compile(v, re.I if k not in ("W5_beginthread", "W14_heapchk_offsetof_zm") else 0) for k, v in W.items()}
CONCEPT = re.compile(r"\b(?:peer[- ]to[- ]peer|p2p|decentrali[sz]ed|serverless|distributed)\s+(?:online\s+)?poker\b|poker[\s\S]{0,80}without (?:a |any )?(?:central )?server", re.I)
WORD = re.compile(r"[a-z][a-z'\-]*")


def post_terms(txt):
    found = {}
    for k, fam in T.tech_terms(txt).items():
        found[k] = fam
        if "::" in k:
            parts = k.split("::")
            for i in range(2, len(parts)): found.setdefault("::".join(parts[:i]), fam)
    ids = {m.group(0) for m in T.IDRX.finditer(txt) if T.is_poker_ident(m.group(0))}
    w = WORD.findall(txt.lower().replace("&", ""))
    grams = {" ".join(w[i:i + n]) for n in (2, 3, 4) for i in range(len(w) - n + 1)}
    return found, ids, grams


def main(terms_p, posts_p, label, outdir):
    LISTS = os.environ.get("LISTS", "ab"); R = int(os.environ.get("R", "500")); rnd = random.Random(int(os.environ.get("SEED", "2611")))
    T0, T1 = os.environ.get("T0", "2006-01-01"), os.environ.get("T1", "2008-10-31"); PFX = os.environ.get("PREFIX", "F")
    TD = json.load(open(terms_p)); v = TD["v01"]
    # ---- per author: terms used, first date per term, W and concept hits
    used = collections.defaultdict(dict); wh = collections.defaultdict(dict); ch = collections.defaultdict(list)
    act = collections.defaultdict(lambda: [0, "9999", "0000", 0]); n_in = 0
    astr_all = set(v["a_str"]) | {s for p in TD["poker_null"].values() for s in p["a_str"]}
    for l in open(posts_p, errors="replace"):
        p = json.loads(l); d = (p.get("date") or "")[:10]; a = p.get("author") or ""
        if not a or not d or not (T0 <= d <= T1): continue
        if p.get("kind") == "title" and (p.get("capture") or "9")[:8] > T1.replace("-", ""): continue
        n_in += 1; txt = (p.get("text") or "") + "\n" + (p.get("code") or ""); x = act[a]
        x[0] += 1; x[1] = min(x[1], d); x[2] = max(x[2], d); x[3] += len(txt.split())
        tech, ids, grams = post_terms(txt)
        for k in list(tech) + list(ids) + [g for g in grams if g in astr_all]:
            if d < used[a].get(k, "9999"): used[a][k] = d
        for k, rx in WRX.items():
            if k not in wh[a] and rx.search(txt): wh[a][k] = d
        if CONCEPT.search(txt): ch[a].append(d)
    authors = sorted(act); N = len(authors)
    df = collections.Counter(k for a in authors for k in used[a])
    w = lambda k: math.log((N + 1) / (df[k] + 0.5))
    rare = lambda k: df[k] <= max(3, 0.01 * N)
    # ---- the observed list (v0.1) and its families
    def fam_of(lst):
        f = {}
        if "a" in LISTS:
            for k in lst.get("a_id", []): f[k] = "poker"
            for k in lst.get("a_str", []): f[k] = "poker"
        for k, fam in lst.get("b", {}).items(): f.setdefault(k, fam)
        return f
    obs = fam_of(v)
    def score_all(lst):
        out = {}
        for a in authors:
            hit = [k for k in lst if k in used[a]]
            if hit: out[a] = (sum(w(k) for k in hit), len({lst[k] for k in hit}), hit)
        return out
    S = score_all(obs)
    # ---- primary null: size-matched lists from held unrelated pre-2009 code
    pk, cp = TD["poker_null"], TD["cpp_null"]
    pool_a = {"a_id": sorted({k for p in pk.values() for k in p["a_id"]}), "a_str": sorted({k for p in pk.values() for k in p["a_str"]})}
    pool_b = collections.defaultdict(set)
    for t in cp.values():
        for k, f in t.items(): pool_b[f].add(k)
    pool_b = {f: sorted(s) for f, s in pool_b.items()}
    nb = collections.Counter(v["b"].values())
    def fill(own, pool, n):
        own = list(own)
        if len(own) >= n: return rnd.sample(own, n)
        rest = [k for k in pool if k not in set(own)]
        return own + rnd.sample(rest, min(n - len(own), len(rest)))
    def replicate():
        lst = {}
        if "a" in LISTS:
            p = pk[rnd.choice(sorted(pk))]
            for kind in ("a_id", "a_str"):
                for k in fill(p[kind], pool_a[kind], len(v[kind])): lst[k] = "poker"
        q = cp[rnd.choice(sorted(cp))]
        for f, n in nb.items():
            own = [k for k, ff in q.items() if ff == f]
            for k in fill(own, pool_b.get(f, []), n): lst.setdefault(k, f)
        return lst
    null_sc = collections.defaultdict(list); glob = []
    for r in range(R):
        Sr = score_all(replicate())
        for a in S: null_sc[a].append(Sr.get(a, (0, 0, []))[0])
        glob.append((max((x[0] for x in Sr.values()), default=0), sum(1 for x in Sr.values() if x[1] >= 2), sum(1 for x in Sr.values() if x[1] >= 3)))
    # ---- secondary null: permute weights across v0.1's terms
    keys = sorted(obs); ws = [w(k) for k in keys]; perm_sc = collections.defaultdict(list)
    for r in range(R):
        sh = ws[:]; rnd.shuffle(sh); m = dict(zip(keys, sh))
        for a, (s, nf, hit) in S.items(): perm_sc[a].append(sum(m[k] for k in hit))
    pct = lambda x, L: round(100 * (sum(1 for y in L if y < x) + 0.5 * sum(1 for y in L if y == x)) / len(L), 1) if L else None
    gobs = (max((x[0] for x in S.values()), default=0), sum(1 for x in S.values() if x[1] >= 2), sum(1 for x in S.values() if x[1] >= 3))
    q95 = lambda i: sorted(g[i] for g in glob)[int(0.95 * len(glob)) - 1] if glob else None
    gl = {"observed": {"max_score": round(gobs[0], 2), "authors_ge2_families": gobs[1], "authors_ge3_families": gobs[2]},
          "null_q95": {"max_score": round(q95(0), 2), "authors_ge2_families": q95(1), "authors_ge3_families": q95(2)},
          "null_mean": {"max_score": round(sum(g[0] for g in glob) / R, 2), "authors_ge2_families": round(sum(g[1] for g in glob) / R, 2), "authors_ge3_families": round(sum(g[2] for g in glob) / R, 2)},
          "p_max_score": round(sum(1 for g in glob if g[0] >= gobs[0]) / R, 3), "p_ge2": round(sum(1 for g in glob if g[1] >= gobs[1]) / R, 3), "p_ge3": round(sum(1 for g in glob if g[2] >= gobs[2]) / R, 3)}
    gl["signal"] = bool(gobs[0] > q95(0) or gobs[1] > q95(1))
    rows = []
    for a, (s, nf, hit) in S.items():
        fams = collections.Counter(obs[k] for k in hit)
        rr = [k for k in hit if rare(k) and obs[k] in ("bdb", "openssl", "win32x", "poker")]
        pc = pct(s, null_sc[a])
        add = nf >= 2 and pc >= 99 and (rr or len(wh[a]) >= 1)
        rows.append({"handle": a, "score": round(s, 2), "n_families": nf, "families": dict(fams), "null_pct": pc, "perm_pct": pct(s, perm_sc[a]),
                     "terms": sorted(({"t": k, "df": df[k], "first": used[a][k]} for k in hit), key=lambda z: z["df"]), "rare_key_terms": sorted(rr),
                     "W": wh[a], "concept_dates": ch[a][:5], "posts_in_window": act[a][0], "words_in_window": act[a][3], "active": [act[a][1], act[a][2]], "add_rule": bool(add)})
    for a in authors:
        if a not in S and (len(wh[a]) >= 2 or ch[a]):
            rows.append({"handle": a, "score": 0, "n_families": 0, "families": {}, "null_pct": None, "perm_pct": None, "terms": [], "rare_key_terms": [], "W": wh[a],
                         "concept_dates": ch[a][:5], "posts_in_window": act[a][0], "words_in_window": act[a][3], "active": [act[a][1], act[a][2]], "add_rule": False})
    rows.sort(key=lambda r: (-r["score"], -len(r["W"])))
    priv = {}
    for i, r in enumerate(rows):
        r["code"] = f"{PFX}-{i + 1:02d}"; priv[r["code"]] = r.pop("handle")
    w_auth = {k: sum(1 for a in authors if k in wh[a]) for k in W}
    any_hit = sum(1 for a in authors if a in S)
    res = {"label": label, "lists": LISTS, "window": [T0, T1], "posts_in_window": n_in, "authors_in_window": N, "authors_with_any_term": any_hit,
           "v01_list_sizes": {"poker_id": len(v["a_id"]) if "a" in LISTS else 0, "poker_str": len(v["a_str"]) if "a" in LISTS else 0, "b": dict(nb)},
           "v01_terms_seen_in_forum": sorted(((k, obs[k], df[k]) for k in obs if df[k]), key=lambda z: z[2]),
           "null": {"primary": f"{R} size-matched replicates from held pre-2009 code: poker {sorted(pk)}; C++ {len(cp)} sfsolo programs", "secondary": f"{R} weight permutations"},
           "global": gl, "W_authors": w_auth, "concept_authors": sum(1 for a in authors if ch[a]),
           "add_rule_passes": sum(1 for r in rows if r["add_rule"]), "expected_chance_passes_1pct": round(0.01 * sum(1 for r in rows if r["n_families"] >= 2), 2),
           "top": rows[:40]}
    od = Path(outdir); od.mkdir(parents=True, exist_ok=True)
    json.dump(res, open(od / f"problem_echo_{label}.json", "w"), indent=1)
    json.dump({"note": "codename -> forum handle; private, never commit or publish", "map": priv}, open(od / f"problem_echo_{label}_handles_private.json", "w"), indent=1)
    print(json.dumps({k: res[k] for k in ("label", "posts_in_window", "authors_in_window", "authors_with_any_term", "global", "W_authors", "concept_authors", "add_rule_passes", "expected_chance_passes_1pct")}), flush=True)
    for r in rows[:20]:
        print(" ", r["code"], r["score"], r["n_families"], r["families"], "pct", r["null_pct"], "perm", r["perm_pct"], [z["t"] for z in r["terms"]][:10], list(r["W"]), r["active"], "ADD" if r["add_rule"] else "", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:5])
