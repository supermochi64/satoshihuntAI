"""Parse the Wayback payloads of two sources fetched with `153_wayback_fetch.py list`:
  fc  : Financial Cryptography entries 685-1450 (corpus/wayback/fc_wb) -> appended to corpus/population/blog_comments/financialcryptography.jsonl (same rows as `169 fc`;
        commenters' e-mail links are not stored)
  cp  : CodeProject articles (corpus/wayback/codeproject) -> corpus/population/devforums/codeproject.jsonl rows {author, date, text, post} (prose, code removed) and
        analysis/results/code_views/codeproject_authors.json: per author the type-agnostic prefix counts (164 "wide"), the less conscious habits ("micro") and the
        strict naming points over all code blocks of his articles.  Bitcoin v0.1: wide 4/4, micro 5/5.
usage: python 178_wb_parse.py fc | cp      (CPU, small: a few thousand pages)"""
import collections, gzip, html, importlib.util, json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; WB = ROOT / "corpus/wayback"
MON = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}


def load(p):
    b = p.read_bytes()
    if b[:2] == b"\x1f\x8b":
        try: b = gzip.decompress(b)
        except Exception: return ""
    return b.decode("utf-8", "replace")


def text(h):
    h = re.sub(r"(?is)<blockquote.*?</blockquote>|<script.*?</script>|<style.*?</style>", " ", h); h = re.sub(r"(?i)<br\s*/?>|</p>|</h\d>|</li>", "\n", h); return re.sub(r"[ \t\xa0]+", " ", html.unescape(re.sub(r"<[^>]+>", "", h))).strip()


if sys.argv[1] == "fc":
    outp = ROOT / "corpus/population/blog_comments/financialcryptography.jsonl"; have = {json.loads(l)["post"] for l in open(outp)} if outp.exists() else set(); n = e = 0
    with open(outp, "a") as fo:
        for p in sorted((WB / "fc_wb/payloads").iterdir()):
            u = f"https://financialcryptography.com/mt/archives/{p.name[2:]}.html"
            if u in have: continue
            h = load(p); pd = re.search(r'class="posted">Posted by (\S+) at ([^<\n]+)', h)
            if not pd and "comments-body" not in h: continue
            e += 1; fo.write(json.dumps({"post": u, "author": "POST:" + (pd.group(1) if pd else ""), "date": pd.group(2).strip() if pd else "", "text": ""}) + "\n")
            for body, au, dt in re.findall(r'(?s)<div class="comments-body">(.*?)<span class="comments-post">Posted by:\s*(.*?)\s+at\s+([^<]+)</span>', h):
                fo.write(json.dumps({"post": u, "author": text(au), "date": dt.strip(), "text": text(body)}) + "\n"); n += 1
    print("fc entries added", e, "comments", n)
else:
    sp = importlib.util.spec_from_file_location("i164", Path(__file__).parent / "164_idiom_screen.py"); I = importlib.util.module_from_spec(sp); sp.loader.exec_module(I)
    A = collections.defaultdict(lambda: {"articles": 0, "code": [], "first": "9999"}); n = 0; outp = ROOT / "corpus/population/devforums/codeproject.jsonl"
    with open(outp, "w") as fo:
        for p in sorted((WB / "codeproject/payloads").iterdir()):
            h = load(p); m = re.search(r'(?s)id="contentdiv">(.*?)(?:<!-- Article Ends -->|id="ctl00_AboutAuthor|<h2>License</h2>|$)', h); au = re.search(r'memberProfileLink" href="[^"]*mid=(\d+)">(.*?)</a>', h)
            if not m or not au: continue
            d = re.search(r"Posted</span>:\s*<b>(\d+) (\w{3}) (\d{4})", h); date = f"{d.group(3)}-{MON.get(d.group(2), 0):02d}-{int(d.group(1)):02d}" if d else ""; body = m.group(1)
            code = "\n".join(html.unescape(re.sub(r"<[^>]+>", "", c)) for c in re.findall(r"(?is)<pre[^>]*>(.*?)</pre>", body)); prose = text(re.sub(r"(?is)<pre[^>]*>.*?</pre>", " ", body)); k = f"{text(au.group(2))}#{au.group(1)}"
            fo.write(json.dumps({"author": k, "date": date, "text": prose, "post": p.name}) + "\n"); a = A[k]; a["articles"] += 1; a["code"].append(code); a["first"] = min(a["first"], date or "9999"); n += 1
    rows = []
    for k, a in A.items():
        t = "\n".join(a["code"]); c = {x: len(r.findall(t)) for x, r in I.RX.items()}
        wide = [c["w_bool_f"] >= 3 and c["w_bool_f"] > 2 * c["w_bool_b"], c["w_int_n"] >= 4 and c["w_int_n"] > c["w_int_o"], c["w_str_str"] >= 3 and c["w_str_str"] > c["w_str_o"], c["w_psz"] >= 2 and c["w_psz"] > c["w_psz_o"]]
        micro = [c["err_fn_colon"] >= 2, c["slash4"] >= 2, c["slash3_note"] >= 1, c["return_error"] >= 2, c["debug_print"] >= 1]
        rows.append({"author": k, "articles": a["articles"], "first": a["first"], "code_lines": t.count("\n"), "wide": int(sum(wide)), "micro": int(sum(micro)), **{x: v for x, v in c.items() if v}})
    rows.sort(key=lambda r: (-r["wide"] - r["micro"], -r.get("w_bool_f", 0))); out = ROOT / "analysis/results/code_views"; out.mkdir(parents=True, exist_ok=True); json.dump(rows, open(out / "codeproject_authors.json", "w"))
    print(f"articles {n} | authors {len(rows)} | wide histogram {sorted(collections.Counter(r['wide'] for r in rows).items())} | micro {sorted(collections.Counter(r['micro'] for r in rows).items())} | flag-f writers {sum(1 for r in rows if r.get('w_bool_f', 0) >= 3 and r.get('w_bool_f', 0) > 2 * r.get('w_bool_b', 0))} vs flag-b {sum(1 for r in rows if r.get('w_bool_b', 0) >= 3 and r.get('w_bool_b', 0) > 2 * r.get('w_bool_f', 0))}")
    for r in rows[:30]: print(f"   {r['author'][:36]:36s} art {r['articles']:3d} first {r['first']} lines {r['code_lines']:6d} wide {r['wide']}/4 micro {r['micro']}/5 | f {r.get('w_bool_f', 0)}:{r.get('w_bool_b', 0)} n {r.get('w_int_n', 0)}:{r.get('w_int_o', 0)} str {r.get('w_str_str', 0)}:{r.get('w_str_o', 0)} psz {r.get('w_psz', 0)}:{r.get('w_psz_o', 0)} | Func(): {r.get('err_fn_colon', 0)} //// {r.get('slash4', 0)} ret-err {r.get('return_error', 0)} m_ {r.get('m_', 0)} toolkit {[x for x in ('loop_macro', 'critical_block', 'pairtype', 'strprintf') if r.get(x)]}")
