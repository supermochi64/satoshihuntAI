"""Named public candidates rated on every dimension with the universe's own methods (30 Nov 2026; user: "why are the public candidates mostly not
rated properly with prose etc. They should also all be properly rated for each dimension.")

ADDENDUM 30 Nov 2026 ~18:15 CET - PRE-REGISTRATION.  Written after the public corpora below were collected and before any of them was scored
against Satoshi (no prose, knowledge, code or activity value of any new corpus or code base had been computed or looked at).  Nothing below is
changed after computing; anything added later is a dated addendum.

WHY  (audit of the live v86 ranking, 59 named entries)
  (a) 240 axes() shows prose / timing only when has_pool (a member unit found by 217), so named prose items are hidden for entries without a
      member account (Gavin Andresen 12.1, Mike Hearn, Craig Wright, Paul Le Roux, ...).
  (b) analysis/results/fusion/named_candidates.json carries BOTH the v84 prose item (table at N 311,454: 18.7 / 0.622) and the v86 item (R7 refit
      table at N 1,247,682: 12.07 / 0.701); 217 takes the family max, so Andresen / Cohen / Finney are scored on the stale v84 value.  Universe units
      carry only v86 values.  -> the v84 item is dropped for everyone (one table for everyone).
  (c) many named people never got a corpus, a code test or an entry in 217 at all.

GENERAL
  G0  Every rule below is the production rule of the universe, applied unchanged; a named person gets no special treatment either way.
      Obfuscation rule: prose, timing, code and activity are controllable and enter 217 damped (max(1, (1-Q) LR + Q)); they can raise, never lower.
      A low value is never evidence against anyone and never changes a status.
  G1  Unit of a named person = (slug, genre) of his own attributed public text, as 293 named units ('named|cand:<slug>|<genre>').  A person's family
      value = max over his units and member accounts (217's rule).  Composite / group entries (pairs, trios, institutions, 'one of King / Oksman /
      Bry') are not single identities: every dimension is 'not a single identity' (no merge of several people's text or code into one profile).
  G2  Text period: prose and knowledge use only documents dated before 2008-11-01 (293 named rule era <= 2; 163 rule ym <= 200810).  Activity uses
      241's own window (Nov 2008 - Dec 2010), code uses releases before 2009-01-01.
  G3  Attribution: only text / code the source itself ties to the person (byline, signature, From line, copyright header, the person's own site).
      Co-authored papers are excluded.  Mixed-authorship code is used only where the person is the documented primary author (PGP 2.6.2: his
      copyright on the core files, contributors noted; Shareaza 2.0.0.0: sole original author until the June 2004 GPL release); otherwise
      reported as sensitivity only (Mike Hearn autopackage files co-authored with Hongli Lai: sensitivity, no item).  Not attributable / not used:
      QvLib 1.0 (Gavin Andresen: README names Paul Strauss), any leaked or unofficial code (Winny), nntp display-name units (may pool several
      people; never linked to a named person, as in 297 F4).
  G4  Kevin Hearn: his pre-Nov-2008 company texts (Frontcode / WinMX pages, release notes, news items; collector's attribution 'company text,
      Hearn presumed', solo company) enter as genre 'doc'; press quotes do not (interview fragments chosen by journalists).

PROSE  (rank-calibrated K_sum2 channel, cleaned text; placed into the FIXED v86 ordering exactly like 297 F1.3)
  P1  rows: every (slug, genre) unit of a public named person with pre-Nov-2008 text in corpus/candidates/<slug>/docs.jsonl that is NOT already a
      named unit of the v86 ordering (e2e295/names_full.json) and has no era <= 2 row in the `named` store venue.  Built exactly as the existing
      named rows and as C-B's extra row (cb_named_rows.py): 140 clean(), documents >= 60 characters, 140 finalize_shard (cross-post dedup, repeated
      paragraphs, eras 1 / 2 / 3, >= 800 words), 292 clean_row, >= 800 words after cleaning -> USB store venue `named_x298` (own data).
      Membership: 293's named rules unchanged (verifier >= 2 chunks and a LUAR vector, idiolect >= 800 words), the rule every existing named unit
      had; the stricter universe rule (>= 5 chunks / >= 1,500 raw words) is reported per unit (flag 'below_universe_rule'), not applied, so that
      new and existing named units follow one rule.
  P2  channels: 293 named_extra_prep -> verif_named -> idio_named with NAMED_EXTRA=named_x298 NAMED_TAG=_x298 (unchanged code; its controls c1-c3
      gate).  up = max(1, max over the scored queries of f1 / f0) with 293 satoshi_named's true-pair sample choice and f0 = density of that query's
      ORIGINAL pool vector, with 295's F0 guard (295 lr_fixed_f0).  idio = 227 v1 with the clean P1prod table (no row -> 1).
  P3  placement: 297 ordering() + place() unchanged: inner rank-LRs by tie or singleton block (R6 quantile rule at the v86 N), K rounded to 9 decimals,
      outer LR with the unchanged R7 refit table (G verified).  The v86 ordering, its N (1,247,682) and every stored LR stay bit-identical.
  P4  controls (stop if any fails): (C-P1) 297 C1b on the ordering; (C-P2) every existing named unit scored in this run: recomputed (up, idio)
      equal the stored v86 channels (up relative |d| < 1e-3, idio exact) and its placed LR with its own slot removed equals its stored v86 LR;
      (C-P3) 293's own controls c1-c3 and the verif_named / idio_named positive controls pass.
  P5  item: prose LR of the person = max over his placed units (v86 value for existing units).  Every v84 prose item is dropped.

KNOWLEDGE  (163 topic counters with 297 F2 / F3 corrections, V87_FIX=1, and 215 prep step 3 calibration)
  K1  text: per (slug, genre) unit, every document dated before 2008-11-01 after 140 clean() with >= 60 characters; 163's rules: dedup on the first
      200 characters, joined with blank lines, cut at 600,000 characters, words = len(text.split()) of the untransformed text, >= 120 words; counts
      = 297 count_on of the F2-transformed documents (297 scan_job code path).
  K2  calibration: 297 scan_table()'s corrected backbone counts; the unit is placed in a reference venue x size band (120-800, 800-3,000,
      3,000-15,000, >= 15,000; >= 200 rows) and gets 215's share-at-or-above per topic as if it were one more row of that band:
      share = (#rows with count >= c + 1) / (n + 1) for c > 0; best (smallest) share over the five topics -> p_to_lr(share, k=5), item only if > 1.
      Reference venue (no named venue exists in the backbone): mail-like genres (email, essay, paper, doc, code_comment, report) -> 'lists'
      (pre-2009 public mailing lists); web genres (blog, forum, comment) -> 'slashdot'.  Sensitivity (reported, not used): the LR against each of
      the nine know venues of 297 (min / median / max).
  K3  control (stop if it fails): 300 random backbone rows of 'lists' and of 'slashdot' (seed 0), each held out of its band and scored by the K2
      function, reproduce 297 topic_items' production LR exactly.
  K4  family: know items enter 217 damped by W (max(1, (1-W) + W LR)); hand-coded named.json / named_candidates know items are unchanged.

TIMING / CLOCK  (215 rules)
  T1  The 215 timing and clock items are population screens of held venues (180 coincidence screens per venue, 200 outage absence, 214 nntp weekly
      co-activity, 185 / 186 clock patterns on nntp Date headers).  A named corpus (blog, paper, list archive copy) is not a member of any screened
      population, so no item can be computed with the same calibration; such an entry is 'no calibrated timing rule for its sources'.  Entries
      with member units carry their units' values (217).  Posting hours remain description only (242).

ACTIVITY  (241 unchanged)
  A1  241 is re-run as a shadow (ACT_OUT=analysis/results/named_full/activity) so the new corpus dirs are read with its own rules (dirs matched by
      entry id; doc_family; population source = held source with a population and the most window events; >= 5 events).  Pre-Nov-2008 corpora
      have no events in the window by construction.  One documented public account is added as a member in the shadow only (proposal, as 241's
      EXTRA_MEMBERS for David Schwartz): Aaron Swartz = hn|aaronsw (his own HN account, profile linked to aaronsw.com).  'Lachesis': its
      BitcoinTalk posts (bitcointalk_bulk early_posts, author_handle == 'Lachesis') are written to corpus/candidates/lachesis/docs.jsonl (genre
      forum, source bitcointalk) and tested against the BitcoinTalk population like every btalk-held entry.

CODE  (263 upgraded whole-program metric, the chosen linear configuration B0 as 296a / 286)
  C1  extract: 150 'extract dir' (unchanged) on each released tree, SKIP_RE = the PROVENANCE skip list (generated, wizard, third-party files),
      duplicate files (same content hash) kept once -> analysis/cache/codeviews/nf298_<label>.npz.
  C2  query: 263 main('linear', 296a's CFG) with NAMED = nf298_* + the existing named code caches (back_hashcash, dai_cryptopp, finney_rpow,
      leroux_e4m, sassaman_mixmaster, donald_kong, ctl_gnucleus = Gnucleus 0.8 / 0.8.1 by John Marshall, russinovich_c, cogswell_cpp) + satoshi_full,
      ctl_wxfb -> analysis/results/code_metric/query_nf298_code.json (new file).  Item LR = lr_tq (true pairs and strangers matched to both the
      target's and the query's size) when available, else lr_t; none when the calibration window is too thin (263 returns None).
  C3  control: satoshi_full and ctl_gnucleus reproduce query_dd296a_code.json (|d score| < 1e-3, same rank).
  C4  the old named code items (150 rank judgements: 'LR taken as 2', 'not compared: different genre', ...) are replaced by the C2 value for every
      named code base, so every named person's code is on one scale.

HARD TRACE  no new data can be collected from public sources (posting-host, dated artefact and court items are already in named_candidates).

OUTPUTS
  analysis/results/named_full/named_items.json   per candidate slug: items in named_candidates.json format (+ calibration, source, dimension),
                                                  'items_v87' = the complete replacement item list, members_proposed
  analysis/results/named_full/audit.json, research_notes/Named full rating/audit.md, 240_patch.md
STAGES  box: rows | prose293 | place | know | code_extract | code_query | lachesis | activity      laptop: items | audit
usage: python 298_named_full.py STAGE"""
import collections, glob, gzip, hashlib, importlib.util, json, math, os, random, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; SSD = Path(os.path.expanduser("~/satoshis_ssd")); OUT = ROOT / "analysis/results/named_full"
USTORE = Path("/mnt/usb/satoshis_data/claude_ml/store"); CODE = Path("/mnt/usb/satoshis_data/named_full_code"); W293 = SSD / "e2e293/clean"; W95 = SSD / "e2e295"
VENUE = "named_x298"; TAG = "_x298"; CUT = "2008-11-01"
NOTES = ROOT / "research_notes/Named full rating"
MAILISH = {"email", "essay", "paper", "doc", "code_comment", "report"}
BOX_ENV = {"MODE": "clean", "VIEWS_DIR": str(SSD / "e2e292/views_p3"), "PU_DIR": str(SSD / "e2e292/pu_p3"), "VDIR": str(SSD / "e2e292/variant_p3"),
           "PYTHONPATH": "/mnt/usb/satoshis_data/claude_ml/libs", "HF_HOME": "/mnt/usb/satoshis_data/claude_ml/hf", "TMPDIR": "/mnt/usb/satoshis_data/claude_ml/tmp",
           "PYTHONUNBUFFERED": "1", "NO_NEURAL": "1", "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True", "V87_FIX": "1"}
