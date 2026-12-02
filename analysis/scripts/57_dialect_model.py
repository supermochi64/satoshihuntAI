"""Dialect attribution of Satoshi's prose against labelled reference writers (runs on the box).
Labels: author region = group hierarchy class AND own-timezone agreement (non-Google posts; >=5 posts, >=75% in class zones);
        US vs CAN and UK vs IE additionally separated by email TLD / national ISP.  Extra class UKEXP_NA = British expats in North America
        (uk.* posters whose own clock is North American + BritishExpats forum users located in US/Canada).
Model 1 (generative): per class, beta-binomial for every alternation and gamma-Poisson for every rate marker (overdispersion = real
        author-to-author variation), naive-Bayes sum, temperature-calibrated on leave-one-out reference authors.
Model 2 (discriminative): multinomial logistic regression on smoothed per-author proportions/log-rates, 5-fold CV.
Also: pairwise mixtures (native A writing among B), feature-set sensitivity, per-source Satoshi, bootstrap over Satoshi documents,
        per-feature log-likelihood-ratio contributions.  Output analysis/results/dialect/dialect_model.json (+ .txt report)"""
import glob, json, math, pickle, re, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from scipy.special import gammaln, betaln
sys.path.insert(0, str(Path(__file__).parent))
import dialect_features as DF

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "analysis/results/dialect"; OUT.mkdir(parents=True, exist_ok=True)
MINW, VALW = 3000, 15000

GROUPCLS = [(r"^(uk|demon|cam)\.|^soc\.culture\.(british|welsh)", "UK"), (r"^scot\.|^soc\.culture\.scottish", "SCOT"), (r"^ie\.|^soc\.culture\.irish", "IE"),
            (r"^(can|ont|tor|ott|ab|bc|ubc|kw|uw)\.|^soc\.culture\.canada", "CAN"), (r"^(ca|ba|la|seattle|tx|dc|chi|ny)\.|^soc\.culture\.usa", "US"),
            (r"^aus\.|^soc\.culture\.australian", "AUS"), (r"^nz\.|^soc\.culture\.new-zealand", "NZ"), (r"^za\.|^soc\.culture\.south-africa", "ZA"),
            (r"^in\.|^soc\.culture\.(indian|pakistan)", "IN"), (r"^sg\.|^soc\.culture\.(singapore|malaysia)", "SG"), (r"^soc\.culture\.japan", "JP"),
            (r"^soc\.culture\.(china|taiwan|hongkong|korean)", "EAS"), (r"^soc\.culture\.(german|netherlands|nordic|french|italian|spain|polish|russian)", "EUR")]
NA = {-150, -210, -240, -300, -360, -420, -480, -540, -600}
ZONES = {"UK": lambda o, s: o == 0 or (o == 60 and s), "SCOT": lambda o, s: o == 0 or (o == 60 and s), "IE": lambda o, s: o == 0 or (o == 60 and s),
         "EUR": lambda o, s: (o == 60 and not s) or (o == 120 and s) or o in (180, 240) or (o == 120 and not s),
         "CAN": lambda o, s: o in NA, "US": lambda o, s: o in NA, "AUS": lambda o, s: o in (480, 570, 600, 630, 660), "NZ": lambda o, s: o in (720, 780),
         "ZA": lambda o, s: o == 120, "IN": lambda o, s: o in (330, 300), "SG": lambda o, s: o == 480, "JP": lambda o, s: o == 540, "EAS": lambda o, s: o in (480, 540)}
CA_ISP = re.compile(r"\.ca$|sympatico|rogers\.com|shaw\.ca|telus|videotron|bell\.net|cogeco|eastlink|mts\.net|sasktel|nbnet|islandnet|uniserve")
IE_ISP = re.compile(r"\.ie$|eircom|esatclear|iol\.ie|indigo\.ie|tinet\.ie")
# features excluded from the core model: topic/place/currency-laden, genre/cohort, function words
EXCL = re.compile(r"^(us_dollar|us_cent|uk_pound_sign|uk_pence|au_aud|nz_nzd|za_rand|ca_cdn|ca_province|ca_riding|us_state|us_county|nz_kiwi|nz_maori|uk_pub|fw_\w+|uk_quite|uk_rather)$|^dblspace|^oxford|^film|^football")
COMPUTING = re.compile(r"^(licence|our|ogue_cs|okay|mobile|ise_ize|tick|whilst|guess)")      # sensitivity: drop features plausibly confounded by software/tech register


