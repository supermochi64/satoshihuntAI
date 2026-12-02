"""298 laptop stages `items` and `audit` (imported by 298_named_full.py; rules in 298's docstring, pre-registered 30 Nov 2026 ~18:15).

items  -> analysis/results/named_full/named_items.json: per 217 slug the new / replaced items in named_candidates.json format (family, lr, why) plus
          calibration, source, dimension; `items_v87` = the complete replacement item list for the v87 merge; `entries` = per public entry id the radar
          axes (README section 4 definitions on the post-merge family values) and a per-axis status, read by 240 under NAMED_FULL=1.
audit  -> analysis/results/named_full/audit.json and research_notes/Named full rating/audit.md: per entry and dimension the status before (live v86
          candidates.json) and after, the data held, what is publicly obtainable, words and lines.
Inputs copied from the box: prose_rows.json, prose_place.json, know.json, members.json, code_extract.json, code_control.json, activity/entries.json,
analysis/results/code_metric/query_nf298_code.json."""
import collections, json, math, os, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "analysis/results/named_full"; NOTES = ROOT / "research_notes/Named full rating"
Q, W, XI = 0.8, 0.5, 0.5; CUT = "2008-11-01"; AX = ("prose", "knowledge", "timing", "code", "hard_trace", "activity")
N_V86 = 1247682
MAILISH = {"email", "essay", "paper", "doc", "code_comment", "report"}
CODE_OF = {"nf298_pgp262_zimmermann": "phil_zimmermann", "nf298_shareaza20_stokes": "michael_stokes", "nf298_exscalibar_wood": "gavin_wood", "nf298_todd_2008": "peter_todd",
           "nf298_trammell_pre2009": "dustin_trammell", "nf298_kaneko_homepage": "isamu_kaneko", "back_hashcash": "adam_back", "dai_cryptopp": "wei_dai",
           "finney_rpow": "hal_finney", "leroux_e4m": "paul_le_roux", "sassaman_mixmaster": "len_sassaman", "donald_kong": "james_a_donald", "ctl_gnucleus": "john_marshall"}
CODE_DESC = {"nf298_pgp262_zimmermann": "PGP 2.6.2 (MIT release, Oct 1994), files under his copyright; Info-ZIP, RSAREF, contrib, getopt dropped; core co-edited by Lankester, Finney, Gutmann, Plumb (noted)",
             "nf298_shareaza20_stokes": "Shareaza 2.0.0.0 core source (first GPL release, Jul 2004; sole original author until the release); RSA MD4/MD5, Gladman SHA, MIDL / wizard files dropped",
             "nf298_exscalibar_wood": "Geddei / Geddeinite 0.5.0 (Exscalibar, Mar 2004; every copyright header 'Gav Wood')",
             "nf298_todd_2008": "his 2008 GitHub firmware repositories (alternate-pace, meter-clock, 64-bit-counter; identical files once)",
             "nf298_trammell_pre2009": "spamhole 0.1 (2003), enumIAX 0.4a (2006), libfindrtp 0.4b (2007)",
             "nf298_kaneko_homepage": "his self-published 1998-2000 homepage C / C++ samples (neural-net samples, AnimeBody, Car / Wire MFC demos, Qstart; MFC wizard files dropped)",
             "back_hashcash": "hashcash 1.22 C", "dai_cryptopp": "Crypto++ 5.5.2 C++", "finney_rpow": "RPOW 1.2.0 C", "leroux_e4m": "E4M C", "sassaman_mixmaster": "Mixmaster C",
             "donald_kong": "Kong C++", "ctl_gnucleus": "Gnucleus 0.8 / 0.8.1 (Jun 2000, Windows MFC Gnutella client; the project's existing cache)"}
