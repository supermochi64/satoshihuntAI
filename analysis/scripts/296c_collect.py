"""Top-20 deep dive v86, group C (30 Nov 2026), step 1: collect every public text we hold for the five group-C leads.
Leads (codenames; real unit keys only in the private ranking and in the LOCAL work dir): L-487, L-465, L-161, L-263 (person of three member units on the
established named.json link), L-294.  Private individuals: public technical text only; no attempt to find out who is behind an account; nothing about
private life.  Same-handle rows elsewhere are UNVERIFIED and never merged (280's rule).  Under the obfuscation rule nothing collected here is used against
anyone.  280_dd2_collect.py is imported and re-pointed (its globals), never edited.

stages (box; work dir ~/satoshis_ssd/dd296c/, raw/<slug>_*.jsonl; units read from UNITS_FILE, a local private JSON {slug: [unit keys]})
  shards      exact-author scan of every ingest shard (store_tmp usenet3 / nntp / usenet on the SSD; lists / slashdot / hn on the drive): rows [author, yyyymm,
              text] whose author equals a member key (mail| = address, nntp| = display name, slashdot| = 'uid:name') -> raw/<slug>_shards.jsonl
  lists       every list / gmane jsonl under corpus/population (address equals a mail member) with date, group, subject -> raw/<slug>_lists.jsonl
  hosts       rows of satoshis_ssd/allhosts_msgroups8.jsonl for a mail member (posting host, date, group) -> raw/<slug>_hosts.jsonl
  slashdot    280.slashdot + 280.quotes for the Slashdot member (own words, inline quotes cut)
  reddit F..  280.reddit for the Reddit member (raw monthly dumps)
  samehandle  280.samehandle for the handle parts (UNVERIFIED rows, description only)
  summary     per lead: documents, words, first / last month, monthly volume, venue split, Bitcoin-topic share -> WD/collect_summary.private.json and
              analysis/results/deep_dive_v86c/collect_summary.json (codenames and counts only)
usage (box): UNITS_FILE=... python 296c_collect.py shards | lists | hosts | slashdot | reddit FILE... | samehandle | summary"""
import collections, glob, gzip, importlib.util, json, os, re, subprocess, sys
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; SSD = Path(os.path.expanduser("~/satoshis_ssd"))
W = SSD / "dd296c"; RAW = W / "raw"; RAW.mkdir(parents=True, exist_ok=True); OUT = ROOT / "analysis/results/deep_dive_v86c"; OUT.mkdir(parents=True, exist_ok=True)
UNITS = json.load(open(os.environ.get("UNITS_FILE", str(W / "units.private.json"))))      # {slug: {"code": "L-...", "units": [...], "handles": [...]}}
SHARDS = [(v, f) for v in ("usenet3", "nntp", "usenet") for f in sorted(glob.glob(str(SSD / f"store_tmp/{v}/shard-*.jsonl.gz")))]
SHARDS += [(v, f) for v in ("lists", "slashdot", "hn") for f in sorted(glob.glob(f"/mnt/usb/satoshis_data/claude_ml/store_tmp/{v}/shard-*.jsonl.gz"))]
VEN_OF = {"usenet3": "mail", "usenet": "mail", "lists": "mail", "nntp": "nntp", "slashdot": "slashdot", "hn": "hn"}


def member_keys():
    """(venue family, author string) -> slug"""
    K = {}
    for slug, d in UNITS.items():
        for u in d["units"]:
            fam, a = u.split("|", 1); K[(fam, a.lower())] = slug
    return K