def gcls(g):
    for rx, c in GROUPCLS:
        if re.search(rx, g): return c
    return None


def load_refs():
    A = {}
    for p in glob.glob(str(ROOT / "analysis/cache/dialect/*.pkl")):
        d = pickle.load(open(p, "rb")); c = gcls(d["group"])
        if c is None: continue
        for a, e in d["authors"].items():
            x = A.setdefault(a, {"c": Counter(), "n": Counter(), "zones": Counter(), "gg": 0})
            x["c"].update(e["c"]); x["n"][c] += e["n"]; x["zones"].update(e["zones"]); x["gg"] += e["gg"]
    labelled = {}
    for a, x in A.items():
        if x["c"]["words"] < MINW: continue
        cls, n = x["n"].most_common(1)[0]
        if n < 0.7 * sum(x["n"].values()): continue
        zn = sum(x["zones"].values())
        if zn < 5: continue
        inzone = sum(v for (o, s), v in x["zones"].items() if ZONES[cls](o, s)) / zn
        na_share = sum(v for (o, s), v in x["zones"].items() if o in NA) / zn
        if cls == "UK" and na_share >= 0.75: labelled[a] = ("UKEXP_NA", x["c"]); continue      # Brits abroad in North America
        if inzone < 0.75: continue
        if cls == "CAN" and not CA_ISP.search(a): continue
        if cls == "US" and CA_ISP.search(a): continue
        if cls == "IE" and not IE_ISP.search(a): continue
        if cls == "UK" and IE_ISP.search(a): continue
        labelled[a] = (cls, x["c"])
    # BritishExpats forum users located in US/Canada
    USLOC = re.compile(r"\b(usa|us of a|united states|america|canada|ontario|toronto|vancouver|alberta|calgary|[A-Z][a-z]+, [A-Z]{2}\b|arizona|texas|california|florida|"
                       r"carolina|georgia|ohio|michigan|illinois|chicago|kentucky|colorado|boston|seattle|new york|nyc|virginia|maryland|missouri|kansas|oregon|"
                       r"washington|utah|nevada|minnesota|wisconsin|indiana|tennessee|alabama|connecticut|new jersey|pennsylvania|idaho|iowa|houston|dallas|austin|phoenix|denver|atlanta|miami|tampa|los angeles|san diego|san francisco)\b", re.I)
    bx = defaultdict(lambda: [Counter(), set(), Counter()])
    p = ROOT / "corpus/bx_forum/posts.jsonl"
    if p.exists():
        for l in open(p):
            r = json.loads(l)
            if not USLOC.search(r.get("location") or ""): continue
            e = bx[r["user"]]; e[2][r["location"]] += 1
            t = DF.prose(r.get("text") or "", e[1])
            if len(t.split()) >= 5: e[0].update(DF.extract(t))
        for u, (c, _, loc) in bx.items():
            if c["words"] >= MINW: labelled["bx:" + u] = ("UKEXP_NA", c)
    return labelled


def satoshi(sources=None, docs=None):
    D = docs if docs is not None else json.load(open(OUT / "satoshi_docs.json"))
    c = Counter()
    for d in D:
        if d["src"] == "code_comments": continue
        if sources and d["src"] not in sources: continue
        c.update(DF.extract(d["text"]))
    return c