ENTRY_SLUG = {"neal-king": "king_oksman_bry", "vladimir-oksman": "king_oksman_bry", "charles-bry": "king_oksman_bry"}
SELF = {"bilal-khalid", "debo-guido", "jorg-molt", "phil-wilson", "ronald-kua-maria", "stephen-mollah"}
# publicly obtainable data, per entry and dimension, where nothing could be measured (from the 30 Nov collection reports; corpus/candidates/*/SOURCES.md)
NODATA = {
    ("dorian-nakamoto", "prose"): "no public writing before Nov 2008 located (his engineering work was not published); only a 2014 statement, after the period",
    ("isamu-kaneko", "prose"): "his public writing is Japanese (2channel posts, Winny documents); the verifier and idiolect views are English-only, so not measurable with the same scorer",
    ("jed-mccaleb", "prose"): "no public pre-Nov-2008 English text located (eDonkey / Overnet era forums not archived publicly); his BitcoinTalk posts start Jul 2010, after the period",
    ("jed-mccaleb", "code"): "eDonkey2000 / Overnet were closed source; his public GitHub starts 2014",
    ("neal-king", "prose"): "only patent filings (attorney-drafted, several inventors): not attributable single-author prose", ("vladimir-oksman", "prose"): "only patent filings (attorney-drafted, several inventors): not attributable single-author prose",
    ("charles-bry", "prose"): "only patent filings (attorney-drafted, several inventors): not attributable single-author prose",
    ("david-chaum", "code"): "no public pre-2009 C/C++ by him (DigiCash software was proprietary)", ("elon-musk", "code"): "no public pre-2009 code by him",
    ("jack-dorsey", "code"): "no public pre-2009 code by him (his dispatch software was proprietary)", ("mark-karpeles", "code"): "his public pre-2009 code is PHP, outside the validated C/C++ metric",
    ("michael-clear", "prose"): "no attributable pre-Nov-2008 text located (only a co-authored 2009 TCD technical report)", ("michael-clear", "code"): "no public pre-2009 code by him located",
    ("ross-ulbricht", "prose"): "his single-author MS thesis is dated 2009 (after the period); his journal papers are multi-author", ("ross-ulbricht", "code"): "no public pre-2009 code by him",
    ("shinichi-mochizuki", "code"): "no public code (mathematician)", ("vili-lehdonvirta", "code"): "no public pre-2009 C/C++ by him", ("john-nash", "code"): "no programming record",
    ("lachesis", "prose"): "only BitcoinTalk posts from 2010 (after the period); the pre-Nov-2008 rule excludes them, as for every BitcoinTalk account", ("lachesis", "code"): "no code attributable to the handle",
    ("michael-weber", "prose"): "no attributable public writing located (operator of AnonymousSpeech / Vistomail; the services' pages are company text)", ("michael-weber", "code"): "no public code attributable to him",
    ("vinnie-falco", "prose"): "no attributable pre-Nov-2008 text collected (BearShare-era forums not held)", ("vinnie-falco", "code"): "BearShare was closed source; his earliest public C++ (DSPFilters) is copyright 2009, after the period",
    ("erik-westra", "code"): "his public pre-2009 code is Python (wxPython), outside the validated C/C++ metric",
    ("john-marshall", "prose"): "no attributable text collected; one mail-address universe unit carries his handle, but no source documents that it is him, so it is not linked",
    ("michael-stokes", "prose"): "no attributable text collected; the Shareaza project's public mail address (several people) is a universe unit but is not linked",
    ("aaron-swartz", "code"): "his public pre-2009 code is Python (web.py), outside the validated C/C++ metric", ("kevin-hearn", "code"): "WinMX / Tixati are closed source",
    ("david-schwartz", "code"): "no whole pre-2009 C/C++ program by him is held (only posted fragments)", ("peter-todd", "prose"): "no public pre-Nov-2008 prose located; his writing starts 2010",
    ("gavin-andresen", "code"): "no pre-2009 C/C++ released by him (QvLib 1.0 is by Paul Strauss)", ("mike-hearn", "code"): "only autopackage files co-authored with Hongli Lai (G3: sensitivity, no item)",
    ("bram-cohen", "code"): "his public code (BitTorrent) is Python, outside the validated C/C++ metric", ("ian-grigg", "code"): "his public code (Ricardo / SOX) is Java, outside the validated C/C++ metric",
    ("nick-szabo", "code"): "no public pre-2009 code by him", ("tim-may", "code"): "no public code by him", ("dave-kleiman", "code"): "no public pre-2009 code by him",
    ("ray-dillinger", "code"): "no whole pre-2009 C/C++ program by him is held", ("martti-malmi", "code"): "no public pre-2009 C/C++ by him", ("craig-wright", "code"): "no public pre-2009 C/C++ attributable to him is known",
    ("isamu-kaneko", "code_note"): "Winny's source was never officially published; leaked copies are not used",
    ("dorian-nakamoto", "code"): "no public code by him", ("king_oksman_bry", "code"): "no public code by them", ("neal-king", "code"): "no public code by him", ("vladimir-oksman", "code"): "no public code by him",
    ("charles-bry", "code"): "no public code by him", ("shinichi-mochizuki", "prose_note"): "mathematics papers: running English prose with inline formula fragments",
}
for s in SELF:
    NODATA[(s, "prose")] = "no public writing before Nov 2008 located (every trace dates from 2015 or later)"; NODATA[(s, "code")] = "no public pre-2009 code located"


