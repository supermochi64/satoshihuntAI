"""Merge split identities and rescore  (one person = several keys: changed hosts, munged addresses, Gmane-obfuscated addresses, display name in one archive and
e-mail address in another, the same user name on several sites).  Each fragment alone can be too short for the habit screen; the 163 caches hold COUNTS, so
fragments are merged by adding their rows.
Links (union-find over all author keys of the 163 caches):
  e-mail keys   : lower case, "+tag" and anti-spam tokens removed, host reduced to the registered domain  (user@dept.cs.example.edu = user@cs.example.edu)
  Gmane keys    : name-<hash>@public.gmane.org -> local part; joined to an e-mail key with the same local part if that local part (>= 6 chars) is unique
  display names : "first last" (>= 2 tokens, >= 9 letters) joined across venues, and to e-mail keys first.last@ / first_last@ / firstlast@ (at most 5 such addresses)
  site accounts : the same user name (>= 7 chars) on Slashdot, Reddit, Hacker News
Archives overlap (the same Usenet post is in usenet, usenet2, usenet3 and nntp; the same list mail in crypto, lists, lists2), so inside one family only the venue
with the most words is used; different families are added.
Output: merged profiles that reach 1,500 words only through merging, or whose rank improves, scored like 163 and ranked like 179 (habits + subjects).
usage: PYTHONPATH=<libs> python 183_merge_identities.py   -> analysis/results/small_screen/merged_rank.json   (numpy + GPU scoring)"""
import glob, importlib.util, json, os, re, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
sp = importlib.util.spec_from_file_location("s163", Path(__file__).parent / "163_small_screen.py"); S = importlib.util.module_from_spec(sp); sp.loader.exec_module(S); NP = S.NP; T0 = 1 + 2 * NP
FAM = {"usenet": "U", "usenet2": "U", "usenet3": "U", "nntp": "U", "crypto": "L", "lists": "L", "lists2": "L", "misc": "M"}; SPAM = re.compile(r"no[._-]?spam|remove[._-]?(?:this|me)?|invalid|spamexpire-?\d*|delete[._-]?(?:this|me)?|\.nospam|_nospam|spamfree|antispam", re.I)
CC2 = {"co", "ac", "com", "org", "net", "edu", "gov", "ne", "or"}


def canon(key, venue):
    k = str(key).lower().strip()
    if venue in ("slashdot", "reddit", "reddit2", "hn", "hn2"):
        n = k.split(":", 1)[-1]; return ["u:" + n] if len(n) >= 7 and not n.isdigit() and n != "anonymous coward" else []
    if venue == "so": return []
    if "@" in k:
        local, _, dom = k.rpartition("@"); local = SPAM.sub("", re.sub(r"\+.*$", "", local)).strip("._-"); dom = SPAM.sub("", dom).strip(".")
        if dom == "public.gmane.org": local = re.sub(r"-[a-z0-9+/_]{12,}$", "", local); return ["g:" + local] if len(local) >= 6 else []
        p = dom.split("."); d2 = ".".join(p[-3:] if len(p) >= 3 and p[-2] in CC2 and len(p[-1]) == 2 else p[-2:]); return ["e:" + local + "@" + d2] if local and d2 else []
    t = re.findall(r"[a-z]+", k)
    return ["n:" + t[0] + " " + t[-1]] if len(t) >= 2 and len(t[0]) >= 2 and len(t[-1]) >= 3 and len(t[0]) + len(t[-1]) >= 9 else []