class Model:
    def __init__(self, labelled, feats):
        self.F = feats; self.alt = sorted({f.split(":")[0] for f in feats if ":" in f}); self.rate = sorted(f for f in feats if ":" not in f)
        self.classes = sorted({c for c, _ in labelled.values()})
        self.authors = list(labelled.items())
        C = len(self.classes); self.ci = {c: i for i, c in enumerate(self.classes)}
        N = len(self.authors)
        self.y = np.array([self.ci[c] for _, (c, _) in self.authors])
        self.w = np.array([x["words"] for _, (_, x) in self.authors], float)
        self.XA = np.array([[x.get(f"{k}:A", 0) for k in self.alt] for _, (_, x) in self.authors], float)
        self.XB = np.array([[x.get(f"{k}:B", 0) for k in self.alt] for _, (_, x) in self.authors], float)
        self.XR = np.array([[x.get(k, 0) for k in self.rate] for _, (_, x) in self.authors], float)
        # sufficient stats per class
        self.SA = np.array([self.XA[self.y == i].sum(0) for i in range(C)]); self.SB = np.array([self.XB[self.y == i].sum(0) for i in range(C)])
        self.SR = np.array([self.XR[self.y == i].sum(0) for i in range(C)]); self.SW = np.array([self.w[self.y == i].sum() for i in range(C)])
        # overdispersion per class (MoM), fixed for LOO
        self.rho = np.zeros((C, len(self.alt))); self.k = np.zeros((C, len(self.rate)))
        for i in range(C):
            m = self.y == i; nA, nB = self.XA[m], self.XB[m]; n = nA + nB
            mu = (nA.sum(0) + 1) / (n.sum(0) + 2)
            for j in range(len(self.alt)):
                ok = n[:, j] >= 3
                if ok.sum() >= 5:
                    p = nA[ok, j] / n[ok, j]; nn = n[ok, j]
                    var = np.average((p - mu[j]) ** 2, weights=nn); binv = mu[j] * (1 - mu[j]) * np.mean(1 / nn)
                    self.rho[i, j] = np.clip((var - binv) / max(mu[j] * (1 - mu[j]) * (1 - np.mean(1 / nn)), 1e-9), 0.01, 0.9)
                else: self.rho[i, j] = 0.3
            r = self.XR[m] / self.w[m, None]; lam = (self.XR[m].sum(0) + 0.5) / self.w[m].sum()
            vg = r.var(0) - lam * np.mean(1 / self.w[m])
            self.k[i] = np.clip(lam ** 2 / np.maximum(vg, 1e-12), 0.3, 200)
        self.T = 1.0

    def params(self, i, drop=None):
        SA, SB, SR, SW = self.SA[i].copy(), self.SB[i].copy(), self.SR[i].copy(), self.SW[i]
        if drop is not None: SA -= self.XA[drop]; SB -= self.XB[drop]; SR -= self.XR[drop]; SW -= self.w[drop]
        mu = (SA + 0.5) / (SA + SB + 1.0); lam = (SR + 0.5) / SW
        return mu, lam

    def loglik(self, a, b, r, w, drop=None):
        """per-class log-likelihood vectors (C,), plus per-feature contributions (C, F)"""
        out = np.zeros(len(self.classes)); contrib = np.zeros((len(self.classes), len(self.alt) + len(self.rate)))
        for i in range(len(self.classes)):
            mu, lam = self.params(i, drop if (drop is not None and self.y[drop] == i) else None)
            s = 1 / self.rho[i] - 1; al, be = mu * s, (1 - mu) * s
            bb = betaln(a + al, b + be) - betaln(al, be)            # beta-binomial (combinatorial term identical across classes)
            k = self.k[i]; m = lam * w
            nb = gammaln(r + k) - gammaln(k) + k * np.log(k / (k + m)) + r * np.log(m / (k + m))
            contrib[i] = np.concatenate([bb, nb]); out[i] = contrib[i].sum()
        return out, contrib

    def post(self, ll):
        z = ll / self.T; z -= z.max(); p = np.exp(z); return p / p.sum()

    def loo(self, minw=VALW):
        idx = np.where(self.w >= minw)[0]; L = []
        for j in idx:
            ll, _ = self.loglik(self.XA[j], self.XB[j], self.XR[j], self.w[j], drop=j); L.append(ll)
        L = np.array(L); y = self.y[idx]
        best, bestT = -1e18, 1.0
        for T in np.exp(np.linspace(np.log(0.5), np.log(500), 120)):
            z = L / T; z -= z.max(1, keepdims=True); lp = z - np.log(np.exp(z).sum(1, keepdims=True))
            s = lp[np.arange(len(y)), y].sum()
            if s > best: best, bestT = s, T
        self.T = bestT
        pred = L.argmax(1); conf = np.zeros((len(self.classes),) * 2, int)
        for t, p in zip(y, pred): conf[t, p] += 1
        return {"n": int(len(idx)), "acc": float((pred == y).mean()), "T": float(bestT), "per_class_n": {c: int((y == i).sum()) for i, c in enumerate(self.classes)},
                "per_class_recall": {c: float((pred[y == i] == i).mean()) if (y == i).any() else None for i, c in enumerate(self.classes)},
                "confusion": conf.tolist(), "mean_logloss": float(-best / len(y))}

    def score(self, sc):
        a = np.array([sc.get(f"{k}:A", 0) for k in self.alt], float); b = np.array([sc.get(f"{k}:B", 0) for k in self.alt], float)
        r = np.array([sc.get(k, 0) for k in self.rate], float); w = float(sc["words"])
        ll, contrib = self.loglik(a, b, r, w); return ll, contrib, self.post(ll)

    def mixture(self, sc, grid=np.linspace(0, 1, 11)):
        a = np.array([sc.get(f"{k}:A", 0) for k in self.alt], float); b = np.array([sc.get(f"{k}:B", 0) for k in self.alt], float)
        r = np.array([sc.get(k, 0) for k in self.rate], float); w = float(sc["words"]); res = []
        P = [self.params(i) for i in range(len(self.classes))]
        for i in range(len(self.classes)):
            for j in range(i + 1, len(self.classes)):
                for g in grid:
                    mu = g * P[i][0] + (1 - g) * P[j][0]; lam = g * P[i][1] + (1 - g) * P[j][1]
                    rho = g * self.rho[i] + (1 - g) * self.rho[j]; k = g * self.k[i] + (1 - g) * self.k[j]
                    s = 1 / rho - 1; ll = (betaln(a + mu * s, b + (1 - mu) * s) - betaln(mu * s, (1 - mu) * s)).sum()
                    m = lam * w; ll += (gammaln(r + k) - gammaln(k) + k * np.log(k / (k + m)) + r * np.log(m / (k + m))).sum()
                    res.append((float(ll), self.classes[i], self.classes[j], float(g)))
        res.sort(reverse=True); return res[:15]


