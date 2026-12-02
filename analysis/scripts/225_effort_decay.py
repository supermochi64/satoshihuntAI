"""Effort-decay split: do Satoshi's controllable choices slip where his effort was low?  (23 Nov 2026, deobfuscation)
Why: a disguise kept up by attention (a British persona typed by an American, forced double spacing) leaks where attention is short: quick replies, short posts,
late hours, and later in a long tenure (fatigue).  A native habit does not depend on these.  So the covariates of the posts holding his US-type forms are compared with
those of the posts holding his UK-type forms, and single-spaced sentence breaks are compared with double-spaced ones, by post.
  covariates  words of the post; reply latency (forum: minutes since the latest earlier post by someone else in the same topic, from the posts of his threads in
              corpus/distractors/bitcointalk_2009_2011); UTC hour; days since his first post; medium
  markers     dialect pairs of 219 (strict set: unambiguous spellings; the tech terms dialog / catalog / license and the weak toward / while / got are reported apart),
              -ise / -ize, anymore / any more; sentence breaks with one vs two spaces (forum and list mail)
  tests       token level: Mann-Whitney of each covariate, US-type vs UK-type tokens; post level: Spearman of the US share / single-space share with each covariate;
              p-values by permutation of posts (10,000)
  output      analysis/results/deobf/effort_decay.json
Description only (obfuscation rule): a slip pattern would say where a disguise was; its absence says the layer was kept up evenly or is native.
usage: python3 225_effort_decay.py"""
import collections, datetime as dt, importlib.util, json, re
from pathlib import Path
import numpy as np
HERE = Path(__file__).parent; ROOT = HERE.parents[1]
sp = importlib.util.spec_from_file_location("l219", HERE / "219_layer_split.py"); L = importlib.util.module_from_spec(sp); sp.loader.exec_module(L)
STRICT_OUT = {"dialog", "catalog", "license_noun", "toward", "while", "got_gotten", "among", "anyway", "okay", "percent", "pounds", "kinda"}
EXTRA = [("anymore", r"\bany ?more\b(?![\s,]+(?:of|than|[a-z]+s\b))", "any more")]      # 'any more' as the adverb only (not 'any more money', 'any more than')
SENT = re.compile(r"[a-z0-9\)\"'][.!?][\"')]?( +)(?=[A-Z])")
rng = np.random.default_rng(0)


def ts(s):
    s = (s or "").replace("Z", "")
    for f in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try: return dt.datetime.strptime(s[:19], f)
        except ValueError: pass


def latencies():
    top = lambda u: (re.search(r"topic=(\d+)", u or "") or [None, None])[1]
    others = collections.defaultdict(list)
    for l in open(ROOT / "corpus/distractors/bitcointalk_2009_2011/docs.jsonl"):
        x = json.loads(l); t = ts(x.get("datetime_utc"))
        if t and top(x.get("source_url")): others[top(x["source_url"])].append(t)
    lat = {}
    for l in open(ROOT / "corpus/satoshi/forum_posts.jsonl"):
        x = json.loads(l); t = ts(x["date"]); k = top(x.get("url"))
        prev = [o for o in others.get(k, []) if o < t]
        if t and prev: lat[x.get("url")] = (t - max(prev)).total_seconds() / 60
    return lat


def markers(t):
    t = t.replace("\xa0", " "); out = []
    for lab, rx, _ in L.PAIRS:
        uk = re.compile(L.UKFORM[lab], re.I)
        for m in re.finditer(rx, t, re.I):
            if lab in ("anyway", "okay", "percent", "pounds", "kinda"): continue
            out.append((lab, "UK" if uk.search(m.group(0)) else "US", m.group(0)))
    for m in re.finditer(L.IZE, t, re.I): out.append(("ise_ize", "UK" if "is" in m.group(2).lower()[:2] else "US", m.group(0)))
    for lab, rx, ukf in EXTRA:
        for m in re.finditer(rx, t, re.I): out.append((lab, "UK" if m.group(0).lower() == ukf else "US", m.group(0)))
    sp_ = [len(m.group(1)) for m in SENT.finditer(t)]
    return out, sum(1 for s in sp_ if s == 1), sum(1 for s in sp_ if s >= 2)


