"""Publicly proposed Satoshi candidates inside the holistic fusion (215): one likelihood ratio, rank and posterior per named candidate.  (23 Nov 2026, user request:
research the historically proposed candidates and rank them)
How: every candidate is a virtual person = his units in the 7.6 M-unit universe (accounts held by the project, from units.npz) merged as in 215 (max per family, product for
the alibi family), plus evidence items from the candidate research (research_notes/Historical Satoshi candidates ranked/, research/named_candidates_2026-11-23.md), each
with a likelihood ratio and a family.  The merged raw vector goes through 215's own `effective` (disguise mixture Q for prose / timing / clock, damping W for knowledge,
presence-only address, two-sided alibi) and its posterior formula with the default parameters, so a named candidate is scored exactly like every other identity.
Rank = 1 + number of universe units with a higher log LR (his own member units excluded).
  input   analysis/results/fusion/named_candidates.json  {"candidates": {slug: {"label", "members": [unit keys], "items": [{"family", "lr" | "p" (+ "k"), "why"}], "status"}}}
          satoshis_ssd/fusion/units.npz, extras.json (215 prep)
  output  analysis/results/fusion/named_rank{TAG}.json; prints a table
Families beyond 215's six (named items only):
  code   robust code-style comparison (150) of the candidate's own pre-2009 code with Bitcoin v0.1: controllable, enters like prose (max(1, (1-Q) LR + Q))
  other  two-sided items given directly: a court finding, custody / death before the 7 Mar 2014 Satoshi-account post (conditional on its authenticity)
Judgement items (scenario parameters, varied in the report):
  "scenario": "precursor"  author of a published precursor design (b-money, hashcash, bit gold, RPOW, ...): raw knowledge LR = PI * M / NPRE  (PI = probability that
                           the inventor had himself published such a design; NPRE = number of such authors, his share split evenly); enters the know family (W applies)
  "scenario": "name"       the candidate's legal name is "Satoshi Nakamoto": LR = EPS * M / NNAME  (EPS = probability that the inventor used his real name; NNAME =
                           namesakes among plausible people); enters `other` (the disguise is already inside EPS)
  "scenario": "phrase"     shared rare phrase found by a post-hoc search: LR = PHR_H / (PHR_K * PHR_BASE), all three from the item
usage: python3 217_named_rank.py   (215's env parameters apply: C Q W XI ...;  PI=0.2 NPRE=20 EPS=1e-5 NNAME=3)
shadow runs (27 Nov 2026; defaults unchanged): FUDIR / FUSION_OUT / TAG as 215 (output = FUSION_OUT/named_rank{TAG}.json, default analysis/results/fusion),
       NC_FILE=<repo-relative path> of the named-candidate file (default analysis/results/fusion/named_candidates.json).  research/ranking/README.md, "Shadow runs"."""
import importlib.util, json, math, os, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent; ROOT = HERE.parents[1]
sp = importlib.util.spec_from_file_location("f215", HERE / "215_fusion.py"); F = importlib.util.module_from_spec(sp); sp.loader.exec_module(F)


XF = ("code", "other"); ALLF = F.FAMS + XF
J = {k: float(os.environ.get(k, v)) for k, v in (("PI", 0.2), ("NPRE", 20), ("EPS", 1e-5), ("NNAME", 3))}


def item_lr(it, M):
    s = it.get("scenario")
    if s == "precursor": return J["PI"] * M / J["NPRE"]
    if s == "name": return J["EPS"] * M / J["NNAME"]
    if s == "phrase": return it["phr_h"] / (it["phr_k"] * it["phr_base"])
    return float(it["lr"]) if "lr" in it else float(F.p_to_lr(it["p"], k=it.get("k", 1)))


