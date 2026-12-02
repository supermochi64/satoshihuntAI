"""Which national variety of English does Satoshi's SYNTAX belong to?  (spelling-free, so a put-on British spelling does not enter)

Earlier dialect work used spelling (-our, -ise/-ize, grey, cheque) and vocabulary (maths, bloody).  Those are the easiest things to imitate and the first things a style
guide or spell checker changes.  This test uses only the verifier's S view: the 500 most common words plus shape classes of all other words and punctuation
(-ise and -ize are one class; no content words), i.e. function-word and construction habits, which differ measurably between American, British, Canadian, Australian
writers and between native and non-native writers (native-language identification).

Training labels: country-code domain of the e-mail address of Usenet / mailing-list authors (.uk .ca .au .nz .ie .de .nl .fr .se ...; .edu .gov .mil .us = United
States).  .com/.net/.org addresses are unlabelled and not used.  One vector per identity (chunk-weighted mean of its venue-normalised slot vectors), multinomial logistic
regression, 5-fold cross-validation by identity.  Then Satoshi's e-mail corpus, his list-member profile, his forum corpus and forum account are classified.
usage: NO_NEURAL=1 PYTHONPATH=<libs> python 161_dialect.py [MINCH]   -> analysis/results/verifier_v4/dialect_syntax.json"""
import importlib.util, json, os, re, sys
from collections import Counter
from pathlib import Path
import numpy as np
os.environ["NO_NEURAL"] = "1"; minch = int(sys.argv[1]) if len(sys.argv) > 1 else 3
sp = importlib.util.spec_from_file_location("b142", Path(__file__).parent / "142_backend.py"); B = importlib.util.module_from_spec(sp); sys.modules["b142"] = B; _a = sys.argv; sys.argv = [_a[0]]; sp.loader.exec_module(B); sys.argv = _a
TLD = {"uk": "UK", "ca": "Canada", "au": "Australia/NZ", "nz": "Australia/NZ", "ie": "UK", "edu": "USA", "gov": "USA", "mil": "USA", "us": "USA", "de": "German", "at": "German", "ch": "German", "nl": "Dutch", "be": "Dutch",
       "fr": "French", "se": "Nordic", "no": "Nordic", "dk": "Nordic", "fi": "Nordic", "it": "Romance (it/es/pt)", "es": "Romance (it/es/pt)", "pt": "Romance (it/es/pt)", "br": "Romance (it/es/pt)", "jp": "Japanese",
       "ru": "Slavic", "pl": "Slavic", "cz": "Slavic", "ua": "Slavic", "in": "India", "za": "South Africa", "il": "Israel"}
NATIVE = {"USA", "UK", "Canada", "Australia/NZ"}


def label(a):
    m = re.search(r"@[\w.\-]*?\.([a-z]{2,4})$", a.lower().strip("> "))
    if not m: return None
    t = m.group(1)
    if t == "uk" and re.search(r"\.ac\.uk$|\.co\.uk$|\.org\.uk$|\.gov\.uk$|\.uk$", a.lower()): return "UK"
    return TLD.get(t)


