"""Top-20 deep dive v86, group C (30 Nov 2026), step 2: knowledge, toolkit, code lines, Bitcoin mentions and timeline for the five group-C leads, from the
texts collected by 296c_collect.py.  Lexicons are imported from 204 (KNOW, TOOLKIT, CODELINE), unchanged, plus a few extra description items below.
Quoted text: mail lines that start with '>' (or '|' quote bars) and the block after an 'wrote:' / '-----Original Message-----' line are cut; Slashdot uses
280's own words.  OBFUSCATION RULE: hours, volume, spelling, habits are description only; knowledge presence is the only text item that can add weight;
absence of knowledge, code or Bitcoin talk counts for nothing.

  run    -> WD/battery.private.json (with snippets, local), WD/knowledge_hits_<slug>.md (local reading file), WD/code/<slug>/*.txt (code-like blocks for 150),
            analysis/results/deep_dive_v86c/battery.json (codenames and counts only)
usage (box): UNITS_FILE=... python 296c_battery.py run"""
import collections, importlib.util, json, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; SSD = Path(os.path.expanduser("~/satoshis_ssd")); W = SSD / "dd296c"; RAW = W / "raw"
OUT = ROOT / "analysis/results/deep_dive_v86c"; OUT.mkdir(parents=True, exist_ok=True)
UNITS = json.load(open(os.environ.get("UNITS_FILE", str(W / "units.private.json"))))


def mod(name, file):
    if name in sys.modules: return sys.modules[name]
    sp = importlib.util.spec_from_file_location(name, HERE / file); m = importlib.util.module_from_spec(sp); sys.modules[name] = m; sp.loader.exec_module(m); return m


B = mod("b204", "204_hypothesis_battery.py")
EXTRA = {"haber-stornetta": r"\bhaber\b.{0,40}stornetta|stornetta", "windows c++ (msvc/vc++)": r"visual c\+\+|\bmsvc|\bvc\+\+|\bvc[6-9]\b|visual studio",
         "win32 api": r"\bwin32\b|\bwinapi\b|createthread|criticalsection|\bmfc\b", "bitcoin": r"\bbitcoin", "double-spend (any)": r"double[- ]?spen",
         "timestamp (any)": r"time-?stamp", "p2p (generic)": r"peer[- ]to[- ]peer|\bp2p\b", "nsis": r"\bnsis\b"}
ERX = {k: re.compile(v, re.I) for k, v in EXTRA.items()}
TOOLX = re.compile(B.TOOLKIT.pattern + r"|\bvch[A-Z]\w*|\bpsz[A-Z]\w*|\bpindex\w*|\bCBigNum\b|\bCTransaction\b|\buint256\b")
QSTART = re.compile(r"^\s*(?:>|\|\s)", re.M)
QHEAD = re.compile(r"^(?:-{3,} ?Original Message ?-{3,}|.{0,120}\bwrote:\s*$|.{0,80}\bwrites:\s*$)", re.M | re.I)
MILESTONES = {"2008-08": "first e-mail to Adam Back", "2008-10": "whitepaper", "2009-01": "genesis / v0.1", "2009-11": "bitcointalk opens", "2010-12": "last forum post", "2011-04": "last e-mail"}


def own_mail(t):
    m = QHEAD.search(t)
    if m: t = t[:m.start()]
    return "\n".join(l for l in t.split("\n") if not QSTART.match(l))


def docs_of(slug, d):
    out = []; seen = set()
    for p in sorted(RAW.glob(f"{slug}_shards*.jsonl")):
        for l in open(p):
            r = json.loads(l)
            if r["venue"] == "slashdot": continue                       # the dump's own words are used instead
            t = own_mail(r["text"]) if r["venue"] in ("usenet3", "usenet", "lists", "nntp") else r["text"]; ym = str(r["ym"])
            out.append({"ym": ym, "date": None, "venue": r["venue"], "unit": r["author"], "text": t, "full": r["text"], "group": r.get("group")})
    p = RAW / f"{slug}_own.jsonl"
    if p.exists():
        for l in open(p):
            r = json.loads(l); out.append({"ym": (r["utc"] or "")[:7].replace("-", ""), "date": r["utc"], "venue": "slashdot", "unit": r["uid"], "text": r["own_text"], "full": r["text"], "id": r["id"]})
    rd = RAW / "samehandle_reddit"; hs = {u.split("|", 1)[1].lower() for u in d["units"] if u.startswith("reddit|")}
    if hs and rd.exists():
        for g in sorted(rd.glob("*.jsonl")):
            for l in open(g):
                r = json.loads(l)
                if r["handle"].lower() in hs:
                    t = "\n".join(x for x in r["text"].split("\n") if not x.lstrip().startswith(">"))
                    out.append({"ym": r["utc"][:7].replace("-", ""), "date": r["utc"], "venue": "reddit", "unit": r["handle"], "text": t, "full": r["text"], "subreddit": r.get("subreddit")})
    res = []
    for x in out:
        k = re.sub(r"\W+", " ", x["full"][:400].lower()).strip()
        if k in seen: continue
        seen.add(k); res.append(x)
    return sorted(res, key=lambda x: (x["ym"], x.get("date") or ""))


def snippet(t, m, w=220): a = max(0, m.start() - w); return re.sub(r"\s+", " ", t[a:m.end() + w])