def scan(job):
    v, f = job; K = member_keys(); fam = VEN_OF[v]; want = sorted({a for (fm, a) in K if fm == fam})
    if not want: return v, f, []
    pats = "\n".join('["' + a.replace("\\", "\\\\").replace('"', '\\"') + '",' for a in want) + "\n"
    pf = W / f"pats_{os.getpid()}.txt"; pf.write_text(pats)
    p = subprocess.Popen(["sh", "-c", f"zcat '{f}' | LC_ALL=C grep -i -F -f '{pf}'"], stdout=subprocess.PIPE, bufsize=1 << 20); rows = []
    for line in p.stdout:
        try: d = json.loads(line); a, ym, t = d[0], d[1], d[2]
        except Exception: continue
        s = K.get((fam, str(a).lower()))
        if s: rows.append((s, {"venue": v, "author": a, "ym": ym, "text": t, "shard": Path(f).name, "group": d[3] if len(d) > 3 else None}))
    p.wait(); return v, f, rows


def shards():
    out = collections.defaultdict(list); n = 0; VS = os.environ.get("VENUES"); sfx = os.environ.get("SUFFIX", "")   # VENUES=nntp SUFFIX=_nntp: rerun one venue
    jobs = [j for j in SHARDS if not VS or j[0] in VS.split(",")]
    with Pool(int(os.environ.get("NPROC", 6))) as P:
        for v, f, rows in P.imap_unordered(scan, jobs):
            n += 1
            for s, r in rows: out[s].append(r)
            if n % 50 == 0: print(n, "of", len(jobs), {k: len(x) for k, x in out.items()}, flush=True)
    for s in UNITS:
        with open(RAW / f"{s}_shards{sfx}.jsonl", "w") as fo:
            for r in sorted(out.get(s, []), key=lambda r: (r["ym"], r["venue"])): fo.write(json.dumps(r) + "\n")
        print(s, len(out.get(s, [])), collections.Counter(r["venue"] for r in out.get(s, [])), flush=True)
    for x in W.glob("pats_*.txt"): x.unlink()


def lists():
    K = {a for (fm, a) in member_keys() if fm == "mail"}; slug = {a: s for (fm, a), s in member_keys().items() if fm == "mail"}; out = collections.defaultdict(list)
    for f in sorted(glob.glob(str(ROOT / "corpus/population/**/*.jsonl"), recursive=True)):
        with open(f, "rb") as fh:
            for line in fh:
                lo = line.lower()
                if not any(k.encode() in lo for k in K): continue
                try: x = json.loads(line)
                except Exception: continue
                a = str(x.get("addr") or x.get("author_email") or x.get("from_addr") or "").lower().strip("<> ")
                if a in K:
                    out[slug[a]].append({"file": str(Path(f).relative_to(ROOT)), "addr": a, "date": x.get("date") or x.get("datetime_utc"), "group": x.get("group") or x.get("list"),
                                         "subject": x.get("subject"), "msgid": x.get("message_id") or x.get("msgid"), "text": x.get("text") or x.get("body") or ""})
    for s in UNITS:
        with open(RAW / f"{s}_lists.jsonl", "w") as fo:
            for r in out.get(s, []): fo.write(json.dumps(r, default=str) + "\n")
        print(s, len(out.get(s, [])), collections.Counter(r["file"].split("/")[2] for r in out.get(s, [])), flush=True)


def hosts():
    K = {a: s for (fm, a), s in member_keys().items() if fm == "mail"}; out = collections.defaultdict(list); f = SSD / "allhosts_msgroups8.jsonl"
    with open(f, "rb") as fh:
        for line in fh:
            lo = line.lower()
            if not any(k.encode() in lo for k in K): continue
            x = json.loads(line); a = json.dumps(x).lower()
            for k, s in K.items():
                if k in a: out[s].append(x)
    for s in UNITS:
        with open(RAW / f"{s}_hosts.jsonl", "w") as fo:
            for r in out.get(s, []): fo.write(json.dumps(r, default=str) + "\n")
        print(s, len(out.get(s, [])), flush=True)


