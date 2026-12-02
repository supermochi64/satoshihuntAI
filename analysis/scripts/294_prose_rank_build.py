"""Build the fusion units with the rank-calibrated prose family (phase 3, cleaned, K_sum2) in place of the f1/f0 verifier LRs.  (29 Nov 2026, user request:
"yes build it we want the most honest version live")

WHAT CHANGES (everything else is the production 215 input of 22 Nov, read-only from satoshis_ssd/fusion):
  prose family  = max(habit items of production 215, rank LR of the 293 chosen ordering K_sum2 on CLEANED text, G-verified table, ties averaged).
                  The production verifier items (f1/f0 per key, over-claims for strangers: 291 round 1) are dropped.  Units outside the harness universe
                  (311,424 units) get no verifier item (LR 1), exactly as 293's shadow.  person| units take the max over their member accounts (named.json).
  idiolect      K_sum2 already contains idiolect v1 (sum of the inner rank-LR logs of upgraded verifier + idiolect), so 227 must run with an EMPTY
                  IDIO_LR override (every idiolect LR 1); otherwise idiolect would be counted twice.
  sim           verifier_keys = one key; its true-pair LR sample = the G-verified table itself (bin LR N*density, weight P1, 10,000 draws), so `215 sim`
                  plants a Satoshi whose prose behaves like a true cross-genre pair.  Only harness units (vpool) get the draw.
CHECK  the production prose value must equal max(all production prose notes) for >= 99.9 % of units with notes (notes are complete), else stop.
usage (box): python 294_prose_rank_build.py  -> satoshis_ssd/fusion_v84/{units.npz, extras.json, named.json}
NAMED=1 (29 Nov 2026): read the ENLARGED ordering of 293 satoshi_named (WD/satoshi_orderings_named.npz, names_named.json: harness units + the named
  candidates' own pre-Nov-2008 corpus units 'named|cand:<slug>|<genre>', ranks over the enlarged universe) and write satoshis_ssd/fusion_v84n/ instead
  (override with DST=<dir name>).  Named units are not units of the fusion universe; they reach it only through persons:
    - a named.json person whose slug has named units gets them as extra members (person|hal_finney; person|bryce_cogswell and person|mark_russinovich
      already list them), so its prose = max over member accounts and its named units, as for every person| unit;
    - 217's candidates (most have only mail| members, or none) get them through an edited COPY of named_candidates.json written to
      analysis/results/fusion_v84/named_candidates.json: one prose item per slug = max rank LR over its named units (217 takes the max within the prose
      family, so the same value arriving via a person| member is not counted twice).  Run 217 with NC_FILE=analysis/results/fusion_v84/named_candidates.json.
  Without NAMED the behaviour is unchanged.
SHADOW EXTENSIONS (29 Nov 2026, v85 shadow; every default unchanged):
  NAMED_TAG=<suffix>  read 293's tagged enlarged ordering (satoshi_orderings_named<suffix>.npz, names_named<suffix>.json: 293 NAMED_EXTRA run).
  NC_DST=<repo path>  where the edited named_candidates.json copy goes (default analysis/results/fusion_v84/named_candidates.json).
  PERSONS_EXTRA=<.private.json>  {"persons": {slug: [member unit keys]}}: persons that are NOT in named.json become universe units 'person|<slug>'
      here, exactly as 215 prep merges a person (max per family, product for alibis, words max, vpool or; members that are universe units are
      removed so nobody is counted twice; member notes kept with a neutral '[linked account]' prefix); named units among the members reach it
      through the prose rule above.  The member list stays in DST/named_persons.private.json; DST/named.json gets the person with its named-unit
      members only (no account key of a private person outside a .private.json file).
"""
import importlib.util, json, math, os, re, shutil, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; SSD = Path.home() / "satoshis_ssd"
NAMED = os.environ.get("NAMED") == "1"
SRC = SSD / "fusion"; DST = SSD / os.environ.get("DST", "fusion_v84n" if NAMED else "fusion_v84"); WD = SSD / "e2e293/clean"; CHOSEN = "K_sum2"
NTAG = os.environ.get("NAMED_TAG", ""); PX = os.environ.get("PERSONS_EXTRA", "")
ORD, NAMES = (f"satoshi_orderings_named{NTAG}.npz", f"names_named{NTAG}.json") if NAMED else ("satoshi_orderings.npz", "names.json")
NC_SRC = ROOT / "analysis/results/fusion/named_candidates.json"; NC_DST = ROOT / os.environ.get("NC_DST", "analysis/results/fusion_v84/named_candidates.json"); ALIAS = {"mike_hearn_pre2009": "mike_hearn"}
FAMS = ("prose", "timing", "clock", "know", "addr", "alibi")
PH = json.load(open(ROOT / "analysis/results/prose_e2e/phase3_clean.json"))


