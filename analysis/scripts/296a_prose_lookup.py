"""Top-20 deep dive v86, group A (30 Nov 2026), step 1: read-only lookup of the v86 prose ordering (295 refit) and the nntp <-> mail shared-document
overlap for the group-A leads.  Nothing is recomputed; 295 outputs are only read.
Leads (codenames public; units only in the .private output): L-591, L-564, L-349, L-136, L-686.
For every target unit (and every member of a person| unit): ch_up, ch_idio, K_sum2, rank by K_sum2 among 1,247,682 units, refit LR and transfer LR; the
10 nearest K neighbours; and all overlap_pairs rows (nntp <-> mail) that touch the unit.
Output (box): ~/satoshis_ssd/dd296a/prose_lookup.private.json
usage: python 296a_prose_lookup.py"""
import json, os
from pathlib import Path
import numpy as np, pyarrow.parquet as pq

SSD = Path(os.path.expanduser("~/satoshis_ssd")); WD = SSD / "e2e295"; OUT = SSD / "dd296a"; OUT.mkdir(parents=True, exist_ok=True)
KEYS = json.load(open(os.path.expanduser("~/satoshis_ssd/dd296a/keys.private.json")))   # real keys only in the .private file (copy: research_notes/Top20 deep dive v86/A_keys.private.json)
LEADS = KEYS["lookup"]


def main():
    names = json.load(open(WD / "names_full.json")); Z = np.load(WD / "satoshi_orderings_refit.npz"); K = Z["K_sum2"]; sat = Z["sat"]
    idx = {n: i for i, n in enumerate(names)}
    Kr = np.where(sat, -np.inf, np.round(K, 9)); order = np.argsort(-Kr, kind="stable"); rank = np.empty(len(K), np.int64); rank[order] = np.arange(1, len(K) + 1)
    top = [{"rank": int(rank[i]), "unit": names[i], "K": float(K[i]), "LR": float(Z["LR"][i])} for i in order[:30]]
    t = pq.read_table(WD / "overlap_pairs.private.parquet").to_pylist()
    res = {"N": int(len(K)), "n_sat": int(sat.sum()), "top30": top, "leads": {}}
    for cn, units in LEADS.items():
        rows = []
        for u in units:
            i = idx.get(u)
            r = {"unit": u, "in_ordering": i is not None}
            if i is not None:
                r.update(ch_up=float(Z["ch_up"][i]), ch_idio=float(Z["ch_idio"][i]), K=float(K[i]), rank=int(rank[i]), LR=float(Z["LR"][i]), LR_transfer=float(Z["LR_transfer"][i]))
                p = int(np.searchsorted(rank[order], rank[i])); lo, hi = max(0, p - 5), p + 6
                r["neighbours"] = [{"rank": int(rank[j]), "unit": names[j], "K": float(K[j])} for j in order[lo:hi]]
            ov = sorted((o for o in t if o["nntp"] == u or o["mail"] == u), key=lambda o: -o["shared"])
            r["overlap"] = [dict(o) for o in ov[:50]]; r["overlap_n"] = len(ov)
            for o in r["overlap"]:
                other = o["mail"] if o["nntp"] == u else o["nntp"]; j = idx.get(other)
                o["other_rank"] = int(rank[j]) if j is not None else None; o["other_K"] = float(K[j]) if j is not None else None
            rows.append(r)
        res["leads"][cn] = rows
    json.dump(res, open(OUT / "prose_lookup.private.json", "w"), indent=1, default=str)
    for cn, rows in res["leads"].items():
        for r in rows:
            print(cn, r["unit"], {k: r.get(k) for k in ("ch_up", "ch_idio", "K", "rank", "LR", "LR_transfer")}, "overlap", r["overlap_n"], [(o["nntp"], o["mail"], o["shared"], o["n_docs"], o["other_rank"]) for o in r["overlap"][:8]])


if __name__ == "__main__":
    main()
