"""Cross-genre calibration of the rare-marker lens: treat a KNOWN author's post-2009 Bitcoin-era writing
as the 'query' (like Satoshi's), derive markers with exactly the same rules, and see where that author's
OWN pre-2009 writing ranks among all reference authors.  Tells us whether the null result for Satoshi
means anything."""
import sys, math, random, re, glob
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import importlib.util
spec = importlib.util.spec_from_file_location("11_rare_markers", Path(__file__).parent / "11_rare_markers.py")
rm = importlib.util.module_from_spec(spec); sys.modules[spec.name] = rm; spec.loader.exec_module(rm)
from common import *

TESTS = {  # query author key -> (query docs filter = post-2009, target = same person's pre-2009 docs)
    "cand:hal_finney": "hal", "cand:adam_back": "back", "cand:mike_hearn": "hearn", "cand:gavin_andresen": "gavin",
    "cand:nick_szabo": "szabo", "cand:wei_dai": "dai", "cand:peter_todd": "todd",
}

if __name__ == "__main__":
    authors = rm.load_all_authors()
    # split each test author into post-2009 query and pre-2009 target (as separate reference rows)
    for k in list(TESTS):
        if k not in authors: TESTS.pop(k); continue
        d = authors.pop(k)
        authors[k + "#pre2009"] = [x for x in d if (x.get("date") or "9999")[:4] < "2009"]
        TESTS[k] = [x for x in d if (x.get("date") or "0000")[:4] >= "2009"]
    if "cand:mike_hearn_pre2009" in authors:
        authors["cand:mike_hearn#pre2009"] = authors.pop("cand:mike_hearn_pre2009") + authors.get("cand:mike_hearn#pre2009", [])
    authors = {a: d for a, d in authors.items() if words(d) >= 5000}
    with ProcessPoolExecutor(4) as ex:
        res = list(ex.map(rm._author_sets, authors.items(), chunksize=4))
    pre_af = Counter(); n_pre = 0
    for a, pre, per in res:
        if pre: pre_af.update(pre); n_pre += 1
    btc_base = Counter()
    for a, pre, per in res:
        if a.startswith(("bt:", "dev:")) or "bitcoin" in a:
            btc_base.update(set().union(*[ts for _, ts, _ in per]))
    rng = random.Random(0)
    for qk, qdocs in TESTS.items():
        if words(qdocs) < 20000 or (qk + "#pre2009") not in authors:
            print(f"{qk}: insufficient data"); continue
        mc = Counter()
        for d in qdocs: mc.update(rm.doc_tokens(d["text"]))
        btc_af = Counter(btc_base)
        for a, pre, per in res:          # other candidates' post-2009 text counts as 'Bitcoin community'
            if a.startswith("cand:") and not a.startswith(qk):
                post = [ts for _, ts, y in per if y >= "2009"]
                if post: btc_af.update(set().union(*post))
        floor = 0.5 / n_pre
        af = lambda t: max(pre_af.get(t, 0) / n_pre, floor)
        M = {t: math.log(1 / af(t)) for t, c in mc.items() if c >= 2 and af(t) <= 0.02 and len(t) >= 3
             and t not in rm.TOPICAL and btc_af.get(t, 0) < 2}
        Ms = set(M)
        scores = {}
        for a, pre, per in res:
            tot = sum(x[0] for x in per); vals = []
            for s in range(10 if tot >= 20000 else 1):
                idx = list(range(len(per))); rng.shuffle(idx); acc, w = set(), 0
                for i in idx:
                    acc |= per[i][1]; w += per[i][0]
                    if w >= 20000: break
                vals.append(sum(M[t] for t in acc & Ms))
            scores[a] = np.mean(vals)
        order = sorted(scores, key=lambda a: -scores[a])
        sc = np.array(list(scores.values())); mu, sd = sc.mean(), sc.std()
        tgt = qk + "#pre2009"
        print(f"{qk:24s} markers={len(M):4d}  true-author pre-2009 rank={order.index(tgt)+1:4d}/{len(order)}  z={(scores[tgt]-mu)/sd:+.2f}  top3={order[:3]}")