def l10(x): return math.log10(max(x, 1e-300))
def clip(x): return round(max(0.0, min(1.0, x)), 3)
def effc(lr): return max(1.0, (1 - Q) * lr + Q)                      # controllable families (prose, timing, clock, code)
def effk(lr): return max(1.0, (1 - W) + W * lr)                       # knowledge
def p_to_lr(p, k=1): p = min(1.0, max(1e-12, p * k)); return XI * p ** (XI - 1.0)
def jl(p, d=None):
    p = Path(p)
    return json.load(open(p)) if p.exists() else d


def load():
    det = json.load(open(ROOT / "research/ranking/candidate_details.json"))["candidates"]
    live = {c["id"]: c for c in json.load(open(ROOT / "docs/data/candidates.json"))["candidates"] if c.get("named")}
    NC = json.load(open(ROOT / "analysis/results/fusion/named_candidates.json"))["candidates"]
    S = {k: jl(OUT / f) for k, f in (("rows", "prose_rows.json"), ("place", "prose_place.json"), ("know", "know.json"), ("mem", "members.json"), ("cx", "code_extract.json"), ("cc", "code_control.json"))}
    S["code"] = jl(ROOT / "analysis/results/code_metric/query_nf298_code.json"); S["act"] = (jl(OUT / "activity/entries.json") or {}).get("entries", {})
    S["act_live"] = (jl(ROOT / "analysis/results/activity/entries.json") or {}).get("entries", {})
    return det, live, NC, S


def slug_of(cid, c):
    if cid in ENTRY_SLUG: return ENTRY_SLUG[cid]
    if cid in SELF: return "self_claimants"
    return c["score"].get("slug") or cid.replace("-", "_")


def corpus_slugs(cid, slug):
    s = [cid.replace("-", "_"), slug] + (["mike_hearn_pre2009"] if cid == "mike-hearn" else [])
    return [x for x in dict.fromkeys(s) if (ROOT / "corpus/candidates" / x).is_dir()]


def corpus_words(slugs):
    pre = post = 0; nd = 0; genres = collections.Counter()
    for s in slugs:
        f = ROOT / "corpus/candidates" / s / "docs.jsonl"
        if s == "kevin_hearn": f = ROOT / "corpus/candidates/kevin_hearn/hearn_posts_all.json_lines"
        if not f.exists(): continue
        for l in open(f):
            try: x = json.loads(l)
            except Exception: continue
            d = str(x.get("date") or x.get("sort_date") or x.get("datetime_utc") or ""); w = len(str(x.get("text") or "").split()); nd += 1
            if d[:10] and d[:10] < CUT: pre += w; genres[str(x.get("genre") or x.get("kind"))] += w
            else: post += w
    return {"documents": nd, "words_pre_nov2008": pre, "words_later": post, "genres_pre": dict(genres)}


def code_item(lab, r):
    lr = r.get("lr_tq") if r.get("lr_tq") is not None else r.get("lr_t"); which = "lr_tq" if r.get("lr_tq") is not None else "lr_t"
    return lr, which