def m280(acc):
    sp = importlib.util.spec_from_file_location("c280", HERE / "280_dd2_collect.py"); M = importlib.util.module_from_spec(sp); sp.loader.exec_module(M)
    M.W = W; M.RAW = RAW; M.OUT = OUT; M.ACC = acc; M.HANDLES = tuple(h for _, h, _ in acc.values()); return M


def sd_acc():
    acc = {}
    for slug, d in UNITS.items():
        for u in d["units"]:
            if u.startswith("slashdot|"):
                uid, h = u.split("|", 1)[1].split(":", 1); acc[uid] = (slug, h, d["code"])
    return acc


def reddit_acc():
    return {f"r{i}": (slug, u.split("|", 1)[1], d["code"]) for i, (slug, d) in enumerate(UNITS.items()) for u in d["units"] if u.startswith("reddit|")}


def summary():
    T = m280({}); clean, SKIP = T.clean, T.SKIP; priv = {}; pub = {}
    for slug, d in UNITS.items():
        docs = []
        for l in open(RAW / f"{slug}_shards.jsonl") if (RAW / f"{slug}_shards.jsonl").exists() else []:
            r = json.loads(l); docs.append((str(r["ym"]), r["venue"], r["author"], r["text"]))
        for fn, ven in ((f"{slug}_own.jsonl", "slashdot_dump"),):
            if (RAW / fn).exists():
                for l in open(RAW / fn):
                    r = json.loads(l); docs.append(((r["utc"] or "????-??")[:7].replace("-", ""), ven, r["uid"], r["own_text"]))
        rd = RAW / "samehandle_reddit"
        for g in sorted(rd.glob("*.jsonl")) if rd.exists() else []:
            for l in open(g):
                r = json.loads(l)
                if any(r["handle"].lower() == u.split("|", 1)[1].lower() for u in d["units"] if u.startswith("reddit|")):
                    docs.append((r["utc"][:7].replace("-", ""), "reddit_dump", r["handle"], r["text"]))
        seen = set(); mon = collections.Counter(); ven = collections.Counter(); words = 0; btc = 0; pre = 0; vw = collections.Counter()
        for ym, v, a, t in docs:
            k = re.sub(r"\W+", " ", t[:400].lower())
            if k in seen: continue
            seen.add(k); c = clean(t); n = len(c.split()); words += n; mon[ym] += 1; ven[v] += 1; vw[v] += n; b = bool(SKIP.search(c)); btc += b
            if ym < "200811": pre += n
        ms = sorted(m for m in mon if m[:1].isdigit())
        pub[d["code"]] = {"documents_distinct": len(seen), "words": words, "words_pre_nov2008": pre, "first_month": ms[0] if ms else None, "last_month": ms[-1] if ms else None,
                          "documents_by_year": dict(sorted(collections.Counter(m[:4] for m in ms for _ in range(mon[m])).items())),
                          "documents_in_window_2008_10_to_2011_04": sum(mon[m] for m in ms if "200810" <= m <= "201104"), "bitcoin_topic_docs": btc,
                          "venue_docs": dict(ven), "venue_words": dict(vw)}
        priv[slug] = {**pub[d["code"]], "units": d["units"], "monthly": dict(sorted(mon.items()))}
        print(d["code"], json.dumps(pub[d["code"]]), flush=True)
    json.dump(priv, open(W / "collect_summary.private.json", "w"), indent=1); json.dump(pub, open(OUT / "collect_summary.json", "w"), indent=1)


if __name__ == "__main__":
    md = sys.argv[1]
    if md == "shards": shards()
    elif md == "lists": lists()
    elif md == "hosts": hosts()
    elif md == "slashdot": M = m280(sd_acc()); M.slashdot(); M.quotes()
    elif md == "reddit": M = m280(reddit_acc()); M.reddit(sys.argv[2:])
    elif md == "samehandle":
        M = m280({}); M.HANDLES = tuple(h for d in UNITS.values() for h in d.get("handles", [])); M.samehandle()
    elif md == "summary": summary()
