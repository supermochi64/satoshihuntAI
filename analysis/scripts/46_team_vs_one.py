"""One person or a team?  Calibrated tests on public data (13 Nov 2026).

TEMPORAL (Satoshi timestamps: forum, public + private emails, SVN commits; cryptography-list excluded as moderated)
 T1 sleep trough: share of activity in the quietest 6-h circular window.  Reference: real individual Usenet authors
    (>=200 posts, analysis/cache/zone_author_hists.pkl) vs synthetic 2-person and 3-person "teams" pooled from them
    (random pairs, and same-zone pairs whose peaks are <=2 h apart = one office).
 T2 weekend: weekend/weekday per-day rate in local time (UTC-8, UTC+0).  Office team predicts << 1.
 T3 channel coherence: hour histograms of forum vs private email vs commits (circular correlation, trough position).
 T6 Patoshi mining stops/restarts (gap >= 3 h) vs Satoshi's awake hours.

STYLE (char-4-gram tf-idf AND topic-robust function-word profile; 2500-word slices in date order)
 T4 cohesion: mean within-author slice cosine.  T5 split test: best 2-cluster silhouette within an author.
    Reference: 17 candidate authors (individuals) vs synthetic teams (slices from 2 real authors merged).
    Question: does Satoshi look like the individuals or like the merged pairs?
 T7 habit uniformity per Satoshi slice: double spacing, -ize share, British-form share.
Output analysis/results/team/team_vs_one.json"""
import glob, html, importlib.util, json, pickle, random, re, sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "analysis/results/team"; OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(Path(__file__).parent))


def load_mod(name, fn):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).parent / fn)
    m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m


T = load_mod("t02", "02_temporal.py")
SC = load_mod("sc20", "20_spelling_classes.py")
rng = np.random.default_rng(7); random.seed(7)
R = {}


def trough(h, w=6):
    h = np.asarray(h, float); hh = np.concatenate([h, h[:w - 1]])
    s = np.array([hh[i:i + w].sum() for i in range(24)])
    return float(s.min() / h.sum()), int(s.argmin())


def ccorr(a, b):
    a = np.array(a, float); b = np.array(b, float); a -= a.mean(); b -= b.mean()
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))


def pct(x, arr): return float((np.asarray(arr) <= x).mean())


# ---------------------------------------------------------------- temporal
sat = T.load_satoshi()
H = np.zeros(24); byk = defaultdict(lambda: np.zeros(24))
for k, dt in sat: H[dt.hour] += 1; byk[k][dt.hour] += 1
st, sstart = trough(H)
Z = pickle.load(open(ROOT / "analysis/cache/zone_author_hists.pkl", "rb"))
ind = [np.asarray(v[0], float) for v in Z.values() if np.asarray(v[0]).sum() >= 200]
ind_tr = np.array([trough(h)[0] for h in ind])
N = int(H.sum())


def sample(h, n):
    p = h / h.sum(); return np.bincount(rng.choice(24, n, p=p), minlength=24)