def items():
    det, live, NC, S = load(); place = (S["place"] or {}).get("units", {}); know = (S["know"] or {}).get("units", {}); mem = S["mem"] or {}
    code_named = (S["code"] or {}).get("named", {}); ncand = {}; entries = {}
    pcal = "R7 refit G-verified table at N 1,247,682 (bins 1 | 2-3 | 4-10 | 11-30 | 31-100 | 101-1 % | 1-10 % | rest -> LR 45,243 | 45,243 | 9,542 | 253 | 253 | 12.6 | 0.70 | 0.70); stranger mean LR 1; cross-fitted slope 1.14 [1.07, 1.23]; a weak, controllable channel"
    kcal = "163 topic counters with 297 F2/F3 corrections; share of the reference venue x size band at or above the count (unit counted as one more row), best of 5 topics, Beta(0.5, 1) p_to_lr with x5 (215 prep step 3)"
    ccal = "263 whole-program metric, chosen linear configuration B0 (296a CFG); LR = KDE density ratio of held-out true pairs vs strangers in a window of 0.5-2x the target's lines (lr_t) and the query's lines (lr_tq); Bitcoin v0.1 itself scores lr_t 19.1 / lr_tq 3.9 against its own full code base"
    by_slug = collections.defaultdict(list)
    for cid, c in det.items(): by_slug[slug_of(cid, c)].append(cid)
    for slug, cids in sorted(by_slug.items()):
        c0 = det[cids[0]]; kind = c0["kind"]
        if kind == "group": continue
        cs = sorted({s for cid in cids for s in corpus_slugs(cid, slug)}); nc = NC.get(slug, {}); new = []; dropped = []
        # prose (P5): best placed / stored unit of his corpus slugs
        pu = {u: r for u, r in place.items() if u.split("|")[1][5:] in cs}
        if pu:
            bu = max(pu, key=lambda u: (pu[u]["LR"], u)); b = pu[bu]
            new.append({"family": "prose", "lr": b["LR"], "dimension": "prose", "calibration": pcal, "source": "analysis/results/named_full/prose_place.json (298 P1-P5; 293 named units, v86 ordering)",
                        "why": f"rank-calibrated text match of his own pre-Nov-2008 corpus (K_sum2, cleaned, v86 full-universe ordering, 298 placement): best unit {bu}, " + (f"its stored v86 value (reproduced by control C-P2) " if b.get("existing") else f"placed at K_sum2 position {b['rank']:,} of {N_V86:,} ") +
                               "(units: " + ", ".join(f"{u} {pu[u]['LR']:.3g}" for u in sorted(pu)) + ")"})
        dropped += [it["why"][:80] for it in nc.get("items", []) if it["family"] == "prose"]
        # knowledge (K1-K4)
        ku = {u: r for u, r in know.items() if r.get("slug") in cs and r.get("LR") is not None}
        if ku:
            bu = max(ku, key=lambda u: (ku[u]["LR"], u)); b = ku[bu]
            if b["LR"] > 1: new.append({"family": "know", "lr": b["LR"], "dimension": "knowledge", "calibration": kcal, "source": "analysis/results/named_full/know.json (298 K1-K4)",
                                         "why": f"topic counter on his own pre-Nov-2008 text ({bu}, {b['words']:,} words): {b['why']}; sensitivity over the nine venues min / median / max {b['sens_min_median_max']}"})
        # code (C1-C4)
        cl = [lab for lab, s in CODE_OF.items() if s == slug and lab in code_named]
        for lab in cl:
            r = code_named[lab]; lr, which = code_item(lab, r)
            if lr is None: continue
            new.append({"family": "code", "lr": float(lr), "dimension": "code", "calibration": ccal, "source": "analysis/results/code_metric/query_nf298_code.json (298 C1-C4)",
                        "why": f"robust whole-program code metric (263 B0) of {CODE_DESC.get(lab, lab)} against Bitcoin v0.1: score {r['score']}, rank {r['rank_in_gh']:,} of {r['of']:,} GitHub programs, "
                               f"{which} {lr} (~{r['lines_est']:,} lines)"})
        if cl: dropped += [it["why"][:80] for it in nc.get("items", []) if it["family"] == "code"]
        keep = [it for it in nc.get("items", []) if it["family"] != "prose" and not (cl and it["family"] == "code")]
        best = {}
        for it in new:
            if it["family"] not in best or it["lr"] > best[it["family"]]["lr"]: best[it["family"]] = it
        v87 = keep + [{k: v for k, v in it.items()} for it in best.values()]
        prop = {"aaron_swartz": ["hn|aaronsw"]}.get(slug, [])
        ncand[slug] = {"label": nc.get("label", c0["display_name"]), "entry_ids": cids, "in_217_input": slug in NC, "members": nc.get("members", []), "members_proposed": prop,
                       "corpus_slugs": cs, "items_new": new, "items_dropped": dropped, "items_v87": v87}
    # per entry: axes (README section 4 on the post-merge family values) and status
    for cid, c in det.items():
        slug = slug_of(cid, c); kind = c["kind"]; lv = live.get(cid, {}); lf = lv.get("fit") or {}
        if kind == "group":
            entries[cid] = {"kind": "group", "slug": None, "axes": None, "status": {a: "not a single identity (composite or institutional theory): no single text, code or posting record to rate" for a in AX}}; continue
        nc = ncand.get(slug, {}); v87 = nc.get("items_v87", []); mrow = [r for r in (mem.get(slug) or {}).values() if r] + ([r for k, r in (mem.get(cid.replace("-", "_")) or {}).items() if r] if cid.replace("-", "_") != slug else [])
        fam = lambda f: max([1.0] + [float(r[f]) for r in mrow])
        def itm(f, scen_ok=False):
            v = 1.0
            for it in v87:
                if it["family"] != f or (it.get("scenario") and not scen_ok): continue
                v = max(v, float(it["lr"]) if "lr" in it else p_to_lr(it["p"], it.get("k", 1)) if "p" in it else 1.0)
            return v
        prose_raw = max(fam("prose"), itm("prose")); know_raw = max(fam("know"), itm("know")); tim = fam("timing"); clk = fam("clock"); code_items = [it for it in v87 if it["family"] == "code"]
        pu = [it for it in nc.get("items_new", []) if it["family"] == "prose"]; vp_mem = any(r.get("vpool") for r in mrow)
        ax = {"prose": clip(l10(effc(prose_raw)) / 2) if (pu or vp_mem or mrow) else None,
              "knowledge": clip(l10(effk(know_raw)) / 2),
              "timing": clip(l10(effc(tim) * effc(clk)) / 2) if mrow else None,
              "code": clip(l10(max(max(float(it["lr"]) for it in code_items), 1.0)) / 2) if code_items else None,
              "hard_trace": lf.get("hard_trace") if lf else None}
        st = {}
        st["prose"] = ("measured: " + (pu[0]["why"][:160] if pu else "member account(s) in the v86 ordering")) if ax["prose"] is not None else ("no public data: " + NODATA.get((cid, "prose"), "no attributable pre-Nov-2008 text collected"))
        kn = [it for it in nc.get("items_new", []) if it["family"] == "know"]; ku = [u for u, r in ((S["know"] or {}).get("units", {})).items() if r.get("slug") in nc.get("corpus_slugs", [])]
        st["knowledge"] = "measured" + (f": topic counter on {len(ku)} own corpus unit(s)" if ku else "") + (" and member account(s)" if mrow else "") + ("; hand-coded items kept" if any(it["family"] == "know" for it in v87 if it not in kn) else "") \
            if (ku or mrow or any(it["family"] == "know" for it in v87)) else "no public data: no text to count topics in and no knowledge item"
        st["timing"] = "measured: member account(s) in the venue timing screens (215)" if mrow else "no calibrated timing rule for its sources (298 T1: the 215 timing and clock items are population screens of held venues; no member account)"
        st["code"] = ("measured: " + code_items[0]["why"][:170]) if code_items else ("no public data: " + NODATA.get((cid, "code"), "no public pre-2009 C/C++ attributable to the person located"))
        st["hard_trace"] = ("measured: item held (see evidence)" if (lf.get("hard_trace") or 0) > 0 else "measured: no posting-host or positive dated item among his member accounts and items") if lf.get("hard_trace") is not None \
            else "no public data: no member account or physical item to check (posting-host, dated artefact and court items cannot be collected from public text)"
        a = S["act"].get("named:" + cid) or S["act_live"].get("named:" + cid) or {}
        st["activity"] = (f"measured: r {a.get('r'):+.3f}, p {a.get('p'):.3g} in {a.get('population_label', a.get('population_source'))} ({a.get('n_window')} events)" if a.get("testable") else "not testable: " + str(a.get("reason") or "no dated posts in a held source"))
        if not st["knowledge"].startswith("measured"): ax["knowledge"] = None
        ax["activity"] = None                                                         # 240 record() sets activity from RANK_ACT
        if slug == "aaron_swartz":                                                    # member values come from the PROPOSED member hn|aaronsw (needs the user's OK)
            for a_ in ("prose", "knowledge", "timing"): st[a_] += " [includes the proposed member account hn|aaronsw, not yet accepted]"
        entries[cid] = {"kind": kind, "slug": slug, "axes": ax, "status": st, "raw": {"prose": prose_raw, "know": know_raw, "timing": tim, "clock": clk, "code": max([1.0] + [float(it["lr"]) for it in code_items])}}
    res = {"_doc": "298 (30 Nov 2026): named candidates rated on every dimension with the universe's methods. candidates.<slug>.items_v87 replaces named_candidates.json "
                   "candidates.<slug>.items for the v87 merge (v84 prose items dropped, code items replaced by 263 B0, topic-counter know items added); members_proposed needs the "
                   "user's OK. entries.<id> feeds 240 under NAMED_FULL=1. Pre-registration: analysis/scripts/298_named_full.py docstring.",
           "calibration": {"prose": pcal, "knowledge": kcal, "code": ccal}, "controls": {"prose": (S["place"] or {}).get("controls", {}).get("passed"), "knowledge": (S["know"] or {}).get("control"),
                                                                                             "code": S["cc"]}, "candidates": ncand, "entries": entries}
    json.dump(res, open(OUT / "named_items.json", "w"), indent=1, default=float); print("named_items:", len(ncand), "slugs,", len(entries), "entries")


