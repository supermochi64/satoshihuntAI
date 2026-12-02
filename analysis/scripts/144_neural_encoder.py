"""Neural style encoder (third view "N"): a convolutional network over the same spelling- and vocabulary-free token streams as 141
(S: function words + shape classes, L: layout), trained contrastively so that two profiles of the SAME identity from different eras or
different platforms are close and everybody else in the batch is far.  It learns its own pattern detectors (1-7 tokens, two layers)
instead of fixed hashed n-grams, and is trained with layout perturbation (double/single spacing swapped, random token masking) so that
no single controllable habit is indispensable.
Everything runs on the GPU with mixed precision; the token matrices stay in RAM and batches are sliced as tensors.
usage: PYTHONPATH=<usb libs> python 144_neural_encoder.py train [STEPS]     -> /dev/shm/sat_views/neural.pt
       PYTHONPATH=<usb libs> python 144_neural_encoder.py embed             -> <venue>/N_slot.npy, N_E.npy, N_n.npy, N_slots.json"""
import importlib.util, json, math, os, re, sys, time
from pathlib import Path
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
VIEWS = Path(os.environ.get("VIEWS_DIR", "/dev/shm/sat_views")); DEV = "cuda"
VENUES = ["slashdot", "reddit", "hn", "usenet", "lists", "named"]; COMMENT = {"slashdot", "reddit", "hn"}; MAILISH = {"usenet", "lists"}
WS, WL = 768, 1152; NWIN = 5                                    # window lengths (S tokens, L tokens); windows averaged per profile at inference
sp = importlib.util.spec_from_file_location("v141", Path(__file__).parent / "141_views.py"); V141 = importlib.util.module_from_spec(sp); sp.loader.exec_module(V141)
NS = None


