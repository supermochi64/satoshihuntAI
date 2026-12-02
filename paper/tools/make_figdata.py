#!/usr/bin/env python3
"""Generate the coordinate tables and LaTeX tables of the paper from the public result files.

Inputs (read only, all public):
  docs/data/candidates.json                       final publication ranking (codenamed)
  docs/data/activity.json                         public activity calendars (codenamed leads: quarterly3 only)
  analysis/results/fusion/simulation*.json        planted-author identifiability runs
  analysis/results/deobf/rj_bench.json            verifier on the Riddell-Juola corpus
  analysis/results/code_views/bench_gcj.json      robust code views on Google Code Jam
  analysis/results/verifier_v4/bench_minch5.json  verifier benchmark (same person, other era / site)

Outputs:
  paper/figures/data/*.dat   pgfplots coordinate tables
  paper/tables/*.tex         booktabs / longtable bodies

Run from anywhere with plain python3:  python3 paper/tools/make_figdata.py
Nothing here invents a number: every value is copied or reformatted from the inputs.
"""
import json
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
PAPER = os.path.dirname(HERE)
ROOT = os.path.dirname(PAPER)
FIG = os.path.join(PAPER, "figures", "data")
TAB = os.path.join(PAPER, "tables")
os.makedirs(FIG, exist_ok=True)
os.makedirs(TAB, exist_ok=True)


