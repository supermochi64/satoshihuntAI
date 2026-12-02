"""Temporal lens: when did Satoshi write?  Infers the most likely UTC offset from the diurnal
activity profile and compares it with candidates' activity profiles (if datetime_utc available).

Method
------
1. Histogram of Satoshi's message timestamps (emails + forum posts) by UTC hour and weekday.
2. Fit a template of 'typical human online activity by local hour' to Satoshi's UTC histogram
   for every candidate offset -12..+14; report the log-likelihood profile.  The template is
   derived empirically from the pooled non-Satoshi BitcoinTalk authors in the same threads,
   after shifting each of them by their own most-likely offset (circular), or, as a fallback,
   a generic template (low 02-07 local, rising morning, peak afternoon/evening).
3. Longest quiet window ('sleep window') in UTC.
4. For each candidate with timestamps: the same histogram, a circular correlation with Satoshi,
   and the inferred offset.
"""
import json, sys, math
from pathlib import Path
from collections import Counter
from datetime import datetime
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "analysis/results/temporal"
OUT.mkdir(parents=True, exist_ok=True)


def load_satoshi():
    ts = []
    for f in ["emails.jsonl", "forum_posts.jsonl"]:
        for line in open(ROOT / "corpus/satoshi" / f):
            r = json.loads(line)
            if r["date"] > "2011-06":        # 2014 'I am not Dorian' P2PF post: account possibly compromised
                continue
            if r.get("source") == "cryptography":   # moderated list: timestamp = moderator release time
                continue
            ts.append(("email" if f.startswith("email") else "forum", r["date"]))
    sup = ROOT / "corpus/satoshi/supplementary/private_emails.jsonl"
    if sup.exists():
        for line in open(sup):
            r = json.loads(line)
            if r.get("date_utc") and str(r.get("to_or_from", "")).lower().startswith("from"):
                ts.append(("private_email", r["date_utc"]))
    sup = ROOT / "corpus/satoshi/supplementary/commits.jsonl"
    if sup.exists():
        for line in open(sup):
            r = json.loads(line)
            if r.get("date_utc"):
                ts.append(("commit", r["date_utc"]))
    out = []
    for kind, d in ts:
        try:
            dt = datetime.fromisoformat(d.replace("Z", "+00:00"))
            out.append((kind, dt))
        except Exception:
            pass
    return out


def generic_template():
    """Relative activity by LOCAL hour for a typical individual who posts online in spare time.
    Shape: minimum 03-06, rise from 07, plateau 10-23, slight evening peak.  Normalised to sum 1.
    Used only as a fallback/sensitivity check; empirical template preferred."""
    t = np.array([.35, .2, .1, .05, .04, .05, .1, .3, .6, .8, .9, 1, 1, 1, 1, 1, 1, 1, 1.05, 1.1, 1.15, 1.15, 1.0, .7])
    return t / t.sum()


def hist(dts):
    h = np.zeros(24)
    for d in dts:
        h[d.hour] += 1
    return h


def fit_offset(h, template):
    """Multinomial log-likelihood of UTC-hour counts h given local template shifted by offset."""
    res = {}
    for off in range(-12, 15):
        # local hour = (utc + off) % 24  -> p_utc[u] = template[(u+off)%24]
        p = np.array([template[(u + off) % 24] for u in range(24)])
        p = (p + 1e-6) / (p + 1e-6).sum()
        res[off] = float((h * np.log(p)).sum())
    return res


def quiet_window(h, width=6):
    best = None
    for s in range(24):
        tot = sum(h[(s + i) % 24] for i in range(width))
        if best is None or tot < best[1]:
            best = (s, tot)
    return best


def circ_corr(a, b):
    a = (a - a.mean()) / (a.std() + 1e-9)
    b = (b - b.mean()) / (b.std() + 1e-9)
    return float((a * b).mean())


