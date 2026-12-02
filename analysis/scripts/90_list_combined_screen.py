"""Combined no-minimum screen of a mailing-list JSONL directory (31_gmane_toolchain format: name, addr, date, text, group).
Per author (address), own text dated before CUTOFF (default 2008-11-01):
  code   : Satoshi-specific identifiers (code_idiolect.specific) + 12-convention log10 LR when >= 50 code lines
  rare5  : distinct Satoshi 5-grams that <= 2 other authors of the corpus use (89's index)
  habits : double spacing, -ise share, British -our/-ll-/grey/cheque share, maths/math, gotten, Date offsets, UTC-hour r vs Satoshi
Rows are kept if any channel is notable; output analysis/results/list_screen/<LABEL>.json
usage: python 90_list_combined_screen.py LABEL DIR"""
import glob, importlib.util, json, math, os, re, sys
from collections import Counter, defaultdict
from email.utils import parsedate_tz, mktime_tz
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
import code_idiolect as C
sp = importlib.util.spec_from_file_location("r5", Path(__file__).parent / "89_rare5_population.py"); R5 = importlib.util.module_from_spec(sp); sp.loader.exec_module(R5)
R75 = json.load(open(ROOT / "analysis/results/code_idiolect/rank75.json")); PS, PP = R75["P_sat"], R75["P_pop"]
SAT_H = np.array(json.load(open(ROOT / "analysis/results/deep_candidates.json"))["SATOSHI_ALL"]["hours"], float)
BRIT = re.compile(r"\b(?:colou?r|favou?r|behaviou?r|neighbou?r|honou?r|labou?r|cancell?ed|travell?ed|labell?ed|modell?ing|gr[ae]y)\w*\b", re.I)
IS_BRIT = re.compile(r"our|lled|lling|grey", re.I)
ISE = re.compile(r"\b\w{3,}(?:is|iz)(?:e|ed|es|ing|ation)\b", re.I)
NOT_ISE = re.compile(r"(?i)\b(?:rais|pra[iy]s|pro[mp]is|otherwis|likewis|precis|concis|exercis|advertis|advis|surpris|compris|compromis|devis|revis|supervis|televis|disguis|enterpris|franchis|premis|expertis|paradis|nois|pois|cruis|bruis|clockwis|aris|ris|wis|siz|seiz|priz)\w*")


def lr(res):
    s = 0.0
    for q, v in res.items():
        if v is None or q not in PS: continue
        ps, pp = PS[q], min(max(PP[q], .01), .99); s += math.log10(ps / pp) if v else math.log10((1 - ps) / (1 - pp))
    return s