if __name__ == "__main__":
    fs = sorted(glob.glob(str(S.OUT / "*.npz"))); Z = [np.load(f, allow_pickle=True) for f in fs]; keys = np.concatenate([z["keys"] for z in Z]); ven = np.concatenate([[Path(f).stem] * len(z["keys"]) for f, z in zip(fs, Z)]); C = np.concatenate([z["C"] for z in Z]); N = len(keys); del Z
    par = np.arange(N)
    def find(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    first = {}; e_by_local = defaultdict(set)
    for i in range(N):
        for c in canon(keys[i], ven[i]):
            j = first.setdefault(c, i)
            if j != i: par[find(i)] = find(j)
            if c[0] == "e": e_by_local[c[2:].split("@")[0]].add(c)
    nl = 0
    for c, i in list(first.items()):                                              # second-level links between key types
        if c[0] == "g":
            es = e_by_local.get(c[2:], ())
            if len(es) == 1: par[find(i)] = find(first[next(iter(es))]); nl += 1
        elif c[0] == "n":
            a, b = c[2:].split(" "); es = set().union(*[e_by_local.get(x, set()) for x in (a + "." + b, a + "_" + b, a + b, a + "-" + b)])
            if 1 <= len(es) <= 5:
                for e in es: par[find(i)] = find(first[e]); nl += 1
    root = np.array([find(i) for i in range(N)]); u, inv, cnt = np.unique(root, return_inverse=True, return_counts=True); multi = np.flatnonzero(cnt[inv] > 1); print(f"author keys {N} | canonical ids {len(first)} | cross-type links {nl} | groups with more than one key: {int((cnt > 1).sum())} covering {len(multi)} keys", flush=True)
    # merged rows: per group, per family the venue with most words, families added
    G = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for i in multi: G[int(inv[i])][FAM.get(ven[i], ven[i])][ven[i]].append(int(i))
    gid = []; M = []; members = []
    for g, fam in G.items():
        row = np.zeros(C.shape[1], np.int64); mem = []
        for f, vs in fam.items():
            best = max(vs.values(), key=lambda ix: int(C[ix, 0].sum())); row += C[best].sum(0); mem += best
        gid.append(g); M.append(row); members.append(mem)
    M = np.array(M, np.int32); print(f"merged profiles {len(M)} | reach 1,500 words only by merging: {int(((M[:, 0] >= 1500) & np.array([C[m, 0].max() < 1500 for m in members])).sum())}", flush=True)
    # Satoshi model exactly as in 163 / 177
    names = [n for n, *_ in S.PAIRS]; docs = S.satoshi_text(); Sx = np.array(S.count("\n\n".join(docs))); sa = Sx[1:1 + 2 * NP:2].copy(); sb = Sx[2:2 + 2 * NP:2].copy(); jd = names.index("double space after a sentence : single")
    Se = np.array(S.count("\n\n".join(json.loads(l).get("clean") or "" for l in open(S.ROOT / "corpus/satoshi/emails.jsonl")))); sa[jd] = Se[1 + 2 * jd]; sb[jd] = Se[2 + 2 * jd]; use = (sa + sb) >= 4
    a = C[:, 1:1 + 2 * NP:2]; b = C[:, 2:2 + 2 * NP:2]; t = a + b; fr = a / np.maximum(t, 1); PI = np.zeros((NP, len(S.GRID)))
    for j in range(NP): PI[j] = np.histogram(fr[t[:, j] >= 10, j], np.linspace(0, 1, len(S.GRID) + 1))[0] + 2.0
    PI /= PI.sum(1, keepdims=True); lw_ = sa[:, None] * np.log(S.GRID) + sb[:, None] * np.log(1 - S.GRID); WS = np.exp(lw_ - lw_.max(1, keepdims=True)); WS = WS / WS.sum(1, keepdims=True) * 0.9 + 0.1 / len(S.GRID); WS = np.where(use[:, None], WS, PI); del a, b, t, fr
    w = None
    if os.environ.get("WEIGHTS") and (S.RES / "stable_weights.json").exists(): W = json.load(open(S.RES / "stable_weights.json")); w = np.array([W["weights"][n] for n in names])
    def sc(X):
        L, tot = S.loglr(X, WS, PI); return tot if w is None else L.astype(np.float64) @ w
    tot = sc(C); tm = sc(M); rows = []
    for lo, hi in ((800, 1500), (1500, 5000), (5000, 20000), (20000, 10 ** 9)):
        m = np.flatnonzero((C[:, 0] >= lo) & (C[:, 0] < hi)); tp = C[m, T0:]; share = np.maximum((tp > 0).mean(0), 1e-7); lw = np.log(1 / share); wt = (np.minimum(tp, 3) * lw).sum(1); o_s = np.sort(tot[m]); o_w = np.sort(wt)
        g = np.flatnonzero((M[:, 0] >= lo) & (M[:, 0] < hi)); ph = (len(m) - np.searchsorted(o_s, tm[g], "left") + 1) / (len(m) + 1); wg = (np.minimum(M[g, T0:], 3) * lw).sum(1); pt = (len(m) - np.searchsorted(o_w, wg, "left") + 1) / (len(m) + 1); pt[wg == 0] = 1.0; Sg = -np.log10(ph) - np.log10(pt)
        print(f"\nband {lo}-{hi} words (merged size): merged profiles {len(g)} | S 99 % {np.quantile(Sg, .99) if len(g) else 0:.2f}, max {Sg.max() if len(g) else 0:.2f}  (unmerged population of this band: {len(m)} authors)", flush=True)
        for k in np.argsort(-Sg)[:int(os.environ.get("TOP", "25"))]:
            i = g[k]; mem = members[i]; bw = int(C[mem, 0].max()); bs = float(tot[mem].max()); tpc = {S.TOPICS[q][0]: int(M[i, T0 + q]) for q in range(len(S.TOPICS)) if M[i, T0 + q]}
            rows.append({"band": f"{lo}-{hi}", "S": round(float(Sg[k]), 2), "p_habits": float(ph[k]), "p_topics": float(pt[k]), "habit_score": round(float(tm[i]), 2), "words": int(M[i, 0]), "largest_fragment_words": bw, "best_fragment_score": round(bs, 2), "topics": tpc, "keys": [[str(ven[x]), str(keys[x]), int(C[x, 0])] for x in sorted(mem, key=lambda x: -C[x, 0])[:12]]})
            print(f"   S {Sg[k]:5.2f} | habits p {ph[k]:.1e} (score {tm[i]:6.2f}; best fragment {bs:6.2f}) topics p {pt[k]:.1e} | words {int(M[i, 0]):6d} (largest fragment {bw}) | " + ", ".join(f"{a_} {b_}" for a_, b_ in tpc.items()) + "\n          " + " + ".join(f"{ven[x]}:{str(keys[x])[:34]} ({int(C[x, 0])})" for x in sorted(mem, key=lambda x: -C[x, 0])[:6]), flush=True)
    json.dump(rows, open(S.RES / "merged_rank.json", "w"), indent=1)