def audit():
    det, live, NC, S = load(); NI = json.load(open(OUT / "named_items.json")); rows = []; cnt = collections.Counter()
    cx = S["cx"] or {}; cn = (S["code"] or {}).get("named", {})
    for cid, c in det.items():
        lv = live.get(cid, {}); lf = lv.get("fit"); e = NI["entries"][cid]; slug = e.get("slug"); cs = corpus_slugs(cid, slug) if slug else []
        cw = corpus_words(cs) if cs else {}
        nc = NC.get(slug or "", {}); has_item = {f: any(it["family"] == f for it in nc.get("items", [])) for f in ("prose", "know", "code")}
        row = {"id": cid, "display_name": c["display_name"], "kind": c["kind"], "slug": slug, "corpus_slugs": cs, "corpus": cw, "dims": {}}
        for a in AX:
            if c["kind"] == "group":
                b = af = "not_single_identity"
            else:
                v0 = (lf or {}).get(a); v1 = (e["axes"] or {}).get(a) if a != "activity" else None
                fam = {"prose": "prose", "knowledge": "know", "code": "code"}.get(a)
                b = "measured" if v0 is not None else ("measured_hidden" if fam and has_item.get(fam) and a == "prose" else "missing")
                s1 = e["status"][a]
                af = "measured" if s1.startswith("measured") or s1.startswith("item held") else ("not_testable" if s1.startswith("not testable") else "no_public_data")
                if a == "activity":
                    af = "measured" if s1.startswith("measured") else "not_testable"
                if b == "missing":
                    b = "measurable_but_missing" if (a == "prose" and cw.get("words_pre_nov2008", 0) >= 800) else "no_value"
            held = None
            if a == "prose": held = {k: cw.get(k) for k in ("words_pre_nov2008", "words_later", "documents")} if cw else None
            if a == "code":
                labs = [l for l, s in CODE_OF.items() if s == slug]; held = {l: {"lines_est": cn.get(l, {}).get("lines_est"), "lines_counted": (cx.get(l.replace("nf298_", "")) or {}).get("lines")} for l in labs} or None
            row["dims"][a] = {"before": b, "after": af, "value_before": (lf or {}).get(a), "value_after": (e["axes"] or {}).get(a) if e["axes"] else None, "status_after": e["status"][a], "data_held": held}
            cnt[(a, "before", b)] += 1; cnt[(a, "after", af)] += 1
        rows.append(row)
    summ = {a: {"before": {k[2]: v for k, v in cnt.items() if k[0] == a and k[1] == "before"}, "after": {k[2]: v for k, v in cnt.items() if k[0] == a and k[1] == "after"}} for a in AX}
    json.dump({"_doc": "298 audit (30 Nov 2026): per public named entry and dimension, status before (live v86 docs/data/candidates.json) and after (298 named_items.json)", "summary": summ, "entries": rows},
              open(OUT / "audit.json", "w"), indent=1, default=float)
    print(json.dumps(summ, indent=1)); audit_md()