# public entry id -> corpus slugs (cid with '-' -> '_' is always tried; these add the 217 slug and known aliases)
EXTRA_SLUGS = {"mike-hearn": ["mike_hearn_pre2009"], "craig-wright": ["craig_wright"]}
CODE_LABELS = {"pgp262_zimmermann": "phil_zimmermann", "shareaza20_stokes": "michael_stokes", "exscalibar_wood": "gavin_wood", "todd_2008": "peter_todd",
               "trammell_pre2009": "dustin_trammell", "kaneko_homepage": "isamu_kaneko"}
CODE_SENS = {"hearn_pre2009": "mike_hearn"}                                       # G3: co-authored, sensitivity only
CODE_OLD = {"back_hashcash": "adam_back", "dai_cryptopp": "wei_dai", "finney_rpow": "hal_finney", "leroux_e4m": "paul_le_roux", "sassaman_mixmaster": "len_sassaman",
            "donald_kong": "james_a_donald", "ctl_gnucleus": "john_marshall"}
CTL_CODE = ["satoshi_full", "ctl_wxfb", "russinovich_c", "cogswell_cpp"]
CFG263 = '{"pool":"clean","onepair_orig":false,"allpairs":true,"pairs":{"gh_x":1.0},"norm":"as","K":300}'      # = 296a_code.py CFG


