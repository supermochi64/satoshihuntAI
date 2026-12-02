"""Top-20 deep dive v86, group A (30 Nov 2026), step 5: split / held-out slots for the two new mail / nntp leads, built exactly as `named` venue rows (the
path of research_notes/Gallatin and Culver/scripts/cb_named_rows.py, copied here, not edited), so that 293's NAMED_EXTRA stages can score them with the
production prose rules (293 universe, N ~311k; K_sum2, the same G-verified table).  Pre-registered before any slot was scored (30 Nov 2026 ~01:30 CET):
  question  does the lead's top prose rank replicate on a part of its own text?  criterion: a slot 'replicates' if its K_sum2 rank is in the top 1 % of the
            293 universe (rank <= 3,115) and 'replicates strongly' if in the top 100 (the rank bins that carry LR >= 250 in the refit table).
            The 'all' slot is the positive control: it must land within the top 100 (the lead's own full text, as in 295); otherwise the comparison is void.
  slots     L-686 (one key; Aug - Dec 1994): all | h1 = Aug - Oct 1994 | h2 = Nov - Dec 1994  (month split near half the words)
            L-136 (two keys of one author by 295 overlap: 16 of 16 nntp-key documents also under the mail key): all (merged, de-duplicated) |
            k_nntp = documents of the nntp key | k_mail_only = mail-key documents not under the nntp key | h1 = <= Dec 2002 | h2 = >= Jan 2003
  rules     author 'cand:dd296a_<slot>|email'; 140 clean(); documents >= 60 characters; 140 finalize_shard (cross-post dedup, repeated-paragraph rule,
            eras, >= 800 words per era row; the 40,000-word CAP applies because the venue is not literally "named", as for C-B's named_x); 292 clean_row; slots under 2,000 words are reported and not scored.
Output: USB store venue named_x296a (own data), ~/satoshis_ssd/dd296a/slots_summary.private.json
usage (box, repo root): .venv/bin/python analysis/scripts/296a_slots.py"""
import collections, gzip, importlib.util, json, os, re, sys, tempfile
from pathlib import Path

ROOT = Path.cwd(); S = ROOT / "analysis/scripts"; RAW = Path.home() / "satoshis_ssd/dd296a/raw"; VENUE = "named_x296a"
OUTJ = Path.home() / "satoshis_ssd/dd296a/slots_summary.private.json"


def mod(name, file):
    sp = importlib.util.spec_from_file_location(name, S / file); m = importlib.util.module_from_spec(sp); sys.modules[name] = m; sp.loader.exec_module(m); return m


def load(name, keep=None):
    out = []
    for l in open(RAW / f"{name}.jsonl"):
        d = json.loads(l)
        if str(d.get("src", "")).startswith("store:"): continue
        out.append((int(str(d["ym"])[:6]), d["text"]))
    return out


def key(ym, t): return (ym, re.sub(r"\W+", "", t[:300].lower()))


def slots():
    K = json.load(open(Path.home() / "satoshis_ssd/dd296a/keys.private.json"))["slots"]
    v = load(K["l686"])
    n = load(K["l136_nntp"]); m = load(K["l136_mail"]); nk = {key(*x) for x in n}
    merged = list(n) + [x for x in m if key(*x) not in nk]
    return {"l686_all": v, "l686_h1": [x for x in v if x[0] <= 199410], "l686_h2": [x for x in v if x[0] >= 199411],
            "l136_all": merged, "l136_k_nntp": n, "l136_k_mail_only": [x for x in m if key(*x) not in nk],
            "l136_h1": [x for x in merged if x[0] <= 200212], "l136_h2": [x for x in merged if x[0] >= 200301]}


def main():
    T = mod("t140", "140_text_store.py"); C = mod("c292", "292_prose_hygiene.py")
    rows = []; summ = {"venue": VENUE, "slots": {}}
    with tempfile.TemporaryDirectory(dir="/dev/shm") as td:
        T.TMP = Path(td) / "tmp"; T.STORE = Path(td) / "store"; (T.TMP / VENUE).mkdir(parents=True)
        for sl, docs in slots().items():
            A = f"cand:dd296a_{sl}|email"; dd = [(ym, T.clean(t)) for ym, t in docs]; dd = [(ym, t) for ym, t in dd if len(t) >= 60]
            sh = T.shard_of(A); f = T.TMP / VENUE / f"shard-{sh:02d}.jsonl.gz"
            with gzip.open(f, "at") as fo:
                for ym, t in dd: fo.write(json.dumps([A, ym, t]) + "\n")
            summ["slots"][sl] = {"author": A, "documents_into_140": len(dd), "words_into_140": sum(len(t.split()) for _, t in dd), "months": sorted({ym for ym, _ in dd})[:1] + sorted({ym for ym, _ in dd})[-1:]}
        import pyarrow.parquet as pq
        for f in sorted((T.TMP / VENUE).glob("shard-*.jsonl.gz")):
            sh = int(f.name[6:8]); T.finalize_shard((VENUE, sh))
            tb = pq.read_table(T.STORE / VENUE / f"part-{sh:02d}.parquet").to_pydict()
            for a, e, dd in zip(tb["author"], tb["era"], tb["docs"]):
                out, rem, ch = C.clean_row(list(dd)); w1 = sum(len(x.split()) for x in out); sl = a.split("dd296a_")[1].split("|")[0]
                summ["slots"][sl].setdefault("eras", {})[str(e)] = {"docs_140": len(dd), "words_140": sum(len(x.split()) for x in dd), "words_clean": w1, "removed_by_292": dict(rem)}
                if w1 >= T.MINW: rows.append((a, int(e), out))
    C.write_venue(VENUE, rows); summ["rows_written"] = [(a, e, sum(len(x.split()) for x in d)) for a, e, d in rows]
    json.dump(summ, open(OUTJ, "w"), indent=1); print(json.dumps(summ, indent=1), flush=True)


if __name__ == "__main__":
    main()
