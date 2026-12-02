"""Spelling-variety test: separate the two independent dimensions of English spelling.
  Class A (-ise vs -ize):    realise/realize, organise/organize, optimise/optimize, minimise, criticise, ...
  Class B (-our/-re/-ce/-ll-/grey/cheque vs US): colour/color, favour, neighbour, labour, behaviour, centre/center,
                              defence/defense, licence, cancelled/canceled, labelled/labeled, travelled, grey/gray,
                              cheque/check(bank), catalogue/catalog, sceptic/skeptic, programme (non-software).
Typical patterns:   US = A:-ize, B:US     UK (common) = A:-ise, B:Brit     Canada/Oxford = A:-ize, B:Brit
                    Australia/NZ = A:-ise, B:Brit
Code identifiers/UI labels are excluded (serialize, initialize, Minimize-to-tray ...).  Calibrated on authors of known
nationality.  Output: per author (A_ise_share, B_brit_share) with counts."""
import re, sys, json, sqlite3
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from common import *

A = [r"reali[sz]", r"organi[sz]", r"optimi[sz]", r"minimi[sz]", r"maximi[sz]", r"recogni[sz]", r"apologi[sz]",
     r"critici[sz]", r"emphasi[sz](?:e|ed|es|ing)\b", r"summari[sz]", r"standardi[sz]", r"prioriti[sz]", r"utili[sz]",
     r"categori[sz]", r"authori[sz]", r"customi[sz]", r"speciali[sz]", r"generali[sz]", r"centrali[sz]", r"decentrali[sz]",
     r"finali[sz]", r"memori[sz]", r"stabili[sz]", r"synchroni[sz]", r"moderni[sz]", r"characteri[sz]", r"legali[sz]",
     r"monopoli[sz]", r"sympathi[sz]", r"theori[sz]", r"jeopardi[sz]", r"mobili[sz]", r"neutrali[sz]", r"analy[sz](?:e|ed|es|ing)\b"]
B = [(r"colour", r"color"), (r"favour", r"favor"), (r"neighbour", r"neighbor"), (r"labour", r"labor"), (r"behaviour", r"behavior"),
     (r"honour", r"honor"), (r"humour", r"humor"), (r"flavour", r"flavor"), (r"harbour", r"harbor"), (r"rumour", r"rumor"),
     (r"\bcentre", r"\bcenter"), (r"\bmetre", r"\bmeter(?!ed)"), (r"\btheatre", r"\btheater"), (r"defence", r"defense"),
     (r"licence", r"license(?!d)"), (r"offence", r"offense"), (r"cancell(?:ed|ing)", r"cancel(?:ed|ing)\b"),
     (r"labell(?:ed|ing)", r"label(?:ed|ing)\b"), (r"travell(?:ed|ing|er)", r"travel(?:ed|ing|er)\b"),
     (r"modell(?:ed|ing)", r"model(?:ed|ing)\b"), (r"signall(?:ed|ing)", r"signal(?:ed|ing)\b"), (r"\bgrey", r"\bgray"),
     (r"\bcheque", r"\bchecking account|\bbank check"), (r"catalogue", r"\bcatalog\b"), (r"sceptic", r"skeptic"),
     (r"\bfulfil\b", r"\bfulfill\b"), (r"\benrol\b", r"\benroll\b"), (r"aluminium", r"aluminum"), (r"\btyre", r"\btire[sd]?\b(?= of)")]


def prose(t):
    t = re.sub(r"https?://\S+|\S+@\S+", " ", t)
    t = re.sub(r"\S*(?:[a-z][A-Z]|_|::|\(\))\S*", " ", t)                    # code identifiers
    t = re.sub(r"\b[A-Z][A-Za-z]*(?:ize|ise|izing|ising)\w*", " ", t)         # Capitalised API/UI names
    t = re.sub(r"(?i)\b(?:de)?seriali[sz]\w*|\binitiali[sz]\w*|minimi[sz]e (?:to|on)\b[^.]*", " ", t)
    return t.lower()