if __name__ == "__main__":
    label, d = sys.argv[1], sys.argv[2]
    A = defaultdict(lambda: {"names": Counter(), "groups": Counter(), "posts": 0, "words": 0, "r5": set(), "conv": Counter(), "spec": Counter(), "lines": 0,
                             "tz": Counter(), "hours": np.zeros(24), "dd": 0, "ds": 0, "ise": 0, "ize": 0, "brit": 0, "amer": 0, "maths": 0, "math": 0, "gotten": 0,
                             "years": Counter(), "samples": []})
    for f in sorted(glob.glob(os.path.join(d, "*.jsonl"))):
        for l in open(f, errors="replace"):
            try: x = json.loads(l)
            except Exception: continue
            p = parsedate_tz(x.get("date") or "")
            if not p: continue
            try: ts = mktime_tz(p)
            except Exception: continue
            if ts >= R5.CUT_TS: continue
            raw = x.get("text") or ""
            t = "\n".join(s for s in raw.split("\n") if not s.lstrip().startswith((">", "|")) and not re.match(r"^.{0,90}(wrote|writes):\s*$", s))
            a = A[(x.get("addr") or x.get("name") or "?").lower()]
            a["names"][x.get("name") or ""] += 1; a["groups"][x.get("group", "").replace("gmane.", "")] += 1; a["posts"] += 1
            nw, h = R5.hits_of(t); a["words"] += nw; a["r5"] |= h
            a["tz"][p[9] // 3600 if p[9] is not None else None] += 1; a["hours"][(ts // 3600) % 24] += 1; a["years"][p[0]] += 1
            L = C.code_text(t)
            if L:
                ct = "\n".join(L); a["lines"] += len(L); a["conv"].update(C.conv(ct)); s = C.specific(ct); a["spec"].update(s)
                if s and len(a["samples"]) < 8: a["samples"] += [q.strip()[:140] for q in L if C.specific(q)][:3]
            a["dd"] += len(re.findall(r"[a-z\)][.?!]  +[A-Z]", t)); a["ds"] += len(re.findall(r"[a-z\)][.?!] [A-Z]", t))
            for m in ISE.findall(t):
                if NOT_ISE.match(m): continue
                if re.search(r"(?i)is(?:e|ed|es|ing|ation)$", m): a["ise"] += 1
                else: a["ize"] += 1
            for m in BRIT.findall(t):
                if IS_BRIT.search(m): a["brit"] += 1
                else: a["amer"] += 1
            a["maths"] += len(re.findall(r"\bmaths\b", t)); a["math"] += len(re.findall(r"\bmath\b", t)); a["gotten"] += len(re.findall(r"\bgotten\b", t))
    df = Counter()
    for a in A.values(): df.update(a["r5"])
    rows = []
    for k, a in A.items():
        rare = [j for j in a["r5"] if df[j] <= 3]
        s, st = C.spec_score(dict(a["spec"])); m, n, res = C.conventions(a["conv"], a["lines"])
        L = round(lr(res), 2) if a["lines"] >= 50 else None
        dbl = a["dd"] / (a["dd"] + a["ds"]) if a["dd"] + a["ds"] >= 15 else None
        ise = a["ise"] / (a["ise"] + a["ize"]) if a["ise"] + a["ize"] >= 5 else None
        br = a["brit"] / (a["brit"] + a["amer"]) if a["brit"] + a["amer"] >= 4 else None
        hr = float(np.corrcoef(a["hours"], SAT_H)[0, 1]) if a["posts"] >= 30 else None
        triad = dbl is not None and dbl >= .5 and br is not None and br >= .3 and ise is not None and ise <= .5
        r5rate = len(rare) / max(a["words"], 1) * 1e4
        keep = st >= 2 or (L is not None and L >= 1.5) or len(rare) >= 6 or triad
        if not keep: continue
        rows.append({"addr": k, "name": a["names"].most_common(1)[0][0], "groups": dict(a["groups"]), "posts": a["posts"], "words": a["words"],
                     "years": f"{min(a['years'])}-{max(a['years'])}", "code_lines": a["lines"], "spec_score": s, "spec_strong": st, "spec": dict(a["spec"]),
                     "samples": a["samples"], "conv": f"{m}/{n}", "code_LR": L, "conv_failed": [q for q, v in res.items() if v is False],
                     "rare5": len(rare), "rare5_per10k": round(r5rate, 2), "dbl_space": None if dbl is None else round(dbl, 2),
                     "ise_share": None if ise is None else round(ise, 2), "brit_share": None if br is None else round(br, 2), "maths:math": f"{a['maths']}:{a['math']}",
                     "gotten": a["gotten"], "hour_r": None if hr is None else round(hr, 2), "tz": dict(Counter({str(z): c for z, c in a["tz"].items()}).most_common(3)), "triad": triad})
    out = ROOT / "analysis/results/list_screen"; out.mkdir(parents=True, exist_ok=True)
    json.dump({"label": label, "cutoff": R5.CUT, "authors": len(A), "rows": rows}, open(out / f"{label}.json", "w"), indent=1)
    print(f"{label}: authors={len(A)} kept={len(rows)}")
    show = lambda r: print(f"   LR={r['code_LR']} conv={r['conv']} lines={r['code_lines']} spec={r['spec_strong']}:{r['spec']} rare5={r['rare5']}({r['rare5_per10k']}) dbl={r['dbl_space']} ise={r['ise_share']} brit={r['brit_share']} maths={r['maths:math']} gotten={r['gotten']} hr={r['hour_r']} tz={r['tz']} w={r['words']} {r['years']} | {r['name']} <{r['addr']}> {list(r['groups'])[:2]}")
    print("== Satoshi-specific code (>=2 strong features)"); [show(r) for r in sorted(rows, key=lambda r: -r["spec_score"]) if r["spec_strong"] >= 2][:15]
    print("== top code-convention LR"); [show(r) for r in sorted([r for r in rows if r["code_LR"] is not None], key=lambda r: -r["code_LR"])[:15]]
    print("== habit triad (double space + British forms + -ize)"); [show(r) for r in sorted([r for r in rows if r["triad"]], key=lambda r: -(r["hour_r"] or -1))[:25]]
    print("== rare5"); [show(r) for r in sorted(rows, key=lambda r: -r["rare5_per10k"] if r["rare5"] >= 6 else 0)[:10]]
