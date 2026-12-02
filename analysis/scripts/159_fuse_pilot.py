"""Does a pretrained style embedding ADD to the verifier?  Same queries, same reduced pool (158 pilot files), three scores: verifier (PLDA on S + L views), embedding
cosine, and their sum after symmetric z-normalisation.  Only identities of the verifier's test split are scored (its LDA never saw them).
usage: PYTHONPATH=<libs> python 159_fuse_pilot.py   -> analysis/results/verifier_v4/style_embed_fusion.json"""
import glob, importlib.util, json, sys, zlib
from pathlib import Path
import numpy as np, torch
sp = importlib.util.spec_from_file_location("b142", Path(__file__).parent / "142_backend.py"); B = importlib.util.module_from_spec(sp); sys.modules["b142"] = B; _a = sys.argv; sys.argv = [_a[0], "apply"]; sp.loader.exec_module(B); sys.argv = _a
DEV = B.DEV; Z = torch.load(B.VIEWS / "backend_minch5.pt", weights_only=False); Y = {k: v.float().to(DEV) for k, v in Z["Y"].items()}; models = {k: tuple(t.to(DEV) for t in m) for k, m in Z["models"].items()}
venue, author, era, n, ident, split = Z["venue"], Z["author"], Z["era"], Z["n"], Z["ident"], Z["split"]
class Dl: pass
D = Dl(); D.ident = ident; D.n = n; D.nv = Z["nv"]
hand = np.array([(a.split(":", 1)[1] if v == "slashdot" else a).lower() for v, a in zip(venue, author)]); res = {}
zn = lambda S: 0.5 * ((S - S.mean(1, keepdim=True)) / S.std(1, keepdim=True) + (S - S.mean(0, keepdim=True)) / S.std(0, keepdim=True))


def ver(qmask, pmask):
    uq, Yq, nq = B.merge_profiles(D, Y, qmask); up, Yp, npl = B.merge_profiles(D, Y, pmask); tot = 0
    for k, w in (("S", 1.7), ("L", 0.3)):
        psi, s, e = models[k]; tot = tot + w * zn(B.plda_scores(Yq[k], nq[k], Yp[k], npl[k], psi, s, e))
    return uq, up, tot / 2


for tag, qv, qe, pv, pe in (("A reddit 2009-10 -> slashdot pre", "reddit", lambda e: e == 3, "slashdot", lambda e: e <= 2), ("B forum -> reddit 2011-14", "btalk", lambda e: e > 0, "reddit2", lambda e: e > 0)):
    for f in sorted(glob.glob(f"/dev/shm/pilot_*_{tag[0]}.pt")):
        P_ = torch.load(f, weights_only=False); name = Path(f).name[6:-5]; kq = {h: i for i, h in enumerate(P_["kq"])}; kp = {h: i for i, h in enumerate(P_["kp"])}
        qm = (venue == qv) & np.array([qe(x) for x in era]) & np.isin(hand, list(kq)) & (split == 2); pm = (venue == pv) & np.array([pe(x) for x in era]) & np.isin(hand, list(kp))
        if qm.sum() < 8: continue
        uq, up, V = ver(qm, pm); first = {}
        for i in np.flatnonzero(qm | pm): first.setdefault((str(venue[i]) == qv, int(ident[i])), hand[i])
        hq = [first[(True, int(u))] for u in uq]; hp = [first[(False, int(u))] for u in up]; pos = {int(u): j for j, u in enumerate(up)}; keep = [i for i, u in enumerate(uq) if int(u) in pos]
        if len(keep) < 8: continue
        Nn = zn((P_["Q"].float().to(DEV)[[kq[h] for h in hq]] @ P_["P"].float().to(DEV)[[kp[h] for h in hp]].T)); kt = torch.tensor(keep, device=DEV); t = torch.tensor([pos[int(uq[i])] for i in keep], device=DEV); out = {}
        for lab, S in (("verifier", V), ("embedding", Nn), ("verifier + embedding", V + Nn), ("verifier + 0.5 embedding", V + 0.5 * Nn)):
            own = S[kt, t]; r = (S[kt] > own[:, None]).sum(1) + 1; out[lab] = {"top1": round(float((r <= 1).float().mean()), 3), "top10": round(float((r <= 10).float().mean()), 3), "median_rank": int(r.median())}
        res[f"{tag} | {name}"] = {"queries": len(keep), "pool": len(up), **out}; print(tag, "|", name, "| queries", len(keep), "pool", len(up), json.dumps(out), flush=True)
json.dump(res, open(B.OUT / "style_embed_fusion.json", "w"), indent=1)