def spearman(x, y):
    rx, ry = np.argsort(np.argsort(x)), np.argsort(np.argsort(y)); return float(np.corrcoef(rx, ry)[0, 1]) if len(x) > 2 and np.std(rx) and np.std(ry) else float("nan")


def perm_p(x, y, stat, n=10000):
    x, y = np.asarray(x, float), np.asarray(y, float); s0 = stat(x, y); c = 0
    for _ in range(n):
        if abs(stat(x, rng.permutation(y))) >= abs(s0) - 1e-12: c += 1
    return s0, (c + 1) / (n + 1)


def mwu(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if not len(a) or not len(b): return None
    r = np.argsort(np.argsort(np.r_[a, b])) + 1.0; u = r[:len(a)].sum() - len(a) * (len(a) + 1) / 2; return float(u / (len(a) * len(b)))     # P(US-type covariate > UK-type)


def main():
    M = L.media(); lat = latencies(); posts = []
    for med in ("forum", "list_email", "private_email"):
        for d, t, ref in M[med]:
            w = len(re.findall(r"[A-Za-z']+", t))
            if w < 5: continue
            mk, s1, s2 = markers(t); tt = ts(d)
            posts.append({"medium": med, "ref": ref, "date": d, "words": w, "latency_min": lat.get(ref) if med == "forum" else None, "hour": tt.hour if tt else None,
                          "t": tt, "marks": mk, "single": s1, "double": s2})
    t0 = min(p["t"] for p in posts if p["t"])
    for p in posts: p["tenure_days"] = (p["t"] - t0).days if p["t"] else None
    res = {"posts": len(posts), "with_latency": sum(1 for p in posts if p["latency_min"] is not None),
           "median_latency_min": float(np.median([p["latency_min"] for p in posts if p["latency_min"] is not None]))}
    COV = ("words", "latency_min", "hour", "tenure_days")
    for setname, keep in (("strict", lambda lab: lab not in STRICT_OUT), ("tech_and_weak", lambda lab: lab in STRICT_OUT), ("all", lambda lab: True)):
        tok = [(p, side, lab, w) for p in posts for lab, side, w in p["marks"] if keep(lab) and lab != "ise_ize"]
        r = {"US_tokens": sum(1 for x in tok if x[1] == "US"), "UK_tokens": sum(1 for x in tok if x[1] == "UK"),
             "US_forms": collections.Counter(x[3].lower() for x in tok if x[1] == "US").most_common(25), "UK_forms": collections.Counter(x[3].lower() for x in tok if x[1] == "UK").most_common(25)}
        for c in COV:
            us = [x[0][c] for x in tok if x[1] == "US" and x[0][c] is not None]; uk = [x[0][c] for x in tok if x[1] == "UK" and x[0][c] is not None]
            r[c] = {"median_US": float(np.median(us)) if us else None, "median_UK": float(np.median(uk)) if uk else None, "P(US>UK)": mwu(us, uk), "n": [len(us), len(uk)]}
        pp = [p for p in posts if any(keep(lab) and lab != "ise_ize" for lab, _, _ in p["marks"])]
        share = [np.mean([s == "US" for lab, s, _ in p["marks"] if keep(lab) and lab != "ise_ize"]) for p in pp]
        for c in COV:
            xy = [(p[c], s) for p, s in zip(pp, share) if p[c] is not None]
            if len(xy) > 5:
                rho, pv = perm_p([a for a, _ in xy], [b for _, b in xy], spearman); r[c]["post_spearman_US_share"] = round(rho, 3); r[c]["perm_p"] = round(pv, 4); r[c]["posts"] = len(xy)
        res[setname] = r
    # -ise / -ize alone
    tok = [(p, s, w) for p in posts for lab, s, w in p["marks"] if lab == "ise_ize"]
    res["ise_ize"] = {"US_ize": sum(1 for x in tok if x[1] == "US"), "UK_ise": sum(1 for x in tok if x[1] == "UK"), "UK_forms": collections.Counter(x[2].lower() for x in tok if x[1] == "UK").most_common(20)}
    for c in COV:
        us = [x[0][c] for x in tok if x[1] == "US" and x[0][c] is not None]; uk = [x[0][c] for x in tok if x[1] == "UK" and x[0][c] is not None]
        res["ise_ize"][c] = {"median_ize": float(np.median(us)) if us else None, "median_ise": float(np.median(uk)) if uk else None, "P(ize>ise)": mwu(us, uk)}
    # double spacing: single-space share per post vs covariates
    for med in ("forum", "list_email", "private_email"):
        pp = [p for p in posts if p["medium"] == med and p["single"] + p["double"] >= 2]
        sh = [p["single"] / (p["single"] + p["double"]) for p in pp]; r = {"posts": len(pp), "single": sum(p["single"] for p in pp), "double": sum(p["double"] for p in pp)}
        for c in COV:
            xy = [(p[c], s) for p, s in zip(pp, sh) if p[c] is not None]
            if len(xy) > 5: rho, pv = perm_p([a for a, _ in xy], [b for _, b in xy], spearman, 5000); r[c] = {"spearman_single_share": round(rho, 3), "perm_p": round(pv, 4), "posts": len(xy)}
        # quickest quarter vs slowest quarter of replies (forum)
        if med == "forum":
            q = [(p["latency_min"], p) for p in pp if p["latency_min"] is not None]; q.sort(key=lambda x: x[0]); k = len(q) // 4
            for nm, part in (("quickest_quarter", q[:k]), ("slowest_quarter", q[-k:])):
                s1 = sum(p["single"] for _, p in part); s2 = sum(p["double"] for _, p in part); r[nm] = {"latency_max_min" if nm.startswith("quick") else "latency_min_min": part[-1][0] if nm.startswith("quick") else part[0][0], "single": s1, "double": s2, "double_rate": round(s2 / max(s1 + s2, 1), 3)}
            q = sorted(pp, key=lambda p: p["words"]); k = len(q) // 4
            for nm, part in (("shortest_quarter", q[:k]), ("longest_quarter", q[-k:])):
                s1 = sum(p["single"] for p in part); s2 = sum(p["double"] for p in part); r[nm] = {"single": s1, "double": s2, "double_rate": round(s2 / max(s1 + s2, 1), 3)}
        res[f"double_spacing_{med}"] = r
    # where are the single-spaced breaks? (context, to tell typed slips from pasted / edited text)
    ex = []
    for p in posts:
        if p["medium"] != "forum" or not p["single"]: continue
        for m in SENT.finditer(next(t for d, t, ref in M["forum"] if ref == p["ref"]).replace("\xa0", " ")):
            if len(m.group(1)) == 1 and len(ex) < 60: ex.append({"ref": p["ref"], "latency_min": p["latency_min"], "words": p["words"], "ctx": m.string[max(0, m.start() - 40): m.end() + 25].replace("\n", " ")})
    res["single_space_examples"] = ex
    # dialect tokens with their post covariates (for reading)
    res["tokens"] = [{"form": w, "side": s, "pair": lab, "medium": p["medium"], "words": p["words"], "latency_min": None if p["latency_min"] is None else round(p["latency_min"], 1), "hour": p["hour"],
                      "date": str(p["date"])[:10], "ref": p["ref"]} for p in posts for lab, s, w in p["marks"] if lab not in ("while", "toward", "got_gotten", "ise_ize")]
    o = ROOT / "analysis/results/deobf/effort_decay.json"; json.dump(res, open(o, "w"), indent=1, default=str)
    show = {k: v for k, v in res.items() if k not in ("tokens", "single_space_examples")}
    print(json.dumps(show, indent=1, default=str)[:9000])


if __name__ == "__main__":
    main()