def audit_md():
    A = json.load(open(OUT / "audit.json")); NI = json.load(open(OUT / "named_items.json")); NOTES.mkdir(parents=True, exist_ok=True)
    ab = {"measured": "M", "measured_hidden": "M (hidden)", "measurable_but_missing": "missing", "no_value": "-", "not_single_identity": "group", "no_public_data": "no data", "not_testable": "n/t"}
    L = ["# Named candidates: rating audit per dimension (30 Nov 2026, script 298)", "",
         "Every publicly proposed entry of the live ranking (59), per dimension. Before = live v86 `docs/data/candidates.json`; after = `analysis/results/named_full/named_items.json`",
         "(same scorers and calibration as the universe units; rules pre-registered in `analysis/scripts/298_named_full.py`). Prose, timing, code and activity are",
         "controllable and can only raise a score; a low value is never evidence against anyone. Values are the radar axes (0-1, README section 4).", "",
         "M = measured, M (hidden) = an item existed but 240 did not show it (has_pool gate), missing = public text held but not scored, n/t = not testable, - = no value.", "",
         "## Counts", "", "| dimension | before | after |", "|---|---|---|"]
    for a, v in A["summary"].items(): L.append(f"| {a} | " + ", ".join(f"{ab.get(k, k)} {n}" for k, n in sorted(v['before'].items())) + " | " + ", ".join(f"{ab.get(k, k)} {n}" for k, n in sorted(v['after'].items())) + " |")
    L += ["", "## Per entry", "", "| entry | pre-Nov-2008 words held | prose | knowledge | timing | code | hard trace | activity |", "|---|---|---|---|---|---|---|---|"]
    for r in sorted(A["entries"], key=lambda r: (r["kind"] == "group", r["display_name"])):
        def cell(a):
            d = r["dims"][a]; v0, v1 = d["value_before"], d["value_after"]
            f = lambda x: "" if x is None else f" {x:.2f}"
            return f"{ab.get(d['before'], d['before'])}{f(v0)} → {ab.get(d['after'], d['after'])}{f(v1)}"
        L.append(f"| {r['display_name']} | {(r['corpus'] or {}).get('words_pre_nov2008', 0):,} | " + " | ".join(cell(a) for a in AX) + " |")
    L += ["", "## Status and reason after this pass", ""]
    for r in sorted(A["entries"], key=lambda r: (r["kind"] == "group", r["display_name"])):
        if r["kind"] == "group": continue
        L.append(f"**{r['display_name']}** (corpus: {', '.join(r['corpus_slugs']) or 'none'}; documents {(r['corpus'] or {}).get('documents', 0)}, words before Nov 2008 {(r['corpus'] or {}).get('words_pre_nov2008', 0):,}, later {(r['corpus'] or {}).get('words_later', 0):,})")
        for a in AX: L.append(f"- {a}: {r['dims'][a]['status_after']}")
        L.append("")
    L += ["Groups (" + ", ".join(r["display_name"] for r in A["entries"] if r["kind"] == "group") + "): not a single identity in every dimension; no text, code or posting record of one person to rate.", ""]
    (NOTES / "audit.md").write_text("\n".join(L)); print("wrote", NOTES / "audit.md")