def mod(name, file):
    if name in sys.modules: return sys.modules[name]
    sp = importlib.util.spec_from_file_location(name, HERE / file); m = importlib.util.module_from_spec(sp); sys.modules[name] = m; sp.loader.exec_module(m); return m


def log(*a): print(time.strftime("%H:%M:%S"), *a, flush=True)


def entries():
    """public named entries (candidate_details.json) -> {cid: {kind, slug217, slugs}}"""
    det = json.load(open(ROOT / "research/ranking/candidate_details.json"))["candidates"]; out = {}
    for cid, c in det.items():
        s = c["score"]; slug = s.get("slug"); sl = [cid.replace("-", "_")] + ([slug] if slug else []) + EXTRA_SLUGS.get(cid, [])
        out[cid] = {"kind": c["kind"], "type": s["type"], "slug217": slug, "slugs": list(dict.fromkeys(sl)), "display_name": c["display_name"]}
    return out


def corpus_docs(slug):
    """pre-Nov-2008 attributable documents of one corpus slug -> [(genre, date, text)] (G2-G4)"""
    d = ROOT / "corpus/candidates" / slug; out = []
    if slug == "kevin_hearn":
        f = d / "hearn_posts_all.json_lines"
        for l in open(f):
            x = json.loads(l)
            if str(x.get("sort_date") or "") < CUT and x.get("kind") != "press_quote" and "hearn" in str(x.get("attribution")): out.append(("doc", str(x["sort_date"])[:10], x.get("text") or ""))
        return out
    f = d / "docs.jsonl"
    if not f.exists(): return out
    for l in open(f):
        try: x = json.loads(l)
        except Exception: continue
        dt = str(x.get("date") or x.get("datetime_utc") or "")[:10]
        if len(dt) >= 7 and dt < CUT and (x.get("text") or "").strip(): out.append((str(x.get("genre") or "doc").lower(), dt, x["text"]))
    return out


