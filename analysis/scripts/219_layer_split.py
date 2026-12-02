"""Layer split of Satoshi's English by medium: where does each dialect / notation choice appear?  (23 Nov 2026, deobfuscation pass)
Why: if he disguised his writing with help (a spell checker set to British English, AutoCorrect, a conscious persona), the disguise is tied to the medium in which the
tool or the attention was present.  Code comments and commit messages are typed in an editor without a browser spell checker and with little thought of an audience;
forum posts are typed in a browser textarea (Firefox 2+ spell-checks textareas); list e-mails in webmail; the whitepaper in OpenOffice.org 2.4.  A layer that is
present only where a tool ran, or that thins out in low-attention media, is a candidate disguise; what remains in the unassisted media is the candidate native layer.
  input   corpus/satoshi: forum_posts.jsonl (clean, quotes removed), emails.jsonl (list mail; '>' lines dropped), supplementary/private_emails.jsonl (from_satoshi,
          quoted part dropped), supplementary/commits.jsonl (messages), supplementary/code/code_comments_all.jsonl (prose comments, first occurrence only),
          whitepaper PDFs (pdftotext): 3 Oct 2008 draft and the final bitcoin.pdf
  output  analysis/results/deobf/layer_split.json: per medium words, per variant pair US / UK counts with examples, double-space rate, non-ASCII characters
usage: python3 219_layer_split.py"""
import collections, json, re, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; S = ROOT / "corpus/satoshi"; SUP = S / "supplementary"; D = SUP / "downloads/lugaxker_nakamoto-archive/src"
OUT = ROOT / "analysis/results/deobf"; OUT.mkdir(parents=True, exist_ok=True)

# (label, US regex, UK regex): word-level variants; inflections included.  -ize / -ise handled separately below.
PAIRS = [("color", r"colou?rs?\b|colou?red|colou?ring", None), ("favor", r"favou?r(s|ed|ing|able|ite|ites)?\b", None), ("behavior", r"behaviou?rs?\b", None),
         ("honor", r"honou?r(s|ed|ing|able)?\b", None), ("labor", r"labou?r(s|ed|ing)?\b", None), ("neighbor", r"neighbou?r(s|ing|hood)?\b", None),
         ("flavor", r"flavou?r(s|ed)?\b", None), ("rumor", r"rumou?rs?\b", None), ("endeavor", r"endeavou?r(s|ed)?\b", None), ("harbor", r"harbou?r", None),
         ("center", r"cent(er|re)(s|ed)?\b", None), ("fiber", r"fib(er|re)s?\b", None), ("theater", r"theat(er|re)s?\b", None),
         ("defense", r"defen[cs]e\b|defen[cs]es\b", None), ("offense", r"offen[cs]e\b", None), ("license_noun", r"(a|the|this|our|that|its|open source|mit|gpl|software) licen[cs]e\b", None),
         ("check_cheque", r"\bche(ck|que)s?\b(?=[^.]{0,40}\b(bank|pay|cash|money|paper|write|wrote|deposit))", None),
         ("gray", r"\bgr[ae]y(s|ed|ish)?\b", None), ("catalog", r"\bcatalog(ue)?s?\b", None), ("dialog", r"\bdialog(ue)?s?\b", None), ("analog", r"\banalog(ue)?s?\b", None),
         ("judgment", r"\bjudge?ments?\b", None), ("acknowledgment", r"\backnowledge?ments?\b", None), ("fulfill", r"\bfulfill?(s|ed|ing|ment)?\b", None),
         ("enroll", r"\benroll?(s|ed|ing|ment)?\b", None), ("skeptic", r"\b[sk]{1}[ck]eptic(al|ism|s)?\b", None), ("math", r"\bmaths?\b", None),
         ("mold", r"\bmou?ld", None), ("toward", r"\btowards?\b", None), ("among", r"\bamongst\b|\bamong\b", None), ("while", r"\bwhilst\b|\bwhile\b", None),
         ("learned", r"\blearn(ed|t)\b", None), ("spelled", r"\bspel(led|t)\b", None), ("burned", r"\bburn(ed|t)\b", None), ("dreamed", r"\bdream(ed|t)\b", None),
         ("got_gotten", r"\b(have|has|had|'ve|'s|having)\s+(got|gotten)\b", None), ("program_tv", r"\bprogramme?s?\b", None), ("tire", r"\bt[iy]res?\b", None),
         ("traveled", r"\btravel+(ed|ing|er|ers)\b", None), ("labeled", r"\blabel+(ed|ing)\b", None), ("canceled", r"\bcancel+(ed|ing|ation)\b", None),
         ("modeled", r"\bmodel+(ed|ing|er|ers)\b", None), ("signaled", r"\bsignal+(ed|ing)\b", None), ("totaled", r"\btotal+(ed|ing)\b", None),
         ("leveled", r"\blevel+(ed|ing)\b", None), ("fueled", r"\bfuel+(ed|ing)\b", None), ("counseled", r"\bcounsel+(ed|ing|or|lor)\b", None),
         ("tranquil", r"\bwoolen|\bwoollen", None), ("aluminum", r"\balumini?um\b", None), ("plow", r"\bplo(w|ugh)", None), ("pajamas", r"\bp[ay]jamas\b", None),
         ("practice_verb", r"\b(to|will|would|should|must|can|could) practi[cs]e\b", None), ("anyway", r"\banyways?\b", None), ("okay", r"\bok(ay)?\b", None),
         ("percent", r"\bper ?cent\b", None), ("pounds", r"£|\bGBP\b|\bquid\b", None), ("kinda", r"\bkinda\b|\bsorta\b|\bgonna\b|\bwanna\b", None)]
