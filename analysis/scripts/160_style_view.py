"""Third verifier view "N": a pretrained content-independent style embedding (StyleDistance/styledistance, a standard public sentence-transformers checkpoint) per
profile, written in the layout 142 expects, so that it gets the same treatment as S and L (per-venue normalisation, LDA on linked identities, count-aware PLDA, fusion).
Pilot (158/159): alone it is weak (2-4 % top-1 across sites, where the verifier has 61 %), but added at half weight it lifted Reddit->Slashdot 61.2 -> 67.1 % and
forum->Reddit 73.5 -> 79.4 % on the same queries and pool; a trained projection should use it better than raw cosine.
Per slot with >= MINCH chunks: NSNIP snippets of ~110 words spread over the profile -> mean of L2-normalised embeddings; E = pooled within-slot snippet covariance.
usage: PYTHONPATH=<libs> python 160_style_view.py VENUE [...]   -> /dev/shm/sat_views/<venue>/{N_slot.npy, N_E.npy, N_n.npy, N_slots.json}   (GPU, fp16)"""
import glob, json, os, random, sys, time
from pathlib import Path
import numpy as np, torch
VIEWS = Path(os.environ.get("VIEWS_DIR", "/dev/shm/sat_views")); STORE = "/mnt/usb/satoshis_data/claude_ml/store"; NSNIP = int(os.environ.get("NSNIP", "24")); MODEL = os.environ.get("STYLE_MODEL", "StyleDistance/styledistance")


def snippets(docs, rnd):
    words = " \n ".join(docs).split(" "); n = len(words)
    if n < 150: return [" ".join(words)]
    return [" ".join(words[s:s + 110]) for s in sorted(rnd.sample(range(0, max(n - 110, 1)), min(NSNIP, max(n // 110, 1))))]


if __name__ == "__main__":
    import pyarrow.parquet as pq
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer(MODEL, device="cuda"); m.half(); m.max_seq_length = 160
    for v in sys.argv[1:]:
        d = VIEWS / v; t0 = time.time(); meta = json.load(open(d / "slots.json")); nch = np.load(d / "n_chunks.npy"); minch = 2 if v == "named" else int(os.environ.get("MINCH", "5"))
        want = {(a, int(e)) for (a, e, _), k in zip(meta, nch) if k >= minch}; keys = []; M = []; N = []; Esum = None; dof = 0; rnd = random.Random(0)
        for f in sorted(glob.glob(f"{STORE}/{v}/part-*.parquet")):
            rows = [r for r in pq.read_table(f, columns=["author", "era", "docs"]).to_pylist() if (r["author"], int(r["era"])) in want]
            for b0 in range(0, len(rows), 400):
                sn = []; own = []
                for i, r in enumerate(rows[b0:b0 + 400]):
                    for s in snippets(r["docs"], rnd): sn.append(s); own.append(i)
                E = m.encode(sn, batch_size=192, convert_to_tensor=True, normalize_embeddings=True, show_progress_bar=False).float(); o = torch.tensor(own, device=E.device); nb = len(rows[b0:b0 + 400])
                cnt = torch.bincount(o, minlength=nb).float(); mu = torch.zeros(nb, E.shape[1], device=E.device).index_add_(0, o, E) / cnt[:, None]; R = E - mu[o]
                Esum = (R.T @ R).double() if Esum is None else Esum + (R.T @ R).double(); dof += len(sn) - nb
                M.append(mu.cpu().numpy().astype(np.float32)); N.append(cnt.cpu().numpy().astype(np.int32)); keys += [[r["author"], int(r["era"])] for r in rows[b0:b0 + 400]]
        np.save(d / "N_slot.npy", np.concatenate(M)); np.save(d / "N_n.npy", np.concatenate(N)); np.save(d / "N_E.npy", (Esum / max(dof, 1)).float().cpu().numpy()); json.dump(keys, open(d / "N_slots.json", "w"))
        print(f"{v}: {len(keys)} slots, {int(np.concatenate(N).sum())} snippets in {time.time() - t0:.0f}s", flush=True)
