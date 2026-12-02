"""Screen the 'where-is-satoshi' mailing-list corpora (Codex download 13 Nov 2026; per-author .txt files with @_date/@_author/@_subject records)
lists: cypherpunks (venona, cpunks1, marc, testlist), cryptography, gnupg-users, tor-talk, winpt-users, p2p-research.
Own text only (quoted '>' lines and 'quoting X, [date]' / 'X wrote:' lines removed), posts dated before 2008-11-01.
Per author: words, A_ise, B_brit, dbl, gotten.  Leads (corpus/leads_usenet/ws_<slug>) for >=4000 words and Satoshi habit profile
(A_ise<=0.4 or None, B_brit>=0.3, dbl>=0.5).  Output analysis/results/wis/screen.json"""
import glob, json, os, re, sys, importlib.util
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("sc20", Path(__file__).parent / "20_spelling_classes.py")
SC = importlib.util.module_from_spec(spec); spec.loader.exec_module(SC)
BASE = ROOT / "corpus/population/where-is-satoshi/data"
LISTS = ["cypherpunks-venona", "cypherpunks-cpunks1", "cypherpunks-marc", "testlist-cpunks", "cryptography", "gnupg-users", "tor-talk", "winpt-users", "p2p-research"]
REC = re.compile(r"^@_date: (.*)\n@_author: (.*)\n@_subject: (.*)\n", re.M)


def own(t):
    out = []
    for l in t.split("\n"):
        s = l.lstrip()
        if s.startswith((">", "|")) or re.match(r"^(quoting|On ).{0,90}(wrote|writes|\]):?\s*$", s) or re.match(r"^.{0,80} (wrote|writes):\s*$", s): continue
        if s.startswith(("Hash: SHA", "-----BEGIN", "-----END", "Version: GnuPG", "iD8D", "iEYE")): continue
        out.append(l)
    return "\n".join(out)


if __name__ == "__main__":
    A = defaultdict(lambda: {"lists": set(), "name": "", "w": 0, "a1": 0, "a2": 0, "b1": 0, "b2": 0, "got": 0, "dd": 0, "ds": 0, "docs": [], "y": set()})
    for L in LISTS:
        for f in glob.glob(str(BASE / L / "*.txt")):
            key = Path(f).stem.lower(); t = open(f, errors="replace").read()
            parts = REC.split(t)          # ['', date, author, subj, body, date, ...]
            for i in range(1, len(parts) - 3, 4):
                date, author, subj, body = parts[i].strip(), parts[i + 1].strip(), parts[i + 2], parts[i + 3]
                if not date[:4].isdigit() or date[:7] >= "2008-11": continue
                txt = own(body).strip(); w = len(txt.split())
                if w < 5: continue
                e = A[key]; e["lists"].add(L); e["name"] = author or key; e["w"] += w; e["y"].add(date[:4])
                a1, a2, b1, b2 = SC.classes(txt); e["a1"] += a1; e["a2"] += a2; e["b1"] += b1; e["b2"] += b2
                e["got"] += len(re.findall(r"\bgotten\b", txt, re.I))
                e["dd"] += len(re.findall(r"[a-z\)][.?!]  +[A-Z]", txt)); e["ds"] += len(re.findall(r"[a-z\)][.?!] [A-Z]", txt))
                if len(e["docs"]) < 2000 and w >= 10:
                    e["docs"].append({"author": key, "date": date[:10], "datetime_utc": date.replace(" ", "T"), "genre": "email", "groups": L,
                                      "source_url": f"wis:{L}/{Path(f).name}", "text": txt, "words": w})
    rows = []; nlead = 0
    for k, e in A.items():
        if e["w"] < 3000: continue
        Ai = e["a1"] / (e["a1"] + e["a2"]) if e["a1"] + e["a2"] >= 3 else None
        Bb = e["b1"] / (e["b1"] + e["b2"]) if e["b1"] + e["b2"] >= 3 else None
        dbl = e["dd"] / (e["dd"] + e["ds"]) if e["dd"] + e["ds"] >= 20 else None
        x = {"author": k, "name": e["name"], "lists": sorted(e["lists"]), "words": e["w"], "years": f"{min(e['y'])}-{max(e['y'])}",
             "A_ise": Ai, "B_brit": Bb, "dbl": dbl, "gotten": e["got"]}
        x["lead"] = bool(e["w"] >= 4000 and (Ai is None or Ai <= 0.4) and (Bb or 0) >= 0.3 and (dbl or 0) >= 0.5)
        rows.append(x)
        if x["lead"]:
            nlead += 1; slug = "ws_" + re.sub(r"[^a-z0-9]+", "_", k)[:40]
            d = ROOT / "corpus/leads_usenet" / slug; d.mkdir(parents=True, exist_ok=True)
            with open(d / "docs.jsonl", "w") as f:
                for y in sorted(e["docs"], key=lambda y: y["date"]): f.write(json.dumps(y) + "\n")
            (d / "SOURCES.md").write_text(f"where-is-satoshi mailing-list posts by {e['name']} ({', '.join(sorted(e['lists']))}); screen 59.\n")
            l = ROOT / "corpus/leads" / slug
            if not l.exists(): os.symlink(f"../leads_usenet/{slug}", l)
    (ROOT / "analysis/results/wis").mkdir(parents=True, exist_ok=True)
    json.dump(rows, open(ROOT / "analysis/results/wis/screen.json", "w"), indent=1)
    print(f"authors>=3000w pre-Nov-2008: {len(rows)}  leads: {nlead}")
    for x in sorted(rows, key=lambda x: -((x['B_brit'] or 0) + (x['dbl'] or 0) - (x['A_ise'] or 0) * 0.5)):
        if x["lead"]: print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in x.items()})