UKFORM = {"color": r"colour", "favor": r"favour", "behavior": r"behaviour", "honor": r"honour", "labor": r"labour", "neighbor": r"neighbour", "flavor": r"flavour",
          "rumor": r"rumour", "endeavor": r"endeavour", "harbor": r"harbour", "center": r"centre", "fiber": r"fibre", "theater": r"theatre", "defense": r"defence",
          "offense": r"offence", "license_noun": r"licence", "check_cheque": r"cheque", "gray": r"grey", "catalog": r"catalogue", "dialog": r"dialogue",
          "analog": r"analogue", "judgment": r"judgement", "acknowledgment": r"acknowledgement", "fulfill": r"^fulfil(s|ment)?$|fulfilled|fulfilling", "enroll": r"^enrol(s|ment)?$",
          "skeptic": r"^sc", "math": r"maths", "mold": r"mould", "toward": r"towards", "among": r"amongst", "while": r"whilst", "learned": r"learnt", "spelled": r"spelt",
          "burned": r"burnt", "dreamed": r"dreamt", "got_gotten": r"\bgot\b", "program_tv": r"programme", "tire": r"tyre", "traveled": r"ll", "labeled": r"ll",
          "canceled": r"ll", "modeled": r"ll", "signaled": r"ll", "totaled": r"ll", "leveled": r"ll", "fueled": r"ll", "counseled": r"ll", "tranquil": r"woollen",
          "aluminum": r"aluminium", "plow": r"plough", "pajamas": r"pyjamas", "practice_verb": r"practise", "anyway": r"^\S+$", "okay": r"^\S+$", "percent": r"per cent",
          "pounds": r".", "kinda": r"^$"}
# -ise / -ize: stems whose two spellings are both in use (Oxford -ize vs -ise); words always spelled -ise (advise, comprise, ...) are not on the list
IZE = r"\b(real|organ|recogn|util|optim|minim|maxim|normal|initial|serial|deserial|synchron|author|prior|special|apolog|critic|emphas|summar|categor|custom|final|standard|visual|general|decentral|central|legal|stabil|capital|memor|symbol|character|local|global|modern|sanit|monet|random|parameter|tokeni|personal|rational|internal|external|harmon|econom|item|emphas|subsid|patron|sympath|theor|agon|fertil|mobil|neutral|penal|popular|public|rubber|vapor|vapour|commercial|civil|computer|digit|maxim|mechan|motor|national|natural|polar|regular|steril|util|vandal|vocal|desensit|sensit|prioriti|incentiv|trivial|vectori|parallel|compartmental|formal|hypothes|industrial|journal|liberal|marginal|material|moral|optim|paralys|catalys|analys|dialys)(ise|ize|ised|ized|ises|izes|ising|izing|isation|ization|isations|izations|iser|izer|isers|izers)\b"
NONASCII = re.compile(r"[^\x00-\x7f]")


def strip_quoted(t):
    out = []
    for l in t.split("\n"):
        if l.lstrip().startswith(">"): continue
        if re.match(r"^\s*(On .{5,80} wrote:|-----Original Message-----|From: )", l): break
        out.append(l)
    return "\n".join(out)


