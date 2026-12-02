"""Pilot: do pretrained style-embedding models add cross-venue signal to the hashed-n-gram verifier?
Models (standard sentence-transformers checkpoints, public, no remote code): AnnaWegmann/Style-Embedding and StyleDistance/styledistance (both trained to separate style
from content) and all-mpnet-base-v2 as a content baseline (how much of a match is topic).
Test (same people as the verifier's cross-venue benchmark, linked by distinctive handle):
    A  Reddit 2009-10  -> own Slashdot profile before Nov 2008, hidden among the linked targets + NDIS random Slashdot profiles   (general topics on both sides: topic shift)
    B  BitcoinTalk     -> own Reddit 2011-14 profile among all such profiles                                                       (same topic on both sides: easy for content)
Profile vector = mean of L2-normalised embeddings of up to NSNIP snippets (~110 words each, sampled over the whole profile); cosine retrieval, GPU, fp16.
usage: PYTHONPATH=<libs> python 158_style_embed_pilot.py   -> analysis/results/verifier_v4/style_embed_pilot.json"""
import glob, json, os, random, re, sys, time, zlib
from pathlib import Path
import numpy as np, torch
ROOT = Path(__file__).resolve().parents[2]; STORE = "/mnt/usb/satoshis_data/claude_ml/store"; NSNIP = int(os.environ.get("NSNIP", "24")); NDIS = int(os.environ.get("NDIS", "3000")); rnd = random.Random(0)
handle_ok = lambda h: len(h) >= 6 and (len(h) >= 9 or bool(re.search(r"[\d_\-]", h))) and not re.match(r"^(anonymous|unknown|deleted|nobody)", h)


def read(venue, want_era, keep=None, sample=0):
    """{handle: [snippets]} for one venue; eras merged"""
    import pyarrow.parquet as pq
    out = {}
    for f in sorted(glob.glob(f"{STORE}/{venue}/part-*.parquet")):
        for r in pq.read_table(f, columns=["author", "era", "docs"]).to_pylist():
            if not want_era(int(r["era"])): continue
            h = (r["author"].split(":", 1)[1] if venue == "slashdot" else r["author"]).lower()
            if keep is not None and h not in keep and not (sample and zlib.crc32(h.encode()) % 1000 < sample): continue
            out.setdefault(h, []).extend(r["docs"])
    return out


def snippets(docs):
    words = " \n ".join(docs).split(" "); n = len(words)
    if n < 150: return [" ".join(words)]
    starts = sorted(rnd.sample(range(0, max(n - 110, 1)), min(NSNIP, max(n // 110, 1)))); return [" ".join(words[s:s + 110]) for s in starts]


def embed(model, profiles):
    keys = list(profiles); sn = []; owner = []
    for i, k in enumerate(keys):
        for s in snippets(profiles[k]): sn.append(s); owner.append(i)
    E = model.encode(sn, batch_size=192, convert_to_tensor=True, normalize_embeddings=True, show_progress_bar=False).float(); own = torch.tensor(owner, device=E.device)
    M = torch.zeros(len(keys), E.shape[1], device=E.device).index_add_(0, own, E); return keys, torch.nn.functional.normalize(M, dim=1)


def retrieval(kq, Q, kp, P, ids):
    pos = {k: i for i, k in enumerate(kp)}; qi = [i for i, k in enumerate(kq) if k in pos and k in ids]; S = Q[qi] @ P.T; S = (S - S.mean(1, keepdim=True)) / S.std(1, keepdim=True)
    t = torch.tensor([pos[kq[i]] for i in qi], device=S.device); own = S[torch.arange(len(qi)), t]; r = (S > own[:, None]).sum(1) + 1
    return {"queries": len(qi), "pool": len(kp), "top1": round(float((r <= 1).float().mean()), 3), "top10": round(float((r <= 10).float().mean()), 3), "median_rank": int(r.median())}, S, t


if __name__ == "__main__":
    from sentence_transformers import SentenceTransformer
    t0 = time.time(); rd = read("reddit", lambda e: e == 3); sdh = None
    link = {h for h in rd if handle_ok(h)}; sd = read("slashdot", lambda e: e <= 2, keep=link, sample=int(1000 * NDIS / 32000)); linkA = {h for h in rd if h in sd and handle_ok(h)}; rdq = {h: rd[h] for h in linkA}; del rd
    bt = read("btalk", lambda e: True); r2 = read("reddit2", lambda e: True); linkB = {h for h in bt if h in r2 and handle_ok(h) and h != "satoshi"}; btq = {h: bt[h] for h in linkB}; del bt
    test = lambda h: zlib.crc32(repr(("h", h)).encode()) % 1000 >= 800
    print(f"A: {len(linkA)} linked Reddit->Slashdot people, pool {len(sd)} | B: {len(linkB)} linked forum->Reddit people, pool {len(r2)} | read in {time.time() - t0:.0f}s", flush=True); res = {}
    for name in ("AnnaWegmann/Style-Embedding", "StyleDistance/styledistance", "sentence-transformers/all-mpnet-base-v2"):
        try: m = SentenceTransformer(name, device="cuda"); m.half(); m.max_seq_length = 160
        except Exception as e: print(name, "not loadable:", repr(e)[:160], flush=True); continue
        t1 = time.time(); out = {}
        for lab, q, p, ids in (("A reddit 2009-10 -> slashdot pre (topic shift)", rdq, sd, linkA), ("B forum -> reddit 2011-14 (same topic)", btq, r2, linkB)):
            kq, Q = embed(m, q); kp, P = embed(m, p); out[lab + " | all linked"] = retrieval(kq, Q, kp, P, ids)[0]; out[lab + " | verifier test identities"] = retrieval(kq, Q, kp, P, {h for h in ids if test(h)})[0]
            torch.save({"kq": kq, "Q": Q.half().cpu(), "kp": kp, "P": P.half().cpu()}, f"/dev/shm/pilot_{name.split('/')[-1]}_{lab[0]}.pt")
        res[name] = out; print(name, f"({time.time() - t1:.0f}s)", json.dumps(out), flush=True); del m; torch.cuda.empty_cache()
    json.dump(res, open(ROOT / "analysis/results/verifier_v4/style_embed_pilot.json", "w"), indent=1)
