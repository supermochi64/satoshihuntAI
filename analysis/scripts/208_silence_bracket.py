"""Silence bracket test (hypothesis passes, 22 Nov 2026): how often does an account that was active before 2009 go completely silent across Satoshi's
public period and come back afterwards, and how often does the silence start and end in the same months as his?
Satoshi's public span: bitcoin.org registered 18 Aug 2008, first mail to Adam Back 20 Aug 2008; last known mails 23-26 Apr 2011.
Reads every record of one ingest-store venue ([author, yyyymm, text]); counts documents per author and month (no text kept).
  population  authors with >= MINPRE documents in 2001-2008 and zero documents from 2008-09 to 2010-12 (silent through his public period)
  output      share of them who return in 2011-2013; distribution of the last month before the silence and of the return month;
              the share whose silence starts in 2008-06..2008-09 AND ends in 2011-04..2011-06 (his bracket), and where the named leads fall
  second      the busiest stretch: active in 2010-01..06, last document in 2010-06..07, silent 2010-08..2011-12, back in 2012-13
              (his forum load exploded after the Slashdot story of 11 Jul 2010; he left in Apr 2011)
  cache       per-author monthly counts are saved (gzip pickle) so other brackets can be read without another pass
usage: python 208_silence_bracket.py VENUE [MINPRE=50] [LEADS=key1|key2]      (CPU, one pass over the venue's shards)"""
import collections, glob, gzip, json, os, sys
from concurrent.futures import ProcessPoolExecutor
STORE = {"slashdot": "/mnt/usb/satoshis_data/claude_ml/store_tmp", "hn": "/mnt/usb/satoshis_data/claude_ml/store_tmp", "lists": "/mnt/usb/satoshis_data/claude_ml/store_tmp"}
MINPRE = int(os.environ.get("MINPRE", "50"))


def one(p):
    C = collections.defaultdict(collections.Counter)
    for l in gzip.open(p, "rt", errors="replace"):
        try: d = json.loads(l); C[str(d[0])][int(d[1] or 0)] += 1
        except Exception: continue
    return C


if __name__ == "__main__":
    v = sys.argv[1]; root = f"{STORE.get(v, __import__('os').path.expanduser('~') + '/satoshis_ssd/store_tmp')}/{v}"
    files = sorted(glob.glob(root + "/shard-*.jsonl.gz")); C = collections.defaultdict(collections.Counter)
    with ProcessPoolExecutor(int(os.environ.get("NWORK", "6"))) as ex:
        for c in ex.map(one, files):
            for a, m in c.items(): C[a].update(m)
    import pickle
    pickle.dump(dict(C), gzip.open(__import__('os').path.expanduser('~') + f"/satoshis_ssd/tmp_monthly_{v}.pkl.gz", "wb"))
    def months(a, lo, hi): return sum(n for ym, n in C[a].items() if lo <= ym <= hi)
    pop = [a for a in C if months(a, 200101, 200812) >= MINPRE and months(a, 200809, 201012) == 0]
    ret = [a for a in pop if months(a, 201101, 201312) > 0]
    last = collections.Counter(max(ym for ym in C[a] if ym <= 200812) for a in pop)
    first = collections.Counter(min(ym for ym in C[a] if ym >= 201101) for a in ret)
    br = [a for a in ret if 200806 <= max(ym for ym in C[a] if ym <= 200812) <= 200809 and 201104 <= min(ym for ym in C[a] if ym >= 201101) <= 201106]
    act = [a for a in C if months(a, 200101, 200812) >= MINPRE]
    print(f"{v}: {len(C)} authors; {len(act)} with >= {MINPRE} documents 2001-08; silent 2008-09..2010-12: {len(pop)}; of those back in 2011-13: {len(ret)} ({len(ret) / max(1, len(pop)):.3f})")
    print("  last month before the silence (2008):", {k: last[k] for k in sorted(last) if k >= 200801})
    print("  return month (2011):", {k: first[k] for k in sorted(first) if k <= 201112})
    print(f"  bracket (last post 2008-06..09 and return 2011-04..06): {len(br)} accounts = {len(br) / max(1, len(act)):.5f} of active authors, {len(br) / max(1, len(ret)):.3f} of returners: {br[:40]}")
    p2 = [a for a in C if months(a, 201001, 201006) >= 10 and months(a, 201006, 201007) > 0 and months(a, 201008, 201112) == 0]
    r2 = [a for a in p2 if months(a, 201201, 201312) > 0]
    print(f"  busiest-stretch bracket: {len(p2)} accounts with >= 10 documents in 2010-01..06, last in 2010-06..07, silent 2010-08..2011-12; back in 2012-13: {len(r2)} = {len(r2) / max(1, len([a for a in C if months(a, 201001, 201006) >= 10])):.5f} of the 2010 H1 actives: {r2[:40]}")
    for k in [x for x in os.environ.get("LEADS", "").split("|") if x]:
        c = C.get(k, {}); print(f"  lead {k}: 2007-2012 months {dict(sorted((ym, n) for ym, n in c.items() if 200701 <= ym <= 201212))}")
    json.dump({"venue": v, "minpre": MINPRE, "active": len(act), "silent": len(pop), "returned": len(ret), "bracket": br, "last": dict(last), "first": dict(first), "busiest_bracket": r2, "busiest_silent": len(p2)},
              open(__import__('os').path.expanduser('~') + f"/satoshis/analysis/results/hypothesis/silence_bracket_{v}.json", "w"), indent=1)