if __name__ == "__main__":
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import StratifiedKFold
    D = B.Data(minch); D.normalise(); V = D.venue; A = np.array(D.author, dtype=object); res = {}
    mail = np.isin(V, list(B.MAILISH)); lab = np.array([label(a) if m else None for a, m in zip(A, mail)], dtype=object); has = np.array([l is not None for l in lab])
    sat = {"e-mail corpus (all his mail)": [i for i in range(D.N) if A[i] == "SATOSHI|email"], "list member (his posts on the cryptography list)": [i for i in range(D.N) if V[i] == "crypto" and A[i] == "satoshi-list"],
           "forum corpus": [i for i in range(D.N) if A[i] == "SATOSHI|forum"], "forum account (BitcoinTalk dump)": [i for i in range(D.N) if V[i] == "btalk" and A[i].lower() == "satoshi"]}
    known = {"Hal Finney (USA)": "cand:hal_finney|email", "Nick Szabo (USA)": "cand:nick_szabo|email", "Tim May (USA)": "cand:tim_may|email", "Len Sassaman (USA)": "cand:len_sassaman|email", "Dave Kleiman (USA)": "cand:dave_kleiman|email",
             "Gavin Andresen (USA, born Australia)": "cand:gavin_andresen|email", "Dustin Trammell (USA)": "corr:Dustin Trammell|email", "Wei Dai (USA, first language Chinese)": "cand:wei_dai|email", "Adam Back (UK)": "cand:adam_back|email",
             "Mike Hearn (UK)": "cand:mike_hearn|email", "Nicholas Bohm (UK)": "corr:Nicholas Bohm|email", "Peter Todd (Canada)": "cand:peter_todd|email", "U9, compiler-list mail (Canada)": "cand:un7_rridge_gcc|email",
             "Craig Wright (Australia)": "cand:craig_wright|email", "Ian Grigg (Australia)": "cand:ian_grigg|email", "James A. Donald (Australia, long in USA)": "cand:james_a_donald|email", "Martti Malmi (Finland)": "corr:mmalmi@cc.hut.fi|email"}
    for views in (("S",), ("S", "L")):
        Z = np.concatenate([D.Z[k].numpy() for k in views], 1); idx = np.flatnonzero(has); ids = D.ident[idx]; u, inv = np.unique(ids, return_inverse=True); w = D.n[idx][:, None]
        X = np.zeros((len(u), Z.shape[1]), np.float32); np.add.at(X, inv, Z[idx] * w); W = np.zeros(len(u), np.float32); np.add.at(W, inv, D.n[idx]); X /= W[:, None]; y = np.empty(len(u), dtype=object); y[inv] = lab[idx]
        cnt = Counter(y); keep = np.array([cnt[c] >= 60 for c in y]); X, y, W = X[keep], y[keep], W[keep]; classes = sorted(set(y)); print("views", views, "| labelled identities", len(y), dict(Counter(y).most_common()), flush=True)
        P = np.zeros((len(y), len(classes))); skf = StratifiedKFold(5, shuffle=True, random_state=0)
        for tr, te in skf.split(X, y):
            m = LogisticRegression(C=0.02, max_iter=400, class_weight="balanced").fit(X[tr], y[tr]); P[te] = m.predict_proba(X[te])
        pred = np.array(classes)[P.argmax(1)]; acc = float((pred == y).mean()); bal = float(np.mean([(pred[y == c] == c).mean() for c in classes])); nat = np.array([c in NATIVE for c in y]); pn = P[:, [c in NATIVE for c in classes]].sum(1)
        from sklearn.metrics import roc_auc_score
        auc_nat = float(roc_auc_score(nat, pn)); big = W >= 15; print(f"   cross-validated: accuracy {acc:.3f}, balanced accuracy {bal:.3f} (chance {1 / len(classes):.3f}) | native vs non-native AUC {auc_nat:.3f} | profiles >= 15 chunks: balanced accuracy {np.mean([(pred[big & (y == c)] == c).mean() for c in classes if (big & (y == c)).any()]):.3f}", flush=True)
        ni = [classes.index(c) for c in sorted(NATIVE)]; yn = np.isin(y, list(NATIVE)); Pn = P[yn][:, ni]; Pn /= Pn.sum(1, keepdims=True); pn_ = np.array(sorted(NATIVE))[Pn.argmax(1)]
        conf = {c: {d: round(float((pn_[y[yn] == c] == d).mean()), 3) for d in sorted(NATIVE)} for c in sorted(NATIVE)}; print("   among native-English writers (rows = true, columns = predicted):", json.dumps(conf), flush=True)
        full = LogisticRegression(C=0.02, max_iter=400, class_weight="balanced").fit(X, y); out = {}
        def show(name, rows):
            if not rows: return
            x = (Z[rows] * D.n[rows][:, None]).sum(0, keepdims=True) / D.n[rows].sum(); p = full.predict_proba(x)[0]; o = np.argsort(-p); pnat = float(p[[c in NATIVE for c in classes]].sum()); pw = p[ni] / p[ni].sum()
            out[name] = {"classes": {classes[j]: round(float(p[j]), 4) for j in o}, "p_native": round(pnat, 4), "within_native": {c: round(float(v), 4) for c, v in zip(sorted(NATIVE), pw)}}
            print(f"   {name:52s} native {pnat:.2f} | within native: " + ", ".join(f"{c} {v:.2f}" for c, v in zip(sorted(NATIVE), pw)) + " | top: " + ", ".join(f"{classes[j]} {p[j]:.2f}" for j in o[:4]), flush=True)
        for k, r in sat.items(): show("SATOSHI " + k, r)
        for k, a in known.items(): show("control " + k, [i for i in range(D.N) if A[i] == a])
        res["+".join(views)] = {"n": int(len(y)), "classes": dict(Counter(y)), "accuracy": acc, "balanced_accuracy": bal, "auc_native": auc_nat, "native_confusion": conf, "profiles": out}
    json.dump(res, open(B.OUT / "dialect_syntax.json", "w"), indent=1)