def person_slugs():
    """every corpus slug of a public (non-group) entry that has a corpus dir"""
    E = entries(); cd = {p.name for p in (ROOT / "corpus/candidates").iterdir() if p.is_dir()}; out = {}
    for cid, e in E.items():
        if e["kind"] == "group": continue
        for s in e["slugs"]:
            if s in cd: out.setdefault(s, []).append(cid)
    return out


# ---------------------------------------------------------------- P1 rows (box)
def rows():
    import pyarrow.parquet as pq
    T = mod("s140", "140_text_store.py"); C = mod("c292", "292_prose_hygiene.py")
    v86 = set(json.load(open(W95 / "names_full.json"))); have = set()
    for f in glob.glob(str(USTORE / "named" / "*.parquet")):
        t = pq.read_table(f, columns=["author", "era"]).to_pydict(); have |= {str(a) for a, e in zip(t["author"], t["era"]) if int(e) <= 2}
    PS = person_slugs(); units = collections.defaultdict(list); summ = {"skipped_existing": [], "units": {}}
    for slug in sorted(PS):
        for g, dt, txt in corpus_docs(slug):
            a = f"cand:{slug}|{g}"
            if f"named|{a}" in v86 or a in have:
                if a not in summ["skipped_existing"]: summ["skipped_existing"].append(a)
                continue
            t = T.clean(txt)
            if len(t) < 60: continue
            units[a].append((int(dt[:4]) * 100 + int(dt[5:7]), t))
    out = []
    for a, docs in sorted(units.items()):
        with tempfile.TemporaryDirectory(dir="/dev/shm") as td:                    # 140 finalize_shard on one shard holding this author only (cb_named_rows.py)
            # finalized under the venue name 'named' so 140's named-venue rules apply (no 40,000-word CAP, era_of(ym)), exactly as the existing named rows
            T.TMP = Path(td) / "tmp"; T.STORE = Path(td) / "store"; sh = T.shard_of(a); (T.TMP / "named").mkdir(parents=True)
            with gzip.open(T.TMP / "named" / f"shard-{sh:02d}.jsonl.gz", "wt") as fo:
                for ym, t in docs: fo.write(json.dumps([a, ym, t]) + "\n")
            T.finalize_shard(("named", sh)); pf = T.STORE / "named" / f"part-{sh:02d}.parquet"
            tb = pq.read_table(pf).to_pydict() if pf.exists() else {"author": [], "era": [], "docs": []}
        s = {"documents_into_140": len(docs), "words_into_140": sum(len(t.split()) for _, t in docs), "eras": {}}
        for aa, e, dd in zip(tb["author"], tb["era"], tb["docs"]):
            cd, rem, ch = C.clean_row(list(dd)); w0 = sum(len(x.split()) for x in dd); w1 = sum(len(x.split()) for x in cd)
            alpha = sum(len(re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", x)) for x in dd)
            r = {"docs_140": len(dd), "words_140": w0, "words_clean": w1, "chunks_141": alpha // 1000, "removed_by_292": dict(rem)}
            if int(e) <= 2 and w1 >= T.MINW: out.append((aa, int(e), cd)); r["row"] = True
            else: r["row"] = False; r["why_not"] = "era 3 (after Oct 2008)" if int(e) > 2 else "< 800 words after cleaning"
            r["below_universe_rule"] = bool(alpha // 1000 < 5 or w0 < 1500); s["eras"][str(e)] = r
        summ["units"][a] = s; log(a, json.dumps(s)[:300])
    C.write_venue(VENUE, out); summ["rows_written"] = [(a, e, sum(len(x.split()) for x in d)) for a, e, d in out]
    OUT.mkdir(parents=True, exist_ok=True); json.dump(summ, open(OUT / "prose_rows.json", "w"), indent=1); log("rows written", len(out))


def prose293():
    env = dict(os.environ, **BOX_ENV, NAMED_EXTRA=VENUE, NAMED_TAG=TAG)
    for st in ("named_extra_prep", "verif_named", "idio_named"):
        r = subprocess.run([sys.executable, str(HERE / "293_prose_phase3.py"), st], env=env); log("293", st, "exit", r.returncode)
        if r.returncode: sys.exit(f"293 {st} failed")


# ---------------------------------------------------------------- P2-P4 placement into the fixed v86 ordering (box)
def place():
    import numpy as np
    os.environ.update(BOX_ENV); T3 = mod("t293", "293_prose_phase3.py"); H1 = T3.h291(); P = mod("p295", "295_prose_full.py"); G = mod("g297", "297_v87_fixes.py")
    vn = json.load(open(W293 / f"vec/satoshi_named{TAG}.json")); vz = np.load(W293 / f"vec/satoshi_named{TAG}.npz"); sv = np.load(W293 / "vec/satoshi.npz")
    inn = json.load(open(W293 / f"idio/satoshi_named{TAG}.json"))["units"]; hup, v10 = T3.up_h1(); P1prod = json.load(open(W293 / "idio/tables.json"))["P1prod"]
    units = sorted(set(vn["units"]) | set(inn)); pool_of = {"comment sites pre": "CP", "usenet+lists pre": "MP", "cryptography + cypherpunks lists before Nov 2008": "CRP", "Stack Overflow 2008-12": "SOP"}
    up = {u: 1.0 for u in units}; upd = collections.defaultdict(dict); guard = {}
    for lab in vz.files:
        if not lab.endswith("|up"): continue
        k0 = lab[:-3]; pk = pool_of[k0.split(" -> ")[1]]; arr = sv[lab].astype(np.float64); x = vz[lab].astype(np.float64)
        if k0.startswith("own e-mail corpus") and pk in ("MP", "CRP"): tp = hup["IM"]
        elif k0.startswith("list member") and v10.get("null: " + k0, {}).get("true_scores"): tp = v10["null: " + k0]["true_scores"]
        else: tp = hup["cross"]
        info = {}; lr = P.lr_fixed_f0(x, arr, tp, H1, info=info); guard[k0] = info
        for j, u in enumerate(vn["units"]):
            if np.isfinite(x[j]): up[u] = max(up[u], float(lr[j])); upd[u][k0] = {"score": float(x[j]), "LR": float(lr[j])}
    T = np.array([inn[u]["T"] if u in inn else np.nan for u in units], float); bb = np.array([inn[u]["bb"] if u in inn else 0 for u in units], int)
    v1, _ = H1.idio_rules(T, bb, np.ones(len(units), int), np.zeros(len(units), int), P1prod); idi = {u: (float(v1[j]) if np.isfinite(v1[j]) else 1.0) for j, u in enumerate(units)}
    O = G.ordering(); ix = {n: i for i, n in enumerate(O["nn"])}; ctl = {"C-P1_C1b": O["c1b"], "C-P2": []}; res = {}
    for u in units:
        if u in ix:                                                                # existing named unit: control C-P2
            j = ix[u]; su, si = float(O["Z"]["ch_up"][j]), float(O["Z"]["ch_idio"][j]); Ls = float(O["L"][j])
            Lp, r, k = G.place(O, su, si, exclude=j); Lr, rr, kr = G.place(O, up[u], idi[u], exclude=j)
            c = {"unit": u, "up_stored": su, "up_recomputed": up[u], "idio_stored": si, "idio_recomputed": idi[u], "LR_stored": Ls, "LR_placed_stored_channels": Lp,
                 "LR_placed_recomputed": Lr, "up_rel": abs(up[u] - su) / su, "idio_equal": idi[u] == si, "LR_equal": Lp == Ls and Lr == Ls}
            ctl["C-P2"].append(c); res[u] = {"existing": True, "LR": Ls, "rank": int((O["L"][O["keep"]] > Ls).sum()) + 1, "up": su, "idio": si}
        else:
            L, r, k = G.place(O, up[u], idi[u]); res[u] = {"existing": False, "LR": L, "rank": r, "K": k, "up": up[u], "idio": idi[u]}
        res[u].update({"up_by_query": upd.get(u, {}), "verifier_key": vn["key"].get(u), "verifier_rows": vn["rows"].get(u, []), "idio_rows": [r_["row"] for r_ in inn.get(u, {}).get("rows", [])]})
    ok = O["c1b"]["K_equal"] and O["c1b"]["LR_equal"] and all(c["up_rel"] < 1e-3 and c["idio_equal"] and c["LR_equal"] for c in ctl["C-P2"])
    ctl["C-P3_293"] = {"verif": vn["control"].get("passed"), "idio": json.load(open(W293 / f"idio/satoshi_named{TAG}.json"))["control"]}
    ctl["passed"] = bool(ok and vn["control"].get("passed")); ctl["N"] = O["N"]; ctl["guard"] = guard
    json.dump({"design": "298 pre-registration 30 Nov 2026 ~18:15 (P1-P5)", "controls": ctl, "units": res}, open(OUT / "prose_place.json", "w"), indent=1, default=float)
    log("place controls", {k: v for k, v in ctl.items() if k not in ("C-P2", "guard")}, "C-P2 ok", all(c["up_rel"] < 1e-3 and c["idio_equal"] and c["LR_equal"] for c in ctl["C-P2"]), len(ctl["C-P2"]))
    for u, r in sorted(res.items(), key=lambda x: -x[1]["LR"]): log(f"  {u:50s} LR {r['LR']:.4g} rank {r['rank']:,} up {r['up']:.3g} idio {r['idio']:.3g} {'(stored)' if r['existing'] else '(placed)'}")
    if not ctl["passed"]: sys.exit("prose placement control failed")


# ---------------------------------------------------------------- K1-K4 knowledge (box)
def know():
    import numpy as np
    os.environ["V87_FIX"] = "1"; G = mod("g297", "297_v87_fixes.py"); F = mod("f215", "215_fusion.py"); T = mod("s140", "140_text_store.py"); assert G.FIX
    Z, newt, rep = G.scan_table(); keys, ven, words = Z["keys"], Z["venue"], Z["words"].astype(np.int64)
    BANDS = ((120, 800), (800, 3000), (3000, 15000), (15000, 10 ** 9)); TOP = ["time-stamping", "proof-of-work", "digital cash", "cryptography", "P2P"]
    ref = {}
    for v in G.KVEN:
        for lo, hi in BANDS:
            m = np.flatnonzero((ven == v) & (words >= lo) & (words < hi))
            if len(m) >= 200: ref[(v, lo)] = (m, np.sort(newt[m], axis=0))
    def band(w): return next((lo for lo, hi in BANDS if lo <= w < hi), None)
    def lr_ext(v, w, c, drop=None):
        lo = band(w)
        if lo is None or (v, lo) not in ref: return None, None
        m, S = ref[(v, lo)]; n = len(m) - (1 if drop is not None else 0); best, which = 1.0, -1
        for t in range(5):
            if c[t] <= 0: continue
            ge = len(S) - np.searchsorted(S[:, t], c[t], side="left") - (1 if drop is not None and newt[drop, t] >= c[t] else 0)
            sh = (ge + 1) / (n + 1)
            if sh < best: best, which = sh, t
        lr = float(F.p_to_lr(best, k=5)) if which >= 0 else 1.0
        return lr, (f"topic '{TOP[which]}' x{int(c[which])}, share >= {best:.2g} ({v}, {lo}+ words band; x5 topics)" if which >= 0 else "no topic match")
    # K3 control: held-out production rows reproduce 297 topic_items
    rng = np.random.default_rng(0); ctl = {}
    for v in ("lists", "slashdot"):
        m = np.flatnonzero(ven == v); kc = collections.Counter(F.unit_key(v, k) for k in keys[m]); single = np.array([i for i in m if kc[F.unit_key(v, keys[i])] == 1])
        pick = rng.choice(single, min(300, len(single)), replace=False)                  # units with one backbone row (a unit's item is the max over its rows)
        ti = G.topic_items(F, keys[m], ven[m], words[m], newt[m]); bad = 0; n = 0
        for i in pick:
            lr, _ = lr_ext(v, int(words[i]), newt[i], drop=i)
            if lr is None: continue
            n += 1; prod = ti.get(F.unit_key(v, keys[i]), (1.0, ""))[0]
            if not (abs(lr - prod) < 1e-9 or (lr <= 1.0 and prod <= 1.0)): bad += 1
        ctl[v] = {"rows": n, "mismatch": bad}
    ctl["passed"] = all(c["mismatch"] == 0 and c["rows"] > 0 for c in ctl.values()); log("K3", ctl)
    if not ctl["passed"]: json.dump({"control": ctl}, open(OUT / "know.json", "w"), indent=1); sys.exit("know control failed")
    res = {}
    for slug, cids in sorted(person_slugs().items()):
        U = collections.defaultdict(list)
        for g, dt, txt in corpus_docs(slug):
            t = T.clean(txt)
            if len(t) >= 60: U[g].append(t)
        for g, ts in sorted(U.items()):
            seen = set(); u = [t for t in ts if not (t[:200] in seen or seen.add(t[:200]))]; text = "\n\n".join(u)[:600_000]; nw = len(text.split())
            if nw < 120: res[f"named|cand:{slug}|{g}"] = {"slug": slug, "words": nw, "LR": None, "why": "< 120 words (163 minimum)"}; continue
            st = collections.Counter(); c = G.count_on("\n\n".join(G.transform(x, st) for x in u)[:600_000]); c0 = G.count_off(text)
            v = "lists" if g in MAILISH else "slashdot"; lr, why = lr_ext(v, nw, np.array(c))
            sens = {vv: lr_ext(vv, nw, np.array(c))[0] for vv in G.KVEN}; sv_ = sorted(x for x in sens.values() if x is not None)
            res[f"named|cand:{slug}|{g}"] = {"slug": slug, "genre": g, "words": nw, "counts_on": [int(x) for x in c], "counts_off": [int(x) for x in c0], "ref_venue": v, "LR": lr, "why": why,
                                              "sensitivity_by_venue": sens, "sens_min_median_max": [sv_[0], sv_[len(sv_) // 2], sv_[-1]] if sv_ else None, "f2_blanked": dict(st)}
            log(f"know {slug}|{g}: words {nw} counts {c} -> {lr} ({why})")
    json.dump({"design": "298 pre-registration K1-K4", "control": ctl, "units": res}, open(OUT / "know.json", "w"), indent=1, default=float)


# ---------------------------------------------------------------- C1-C3 code (box)
def code_extract():
    cv = ROOT / "analysis/cache/codeviews"; rep = {}
    for lab in list(CODE_LABELS) + list(CODE_SENS):
        pv = json.load(open(CODE / lab / "PROVENANCE.json")); src = CODE / lab / "src"; cdir = pv.get("code_dir"); d = Path(cdir) if cdir and Path(cdir).is_absolute() else (CODE / lab / cdir if cdir else src)      # code_dir is relative to the label dir
        skip = (pv.get("skip_re_basename") or "$^").split("  (")[0]                                                  # basename rule (the note after two spaces is prose)
        # C1: one copy per identical file (content hash), relative layout kept, own scratch tree under CODE/<lab>/nf298_dedup
        dd = CODE / lab / "nf298_dedup"
        if dd.exists(): shutil.rmtree(dd)
        seen = {}; kept = 0; dup = 0
        for f in sorted(d.rglob("*")):
            if not f.is_file() or not f.name.lower().endswith((".cpp", ".cc", ".c", ".cxx", ".h", ".hpp")): continue
            if re.search(skip, f.name) or re.search(pv.get("skip_re") or "$^", str(f.relative_to(src))): continue
            h = hashlib.sha256(f.read_bytes()).hexdigest()
            if h in seen: dup += 1; continue
            seen[h] = f; o = dd / f.relative_to(d); o.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(f, o); kept += 1
        lines = sum(open(f, errors="replace").read().count("\n") for f in dd.rglob("*") if f.is_file())
        r = subprocess.run([sys.executable, str(HERE / "150_code_views.py"), "extract", "dir", f"nf298_{lab}", str(dd)], env=dict(os.environ, **BOX_ENV))
        rep[lab] = {"dir": str(d), "files": kept, "duplicates_dropped": dup, "lines": lines, "exit": r.returncode, "cache": str(cv / f"nf298_{lab}.npz")}; log("extract", lab, rep[lab])
    json.dump(rep, open(OUT / "code_extract.json", "w"), indent=1)


def code_query():
    os.environ.update(BOX_ENV); Q = mod("q263", "263_code_metric_query.py"); cv = ROOT / "analysis/cache/codeviews"
    Q.NAMED = sorted(p.stem for p in cv.glob("nf298_*.npz")) + list(CODE_OLD) + CTL_CODE; log("named:", Q.NAMED)
    Q.main("linear", CFG263, "nf298_code")
    r = json.load(open(ROOT / "analysis/results/code_metric/query_nf298_code.json")); ref = json.load(open(ROOT / "analysis/results/code_metric/query_dd296a_code.json"))
    c = {k: {"score": [r["named"][k]["score"], ref["named"][k]["score"]], "rank": [r["named"][k]["rank_in_gh"], ref["named"][k]["rank_in_gh"]]} for k in ("satoshi_full", "ctl_gnucleus")}
    ok = all(abs(v["score"][0] - v["score"][1]) < 1e-3 and v["rank"][0] == v["rank"][1] for v in c.values()); log("C3", c, ok)
    json.dump({"C3": c, "passed": ok}, open(OUT / "code_control.json", "w"), indent=1)
    if not ok: sys.exit("code control failed")


# ---------------------------------------------------------------- A1 activity (box)
def lachesis():
    """the BitcoinTalk posts of 'Lachesis' (bitcointalk_bulk early_posts) -> corpus/candidates/lachesis/docs.jsonl (genre forum, source bitcointalk)"""
    d = ROOT / "corpus/candidates/lachesis"; d.mkdir(parents=True, exist_ok=True); n = 0
    with open(d / "docs.jsonl", "w") as fo:
        for f in sorted(glob.glob("/mnt/usb/satoshis_data/bitcointalk_bulk/early_posts/posts_20*.jsonl.gz")):
            for l in gzip.open(f, "rt", encoding="utf-8", errors="replace"):
                x = json.loads(l)
                if str(x.get("author_handle")).lower() != "lachesis": continue                 # the export stores the handle as 'lachesis'
                ds = str(x.get("datetime_source") or ""); fo.write(json.dumps({"author": "lachesis", "date": ds[:10], "datetime_utc": None, "datetime_source": ds, "genre": "forum", "source": "bitcointalk",
                                                                              "source_url": x.get("source_url") or f"https://bitcointalk.org/index.php?topic={x.get('thread_id')}", "title": x.get("title"), "text": x.get("text") or ""}) + "\n"); n += 1
    (d / "SOURCES.md").write_text(f"# 'Lachesis' (BitcoinTalk)\n\nBuilt by analysis/scripts/298_named_full.py stage lachesis ({time.strftime('%Y-%m-%d')}): every post with author_handle 'lachesis' (case-insensitive) in the public\n"
                                  f"figshare BitcoinTalk export held on the box (/mnt/usb/satoshis_data/bitcointalk_bulk/early_posts, 2009-2012; quotes removed by the publisher). {n} posts.\n"
                                  "datetime_source is the export's own time field (site clock); datetime_utc is left null.\n")
    log("lachesis posts", n)


def activity():
    os.environ.setdefault("ACT_OUT", "analysis/results/named_full/activity"); assert "named_full" in os.environ["ACT_OUT"]
    A = mod("a241", "241_activity.py"); A.EXTRA_MEMBERS["aaron-swartz"] = ["hn|aaronsw"]; A.main()


def members():
    """raw family values of every named candidate's member units in the live universe (units.npz; read-only), for the 240 patch / audit"""
    import numpy as np
    z = np.load(SSD / "fusion/units.npz", allow_pickle=True); idx = {str(n): i for i, n in enumerate(z["names"])}; fams = ("prose", "timing", "clock", "know", "addr", "alibi")
    NC = json.load(open(ROOT / "analysis/results/fusion/named_candidates.json"))["candidates"]; out = {}
    extra = {"david_schwartz": ["mail|davids@webmaster.com"], "aaron_swartz": ["hn|aaronsw"], "kevin_hearn": ["person|kevin_hearn"]}
    for slug, c in list(NC.items()) + [(k, {"members": v}) for k, v in extra.items()]:
        rows = {}
        for k in c.get("members", []):
            j = idx.get(k)
            rows[k] = None if j is None else {f: float(z[f][j]) for f in fams} | {"words": float(z["words"][j]), "vpool": bool(z["vpool"][j])}
        out[slug] = rows
    json.dump(out, open(OUT / "members.json", "w"), indent=1); log("members", {k: len(v) for k, v in out.items()})


# ---------------------------------------------------------------- items + audit (laptop)
if __name__ == "__main__":
    st = sys.argv[1]
    if st in ("items", "audit"):
        sys.path.insert(0, str(HERE)); M = mod("n298b", "298b_named_items.py"); getattr(M, st)()
    else:
        {"rows": rows, "prose293": prose293, "place": place, "know": know, "code_extract": code_extract, "code_query": code_query, "lachesis": lachesis, "activity": activity, "members": members}[st]()