def logistic(labelled, feats, sat_list):
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import cross_val_predict, StratifiedKFold
    from sklearn.preprocessing import StandardScaler
    alt = sorted({f.split(":")[0] for f in feats if ":" in f}); rate = sorted(f for f in feats if ":" not in f)
    def vec(x):
        v = [(x.get(f"{k}:A", 0) + 0.5) / (x.get(f"{k}:A", 0) + x.get(f"{k}:B", 0) + 1) for k in alt]
        v += [math.log((x.get(k, 0) + 0.5) / x["words"] * 1e4) for k in rate]; return v
    items = [(c, x) for c, x in labelled.values() if x["words"] >= VALW]
    cls = sorted({c for c, _ in items}); Xm = np.array([vec(x) for _, x in items]); y = np.array([cls.index(c) for c, _ in items])
    keep = [i for i, c in enumerate(cls) if (y == i).sum() >= 5]
    m = np.isin(y, keep); Xm, y = Xm[m], y[m]
    sc = StandardScaler().fit(Xm); X = sc.transform(Xm)
    clf = LogisticRegression(C=0.05, max_iter=4000, class_weight="balanced")
    pred = cross_val_predict(clf, X, y, cv=StratifiedKFold(5, shuffle=True, random_state=0))
    clf.fit(X, y)
    out = {"n": int(len(y)), "cv_acc": float((pred == y).mean()),
           "per_class_recall": {cls[i]: float((pred[y == i] == i).mean()) for i in keep}}
    for name, s in sat_list:
        p = clf.predict_proba(sc.transform([vec(s)]))[0]
        out[name] = {cls[c]: round(float(pp), 4) for c, pp in sorted(zip(clf.classes_, p), key=lambda t: -t[1])}
    return out