def main():
    z = np.load(F.FU / "units.npz", allow_pickle=True); names = z["names"]; R = {f: z[f] for f in F.FAMS}; notes = json.load(open(F.FU / "extras.json"))["notes"]
    idx = {str(n): i for i, n in enumerate(names)}; L = F.effective(R, F.P); logL = sum(np.log(L[f]) for f in F.FAMS); M = len(names); srt = np.sort(logL)
    S = float(np.exp(logL - logL.max()).sum()) * math.exp(logL.max())
    NC = json.load(open(ROOT / os.environ.get("NC_FILE", "analysis/results/fusion/named_candidates.json")))["candidates"]; out = []      # NC_FILE: shadow runs only
    for slug, c in NC.items():
        raw = {f: 1.0 for f in ALLF}; found, missing, ev = [], [], []
        for k in c.get("members", []):
            j = idx.get(k)
            if j is None: missing.append(k); continue
            found.append(k); ev += [f"[{k}] {s}" for s in notes.get(k, [])]
            for f in F.FAMS: raw[f] = raw[f] * float(R[f][j]) if f == "alibi" else max(raw[f], float(R[f][j]))
        for it in c.get("items", []):
            lr = item_lr(it, M); f = it["family"]
            raw[f] = raw[f] * lr if f in ("alibi", "other") else max(raw[f], lr); ev.append(f"[item] {f}: {it['why']} -> raw LR {lr:.3g}")
        Lc = F.effective({f: np.array([raw[f]]) for f in F.FAMS}, F.P); Lc = {f: float(Lc[f][0]) for f in F.FAMS}
        Lc["code"] = max(1.0, (1 - F.P["Q"]) * raw["code"] + F.P["Q"]); Lc["other"] = raw["other"]
        lg = float(sum(math.log(Lc[f]) for f in ALLF))
        own = sum(1 for k in found if logL[idx[k]] > lg)                 # his own member units do not compete with him
        rank = min(M + 1, int(M - np.searchsorted(srt, lg, side="right")) + 1 - own)   # M + 1 = below every unit
        out.append({"slug": slug, "label": c.get("label", slug), "status": c.get("status", ""), "log10_LR": round(lg / math.log(10), 3), "LR": round(math.exp(lg), 3), "rank_of_universe": rank,
                    "universe": M, **{f"LR_{f}": round(Lc[f], 4) for f in ALLF}, "raw": {f: round(raw[f], 4) for f in ALLF},
                    "members_found": found, "members_missing": missing, "evidence": ev[:40]})
    # posteriors: the universe plus every named candidate outside it (a candidate whose members are in the universe replaces them: approximated by adding his excess)
    # plus the unnamed precursor authors when the precursor scenario is on (NPRE minus those named here), each with the precursor LR damped by W
    npre_named = sum(1 for c in NC.values() if any(it.get("scenario") == "precursor" for it in c.get("items", [])))
    lpre = (1 - F.P["W"]) + F.P["W"] * J["PI"] * M / J["NPRE"] if J["PI"] > 0 else 1.0
    extra = sum(math.exp(r["log10_LR"] * math.log(10)) - 1.0 for r in out) + max(0.0, J["NPRE"] - npre_named) * (lpre - 1.0) * (J["PI"] > 0)
    den = (F.P["C"] / M) * (S + extra) + 1 - F.P["C"]
    for r in out: r["posterior"] = (F.P["C"] / M) * math.exp(r["log10_LR"] * math.log(10)) / den
    p_none = (1 - F.P["C"]) / den
    out.sort(key=lambda r: -r["log10_LR"])
    for i, r in enumerate(out): r["named_rank"] = i + 1
    o = F.OUT / f"named_rank{F.TAG}.json"; json.dump({"params": F.P, "judgement": J, "units": M, "p_none_of_them": p_none, "candidates": out}, open(o, "w"), indent=1)
    print(f"judgement {J} | P(none of them) {p_none:.3f}")
    for r in out:
        fam = " ".join(f"{f}={r['LR_' + f]:.3g}" for f in ALLF if abs(r["LR_" + f] - 1) > 1e-9)
        print(f"{r['named_rank']:3d} {r['label'][:34]:34s} log10LR {r['log10_LR']:6.2f}  rank {r['rank_of_universe']:>9,} of {M:,}  post {r['posterior']:.2e}  {fam}" + (f"  MISSING {r['members_missing']}" if r["members_missing"] else ""))


if __name__ == "__main__":
    main()