ind_s = np.array([trough(sample(h, N))[0] for h in random.sample(ind, min(3000, len(ind)))])  # same n as Satoshi
peaks = [int(np.argmax(np.convolve(np.concatenate([h, h[:4]]), np.ones(5), "valid")[:24])) for h in ind]
pair, pair_same, trio = [], [], []
idx = list(range(len(ind)))
for _ in range(3000):
    i, j = random.sample(idx, 2)
    pair.append(trough(sample(ind[i], N // 2) + sample(ind[j], N - N // 2))[0])
    i, j, k = random.sample(idx, 3)
    trio.append(trough(sample(ind[i], N // 3) + sample(ind[j], N // 3) + sample(ind[k], N - 2 * (N // 3)))[0])
bypeak = defaultdict(list)
for i, p in enumerate(peaks): bypeak[p].append(i)
for _ in range(3000):
    i = random.choice(idx); near = [j for d in (-2, -1, 0, 1, 2) for j in bypeak[(peaks[i] + d) % 24] if j != i]
    if near: pair_same.append(trough(sample(ind[i], N // 2) + sample(ind[random.choice(near)], N - N // 2))[0])
R["T1_sleep_trough"] = {
    "satoshi_quiet6h_share": round(st, 4), "satoshi_quiet_window_utc_start": sstart, "n_events": N,
    "individuals_n": len(ind), "individuals_median": round(float(np.median(ind_s)), 4),
    "pct_individuals_with_deeper_or_equal_trough(resampled_to_N)": round(1 - pct(st - 1e-9, ind_s), 3),
    "random_pairs_median": round(float(np.median(pair)), 4), "share_random_pairs_as_deep": round(pct(st, pair), 4),
    "same_zone_pairs_median": round(float(np.median(pair_same)), 4), "share_same_zone_pairs_as_deep": round(pct(st, pair_same), 4),
    "trios_median": round(float(np.median(trio)), 4), "share_trios_as_deep": round(pct(st, trio), 4)}

# T2 weekend
we = {}
for off in (-8, -5, 0, 1):
    c = Counter((dt + timedelta(hours=off)).weekday() for _, dt in sat)
    we[f"UTC{off:+d}"] = {"weekend_per_day/weekday_per_day": round(((c[5] + c[6]) / 2) / (sum(c[d] for d in range(5)) / 5), 3),
                         "counts_Mon..Sun": [c[d] for d in range(7)]}
R["T2_weekend"] = {"satoshi": we, "reference_medians(Usenet individuals, 35)": {"US": 0.59, "UK": 0.85},
                   "office_team_expectation": "<0.3 (work done in office hours)"}

# T3 channel coherence
ch = {k: v for k, v in byk.items() if v.sum() >= 30}
R["T3_channels"] = {"n": {k: int(v.sum()) for k, v in byk.items()},
                    "trough": {k: trough(v) for k, v in ch.items()},
                    "corr": {f"{a}~{b}": round(ccorr(ch[a], ch[b]), 3) for a in ch for b in ch if a < b},
                    "commits_in_satoshi_quiet_window": int(sum(byk["commit"][(sstart + i) % 24] for i in range(6))),
                    "events_in_quiet_window_by_kind": {k: int(sum(v[(sstart + i) % 24] for i in range(6))) for k, v in byk.items()}}
# individuals: correlation of two random halves of one author (what one-person coherence looks like at this n)
half = []
for h in random.sample(ind, 1000):
    a = sample(h, 160); b = sample(h, 400); half.append(ccorr(a, b))
R["T3_channels"]["reference_one_person_split_corr(n=160 vs 400)_median"] = round(float(np.median(half)), 3)
R["T3_channels"]["reference_one_person_split_corr_p10"] = round(float(np.percentile(half, 10)), 3)

# T6 Patoshi mining restarts vs Satoshi's hours
P = json.load(open(ROOT / "analysis/results/temporal/patoshi.json"))
rs, sp = np.array(P["restarts_gap3h_by_utc_hour"], float), np.array(P["stops_gap3h_by_utc_hour"], float)
qw = [(sstart + i) % 24 for i in range(6)]
from scipy.stats import binomtest
R["T6_patoshi"] = {"restarts_n": int(rs.sum()), "restarts_in_satoshi_quiet_6h": int(rs[qw].sum()),
                   "expected_if_uniform": round(rs.sum() * 6 / 24, 1),
                   "expected_if_follows_satoshi_activity": round(rs.sum() * H[qw].sum() / H.sum(), 2),
                   "p_vs_activity_profile": binomtest(int(rs[qw].sum()), int(rs.sum()), max(H[qw].sum() / H.sum(), 1e-3), alternative="greater").pvalue,
                   "corr_restarts~activity": round(ccorr(rs, H), 3), "corr_stops~activity": round(ccorr(sp, H), 3),
                   "restarts_by_utc_hour": rs.astype(int).tolist(), "stops_by_utc_hour": sp.astype(int).tolist()}

# ---------------------------------------------------------------- style
def clean_html(h):
    h = re.sub(r'(?s)<div class="quoteheader">.*?</div>|<div class="quote">.*?</div>', " ", h or "")
    h = re.sub(r"(?i)<br\s*/?>", "\n", h); return html.unescape(re.sub(r"<[^>]+>", "", h)).replace("\xa0", " ")


def unquote(t): return "\n".join(l for l in (t or "").split("\n") if not l.lstrip().startswith(">"))


sdocs = []
for l in open(ROOT / "corpus/satoshi/emails.jsonl"):
    r = json.loads(l); sdocs.append(("email", r["date"], unquote(r.get("raw") or r.get("clean"))))
for l in open(ROOT / "corpus/satoshi/supplementary/private_emails.jsonl"):
    r = json.loads(l)
    if str(r.get("to_or_from", "")).startswith("from") and not r.get("also_sent_to_public_list"):
        sdocs.append(("private_email", r["date_utc"] or "", unquote(r.get("clean") or r.get("raw"))))
for l in open(ROOT / "corpus/satoshi/forum_posts.jsonl"):
    r = json.loads(l)
    if r["date"] <= "2011-06": sdocs.append(("forum", r["date"], clean_html(r.get("raw_html")) or r.get("clean")))
sdocs.sort(key=lambda x: x[1])

SL = 2500


def slices(docs, cap=40):
    out, cur, w, meta = [], [], 0, []
    for k, d, t in docs:
        cur.append(t); w += len(t.split()); meta.append((k, d))
        if w >= SL:
            out.append((" \n".join(cur), Counter(m[0] for m in meta).most_common(1)[0][0], meta[0][1][:10], meta[-1][1][:10])); cur, w, meta = [], 0, []
    if len(out) > cap: out = [out[i] for i in sorted(random.sample(range(len(out)), cap))]
    return out


S = slices(sdocs, cap=1000)
cand = {}
for f in sorted(glob.glob(str(ROOT / "corpus/candidates/*/docs.jsonl"))):
    a = f.split("/")[-2]
    if a in ("dorian_nakamoto", "mike_hearn_pre2009"): continue
    d = [json.loads(l) for l in open(f)]
    d = [(x.get("genre"), x.get("datetime_utc") or x.get("date") or "", unquote(x["text"])) for x in d if x.get("genre") in ("email", "forum")]
    d.sort(key=lambda x: x[1])
    sl = slices(d, cap=30)
    if len(sl) >= 12: cand[a] = sl

FW = ("the of and to a in that is it for be as with on not this but by are or have from at an which if you can i would will "
      "there all so they one we their has more what about no only other do some any been than then also just into when there's "
      "its it's was were could should may might must however because while though although since until unless whether either "
      "neither both each every such very much many most less least quite rather really actually probably perhaps anyway yes "
      "these those here where how why who whom whose my me our us your he she him her his them itself something anything nothing "
      "anyone someone everyone instead otherwise therefore thus hence still yet already even ever never always often sometimes "
      "again once twice up down out over under after before above below between through during without within against among").split()
from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

alltxt = [s[0] for s in S] + [s[0] for v in cand.values() for s in v]
cv4 = TfidfVectorizer(analyzer="char", ngram_range=(4, 4), sublinear_tf=True, min_df=3, max_features=60000, lowercase=True).fit(alltxt)
fwv = CountVectorizer(vocabulary=sorted(set(FW)), token_pattern=r"(?u)\b[\w']+\b", lowercase=True)


def feats(txts, kind):
    if kind == "char4":
        X = cv4.transform(txts).toarray()
    else:
        X = fwv.transform(txts).toarray().astype(float); X /= np.array([max(len(t.split()), 1) for t in txts])[:, None]
        X = (X - MU) / SD
    return X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-12)


Fall = fwv.transform(alltxt).toarray().astype(float) / np.array([max(len(t.split()), 1) for t in alltxt])[:, None]
MU, SD = Fall.mean(0), Fall.std(0) + 1e-9


def metrics(X):
    C = X @ X.T; n = len(X); iu = np.triu_indices(n, 1)
    best = max(silhouette_score(X, KMeans(2, n_init=10, random_state=s).fit_predict(X), metric="cosine") for s in range(3))
    return float(C[iu].mean()), float(best)


style = {}
for kind in ("char4", "fw"):
    Xs = feats([s[0] for s in S], kind)
    ref_ind = {a: metrics(feats([s[0] for s in v], kind)) for a, v in cand.items()}
    teams = []
    names = list(cand)
    for _ in range(60):
        a, b = random.sample(names, 2); n = 15
        sa = random.sample(cand[a], min(n, len(cand[a]))); sb = random.sample(cand[b], min(n, len(cand[b])))
        teams.append(metrics(feats([s[0] for s in sa + sb], kind)))
    # Satoshi: equalise slice count to ~30 for comparability (bootstrap over subsets)
    sm = [metrics(Xs[sorted(random.sample(range(len(S)), min(30, len(S))))]) for _ in range(20)]
    sc, ss = float(np.mean([m[0] for m in sm])), float(np.mean([m[1] for m in sm]))
    ic, isil = np.array([v[0] for v in ref_ind.values()]), np.array([v[1] for v in ref_ind.values()])
    tc, tsil = np.array([t[0] for t in teams]), np.array([t[1] for t in teams])
    # likelihood-style: distance in (cohesion, silhouette) to individual vs team clouds (standardised)
    def z(x, arr): return (x - arr.mean()) / (arr.std() + 1e-9)
    style[kind] = {"satoshi_cohesion": round(sc, 4), "satoshi_split_silhouette": round(ss, 4),
                   "individuals_cohesion_median": round(float(np.median(ic)), 4), "individuals_silhouette_median": round(float(np.median(isil)), 4),
                   "teams_cohesion_median": round(float(np.median(tc)), 4), "teams_silhouette_median": round(float(np.median(tsil)), 4),
                   "satoshi_cohesion_pct_among_individuals": round(pct(sc, ic), 3), "satoshi_cohesion_pct_among_teams": round(pct(sc, tc), 3),
                   "satoshi_silhouette_pct_among_individuals": round(pct(ss, isil), 3), "satoshi_silhouette_pct_among_teams": round(pct(ss, tsil), 3),
                   "detector_accuracy(individual vs team, cohesion threshold midpoint)": round(float(
                       (((ic > (np.median(ic) + np.median(tc)) / 2).sum()) + ((tc <= (np.median(ic) + np.median(tc)) / 2).sum())) / (len(ic) + len(tc))), 3),
                   "individuals": {a: [round(v[0], 3), round(v[1], 3)] for a, v in ref_ind.items()}}
    # which Satoshi channel split does 2-means find? (team split along channel = writer vs coder)
    lab = KMeans(2, n_init=10, random_state=0).fit_predict(Xs)
    style[kind]["satoshi_2means_vs_channel"] = {str(c): dict(Counter(S[i][1] for i in range(len(S)) if lab[i] == c)) for c in (0, 1)}
    style[kind]["satoshi_2means_vs_date"] = {str(c): [min([S[i][2] for i in range(len(S)) if lab[i] == c and S[i][2]] or [""]), max(S[i][3] for i in range(len(S)) if lab[i] == c)] for c in (0, 1)}
R["T4_T5_style"] = style
R["T4_T5_style"]["n_satoshi_slices"] = len(S); R["T4_T5_style"]["slice_words"] = SL
R["T4_T5_style"]["satoshi_slice_channels"] = dict(Counter(s[1] for s in S))

# T7 habit uniformity per slice
hab = []
for s in S:
    t = s[0]; a1, a2, b1, b2 = SC.classes(t)
    dd = len(re.findall(r"[a-z\)][.?!]  +[A-Z]", t)); ds = len(re.findall(r"[a-z\)][.?!] [A-Z]", t))
    hab.append({"chan": s[1], "from": s[2], "to": s[3], "ise": a1, "ize": a2, "brit": b1, "us": b2, "dbl": round(dd / max(dd + ds, 1), 2), "n_sent": dd + ds})
R["T7_habits_per_slice"] = hab

json.dump(R, open(OUT / "team_vs_one.json", "w"), indent=1, default=float)
for k, v in R.items():
    if k == "T7_habits_per_slice":
        print(k); [print("  ", h) for h in v]
    elif k == "T4_T5_style":
        for kk, vv in v.items():
            print(k, kk, {x: y for x, y in vv.items() if x != "individuals"} if isinstance(vv, dict) else vv)
    else:
        print(k, json.dumps(v, default=float))