def mod(name, file):
    sp = importlib.util.spec_from_file_location(name, HERE / file); m = importlib.util.module_from_spec(sp); sys.modules[name] = m; sp.loader.exec_module(m); return m


def main():
    assert PH["chosen"] == CHOSEN, PH["chosen"]
    tab = PH["curves"][CHOSEN]["G_verified"]
    H = mod("h291", "291_prose_e2e.py")
    Z = np.load(WD / ORD); names = json.load(open(WD / NAMES)); sat = Z["sat"]
    L, N = H.lr_by_rank_vector(Z[CHOSEN], tab, sat); lm = {n: float(L[i]) for i, n in enumerate(names) if not sat[i]}
    rank = {n: r + 1 for r, n in enumerate(sorted(lm, key=lambda k: -lm[k]))}
    print(f"harness units {N:,} | top LR {max(lm.values()):.1f} | units with LR > 1: {sum(v > 1 for v in lm.values()):,}", flush=True)

    z = np.load(SRC / "units.npz", allow_pickle=True); un = [str(x) for x in z["names"]]; data = {k: z[k] for k in z.files}
    ex = json.load(open(SRC / "extras.json")); notes = ex["notes"]
    persons = json.load(open(SRC / "named.json")).get("persons", {})
    nunits = sorted(n for n in lm if n.startswith("named|cand:")); slug = lambda n: ALIAS.get(n.split("|")[1][5:], n.split("|")[1][5:]); added = {}
    if NAMED:
        persons = {p: list(m) for p, m in persons.items()}
        for n in nunits:
            if slug(n) in persons and n not in persons[slug(n)]: persons[slug(n)].append(n); added.setdefault(slug(n), []).append(n)
        print(f"NAMED: {len(nunits)} named units in the ordering; extra person members {added}", flush=True)
    pat = re.compile(r"^prose: (.*) -> LR ([0-9.eE+-]+)$")
    hab = np.ones(len(un)); full = np.ones(len(un)); has = np.zeros(len(un), bool)
    for i, n in enumerate(un):
        for s in notes.get(n, []):
            m = pat.match(s)
            if not m: continue
            v = float(m.group(2)); has[i] = True; full[i] = max(full[i], v)
            if m.group(1).startswith("habit"): hab[i] = max(hab[i], v)
    prose0 = data["prose"].astype(float); ok = np.isclose(full[has], prose0[has], rtol=0.02, atol=0.02)
    print(f"note check: {ok.mean():.5f} of {has.sum():,} units with prose notes match the stored prose LR", flush=True)
    if ok.mean() < 0.999: sys.exit("notes are not complete -> stop")
    pext = {}
    if PX:                                                                     # extra persons as new universe units (215 prep's merge rule)
        pext = json.load(open(PX))["persons"]; idx = {n: i for i, n in enumerate(un)}; keepm = np.ones(len(un), bool); add = []
        for p_, mem in pext.items():
            assert p_ not in persons and "person|" + p_ not in idx, p_
            r = {"names": "person|" + p_, "words": 0, "vpool": False, "vkey": -1, **{f: 1.0 for f in FAMS}}; nt = []
            for m_ in mem:
                j = idx.get(m_)
                if j is None: continue
                keepm[j] = False; r["words"] = max(r["words"], int(data["words"][j])); r["vpool"] |= bool(data["vpool"][j])
                for f in FAMS: r[f] = r[f] * float(data[f][j]) if f == "alibi" else max(r[f], float(data[f][j]))
                nt += ["[linked account] " + s for s in notes.pop(m_, [])]
            if nt: notes["person|" + p_] = nt
            add.append(r); persons[p_] = list(mem)
            print(f"PERSONS_EXTRA: person|{p_}: {len(mem)} members, {int(sum(1 for m_ in mem if m_ in idx))} universe units merged, words {r['words']:,}", flush=True)
        for k in ("names", "words", "vpool", "vkey") + FAMS:
            data[k] = np.concatenate([data[k][keepm], np.array([r[k] for r in add], dtype=data[k].dtype)])
        hab = np.r_[hab[keepm], np.ones(len(add))]; un = [str(x) for x in data["names"]]

    newv = np.array([max([lm.get(m, 1.0) for m in persons.get(n[7:], [])] + [1.0]) if n.startswith("person|") else lm.get(n, 1.0) for n in un])
    inh = np.array([any(m in lm for m in persons.get(n[7:], [])) if n.startswith("person|") else (n in lm) for n in un])
    data["prose"] = np.maximum(hab, newv); data["vpool"] = inh; data["vkey"] = np.where(inh, 0, -1)
    print(f"prose: old max {prose0.max():.1f}, units > 1 {int((prose0 > 1).sum()):,} | new max {data['prose'].max():.1f}, units > 1 {int((data['prose'] > 1).sum()):,} | harness units in fusion {int(inh.sum()):,}", flush=True)

    key = f"rank LR {CHOSEN} (293 cleaned, G verified)"; P1 = np.array(tab["P1"]); dens = np.array(tab["density"]); cnt = np.round(P1 / P1.sum() * 10000).astype(int)
    ex["extras"]["verifier_true_lr_by_key"] = {key: [float(x) for x in np.repeat(np.maximum(dens * tab["N_ref"], 1e-6), cnt)]}
    ex["extras"]["verifier_keys"] = [key]
    ex["extras"]["verifier"] = {key: {"pool": int(N), "source": "analysis/results/prose_e2e/phase3_clean.json", "P1": list(P1), "bin_LR": list(dens * tab["N_ref"])}}
    ex["extras"]["prose_method"] = "v84: rank-calibrated prose (293 K_sum2, cleaned text) + production habit items; production f1/f0 verifier items removed; idiolect inside K_sum2 (227 must use IDIO_LR={})"
    for i, n in enumerate(un):
        if n not in notes: continue
        keep = [s for s in notes[n] if not s.startswith("prose: verifier")]
        if newv[i] > 1:
            src = n if not n.startswith("person|") else max(persons.get(n[7:], []), key=lambda m: lm.get(m, 0))
            keep.insert(0, f"prose: rank-calibrated text match ({CHOSEN}, rank {rank.get(src, 0):,} of {N:,}) -> LR {newv[i]:.4g}")
        notes[n] = keep
    for i in np.flatnonzero((newv > 1) & np.array([n not in notes for n in un])):
        n = un[i]; src = n if not n.startswith("person|") else max(persons.get(n[7:], []), key=lambda m: lm.get(m, 0))
        notes[n] = [f"prose: rank-calibrated text match ({CHOSEN}, rank {rank.get(src, 0):,} of {N:,}) -> LR {newv[i]:.4g}"]
    if NAMED:
        ex["extras"]["prose_named_units"] = {"source": f"293 satoshi_named ({ORD})", "extra_person_members": added,
                                             "units": {n: {"LR": lm[n], "rank": rank[n], "of": int(N)} for n in nunits}}
        nc = json.load(open(NC_SRC)); per = {}
        for n in nunits: per.setdefault(slug(n), []).append(n)
        for s_, c in nc["candidates"].items():
            if s_ not in per: continue
            best = max(per[s_], key=lambda m: lm[m])
            c.setdefault("items", []).append({"family": "prose", "lr": float(lm[best]), "why": f"rank-calibrated text match of his own pre-Nov-2008 corpus ({CHOSEN}, cleaned, 293 named units): best unit {best}, rank {rank[best]:,} of {N:,} (units: " + ", ".join(f"{m} {lm[m]:.3g}" for m in per[s_]) + ")"})
        nc["_doc_v84"] = "Edited copy (29 Nov 2026, 294 NAMED=1): prose items from 293's enlarged K_sum2 ordering added for candidates with own pre-Nov-2008 corpus units; nothing else changed."
        NC_DST.parent.mkdir(parents=True, exist_ok=True); json.dump(nc, open(NC_DST, "w"), indent=1); print("written", NC_DST, "| slugs with a prose item:", sorted(set(per) & set(nc["candidates"])), flush=True)
    DST.mkdir(exist_ok=True); np.savez(DST / "units.npz", **data); json.dump(ex, open(DST / "extras.json", "w")); shutil.copy(SRC / "named.json", DST / "named.json")
    if pext:
        nj = json.load(open(SRC / "named.json")); nj["persons"].update({p_: [m_ for m_ in mem if m_.startswith("named|")] for p_, mem in pext.items()})
        nj["_doc_v85"] = "shadow copy (294 PERSONS_EXTRA): persons " + ", ".join(sorted(pext)) + " added with their named-unit members; their other members are listed only in named_persons.private.json"
        json.dump(nj, open(DST / "named.json", "w"), indent=1); json.dump({"persons": pext}, open(DST / "named_persons.private.json", "w"), indent=1)
        ex["extras"]["persons_extra"] = sorted(pext); json.dump(ex, open(DST / "extras.json", "w"))
    json.dump({}, open(DST / "idio_lr_none.json", "w"))
    print("written", DST, flush=True)


if __name__ == "__main__":
    main()