def load(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return json.load(fh)


R = load("docs/data/candidates.json")
META = R["meta"]
CANDS = R["candidates"]
BYID = {c["id"]: c for c in CANDS}


def tex(s):
    """Escape plain text for LaTeX."""
    s = s.replace("\\", r"\textbackslash{}")
    for a, b in [("&", r"\&"), ("%", r"\%"), ("$", r"\$"), ("#", r"\#"), ("_", r"\_"),
                 ("{", r"\{"), ("}", r"\}"), ("~", r"\textasciitilde{}"), ("^", r"\^{}")]:
        s = s.replace(a, b)
    # opening single quotes: 'X -> `X
    s = re.sub(r"(^|[\s(])'", r"\1`", s)
    s = s.replace("Karpeles", r"Karpel\`es").replace("Jorg ", r"J\"org ")
    s = s.replace("Teichmuller", r"Teichm\"uller").replace("Ducree", r"Ducr\'ee")
    return s


def sci(x, digits=2):
    """siunitx-ready number string, e.g. 5.03e-3."""
    if x is None:
        return "{--}"
    if x == 0:
        return "0"
    e = int(math.floor(math.log10(abs(x))))
    m = x / 10 ** e
    m = round(m, digits)
    if abs(m) >= 10:
        m /= 10
        e += 1
    return f"{m:.{digits}f}e{e}"


KIND = {"public_candidate": "Proposed", "precursor_author": "Precursor",
        "screen_lead": "Screen lead", "claimant": "Claimant", "group": "Group"}
STATUS = {"OPEN": "Open", "REJECTED_CONDITIONAL": "Rej.\\ (cond.)", "REJECTED": "Rejected", "WEAK": "Weak"}
FAMILY = {"precursor": "precursor", "prose": "prose", "knowledge": "knowledge", "code_robust": "code",
          "address": "host", "timing": "timing", "clock": "clock", "alibi": "alibi",
          "hard_item": "hard item", "name_prior": "real name", "idiolect_variants": "idiolect",
          "soft_opportunity": "soft opportunity", "activity": "activity"}


def basis(c):
    items = [e for e in c.get("evidence", []) if e.get("counts", True) and abs(e.get("log10_lr") or 0) >= 0.05]
    items.sort(key=lambda e: -abs(e["log10_lr"]))
    if c["kind"] == "group":
        return "unscored"
    if not items:
        return "no evidence"
    return ", ".join(f"{FAMILY.get(e['channel'], e['channel'])} {e['log10_lr']:+.2f}".replace("-", "$-$") for e in items[:3])


def lead_venue(c):
    """Short venue label for a codenamed lead, derived only from its public tagline."""
    t = re.sub(r"^Lead L-\d+:\s*", "", c.get("tagline", ""))
    linked = t.startswith("linked")
    rules = [("Wikipedia", "Wikipedia"), ("anonymous-remailer", "Usenet remailer nym"),
             ("list, Usenet, Slashdot and Wikipedia", "lists, Usenet, Slashdot, Wikipedia"),
             ("Slashdot and Reddit", "Slashdot, Reddit"), ("Usenet and list", "Usenet, lists"),
             ("driver-development", "driver newsgroup"), ("Microsoft developer", "MS developer groups"),
             ("mailing-list / Usenet", "lists/Usenet e-mail"), ("Usenet author", "Usenet"),
             ("Stack Overflow", "Stack Overflow"), ("Slashdot", "Slashdot"), ("Reddit", "Reddit")]
    lab = t
    for key, val in rules:
        if key in t:
            lab = val
            break
    if t.startswith("mailing-list / Usenet") and "Microsoft" in t:
        lab = "lists/Usenet, MS groups"
    return lab + (", linked" if linked else "")


def display(c):
    if c["kind"] == "screen_lead":
        return f"{c['display_name']} ({lead_venue(c)})"
    return c["display_name"]


# ---------------------------------------------------------------- (b) top-20 posteriors
top = sorted([c for c in CANDS if not c.get("beyond_top100")], key=lambda c: c["rank"])[:20]
with open(os.path.join(FIG, "top20.dat"), "w") as fh:
    fh.write("pos posterior log10lr kind label\n")
    for i, c in enumerate(reversed(top)):
        k = {"public_candidate": 0, "precursor_author": 1, "screen_lead": 2}.get(c["kind"], 3)
        lab = c["display_name"].replace(" ", "~")
        fh.write(f"{i + 1} {c['posterior']:.6e} {c['log10_lr']:.3f} {k} {{{lab}}}\n")
with open(os.path.join(FIG, "top20_labels.tex"), "w") as fh:
    labels = [tex(c["display_name"]) for c in reversed(top)] + [r"\emph{None of the 7.4\,M (P(none))}"]
    fh.write("\\def\\TopTwentyLabels{" + ",".join("{" + l + "}" for l in labels) + "}\n")
    fh.write(f"\\def\\PNone{{{META['p_none']:.6f}}}\n")
for kind, name in [("public_candidate", "top20_pub.dat"), ("precursor_author", "top20_pre.dat"),
                   ("screen_lead", "top20_lead.dat")]:
    with open(os.path.join(FIG, name), "w") as fh:
        fh.write("posterior pos\n")
        for i, c in enumerate(reversed(top)):
            if c["kind"] == kind:
                fh.write(f"{c['posterior']:.6e} {i + 1}\n")
with open(os.path.join(FIG, "top20_none.dat"), "w") as fh:
    fh.write("posterior pos\n")
    fh.write(f"{META['p_none']:.6e} {len(top) + 1}\n")

# ---------------------------------------------------------------- (c) sensitivity across PI
# main setting = own-analysis (PI 0, idiolect family counted, soft opportunity items at LR 1)
pi_cols = [(0.0, None), (0.05, "PI0.05"), (0.2, "PI0.2"), (0.5, "PI0.5")]
recomp = {r["setting"]: r for r in META["sensitivity_table"]["recomputed"]}
series = ["l-591", "l-772", "adam-back", "wei-dai", "nick-szabo", "david-chaum", "hal-finney", "dorian-nakamoto"]
with open(os.path.join(FIG, "sens_pi.dat"), "w") as fh:
    fh.write("PI pnone " + " ".join(s.replace("-", "") for s in series) + "\n")
    for pi, key in pi_cols:
        row = [f"{pi:.2f}"]
        pn = META["p_none"] if key is None else recomp[key]["p_none"]
        row.append(f"{pn:.6f}")
        for s_ in series:
            c = BYID[s_]
            v = c["posterior"] if key is None else c["sensitivity"][key]
            row.append(f"{max(v, 1e-12):.6e}")
        fh.write(" ".join(row) + "\n")

# sensitivity table
cols = [("main", None), ("PI0.05", "PI0.05"), ("PI0.2", "PI0.2"), ("PI0.5", "PI0.5"), ("Q0.5", "Q0.5"),
        ("Q0.95", "Q0.95"), ("opp_full", "opp_full"), ("no_activity", "no_activity"),
        ("activity_undamped", "activity_undamped"), ("23nov_main", "23nov_main")]
rows = []
rows.append(("$P(\\text{none})$", [META["p_none"]] + [recomp[k]["p_none"] for _, k in cols[1:]], "fix"))
rows.append(("Best posterior", [recomp["main"]["best_posterior"]] + [recomp[k]["best_posterior"] for _, k in cols[1:]], "sci"))
for s_ in ["l-591", "l-564", "l-349", "l-223", "l-772", "l-161", "adam-back", "wei-dai", "nick-szabo", "david-chaum", "hal-finney",
           "dorian-nakamoto", "ray-dillinger", "paul-le-roux", "david-schwartz"]:
    c = BYID[s_]
    vals = [c["posterior"]] + [c["sensitivity"][k] for _, k in cols[1:]]
    rows.append((tex(c["display_name"]), vals, "sci"))
with open(os.path.join(TAB, "sensitivity_rows.tex"), "w") as fh:
    for name, vals, fmt in rows:
        if fmt == "fix":
            cells = [f"{v:.3f}" for v in vals]
        else:
            cells = ["\\num{" + sci(v, 1) + "}" for v in vals]
        fh.write(name + " & " + " & ".join(cells) + " \\\\\n")
        if name == "Best posterior":
            fh.write("\\midrule\n")
best_names = [recomp[k]["best"].replace("Lead ", "") for _, k in cols[1:]]
with open(os.path.join(TAB, "sensitivity_best.tex"), "w") as fh:
    fh.write("Best entry & " + tex(recomp["main"]["best"].replace("Lead ", "")) + " & " + " & ".join(tex(b) for b in best_names) + " \\\\\n")

# ---------------------------------------------------------------- (d) LR histogram
h = META["lr_histogram"]
edges = h["edges_log10"]
with open(os.path.join(FIG, "lrhist.dat"), "w") as fh:
    fh.write("lo hi count countidio\n")
    for i, (a, b) in enumerate(zip(edges[:-1], edges[1:])):
        if a < 1e-10 - 1e-12:  # skip LR <= 1 bins (the LR = 1 bin is reported in the caption)
            continue
        n0, n1 = h["counts_main"][i], h["counts_no_idio"][i]
        if b > 50:
            continue
        fh.write(f"{max(a, 0):.2f} {b:.2f} {n0} {n1}\n")

# closed version for ybar interval (last row = closing edge); keeps bins up to the last non-empty one
rows_h = []
for i, (a, b) in enumerate(zip(edges[:-1], edges[1:])):
    if a < 1e-10 - 1e-12 or b > 50:
        continue
    rows_h.append((max(a, 0), b, h["counts_main"][i], h["counts_no_idio"][i]))
last = max(i for i, r in enumerate(rows_h) if r[2] > 0 or r[3] > 0)
rows_h = rows_h[: last + 1]
with open(os.path.join(FIG, "lrhist_closed.dat"), "w") as fh:
    fh.write("lo count countnoidio\n")
    for a, b, n0, n1 in rows_h:
        fh.write(f"{a:.2f} {n0 if n0 > 0 else 'nan'} {n1 if n1 > 0 else 'nan'}\n")
    a, b, n0, n1 = rows_h[-1]
    fh.write(f"{b:.2f} {n0 if n0 > 0 else 'nan'} {n1 if n1 > 0 else 'nan'}\n")
lr1 = h["counts_main"][edges.index(-1e-09)]
n_ge = lambda t: sum(n for a, n in zip(edges[:-1], h["counts_main"]) if a >= t - 1e-9)
with open(os.path.join(FIG, "lrhist_meta.tex"), "w") as fh:
    fh.write(f"\\def\\NLRone{{{lr1:,}}}\n".replace(",", "{,}"))
    fh.write(f"\\def\\LogM{{{math.log10(META['universe_size']):.3f}}}\n")
    fh.write(f"\\def\\NgeTwo{{{n_ge(2.0)}}}\\def\\NgeTwoHalf{{{n_ge(2.5)}}}\\def\\NgeThree{{{n_ge(3.0)}}}\n")
    fh.write(f"\\def\\NwithEv{{{sum(n for a, n in zip(edges[:-1], h['counts_main']) if a > 0):,}}}\n".replace(",", "{,}"))

# ---------------------------------------------------------------- (e) identifiability
sims = [("simulation.json", "A_any_unit", "Q 0.8, any unit"),
        ("simulation.json", "B_unit_with_800_words", "Q 0.8, $\\geq$800 words"),
        ("simulation_q05.json", "B_unit_with_800_words", "Q 0.5, $\\geq$800 words"),
        ("simulation_q0.json", "B_unit_with_800_words", "Q 0 (no disguise), $\\geq$800 words"),
        ("simulation_sbb.json", "B_unit_with_800_words", "SBB bound, Q 0.8, $\\geq$800 words")]
idrows = []
for i, (f, key, lab) in enumerate(sims):
    d = load("analysis/results/fusion/" + f)
    s = d[key]
    with open(os.path.join(FIG, f"ident{i}.dat"), "w") as fh:
        fh.write("k p\n")
        for k, kk in [(1, "P_rank1"), (10, "P_top10"), (100, "P_top100"), (1000, "P_top1000")]:
            fh.write(f"{k} {100 * s[kk]:.4f}\n")
    q = s["planted_log10LR_q50_q90_q99_max"]
    idrows.append((lab, d["nsim"], s["P_rank1"], s["P_top10"], s["P_top100"], s["P_top1000"], s["median_rank"], q[2], q[3]))
with open(os.path.join(TAB, "ident_rows.tex"), "w") as fh:
    for lab, n, p1, p10, p100, p1000, med, q99, mx in idrows:
        fh.write(f"{lab} & {100 * p1:.3f} & {100 * p10:.2f} & {100 * p100:.2f} & {100 * p1000:.1f} & "
                 f"\\num{{{int(med)}}} & {q99:.2f} & {mx:.2f} \\\\\n")

# ---------------------------------------------------------------- calibration panels
rj = load("analysis/results/deobf/rj_bench.json")
rjrows = [("Ordinary", "S:ordinary_loo_control_pool"), ("Control", "S:control"), ("Obfusc.", "S:obfuscation"),
          ("Imitation", "S:imitation"), ("RT de", "S:backtranslation_de"), ("RT ja", "S:backtranslation_ja"),
          ("RT de+ja", "S:backtranslation_de_ja")]
with open(os.path.join(FIG, "calib_rj.dat"), "w") as fh:
    fh.write("x label top1 chance top5\n")
    for i, (lab, k) in enumerate(rjrows):
        v = rj[k]
        fh.write(f"{i} {{{lab}}} {v['top1']:.4f} {v['chance_top1']:.4f} {v['top1_of_5']:.4f}\n")
gcj = load("analysis/results/code_views/bench_gcj.json")
gcrows = [("Layout", "layout Y"), ("Naming", "naming N"), ("Layout+naming", "layout+naming"),
          ("Robust (struct.)", "structure only (P2+T2+S2)"), ("Robust fusion", "FUSION robust + shape + comments")]
with open(os.path.join(FIG, "calib_gcj.dat"), "w") as fh:
    fh.write("x label plain obf\n")
    for i, (lab, k) in enumerate(gcrows):
        fh.write(f"{i} {{{lab}}} {gcj[k]['plain'][0]:.4f} {gcj[k]['obfuscated'][0]:.4f}\n")
bench = load("analysis/results/verifier_v4/bench_minch5.json")
with open(os.path.join(TAB, "verifier_bench_rows.tex"), "w") as fh:
    for r in bench["results"]:
        if r["views"] != "S+L wL0.3":
            continue
        name = " ".join(r["test"].split())
        cross = name.startswith("CROSS ")
        name = name.replace("CROSS ", "")
        src, dst = [p.strip().split() for p in name.split("->")]
        venue = {"slashdot": "Slashdot", "reddit": "Reddit", "hn": "HN", "usenet": "Usenet"}
        period = {"pre": "pre-2008", "any": "any year", "post": "post-2008"}
        def fmt(parts, default_venue):
            if parts[0] in venue:
                v, rest = venue[parts[0]], parts[1:]
            else:
                v, rest = default_venue, parts
            rest = [period.get(x, x.replace("-", "--")) for x in rest]
            return " ".join([v] + rest)
        label = fmt(src, "") + r" $\rightarrow$ " + fmt(dst, venue[src[0]])
        if cross:
            label += r"$^{\ast}$"
        fh.write(f"{label} & \\num{{{r['queries']}}} & \\num{{{r['pool']}}} & "
                 f"{100 * r['top1']:.1f} & {100 * r['top10']:.1f} & {100 * r['top1pct']:.1f} \\\\\n")

# ---------------------------------------------------------------- ranking tables
def row(c, short=False):
    share = c.get("share_listed")
    share_s = f"{100 * share:.2f}" if share is not None else "{--}"
    cells = [str(c["rank"]), tex(display(c)), KIND[c["kind"]], f"\\num{{{c['log10_lr']:.2f}}}", "\\num{" + sci(c["posterior"], 2) + "}",
             share_s, STATUS.get(c["status"], c["status"])]
    if not short:
        cells.append(tex(basis(c)).replace(r"\$-\$", "$-$"))
    return " & ".join(cells) + r" \\"


with open(os.path.join(TAB, "top25_rows.tex"), "w") as fh:
    for c in sorted(CANDS, key=lambda c: c["rank"])[:25]:
        fh.write(row(c) + "\n")
with open(os.path.join(TAB, "full_rows.tex"), "w") as fh:
    prev_beyond = False
    for c in sorted(CANDS, key=lambda c: c["rank"]):
        if c.get("beyond_top100") and not prev_beyond:
            fh.write("\\midrule\n\\multicolumn{8}{l}{\\emph{Beyond the top 100: every other publicly proposed name, claimant and group theory}}\\\\\n\\midrule\n")
            prev_beyond = True
        fh.write(row(c) + "\n")

# ---------------------------------------------------------------- null table
with open(os.path.join(TAB, "nulls_rows.tex"), "w") as fh:
    for n in META["nulls"]:
        res = n["result"]
        test = re.sub(r"\s*\(V\d+\)", "", n["test"])
        res = re.sub(r"^NULL:?\s*", "", res)
        fh.write(f"{tex(test)} & {tex(n['scope'])} & {tex(res) if res else 'null'} \\\\\n")

# ---------------------------------------------------------------- macros with headline numbers
kn = {k["label"]: k for k in META["key_numbers"]}
with open(os.path.join(TAB, "numbers.tex"), "w") as fh:
    fh.write(f"\\def\\Muniverse{{\\num{{{META['universe_size']}}}}}\n")
    fh.write(f"\\def\\PnoneMain{{{META['p_none']:.3f}}}\n")
    fh.write(f"\\def\\PnoneOld{{{META['p_none_23nov_main']:.3f}}}\n")
    fh.write(f"\\def\\NEntries{{{META['n_entries']}}}\n")
    fh.write(f"\\def\\NBeyond{{{META['n_beyond_top100']}}}\n")
    b = BYID["adam-back"]
    fh.write(f"\\def\\BestPost{{{100 * b['posterior']:.2f}}}\n")
    fh.write(f"\\def\\BestLog{{{b['log10_lr']:.2f}}}\n")
    l = BYID["l-772"]
    fh.write(f"\\def\\LeadLog{{{l['log10_lr']:.2f}}}\n")
    fh.write(f"\\def\\LeadLR{{\\num{{{l['lr']:.0f}}}}}\n")
    fh.write(f"\\def\\LeadPost{{\\num{{{l['posterior']:.2e}}}}}\n")
    top1 = sorted(CANDS, key=lambda c: c["rank"])[0]
    rec = {r["setting"]: r for r in META["sensitivity_table"]["recomputed"]}
    fh.write(f"\\def\\TopName{{{tex(top1['display_name'].replace('Lead ', ''))}}}\n")
    fh.write(f"\\def\\TopLog{{{top1['log10_lr']:.2f}}}\n")
    fh.write(f"\\def\\TopLogExact{{{top1['log10_lr']:.3f}}}\n")
    fh.write(f"\\def\\TopLR{{\\num{{{top1['lr']:.0f}}}}}\n")
    fh.write(f"\\def\\TopPostPct{{{100 * top1['posterior']:.3f}}}\n")
    fh.write(f"\\def\\TopGap{{\\num{{{META['universe_size'] / top1['lr']:.0f}}}}}\n")
    fh.write(f"\\def\\PnoneMainFour{{{META['p_none']:.4f}}}\n")
    fh.write(f"\\def\\PnoneNoAct{{{rec['no_activity']['p_none']:.4f}}}\n")
    fh.write(f"\\def\\PnoneActUndamped{{{rec['activity_undamped']['p_none']:.4f}}}\n")
    fh.write(f"\\def\\NoActBestPct{{{100 * rec['no_activity']['best_posterior']:.3f}}}\n")
    fh.write(f"\\def\\ActUndBestPct{{{100 * rec['activity_undamped']['best_posterior']:.3f}}}\n")
    fh.write(f"\\def\\ListedSharePct{{{100 * sum(c['posterior'] for c in CANDS if not c.get('beyond_top100')):.2f}}}\n")

# ---------------------------------------------------------------- (c2) sensitivity across Q and P(none) per setting
qser = ["l-591", "l-564", "l-772", "l-161", "adam-back", "hal-finney", "ray-dillinger"]
with open(os.path.join(FIG, "sens_q.dat"), "w") as fh:
    fh.write("Q " + " ".join(s.replace("-", "") for s in qser) + "\n")
    for q, key in [(0.5, "Q0.5"), (0.8, None), (0.95, "Q0.95")]:
        vals = [BYID[s]["posterior"] if key is None else BYID[s]["sensitivity"][key] for s in qser]
        fh.write(f"{q:.2f} " + " ".join(f"{v:.6e}" for v in vals) + "\n")
with open(os.path.join(FIG, "pnone.dat"), "w") as fh:
    fh.write("setting pnone\n")
    lab = {"main": "main", "PI0.05": "PI 0.05", "PI0.2": "PI 0.2", "PI0.5": "PI 0.5", "Q0.5": "Q 0.5",
           "Q0.95": "Q 0.95", "opp_full": "opp full", "no_activity": "no act",
           "activity_undamped": "act undamp", "23nov_main": "23 Nov"}
    for r in META["sensitivity_table"]["recomputed"]:
        if r["setting"] in lab:
            fh.write("{" + lab[r["setting"]] + "} " + f"{r['p_none']:.5f}\n")

# ---------------------------------------------------------------- (b) generated figure code for the top-20 chart
COLK = {"public_candidate": "colPub", "precursor_author": "colPre", "screen_lead": "colLead"}
labs = [tex(c["display_name"]) for c in reversed(top)] + [r"\textit{None of the 7.4\,M units}"]
with open(os.path.join(PAPER, "figures", "top20.tex"), "w") as fh:
    fh.write("% generated by tools/make_figdata.py -- do not edit\n")
    fh.write("\\begin{tikzpicture}\n\\begin{axis}[\n")
    fh.write("  xbar, bar shift=0pt, xmode=log, log origin x=infty, bar width=4.2pt,\n")
    fh.write("  scale only axis, width=0.56\\columnwidth, height=9.0cm, xmin=1e-6, xmax=1,\n")
    fh.write("  ytick={1,...,%d}, yticklabel style={font=\\scriptsize}, xticklabel style={font=\\scriptsize},\n" % len(labs))
    fh.write("  yticklabels={" + ",".join("{" + l + "}" for l in labs) + "},\n")
    fh.write("  ymin=0.3, ymax=%.1f, enlarge y limits=false, axis x line*=bottom, axis y line*=left,\n" % (len(labs) + 0.7))
    fh.write("  xlabel={Posterior $P(H_i\\mid E)$ at the main setting}, xlabel style={font=\\footnotesize},\n")
    fh.write("  xmajorgrids, grid style={black!12}, tick align=outside, legend style={font=\\scriptsize, at={(0.5,1.01)}, anchor=south, draw=none, legend columns=2, column sep=6pt}, legend cell align=left,\n")
    fh.write("]\n")
    for kind, name in [("screen_lead", "Screen lead (codenamed)"), ("precursor_author", "Precursor author"), ("public_candidate", "Publicly proposed")]:
        pts = " ".join(f"({c['posterior']:.6e},{i + 1})" for i, c in enumerate(reversed(top)) if c["kind"] == kind)
        if not pts:
            continue
        fh.write(f"\\addplot[draw={COLK[kind]}!90!black, fill={COLK[kind]}!75] coordinates {{{pts}}};\n")
        fh.write(f"\\addlegendentry{{{name}}}\n")
    fh.write(f"\\addplot[draw=black!60, fill=black!25] coordinates {{({META['p_none']:.6e},{len(labs)})}};\n")
    fh.write("\\addlegendentry{$P(\\text{none})$}\n")
    for i, c in enumerate(reversed(top)):
        fh.write(f"\\node[font=\\tiny, anchor=west, text=black!70] at (axis cs:{c['posterior']*1.12:.6e},{i + 1}) {{{100 * c['posterior']:.3f}\\,\\%}};\n")
    fh.write(f"\\node[font=\\tiny, anchor=east, text=black] at (axis cs:{META['p_none']*0.9:.6e},{len(labs)}) {{{100 * META['p_none']:.1f}\\,\\%}};\n")
    fh.write("\\end{axis}\n\\end{tikzpicture}\n")

# ---------------------------------------------------------------- (f) activity family (241): calendar, strips, table
# Public input only: docs/data/activity.json. Codenamed leads carry only `quarterly3` there (9 window quarters at
# levels 0 = none, 1 = below the entry's own median non-zero quarter, 2 = at or above); nothing finer is used for them.
import datetime as _dt

ACT = load("docs/data/activity.json")
AMETA = ACT["meta"]
ACAND = ACT["candidates"]
SRC_SHORT = {"slashdot": "Slashdot", "reddit": "Reddit", "hn": "HN", "soall": "Stack Overflow", "nntp": "Usenet",
             "wiki": "Wikipedia", "mail": "lists", "btalk": "BitcoinTalk", "osr": "OSR"}


def _d(s):
    return _dt.date.fromisoformat(s)


ext0, ext1 = _d(AMETA["extended"][0]), _d(AMETA["extended"][1])
win0, win1 = _d(AMETA["window"][0]), _d(AMETA["window"][1])
cal0 = ext0 - _dt.timedelta(days=ext0.weekday())          # Monday of the first week
nweeks = (ext1 - cal0).days // 7 + 1
PITCH_X, CELL_W, PITCH_Y, CELL_H = 1.04, 0.88, 1.30, 1.12   # mm
LABEL_W = 25.0
STRIP_H, STRIP_GAP = 2.5, 0.75


def xpos(day):
    """continuous x (mm) of a date; a day lies inside its week cell"""
    return LABEL_W + (day - cal0).days / 7.0 * PITCH_X


def cal_level(n):
    return 0 if n == 0 else 1 if n == 1 else 2 if n <= 3 else 3 if n <= 7 else 4


daily = ACT["satoshi"]["daily"]
with open(os.path.join(FIG, "activity_daily.dat"), "w") as fh:
    fh.write("date week weekday events level\n")
    day = ext0
    while day <= ext1:
        n = daily.get(day.isoformat(), 0)
        fh.write(f"{day.isoformat()} {(day - cal0).days // 7} {day.weekday()} {n} {cal_level(n)}\n")
        day += _dt.timedelta(days=1)

QUARTERS_A = AMETA["quarters"]
MON_COV = (AMETA["months"][0], AMETA["months"][-1])


def quarterly3_of(monthly, cov):
    """Same rule as analysis/scripts/240_publication_ranking.py quarterly3(); used for Satoshi's reference strip only."""
    vals = []
    for qs in QUARTERS_A:
        y, q = int(qs[:4]), int(qs[-1])
        ms = [f"{y}-{3 * (q - 1) + k:02d}" for k in (1, 2, 3)]
        ms = [m for m in ms if cov[0] <= m <= cov[1]]
        vals.append(sum(monthly.get(m, 0) for m in ms) if ms else None)
    nz = sorted(v for v in vals if v)
    if not nz:
        med = 0.0
    elif len(nz) % 2:
        med = float(nz[len(nz) // 2])
    else:
        med = (nz[len(nz) // 2 - 1] + nz[len(nz) // 2]) / 2
    return [None if v is None else (0 if v == 0 else (1 if v < med else 2)) for v in vals]


def qbounds(qs):
    y, q = int(qs[:4]), int(qs[-1])
    a = _dt.date(y, 3 * (q - 1) + 1, 1)
    b = _dt.date(y + 1, 1, 1) if q == 4 else _dt.date(y, 3 * q + 1, 1)
    return a, b


top10 = sorted([c for c in CANDS if not c.get("beyond_top100")], key=lambda c: c["rank"])[:10]
strips = [("Satoshi (reference)", quarterly3_of(ACT["satoshi"]["monthly"], MON_COV), None, None)]
for c in top10:
    a = ACAND.get(c["id"], {})
    src = SRC_SHORT.get(a.get("source_id"), "no source")
    lab = f"{c['rank']}\\enspace {tex(c['display_name'].replace('Lead ', ''))}, {src}"
    q3 = a.get("quarterly3")
    if a.get("testable"):
        note = f"${a['r']:+.2f}$ / {a['p']:.3f}".replace("+", "{+}").replace("-", "-")
    elif a.get("n_window") is not None:
        note = f"n.t. ({a['n_window']} in $W$)"
    else:
        note = "no data"
    strips.append((lab, q3, note, c))
with open(os.path.join(FIG, "activity_strips.dat"), "w") as fh:
    fh.write("row label " + " ".join(QUARTERS_A) + " note\n")
    for i, (lab, q3, note, c) in enumerate(strips):
        qq = " ".join("nan" if q3 is None or v is None else str(v) for v in (q3 or [None] * len(QUARTERS_A)))
        fh.write(f"{i} {{{lab}}} {qq} {{{note or '--'}}}\n")

CALCOL = ["black!7", "colOut!28", "colOut!50", "colOut!75", "colOut!100!black"]
STRCOL = ["black!7", "colLead!38", "colLead!90"]
y_cal_top = 0.0
out = ["% generated by tools/make_figdata.py from docs/data/activity.json -- do not edit",
       "\\begin{tikzpicture}[x=1mm, y=1mm, font=\\scriptsize]"]
# calendar: rows Monday (top) .. Sunday (bottom); columns = weeks
day = ext0
while day <= ext1:
    w = (day - cal0).days // 7
    x = LABEL_W + w * PITCH_X
    y = y_cal_top - day.weekday() * PITCH_Y
    lev = cal_level(daily.get(day.isoformat(), 0))
    out.append(f"\\fill[{CALCOL[lev]}] ({x:.3f},{y:.3f}) rectangle ++({CELL_W},{-CELL_H});")
    day += _dt.timedelta(days=1)
y_cal_bot = y_cal_top - 6 * PITCH_Y - CELL_H
out.append(f"\\node[anchor=east, align=right, font=\\scriptsize] at ({LABEL_W - 1.2:.2f},{(y_cal_top + y_cal_bot) / 2:.2f}) "
           "{Satoshi, daily\\\\[-1pt]{\\tiny Mon (top) -- Sun}};")
# window W bracket above the calendar
xa, xb = xpos(win0), xpos(win1 + _dt.timedelta(days=1))
out.append(f"\\draw[black!60] ({xa:.3f},{y_cal_top + 1.6:.2f}) -- ++(0,0.9) -- ({xb:.3f},{y_cal_top + 2.5:.2f}) -- ++(0,-0.9);")
out.append(f"\\node[anchor=south, font=\\tiny, text=black!70, inner sep=1pt] at ({(xa + xb) / 2:.3f},{y_cal_top + 2.5:.2f}) "
           "{window $W$ of the statistic: Nov 2008 -- Dec 2010 (26 months)};")
# month ticks and labels
y_ax = y_cal_bot - 0.6
m = _dt.date(ext0.year, ext0.month, 1)
names = "JFMAMJJASOND"
while m <= ext1:
    x = xpos(m)
    out.append(f"\\draw[black!45] ({x:.3f},{y_ax:.2f}) -- ++(0,-0.8);")
    nxt = _dt.date(m.year + (m.month == 12), m.month % 12 + 1, 1)
    xm = (x + xpos(min(nxt, ext1 + _dt.timedelta(days=1)))) / 2
    out.append(f"\\node[font=\\tiny, text=black!70, inner sep=0pt, anchor=north] at ({xm:.3f},{y_ax - 1.0:.2f}) {{{names[m.month - 1]}}};")
    if m.month == 1 or m == _dt.date(ext0.year, ext0.month, 1):
        out.append(f"\\node[font=\\scriptsize\\bfseries, inner sep=0pt, anchor=north west] at ({x:.3f},{y_ax - 3.6:.2f}) {{{m.year}}};")
    m = nxt
# legend for the calendar: GitHub-style "0 [shades] >=8 per day" in the label column, on the year row
ly = y_ax - 3.6
out.append(f"\\node[font=\\tiny, anchor=north east, inner sep=0pt] at ({LABEL_W - 20.2:.2f},{ly:.2f}) {{0}};")
for i, col in enumerate(CALCOL):
    out.append(f"\\fill[{col}] ({LABEL_W - 19.6 + i * 1.75:.2f},{ly:.2f}) rectangle ++(1.4,-1.4);")
out.append(f"\\node[font=\\tiny, anchor=north west, inner sep=0pt] at ({LABEL_W - 10.5:.2f},{ly:.2f}) {{$\\geq$8/day}};")
# quarterly strips
y0 = ly - 6.0
xend = LABEL_W + nweeks * PITCH_X
x2011 = xpos(_dt.date(2011, 1, 1))
out.append(f"\\node[font=\\tiny, anchor=south, text=black!70, inner sep=1pt] at ({(x2011 + xend) / 2 + 1:.2f},{y0 + 0.2:.2f}) {{$r$ / $p$}};")
for i, (lab, q3, note, c) in enumerate(strips):
    yt = y0 - i * (STRIP_H + STRIP_GAP)
    if i == 1:
        out.append(f"\\draw[black!30] ({LABEL_W - 24:.2f},{yt + STRIP_GAP / 2:.2f}) -- ({xend:.2f},{yt + STRIP_GAP / 2:.2f});")
    out.append(f"\\node[anchor=east, font=\\scriptsize, inner sep=0pt] at ({LABEL_W - 1.2:.2f},{yt - STRIP_H / 2:.2f}) {{{lab}}};")
    if q3 is None:
        out.append(f"\\draw[black!30, densely dotted] ({xpos(qbounds(QUARTERS_A[0])[0]):.3f},{yt:.2f}) rectangle ({xpos(qbounds(QUARTERS_A[-1])[1]):.3f},{yt - STRIP_H:.2f});")
        out.append(f"\\node[font=\\tiny, text=black!60, inner sep=0pt] at ({(xpos(win0) + xpos(win1)) / 2:.2f},{yt - STRIP_H / 2:.2f}) {{no dated posts in a held source}};")
    else:
        for qs, v in zip(QUARTERS_A, q3):
            a_, b_ = qbounds(qs)
            xa_, xb_ = xpos(a_) + 0.15, xpos(b_) - 0.15
            if v is None:
                out.append(f"\\draw[black!30, densely dotted] ({xa_:.3f},{yt:.2f}) rectangle ({xb_:.3f},{yt - STRIP_H:.2f});")
            else:
                out.append(f"\\fill[{STRCOL[v]}] ({xa_:.3f},{yt:.2f}) rectangle ({xb_:.3f},{yt - STRIP_H:.2f});")
    if note:
        out.append(f"\\node[font=\\tiny, anchor=west, inner sep=0pt] at ({x2011 + 0.8:.2f},{yt - STRIP_H / 2:.2f}) {{{note}}};")
# quarter labels under the strips
yq = y0 - len(strips) * (STRIP_H + STRIP_GAP) - 0.3
for qs in QUARTERS_A:
    a_, b_ = qbounds(qs)
    out.append(f"\\node[font=\\tiny, text=black!70, inner sep=0pt, anchor=north] at ({(xpos(a_) + xpos(b_)) / 2:.3f},{yq:.2f}) {{{qs[2:4]}\\,{qs[4:]}}};")
# strip legend
lx2 = LABEL_W
out.append(f"\\node[font=\\tiny, anchor=north west, inner sep=0pt] at ({lx2:.2f},{yq - 3.2:.2f}) {{quarterly level (own scale):}};")
for i, (col, t) in enumerate(zip(STRCOL + [None], ["none", "below own median quarter", "at or above", "no data"])):
    xx = lx2 + 30 + i * 30
    if col:
        out.append(f"\\fill[{col}] ({xx:.2f},{yq - 3.2:.2f}) rectangle ++(3,-1.6);")
    else:
        out.append(f"\\draw[black!30, densely dotted] ({xx:.2f},{yq - 3.2:.2f}) rectangle ++(3,-1.6);")
    out.append(f"\\node[font=\\tiny, anchor=north west, inner sep=0pt] at ({xx + 4:.2f},{yq - 3.2:.2f}) {{{t}}};")
out.append("\\end{tikzpicture}")
with open(os.path.join(PAPER, "figures", "activity.tex"), "w") as fh:
    fh.write("\n".join(out) + "\n")

# table: the most complementary listed entries (lowest p among the testable ones)
testable = [(cid, a) for cid, a in ACAND.items() if a.get("testable")]
testable.sort(key=lambda kv: (kv[1]["p"], -kv[1]["lr_damped"]))
with open(os.path.join(TAB, "activity_rows.tex"), "w") as fh:
    for cid, a in testable[:10]:
        c = BYID[cid]
        name = tex(c["display_name"].replace("Lead ", "")) if c["kind"] == "screen_lead" else tex(c["display_name"])
        fh.write(f"{name} & {c['rank']} & {SRC_SHORT.get(a['source_id'], a['source_id'])} & {a['n_window']} & "
                 f"$" + f"{a['r']:+.2f}".replace("-", "-") + f"$ & {a['p']:.3f} & \\num{{{a['pop_n']}}} & {a['lr_raw']:.2f} & {a['lr_damped']:.2f} \\\\\n")

# macros for the activity text
import collections as _co
src_counts = _co.Counter(SRC_SHORT.get(a["source_id"], a["source_id"]) for _, a in testable)
order = sorted(src_counts.items(), key=lambda kv: (-kv[1], kv[0]))
cal = AMETA["calibration"]
with open(os.path.join(TAB, "activity_numbers.tex"), "w") as fh:
    fh.write(f"\\def\\ActTestableListed{{{len(testable)}}}\n")
    fh.write(f"\\def\\ActListed{{{len(ACAND)}}}\n")
    fh.write(f"\\def\\ActGain{{{sum(1 for _, a in testable if a['lr_damped'] > 1.00005)}}}\n")
    fh.write("\\def\\ActBySource{" + ", ".join(f"{k} {v}" for k, v in order) + "}\n")
    fh.write(f"\\def\\ActRecovery{{{100 * cal['planted_recovery_p05']:.1f}}}\n")
    fh.write(f"\\def\\ActEzero{{{cal['e0_damped']:.5f}}}\n")
    fh.write(f"\\def\\ActEzeroUnd{{{cal['e0_undamped']:.5f}}}\n")
    fh.write(f"\\def\\SatEvents{{{ACT['satoshi']['n_events']}}}\\def\\SatEventsW{{{ACT['satoshi']['n_window']}}}\n")
    rmin = min(v["planted_recovery_p05"] for v in cal["by_source"].values())
    rmax = max(v["planted_recovery_p05"] for v in cal["by_source"].values())
    fh.write(f"\\def\\ActRecMin{{{100 * rmin:.1f}}}\\def\\ActRecMax{{{100 * rmax:.1f}}}\n")


print("wrote", sorted(os.listdir(FIG)), sorted(os.listdir(TAB)))
