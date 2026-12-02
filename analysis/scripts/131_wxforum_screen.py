"""Screen the recovered wxFormBuilder forum (SMF pages collected by Codex's script 99 on the external drive) against Satoshi's fingerprint.
Satoshi built the Bitcoin 0.1 GUI with wxFormBuilder, so its small 2006-2008 user forum is a directly relevant population.
Posts are de-duplicated by message id across Wayback captures.  Per poster: words, first/last post date, double spacing (SMF renders it
as '&nbsp; '), British/American forms, -ise/-ize, rare Satoshi 5-grams (89 index), Satoshi-specific code and the 12 conventions on pasted code.
usage: python 131_wxforum_screen.py  -> analysis/results/wxforum/forum_screen.json, corpus/leads/wxf_<slug>/docs.jsonl for posters >= 1500 words"""
import gzip, html, importlib.util, json, math, re, sys, time
from collections import Counter, defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; SRC = Path("/mnt/usb/satoshis_data/wxformbuilder_forum")
sys.path.insert(0, str(Path(__file__).parent))
import code_idiolect as C
sp = importlib.util.spec_from_file_location("r5", Path(__file__).parent / "89_rare5_population.py"); R5 = importlib.util.module_from_spec(sp); sp.loader.exec_module(R5)
R75 = json.load(open(ROOT / "analysis/results/code_idiolect/rank75.json")); PS, PP = R75["P_sat"], R75["P_pop"]
BLOCK = re.compile(r'<td align="left" valign="top" width="16%"')
DATE = re.compile(r"(January|February|March|April|May|June|July|August|September|October|November|December) (\d{1,2}), (\d{4}), (\d\d):(\d\d):(\d\d) (AM|PM)")
MON = {m: i + 1 for i, m in enumerate("January February March April May June July August September October November December".split())}


def strip(h):
    h = re.sub(r"(?is)<div class=\"quoteheader\">.*?</div>\s*<div class=\"quote\">.*?</div>", " ", h)
    code = [html.unescape(re.sub(r"<br ?/?>", "\n", re.sub(r"<(?!br)[^>]+>", "", c))).replace("\xa0", " ") for c in re.findall(r'(?is)<div class="code"[^>]*>(.*?)</div>', h)]
    h = re.sub(r'(?is)<div class="codeheader">.*?</div>\s*<div class="code"[^>]*>.*?</div>', " ", h)
    t = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<br ?/?>", "\n", h))).replace("\xa0", " ")
    return t.strip(), code


def lr(res):
    s = 0.0
    for q, v in res.items():
        if v is None or q not in PS: continue
        ps, pp = PS[q], min(max(PP[q], .01), .99); s += math.log10(ps / pp) if v else math.log10((1 - ps) / (1 - pp))
    return s