def media():
    M = collections.defaultdict(list)
    for l in open(S / "forum_posts.jsonl"):
        x = json.loads(l); M["forum"].append((x["date"], x["clean"], x.get("url", "")))
    for l in open(S / "emails.jsonl"):
        x = json.loads(l); M["list_email"].append((x["date"], strip_quoted(x.get("raw") or x["clean"]), x.get("url", "")))
    for l in open(SUP / "private_emails.jsonl"):
        x = json.loads(l)
        if x.get("to_or_from") == "from_satoshi" and str(x.get("also_sent_to_public_list")) != "True":
            M["private_email"].append((x.get("date_utc"), strip_quoted(x.get("clean") or ""), x.get("id")))          # clean: other people's text (replies, book intros) removed by the corpus builder
    for l in open(SUP / "commits.jsonl"):
        x = json.loads(l)
        if x.get("author") == "s_nakamoto": M["commit_msg"].append((x["date_utc"], x.get("message", ""), f"r{x.get('svn_rev')}"))
    for l in open(SUP / "code/code_comments_all.jsonl"):
        x = json.loads(l)
        if x["class"] == "prose" and not x["duplicate_of_earlier"]: M["code_comment"].append((x["source"], x["text"], f"{x['source']}:{x['file']}:{x['line']}"))
    for lab, f in (("whitepaper_draft_20081003", D / "bitcoin-20081003.pdf"), ("whitepaper_final", D / "bitcoin.pdf")):
        if f.exists():
            t = subprocess.run(["pdftotext", "-raw", str(f), "-"], capture_output=True, text=True).stdout
            t = t.split("References")[0]; M[lab].append(("", t, f.name))
    return M


def analyse(docs):
    docs = [(a, t.replace("\xa0", " "), c) for a, t, c in docs]
    txt = "\n".join(t for _, t, _ in docs); words = len(re.findall(r"[A-Za-z']+", txt)); res = {"docs": len(docs), "words": words, "pairs": {}}
    for lab, rx, _ in PAIRS:
        r = re.compile(rx, re.I); uk = re.compile(UKFORM[lab], re.I); us_n = uk_n = 0; ex = []
        for _, t, ref in docs:
            for m in r.finditer(t):
                w = m.group(0); isuk = bool(uk.search(w))
                if lab in ("anyway", "okay", "percent", "pounds", "kinda"): isuk = None
                if isuk: uk_n += 1
                elif isuk is False: us_n += 1
                if len(ex) < 6: ex.append(f"{w} | {ref} | {t[max(0, m.start() - 50): m.end() + 30].replace(chr(10), ' ')}")
        if us_n or uk_n or (lab in ("anyway", "okay", "percent", "pounds", "kinda") and ex): res["pairs"][lab] = {"US": us_n, "UK": uk_n, "examples": ex}
    ize = re.compile(IZE, re.I); c = collections.Counter(); ex = collections.defaultdict(list)
    for _, t, ref in docs:
        for m in ize.finditer(t):
            k = "UK_ise" if "is" in m.group(2).lower()[:2] else "US_ize"; c[k] += 1
            if len(ex[k]) < 12: ex[k].append(f"{m.group(0)} | {ref}")
    res["ize_ise"] = {"US_ize": c["US_ize"], "UK_ise": c["UK_ise"], "examples": dict(ex)}
    ends = re.findall(r"[a-z0-9)\"'][.?!]( +)(?=[A-Z])", txt); res["sentence_gaps"] = {"double": sum(1 for g in ends if len(g) >= 2), "single": sum(1 for g in ends if len(g) == 1)}
    na = collections.Counter(NONASCII.findall(txt)); res["non_ascii"] = dict(na.most_common(15))
    return res


def main():
    M = media(); out = {m: analyse(d) for m, d in M.items()}
    json.dump(out, open(OUT / "layer_split.json", "w"), indent=1)
    for m, r in out.items():
        g = r["sentence_gaps"]; dbl = g["double"] / max(1, g["double"] + g["single"])
        print(f"\n== {m}: docs {r['docs']} words {r['words']} | -ize {r['ize_ise']['US_ize']} -ise {r['ize_ise']['UK_ise']} | double space {g['double']}/{g['double'] + g['single']} = {dbl:.2f} | non-ascii {r['non_ascii']}")
        for lab, p in r["pairs"].items(): print(f"   {lab:16s} US {p['US']:3d} UK {p['UK']:3d}   e.g. {p['examples'][0][:110]}")


if __name__ == "__main__":
    main()