if __name__ == "__main__":
    labelled = load_refs()
    cnt = Counter(c for c, _ in labelled.values())
    big = Counter(c for c, x in labelled.values() if x["words"] >= VALW)
    print("labelled authors (>=3000 w):", dict(cnt), "\n   >=15000 w:", dict(big), flush=True)
    allf = [f"{k}:A" for k in DF.ALT] + [f"{k}:B" for k in DF.ALT] + list(DF.RATE)
    core = [f for f in allf if not EXCL.search(f.split(":")[0])]
    sets = {"core": core,
            "core_minus_computing_register": [f for f in core if not COMPUTING.search(f.split(":")[0])],
            "spelling_only": [f for f in core if ":" in f and f.split(":")[0] in ("our", "re_er", "ise_ize", "yse_yze", "ll_l", "ence_ense", "licence", "ogue_cs", "grey_cs", "tyre", "alumin", "sceptic", "mould", "plough", "pyjamas", "judgement", "ageing", "fulfil", "ae_oe", "practise", "cheque", "past_t")],
            "lexical_grammar_only": [f for f in core if not (":" in f and f.split(":")[0] in ("our", "re_er", "ise_ize", "yse_yze", "ll_l", "ence_ense", "licence", "ogue_cs", "grey_cs", "tyre", "alumin", "sceptic", "mould", "plough", "pyjamas", "judgement", "ageing", "fulfil", "ae_oe", "practise", "cheque", "past_t", "mr_cs", "qpunct_cs", "qmark_cs", "datew_cs", "date_num", "clock24", "units"))],
            "notation_only": [f for f in core if f.split(":")[0] in ("mr_cs", "qpunct_cs", "qmark_cs", "datew_cs", "date_num", "clock24", "units", "eu_dotdate", "eg_ie")]}
    S_all = satoshi(); D = json.load(open(OUT / "satoshi_docs.json"))
    sat_variants = {"ALL_PROSE": S_all, "forum": satoshi({"forum"}), "emails_public+private": satoshi({"public_email", "private_email"}),
                    "whitepaper": satoshi({"whitepaper"})}
    R = {"labelled_counts": dict(cnt), "labelled_counts_validation": dict(big), "satoshi_words": S_all["words"], "sets": {}}
    rng = np.random.default_rng(0)
    for name, feats in sets.items():
        M = Model(labelled, feats); v = M.loo()
        res = {"n_features": len(feats), "validation": v, "classes": M.classes, "satoshi": {}}
        for sv, s in sat_variants.items():
            ll, contrib, p = M.score(s)
            res["satoshi"][sv] = {"posterior": {c: round(float(x), 4) for c, x in sorted(zip(M.classes, p), key=lambda t: -t[1])},
                                  "loglik": {c: round(float(x), 2) for c, x in zip(M.classes, ll)}}
        if name == "core":
            # feature contributions: top classes vs each other
            ll, contrib, p = M.score(S_all); order = np.argsort(-p); top = [M.classes[i] for i in order[:4]]
            fn = M.alt + M.rate; expl = {}
            for i2 in order[1:6]:
                d = contrib[order[0]] - contrib[i2]; ix = np.argsort(-np.abs(d))[:14]
                expl[f"{M.classes[order[0]]}_vs_{M.classes[i2]}"] = [(fn[j], round(float(d[j]), 2),
                     f"{int(S_all.get(fn[j] + ':A', 0))}:{int(S_all.get(fn[j] + ':B', 0))}" if fn[j] in M.alt else int(S_all.get(fn[j], 0))) for j in ix]
            res["explain"] = expl
            res["mixtures"] = M.mixture(S_all)
            # class means for readable table
            tab = {}
            for f in M.alt:
                j = M.alt.index(f); tab[f] = {"satoshi": f"{int(S_all.get(f + ':A', 0))}:{int(S_all.get(f + ':B', 0))}"}
                for i, c in enumerate(M.classes): tab[f][c] = round(float(M.params(i)[0][j]), 3)
            for f in M.rate:
                j = M.rate.index(f); tab[f] = {"satoshi_per10k": round(S_all.get(f, 0) / S_all["words"] * 1e4, 2)}
                for i, c in enumerate(M.classes): tab[f][c] = round(float(M.params(i)[1][j] * 1e4), 3)
            res["class_means"] = tab
            # bootstrap over Satoshi documents
            prose_docs = [d for d in D if d["src"] != "code_comments"]; ex = [DF.extract(d["text"]) for d in prose_docs]
            B = Counter()
            boots = []
            for _ in range(300):
                ii = rng.integers(0, len(ex), len(ex)); s = Counter()
                for k in ii: s.update(ex[k])
                p = M.score(s)[2]; boots.append(p); B[M.classes[int(np.argmax(p))]] += 1
            boots = np.array(boots)
            res["bootstrap_top_class_freq"] = dict(B.most_common())
            res["bootstrap_posterior_5_50_95"] = {c: [round(float(x), 3) for x in np.percentile(boots[:, i], [5, 50, 95])] for i, c in enumerate(M.classes)}
            # same-size check: how often are reference authors subsampled to Satoshi's size classified correctly is covered by LOO (>=15k words)
        R["sets"][name] = res
        print(f"[{name}] feats={len(feats)} LOO n={v['n']} acc={v['acc']:.3f} T={v['T']:.1f} | Satoshi ALL:",
              list(res['satoshi']['ALL_PROSE']['posterior'].items())[:5], flush=True)
    try: R["logistic_core"] = logistic(labelled, sets["core"], list(sat_variants.items()))
    except Exception as e: R["logistic_core"] = {"error": repr(e)}
    print("logistic:", {k: v for k, v in R["logistic_core"].items() if k in ("n", "cv_acc", "ALL_PROSE")}, flush=True)
    json.dump(R, open(OUT / "dialect_model.json", "w"), indent=1, default=str)
    print("DONE")