class Stream(nn.Module):
    def __init__(self, vocab, pad, d=128, ch=160):
        super().__init__(); self.pad = pad; self.emb = nn.Embedding(vocab + 1, d, padding_idx=pad)
        self.c0 = nn.Conv1d(d, d, 3, padding=1)
        self.bank = nn.ModuleList([nn.Conv1d(d, ch, k, padding=k // 2) for k in (1, 2, 3, 4, 5, 7)]); self.out = nn.Linear(ch * 6 * 2, 512)
    def forward(self, x):
        m = (x != self.pad).unsqueeze(1).float(); h = self.emb(x).transpose(1, 2); h = h + F.gelu(self.c0(h)); feats = []
        for c in self.bank:
            y = F.gelu(c(h))[:, :, : x.shape[1]]; ym = y * m
            feats += [ym.sum(2) / m.sum(2).clamp(min=1), (y - 1e4 * (1 - m)).amax(2)]
        return self.out(torch.cat(feats, 1))


class Encoder(nn.Module):
    def __init__(self, ns, nl):
        super().__init__(); self.S = Stream(ns, ns); self.L = Stream(nl, nl); self.head = nn.Sequential(nn.LayerNorm(1024), nn.Linear(1024, 384))
        self.hS = nn.Sequential(nn.LayerNorm(512), nn.Linear(512, 256)); self.hL = nn.Sequential(nn.LayerNorm(512), nn.Linear(512, 256))
    def forward(self, s, l):
        a, b = self.S(s), self.L(l)
        return F.normalize(self.head(torch.cat([a, b], 1)), dim=1), F.normalize(self.hS(a), dim=1), F.normalize(self.hL(b), dim=1)


def load_tokens():
    S, L, venue, author, era = [], [], [], [], []
    for v in VENUES:
        d = VIEWS / v
        if not (d / "tok_S.npy").exists(): continue
        S.append(np.load(d / "tok_S.npy")); L.append(np.load(d / "tok_L.npy")); m = json.load(open(d / "tok_slots.json"))
        venue += [v] * len(m); author += [a for a, _, _ in m]; era += [e for _, e, _ in m]
    return torch.from_numpy(np.concatenate(S)), torch.from_numpy(np.concatenate(L)), np.array(venue), author, np.array(era)


def identities(venue, author):
    """same rule as the backend: distinctive handle across comment sites, e-mail address across lists/Usenet; split by identity with the same seed"""
    handle_ok = lambda h: len(h) >= 6 and (len(h) >= 9 or bool(re.search(r"[\d_\-]", h))) and not re.match(r"^(anonymous|unknown|deleted|nobody)", h)
    key = []
    for v, a in zip(venue, author):
        if v in COMMENT:
            h = a.split(":", 1)[1] if v == "slashdot" else a; key.append(("h", h.lower()) if handle_ok(h.lower()) else (v, a))
        elif v in MAILISH: key.append(("m", a) if "@" in a else (v, a))
        else: key.append(("n", a.split("|")[0]))
    ids = {}; ident = np.array([ids.setdefault(k, len(ids)) for k in key])
    import zlib
    h = np.array([zlib.crc32(repr(k).encode()) % 1000 for k in key]); split = np.where(h < 700, 0, np.where(h < 800, 1, 2)); split[venue == "named"] = 2
    return ident, split


def windows(S, L, rows, starts_s, pad_s, pad_l, augment):
    """slice one window per row.  The L window covers the same relative position of the profile."""
    idx = torch.arange(WS)[None, :] + starts_s[:, None]; s = S[rows[:, None], idx].long()
    sl = (starts_s.float() * (L.shape[1] - WL) / max(S.shape[1] - WS, 1)).long(); idx = torch.arange(WL)[None, :] + sl[:, None]; l = L[rows[:, None], idx].long()
    if augment:
        m = torch.rand(s.shape) < 0.06; s = torch.where(m & (s != pad_s), torch.full_like(s, pad_s), s)                    # token masking
        sp_id, dsp_id = V141.L_SYM.index("SP"), V141.L_SYM.index("DSP"); r = torch.rand(len(rows), 1)
        l = torch.where((r < 0.25) & (l == dsp_id), torch.full_like(l, sp_id), l)                                         # this profile "switched" to single spacing
        m = torch.rand(l.shape) < 0.04; l = torch.where(m & (l != pad_l), torch.full_like(l, pad_l), l)
    return s.to(DEV, non_blocking=True), l.to(DEV, non_blocking=True)


def nce(a, b, t=0.05):
    lg = a @ b.T / t; y = torch.arange(len(a), device=a.device); return 0.5 * (F.cross_entropy(lg, y) + F.cross_entropy(lg.T, y))


@torch.no_grad()
def embed_all(model, S, L, pad_s, pad_l, nwin=NWIN, bs=int(os.environ.get("EMB_BS", "128"))):
    model.eval(); N = len(S); out = torch.zeros(nwin, N, 384); used = (S != pad_s).sum(1)
    for w in range(nwin):
        st = ((used - WS).clamp(min=0).float() * w / max(nwin - 1, 1)).long().clamp(max=S.shape[1] - WS)
        for i in range(0, N, bs):
            rows = torch.arange(i, min(i + bs, N)); s, l = windows(S, L, rows, st[rows], pad_s, pad_l, False)
            with torch.autocast("cuda", dtype=torch.float16): e, _, _ = model(s, l)
            out[w, i:i + len(rows)] = e.float().cpu()
    model.train(); return out


if __name__ == "__main__":
    mode = sys.argv[1]; t0 = time.time(); S, L, venue, author, era = load_tokens(); pk = V141.Packer(); pad_s, pad_l = pk.NS, len(V141.L_SYM)
    ident, split = identities(venue, author); N = len(S); print("token profiles", N, {v: int((venue == v).sum()) for v in VENUES}, flush=True)
    model = Encoder(pad_s, pad_l).to(DEV)
    if mode == "train":
        steps = int(sys.argv[2]) if len(sys.argv) > 2 else 12000; BS = 192
        tr = np.flatnonzero(split == 0); by = {}
        for i in tr: by.setdefault(ident[i], []).append(i)
        multi = [np.array(v) for v in by.values() if len(v) >= 2]; single = np.array([v[0] for v in by.values() if len(v) == 1])
        cross = sum(1 for v in multi if len(set(venue[v])) >= 2); print("train identities with >=2 profiles:", len(multi), "| of which on >=2 venues:", cross, "| single-profile:", len(single), flush=True)
        opt = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=0.01); sched = torch.optim.lr_scheduler.OneCycleLR(opt, 2e-3, total_steps=steps, pct_start=0.05)
        scaler = torch.amp.GradScaler("cuda"); used = (S != pad_s).sum(1); rng = np.random.default_rng(0)
        # dev pairs for a quick retrieval check
        dv = np.flatnonzero(split == 1); dby = {}
        for i in dv: dby.setdefault(ident[i], []).append(i)
        dpairs = [(v[0], v[1]) for v in dby.values() if len(v) >= 2][:1500]
        for step in range(1, steps + 1):
            nm = int(BS * 0.8); pick = rng.choice(len(multi), nm, replace=False); a = np.empty(BS, np.int64); b = np.empty(BS, np.int64)
            for j, p in enumerate(pick):
                v = multi[p]; x, y = rng.choice(len(v), 2, replace=False); a[j], b[j] = v[x], v[y]
            sg = rng.choice(single, BS - nm, replace=False); a[nm:] = sg; b[nm:] = sg                                         # same profile, two different windows
            ra, rb = torch.from_numpy(a), torch.from_numpy(b)
            sa = (torch.rand(BS) * (used[ra] - WS).clamp(min=1)).long().clamp(max=S.shape[1] - WS); sb = (torch.rand(BS) * (used[rb] - WS).clamp(min=1)).long().clamp(max=S.shape[1] - WS)
            s1, l1 = windows(S, L, ra, sa, pad_s, pad_l, True); s2, l2 = windows(S, L, rb, sb, pad_s, pad_l, True)
            with torch.autocast("cuda", dtype=torch.float16):
                e1, es1, el1 = model(s1, l1); e2, es2, el2 = model(s2, l2)
            loss = nce(e1.float(), e2.float()) + 0.5 * nce(es1.float(), es2.float()) + 0.25 * nce(el1.float(), el2.float())      # the syntax-only head must work on its own
            opt.zero_grad(set_to_none=True); scaler.scale(loss).backward(); scaler.step(opt); scaler.update(); sched.step()
            if step % 200 == 0: print(f"step {step} loss {loss.item():.3f} {(time.time() - t0) / step:.3f}s/step", flush=True)
            if step % 2000 == 0 or step == steps:
                if dpairs:
                    qa = torch.tensor([p[0] for p in dpairs]); qb = torch.tensor([p[1] for p in dpairs]); model.eval()
                    with torch.no_grad(), torch.autocast("cuda", dtype=torch.float16):
                        ea = torch.cat([model(*windows(S, L, qa[i:i + 512], torch.zeros(len(qa[i:i + 512]), dtype=torch.long), pad_s, pad_l, False))[0] for i in range(0, len(qa), 512)]).float()
                        eb = torch.cat([model(*windows(S, L, qb[i:i + 512], torch.zeros(len(qb[i:i + 512]), dtype=torch.long), pad_s, pad_l, False))[0] for i in range(0, len(qb), 512)]).float()
                    sim = ea @ eb.T; r = (sim > sim.diag()[:, None]).sum(1) + 1; model.train()
                    print(f"  dev pairs {len(dpairs)} (one window each, pool = the other {len(dpairs)}): top1 {float((r <= 1).float().mean()):.3f} top10 {float((r <= 10).float().mean()):.3f}", flush=True)
                torch.save(model.state_dict(), VIEWS / "neural.pt")
    else:
        model.load_state_dict(torch.load(VIEWS / "neural.pt", map_location=DEV)); Wn = embed_all(model, S, L, pad_s, pad_l)       # (NWIN, N, 384)
        M = Wn.mean(0); good = torch.isfinite(Wn).all(-1).all(0).numpy(); print('profiles with non-finite embedding (dropped):', int((~good).sum()), flush=True)
        R = (Wn[:, torch.from_numpy(good)] - M[None, torch.from_numpy(good)]).reshape(-1, 384).double(); E = ((R.T @ R) / max(len(R) - int(good.sum()), 1)).float()
        for v in VENUES:
            m = (venue == v) & good
            if not m.any(): continue
            od = VIEWS / v; idx = np.flatnonzero(m); np.save(od / "N_slot.npy", M[idx].numpy().astype(np.float16)); np.save(od / "N_E.npy", E.numpy()); np.save(od / "N_n.npy", np.full(len(idx), NWIN, np.int32))
            json.dump([[author[i], int(era[i])] for i in idx], open(od / "N_slots.json", "w"))
        print("embedded", N, "profiles", flush=True)
    print(f"{mode} done in {time.time() - t0:.0f}s", flush=True)
