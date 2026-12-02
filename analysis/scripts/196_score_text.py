"""Score one person's text against Satoshi's habit model (the 188 variants) and place it among all ranked authors of the same size band.
For testing a named lead on public writing.  Text that passed through HTML has lost its sentence spacing: read `capped` and `neutral`, not `all`.
Prints the per-marker contributions (largest for and against), so that the verdict can be read, not just a number.
usage: PYTHONPATH=<libs> python 196_score_text.py LABEL=FILE.txt [...]     (GPU or CPU, a minute; needs variant_scores.npz of `188 apply`)"""
import importlib.util, sys
from pathlib import Path
import numpy as np
sp = importlib.util.spec_from_file_location("p188", Path(__file__).parent / "188_planted_rank.py"); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P); S = P.S

if __name__ == "__main__":
    _, PI = P.load(); WS, nm = P.model(P.satoshi_counts(), PI); z = np.load(S.RES / "variant_scores.npz", allow_pickle=True); words = z["words"]
    for a in sys.argv[1:]:
        lab, f = a.split("=", 1); c = np.array([S.count(open(f, encoding="utf-8", errors="replace").read()[:600_000])], np.int32); L, _ = S.loglr(c, WS, PI); T = P.variants(L); w = int(c[0, 0]); lo, hi = next(b for b in P.BANDS if b[0] <= max(w, 800) < b[1]); m = (words >= lo) & (words < hi)
        print(f"\n=== {lab}: {w} words | band {lo}-{hi} ({int(m.sum())} ranked authors)")
        for k in ("all", "nospell", "capped", "neutral", "variety"): print(f"   {k:8s} {T[k][0]:7.2f} | share of same-size authors scoring at least as high: {float((z[k][m] >= T[k][0]).mean()):.4f}")
        o = np.argsort(L[0]); fmt = lambda j: f"{P.NAMES[j]} [{int(c[0, 1 + 2 * j])}:{int(c[0, 2 + 2 * j])}] {L[0, j]:+.2f}"
        print("   against:", " | ".join(fmt(j) for j in o[:7] if L[0, j] < -0.05)); print("   for:    ", " | ".join(fmt(j) for j in o[::-1][:7] if L[0, j] > 0.05))