def run():
    priv = {}; pub = {}
    for slug, d in UNITS.items():
        D = docs_of(slug, d); code = d["code"]; K = collections.Counter(); Kp = collections.Counter(); hits = []; tool = collections.Counter(); btc = []
        codeblocks = []; ncode = 0; mon = collections.Counter(); sub = collections.Counter(); vw = collections.Counter()
        for i, x in enumerate(D):
            t = x["text"]; pre = x["ym"] < "200901"; mon[x["ym"]] += 1; vw[x["venue"]] += len(t.split())
            if x.get("subreddit"): sub[x["subreddit"]] += 1
            if x.get("group"): sub[x["group"]] += 1
            for k, rx in list(B.KRX.items()) + list(ERX.items()):
                m = rx.search(t)
                if m:
                    K[k] += 1
                    if pre: Kp[k] += 1; hits.append({"term": k, "ym": x["ym"], "venue": x["venue"], "snippet": snippet(t, m)})
            for m in TOOLX.finditer(t): tool[m.group(0)] += 1
            if ERX["bitcoin"].search(t): btc.append(x["ym"])
            lines = t.split("\n"); cl = [l for l in lines if B.CODELINE.search(l)]; ncode += len(cl)
            if len(cl) >= 8 and x["ym"] < "201101": codeblocks.append((i, x["ym"], t))
        cd = W / "code" / slug; cd.mkdir(parents=True, exist_ok=True)
        for i, ym, t in codeblocks: (cd / f"{ym}_{i:05d}.cpp").write_text(t)
        ms = sorted(m for m in mon if m[:1].isdigit()); yrs = collections.Counter()
        for m in ms: yrs[m[:4]] += mon[m]
        window = {m: mon[m] for m in ms if "200810" <= m <= "201104"}
        # silent spans (months with no documents) of >= 3 months between first and last month
        gaps = []
        if ms:
            def nxt(m): y, mm = int(m[:4]), int(m[4:]); return f"{y + (mm == 12)}{(mm % 12) + 1:02d}"
            m = ms[0]; run_s = None
            while m <= ms[-1]:
                if mon.get(m, 0) == 0: run_s = run_s or m
                else:
                    if run_s:
                        n = 0; q = run_s
                        while q != m: n += 1; q = nxt(q)
                        if n >= 3: gaps.append([run_s, m, n])
                    run_s = None
                m = nxt(m)
        row = {"codename": code, "documents": len(D), "words_own": sum(vw.values()), "words_own_by_venue": dict(vw), "first_month": ms[0] if ms else None, "last_month": ms[-1] if ms else None,
               "documents_by_year": dict(sorted(yrs.items())), "monthly_in_window_2008_10_2011_04": window, "documents_in_window": sum(window.values()),
               "silent_spans_ge3_months": gaps, "knowledge_pre2009_docs": dict(Kp), "knowledge_all_docs": dict(K), "toolkit_names": dict(tool),
               "bitcoin_docs": len(btc), "bitcoin_first_month": min(btc) if btc else None, "code_like_lines": ncode, "code_blocks_ge8_lines_pre2011": len(codeblocks),
               "top_subreddits_or_groups": sub.most_common(15)}
        pub[code] = row; priv[slug] = {**row, "units": d["units"], "hits": hits}
        with open(W / f"knowledge_hits_{slug}.md", "w") as f:
            f.write(f"# {code} ({slug}) knowledge hits before 2009 (own words)\n\n")
            for h in hits: f.write(f"- **{h['term']}** {h['ym']} {h['venue']}: {h['snippet']}\n")
        print(code, json.dumps({k: v for k, v in row.items() if k not in ("monthly_in_window_2008_10_2011_04",)})[:1500], flush=True)
    json.dump(priv, open(W / "battery.private.json", "w"), indent=1); json.dump(pub, open(OUT / "battery.json", "w"), indent=1)


def _agg(f): return B.aggregate_shard([f], None)


def peers(venue, key):
    """V80-style all-shard knowledge calibration (282 peers): 204's per-author pre-2009 words and design-source set over EVERY ingest shard of the venue;
    the lead's 204 source count (own shard result file) placed among authors with 0.5-2x its pre-2009 words.  -> analysis/results/deep_dive_v86c/peers_<code>.json"""
    import glob, math
    from multiprocessing import Pool
    code = os.environ["CODE"]; R = json.load(open(ROOT / f"analysis/results/hypothesis/dd296c_{code}.json")); ks = R["know_summary"]; n = int(os.environ.get("NSRC", ks["sources"])); w = ks["pre2009_words"]   # NSRC: source count after reading the hits (boilerplate removed)
    fs = sorted(glob.glob(f"{B.STORE.get(venue, B.STORE['default'])}/{venue}/shard-*.jsonl.gz")); P = []; tot = 0
    with Pool(int(os.environ.get("NPROC", 6))) as pool:
        for G in pool.imap_unordered(_agg, fs):
            for a, g in G.items():
                if a == key: continue
                tot += 1
                if 0.5 * w <= g[0] <= 2 * w: P.append(len(g[1]))
    ge = sum(1 for x in P if x >= n) / max(len(P), 1); below = (sum(1 for x in P if x < n) + 0.5 * sum(1 for x in P if x == n)) / max(len(P), 1)
    res = {"codename": code, "venue": venue, "shards": len(fs), "authors_scanned": tot, "peers_0.5_2x_words": len(P), "lead_sources": n, "lead_pre2009_words": w,
           "share_peers_at_or_above": round(ge, 4), "pct_below_midrank": round(below, 4), "peer_sources_q50_q90_q99": [sorted(P)[int(q * (len(P) - 1))] for q in (0.5, 0.9, 0.99)] if P else None,
           "lr_beta_alt": round(0.5 * max(ge, 1e-6) ** -0.5, 2), "note": "share at or above -> LR via the Beta(0.5,1) alternative (204 / fusion rule), knowledge W 0.5 damping applies in fusion"}
    json.dump(res, open(OUT / f"peers_{code}{os.environ.get('SUFFIX', '')}.json", "w"), indent=1); print(json.dumps(res), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "run": run()
    elif sys.argv[1] == "peers": peers(sys.argv[2], sys.argv[3])