if __name__ == "__main__":
    posts = {}
    EXTRA = Path("/mnt/usb/satoshis_data/claude_ml/wxforum_rest")                 # captures Codex's collector could not fetch from the box, recovered from the laptop (153 list mode): raw payloads named by key
    rows = [json.loads(l) for l in open(SRC / "manifest.jsonl")] + ([dict(json.loads(l), path=None) for l in open(EXTRA / "manifest.jsonl")] if (EXTRA / "manifest.jsonl").exists() else [])
    for m in rows:
        if m.get("route") != "discussion": continue
        try: t = gzip.open(m["path"]).read().decode("latin-1") if m["path"] else (EXTRA / "payloads" / m["key"]).read_bytes().decode("latin-1")
        except Exception: continue
        parts = BLOCK.split(t)
        for p in parts[1:]:
            a = re.search(r"<b>(?:<a [^>]*>)?([^<]{1,60})(?:</a>)?</b>", p); mid = re.search(r"msg(\d+)#msg\1", p); b = re.search(r'(?is)<div class="post">(.*?)(?:<td valign="bottom" class="smalltext"|<div class="smalltext" id="modified_|$)', p)
            d = re.search(r"on:</b> " + DATE.pattern, p) or DATE.search(p)
            if not (a and mid and b): continue
            g = d.groups()[-7:] if d else None
            if g:
                hh = int(g[3]) % 12 + (12 if g[6] == "PM" else 0); date = "%s-%02d-%02dT%02d:%s:%s" % (g[2], MON[g[0]], int(g[1]), hh, g[4], g[5])
            else: date = None
            text, code = strip(b.group(1))
            subj = re.search(r'id="subject_\d+">\s*<a [^>]*>([^<]*)', p)
            if mid.group(1) not in posts or len(text) > len(posts[mid.group(1)]["text"]):
                posts[mid.group(1)] = {"author": html.unescape(a.group(1)).strip(), "date": date, "text": text, "code": code, "subject": html.unescape(subj.group(1)) if subj else "", "topic": (re.search(r"topic=(\d+)", m["original"]) or [0, ""])[1]}
    A = defaultdict(lambda: {"posts": 0, "words": 0, "dd": 0, "ds": 0, "brit": 0, "amer": 0, "ise": 0, "ize": 0, "r5": set(), "conv": Counter(), "spec": Counter(), "lines": 0, "dates": [], "docs": [], "hours": Counter()})
    for mid, p in posts.items():
        a = A[p["author"]]; t = p["text"]; a["posts"] += 1; nw, h = R5.hits_of(t); a["words"] += nw; a["r5"] |= h
        a["dd"] += len(re.findall(r"[a-z\)][.?!]  +[A-Z]", t)); a["ds"] += len(re.findall(r"[a-z\)][.?!] [A-Z]", t))
        a["brit"] += len(re.findall(r"(?i)\b(?:colour|favour|behaviour|neighbour|centre|grey|maths|cancelled|labelled|licence|defence)\w*", t)); a["amer"] += len(re.findall(r"(?i)\b(?:color|favor|behavior|neighbor|center|gray|math\b|canceled|labeled|defense)\w*", t))
        a["ise"] += len(re.findall(r"(?i)\b(?:real|organ|recogn|optim|util|initial|summar|custom|serial|synchron|apolog|standard)is(?:e|ed|es|ing|ation)", t)); a["ize"] += len(re.findall(r"(?i)\b(?:real|organ|recogn|optim|util|initial|summar|custom|serial|synchron|apolog|standard)iz(?:e|ed|es|ing|ation)", t))
        if p["date"]: a["dates"].append(p["date"]); a["hours"][int(p["date"][11:13])] += 1
        for c in p["code"] + [t]:
            L = C.code_text(c) if c is t else [x for x in c.split("\n") if x.strip()]
            if L: ct = "\n".join(L); a["lines"] += len(L) if c is not t else 0; a["conv"].update(C.conv(ct)); a["spec"].update(C.specific(ct))
        a["docs"].append({"date": (p["date"] or "")[:10], "datetime_utc": None, "site_time": p["date"], "genre": "forum", "source_url": f"wxformbuilder-forum:topic={p['topic']}.msg{mid}", "text": t})
    df = Counter()
    for a in A.values(): df.update(a["r5"])
    rows = []
    for name, a in A.items():
        rare = [j for j in a["r5"] if df[j] <= 2]; s, st = C.spec_score(dict(a["spec"])); m, n, res = C.conventions(a["conv"], a["lines"])
        rows.append({"author": name, "posts": a["posts"], "words": a["words"], "first": min(a["dates"])[:10] if a["dates"] else None, "last": max(a["dates"])[:10] if a["dates"] else None,
                     "dbl": f"{a['dd']}:{a['ds']}", "dbl_share": round(a["dd"] / max(a["dd"] + a["ds"], 1), 2), "brit:amer": f"{a['brit']}:{a['amer']}", "ise:ize": f"{a['ise']}:{a['ize']}",
                     "rare5": len(rare), "code_lines": a["lines"], "spec_strong": st, "spec": dict(a["spec"]), "conv": f"{m}/{n}", "code_LR": round(lr(res), 2) if a["lines"] >= 40 else None,
                     "conv_failed": [q for q, v in res.items() if v is False], "site_hours": [a["hours"][h] for h in range(24)]})
        if a["words"] >= 1500:
            slug = "wxf_" + re.sub(r"[^A-Za-z0-9]+", "_", name)[:40]; out = ROOT / "corpus/leads" / slug; out.mkdir(parents=True, exist_ok=True)
            with open(out / "docs.jsonl", "w") as f:
                for x in a["docs"]: f.write(json.dumps(dict(x, author=slug)) + "\n")
    rows.sort(key=lambda r: -r["words"])
    out = ROOT / "analysis/results/wxforum"; out.mkdir(parents=True, exist_ok=True)
    dates = sorted(p["date"] for p in posts.values() if p["date"])
    json.dump({"posts": len(posts), "authors": len(rows), "topics": len({p["topic"] for p in posts.values()}), "date_range": [dates[0], dates[-1]] if dates else None, "rows": rows}, open(out / "forum_screen.json", "w"), indent=1)
    print(f"posts={len(posts)} authors={len(rows)} topics={len({p['topic'] for p in posts.values()})} dates {dates[0][:10] if dates else None}..{dates[-1][:10] if dates else None} words={sum(r['words'] for r in rows)}")
    print("posts per year:", sorted(Counter(d[:4] for d in dates).items()))
    f = lambda r: f"  {r['author'][:22]:22s} posts={r['posts']:4d} words={r['words']:6d} {r['first']}..{r['last']} dbl={r['dbl']:>7s} brit:amer={r['brit:amer']:>5s} ise:ize={r['ise:ize']:>4s} rare5={r['rare5']:2d} code={r['code_lines']:4d} LR={r['code_LR']} conv={r['conv']} spec={r['spec_strong']}:{r['spec']}"
    print("== all posters with >= 300 words"); [print(f(r)) for r in rows if r["words"] >= 300]
    print("== double-spacers (>= 4 breaks, share >= 0.6)"); [print(f(r)) for r in rows if int(r["dbl"].split(":")[0]) >= 4 and r["dbl_share"] >= 0.6]
    print("== any Satoshi-specific code feature"); [print(f(r)) for r in rows if r["spec"]]