def classes(text):
    p = prose(text)
    a_ise = sum(len(re.findall(r + r"(?=e|ed|es|ing|ation|ations|er|ers)", p)) for r in [x.replace("[sz]", "s") for x in A])
    a_ize = sum(len(re.findall(r + r"(?=e|ed|es|ing|ation|ations|er|ers)", p)) for r in [x.replace("[sz]", "z") for x in A])
    b_br = sum(len(re.findall(b, p)) for b, _ in B)
    b_us = sum(len(re.findall(u, p)) for _, u in B)
    return a_ise, a_ize, b_br, b_us


def row(name, text, note=""):
    a1, a2, b1, b2 = classes(text)
    A_ = a1 / (a1 + a2) if a1 + a2 >= 5 else None
    B_ = b1 / (b1 + b2) if b1 + b2 >= 5 else None
    pat = "?"
    if A_ is not None and B_ is not None:
        pat = ("ise" if A_ >= 0.5 else "ize") + "+" + ("Brit-B" if B_ >= 0.5 else "US-B")
    print(f"{name:34s} A(-ise share)={'%.2f' % A_ if A_ is not None else ' n/a'} ({a1:3d}/{a1+a2:3d})   "
          f"B(Brit share)={'%.2f' % B_ if B_ is not None else ' n/a'} ({b1:3d}/{b1+b2:3d})   -> {pat:12s} {note}")
    return {"A": A_, "B": B_, "counts": (a1, a2, b1, b2), "pattern": pat}


if __name__ == "__main__":
    out = {}
    sat = load_satoshi()
    out["satoshi_all"] = row("SATOSHI (all writing)", "\n".join(d["text"] for d in sat))
    out["satoshi_private"] = row("SATOSHI private emails", "\n".join(d["text"] for d in sat if d.get("src") == "private"))
    out["satoshi_forum"] = row("SATOSHI forum", "\n".join(d["text"] for d in sat if d["genre"] == "forum"))
    cc = open(ROOT / "corpus/satoshi/supplementary/code_comments.txt", errors="replace").read()
    out["satoshi_code"] = row("SATOSHI code comments", re.sub(r"\[CREDITS-OTHERS\][^\n]*", "", cc))
    print("\n--- calibration: candidates of known variety ---")
    KNOWN = {"adam_back": "UK", "mike_hearn": "UK", "mike_hearn_pre2009": "UK", "craig_wright": "Australia",
             "ian_grigg": "Australia/UK", "peter_todd": "CANADA", "hal_finney": "US", "gavin_andresen": "US",
             "nick_szabo": "US", "wei_dai": "US", "james_a_donald": "Australia(?)", "tim_may": "US", "len_sassaman": "US",
             "jed_mccaleb": "US", "bram_cohen": "US", "dave_kleiman": "US"}
    for s, k in KNOWN.items():
        d = load_candidate(s)
        if d:
            out[s] = row(s, "\n".join(x["text"] for x in d), k)
    for s, d in load_dev_controls().items():
        out[s] = row(s, "\n".join(x["text"] for x in d), "bitcoin dev")
    # population: who matches the 'ize + Brit-B' (Canadian/Oxford) pattern?
    print("\n--- population authors with the 'ize + Brit-B' pattern (>=5 obs in each class) ---")
    con = sqlite3.connect(ROOT / "analysis/cache/population.sqlite")
    rows = []
    for a, txt in con.execute("SELECT author, group_concat(text, char(10)) FROM m GROUP BY author HAVING SUM(words) >= 5000"):
        a1, a2, b1, b2 = classes(txt)
        if a1 + a2 >= 5 and b1 + b2 >= 5 and a1 / (a1 + a2) < 0.5 and b1 / (b1 + b2) >= 0.5:
            rows.append((a, round(a1 / (a1 + a2), 2), round(b1 / (b1 + b2), 2), a1 + a2, b1 + b2))
    tot = con.execute("SELECT COUNT(*) FROM (SELECT author FROM m GROUP BY author HAVING SUM(words) >= 5000)").fetchone()[0]
    print(f"{len(rows)} of {tot} authors")
    for r in sorted(rows, key=lambda r: -(r[3] + r[4]))[:40]:
        print("  ", r)
    out["_population_ize_britB"] = rows
    json.dump(out, open(ROOT / "analysis/results/markers/spelling_classes.json", "w"), indent=1, default=str)