def main():
    sat = load_satoshi()
    kinds = Counter(k for k, _ in sat)
    dts = [d for _, d in sat]
    h = hist(dts)
    wd = Counter(d.strftime("%a") for d in dts)

    # empirical template from other bitcointalk authors (same forum, same era)
    tmpl = generic_template()
    others_file = ROOT / "corpus/distractors/bitcointalk_2009_2011/docs.jsonl"
    emp_info = None
    if others_file.exists():
        by_author = {}
        for line in open(others_file):
            r = json.loads(line)
            if r.get("datetime_utc"):
                by_author.setdefault(r["author"], []).append(datetime.fromisoformat(r["datetime_utc"].replace("Z", "+00:00")))
        acc = np.zeros(24); n_auth = 0
        for a, ds in by_author.items():
            if len(ds) < 40:
                continue
            ha = hist(ds)
            fo = fit_offset(ha, generic_template())
            off = max(fo, key=fo.get)
            local = np.array([ha[(l - off) % 24] for l in range(24)])
            acc += local / local.sum(); n_auth += 1
        if n_auth >= 5:
            tmpl = acc / acc.sum()
            emp_info = n_auth

    fo = fit_offset(h, tmpl)
    fo_generic = fit_offset(h, generic_template())
    best = max(fo, key=fo.get)
    # posterior over offsets with flat prior
    ll = np.array([fo[o] for o in sorted(fo)])
    post = np.exp(ll - ll.max()); post /= post.sum()
    qs, qtot = quiet_window(h)

    result = {
        "n_timestamps": len(dts), "by_kind": dict(kinds),
        "utc_hour_hist": h.tolist(), "weekday": dict(wd),
        "template": "empirical(%d authors)" % emp_info if emp_info else "generic",
        "loglik_by_offset": fo, "loglik_by_offset_generic_template": fo_generic,
        "posterior_by_offset": {o: float(p) for o, p in zip(sorted(fo), post)},
        "best_offset": best,
        "quiet_6h_window_utc_start": qs, "quiet_6h_window_count": qtot,
    }

    # candidates
    cand = {}
    for d in sorted((ROOT / "corpus/candidates").glob("*/docs.jsonl")):
        ds = []
        for line in open(d):
            r = json.loads(line)
            if r.get("datetime_utc"):
                try:
                    ds.append(datetime.fromisoformat(r["datetime_utc"].replace("Z", "+00:00")))
                except Exception:
                    pass
        if len(ds) < 30:
            continue
        hc = hist(ds)
        f2 = fit_offset(hc, tmpl)
        cand[d.parent.name] = {"n": len(ds), "utc_hour_hist": hc.tolist(), "best_offset": max(f2, key=f2.get),
                               "corr_with_satoshi": circ_corr(h, hc), "quiet_window_start_utc": quiet_window(hc)[0]}
    result["candidates"] = cand

    # Chronotype sweep: offset and sleep timing are confounded.  For a person whose 8-h sleep block
    # is centred on local hour m, which UTC offset best explains the data?  Model: activity
    # = eps inside sleep block, 1 outside (plus generic morning ramp is ignored on purpose).
    sweep = {}
    for mid in [2, 3, 4, 5, 6, 7, 8]:
        tpl = np.ones(24)
        for k in range(-4, 4):
            tpl[(mid + k) % 24] = 0.03
        tpl /= tpl.sum()
        f3 = fit_offset(h, tpl)
        sweep[f"sleep_mid_{mid:02d}h_local"] = max(f3, key=f3.get)
    result["chronotype_sweep_best_offset"] = sweep
    json.dump(result, open(OUT / "temporal_results.json", "w"), indent=1, default=str)
    print("chronotype sweep:", sweep)
    json.dump(result, open(OUT / "temporal_results.json", "w"), indent=1, default=str)

    # plot
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(12, 4))
    ax[0].bar(range(24), h, color="#d98c1f")
    ax[0].set_title(f"Satoshi activity by UTC hour (n={len(dts)})"); ax[0].set_xlabel("UTC hour")
    offs = sorted(fo); ax[1].bar(offs, [result["posterior_by_offset"][o] for o in offs], color="#3b6ea5")
    ax[1].set_title("Posterior over UTC offset (flat prior)"); ax[1].set_xlabel("UTC offset (h)")
    plt.tight_layout(); plt.savefig(OUT / "satoshi_temporal.png", dpi=120)

    print(json.dumps({k: result[k] for k in ["n_timestamps", "by_kind", "best_offset", "quiet_6h_window_utc_start", "template", "weekday"]}, indent=1))
    print("UTC hist:", [int(x) for x in h])
    print("top offsets:", sorted(result["posterior_by_offset"].items(), key=lambda x: -x[1])[:6])
    for k, v in cand.items():
        print(k, v["n"], "offset", v["best_offset"], "corr", round(v["corr_with_satoshi"], 2))


if __name__ == "__main__":
    main()
