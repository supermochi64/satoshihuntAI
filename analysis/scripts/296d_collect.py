"""Top-20 deep dive v86, group D (30 Nov 2026), step 1: collect every public text we hold for the five group-D leads and read their v86 prose values.
Leads (codenames public; real unit keys only in the LOCAL accounts file and in *.private.* outputs): L-745 (mail unit), L-771 and L-859 (Slashdot
accounts), L-634 (mail unit + its nntp partner, linked by the 295 overlap table: shared documents), L-561 (mail unit).
Private individuals: public technical text only; no attempt to find out who is behind an account; nothing about private life; From-header display names
are not recorded in any public file.  Same-handle rows elsewhere are UNVERIFIED and never merged (280's rule).  Obfuscation rule: nothing collected here is
used against anyone (spelling, habits, spacing, hours, zone, volume and self-statements are description only).
Reuse, never edited: 280_dd2_collect.py (Slashdot dump pass, quote cut, same-handle rows, lead docs), 276_sf77_mail.py (mail collect / battery /
stackrate), 296a_prose_lookup.py (read-only lookup of the 295 refit ordering); their module globals are re-pointed to this deep dive in this process.

stages (box; work dir ~/satoshis_ssd/dd296d/, accounts in dd296d/accounts.private.json:
        {"slashdot": {uid: [slug, handle, code]}, "mail": {slug: key}, "prose": {code: [unit keys]}})
  sd_slashdot | sd_quotes | sd_samehandle | sd_docs     280's stages for the Slashdot accounts (lead docs corpus/leads/dd_sd_<slug>/)
  mail_collect | mail_battery | mail_stackrate          276's stages for the mail / nntp keys (one key per slug; members of one codename merged in the write-up)
  hosts       rows of satoshis_ssd/allhosts_msgroups8.jsonl (header scan of eight Microsoft developer groups) whose From contains a mail key: date, groups,
              posting host / x-trace, organization, client -> dd296d/raw/<slug>_hosts.jsonl (private)
  sd_bat STAGE  282_dd2_battery.py's stages (prep | hits | quotecheck | battery | peers | detail) for the Slashdot accounts, globals re-pointed: DD = dd296d,
              B = dd296d/b273, OUT = dd296d/out282 (box only: battery.json holds snippets; counts are copied to the repo as *.private.json)
  ver STAGE   283_dd2_verifier.py's stages (build | embed | eval SPEC) for the Slashdot accounts, globals re-pointed: DD = dd296d, VPP = dd296d/views,
              VEN = dd296d_heldout (new venue in the shared store, this deep dive's own), OUT = dd296d/out283; same spec, nulls and calibration as V80
  census      POST HOC (chosen after reading L-771's hits): share of Slashdot authors (all ingest shards, 282.peers_shard, 204 lexicon, own text before
              Nov 2008 as the ingest holds it) naming BOTH wxWidgets/wxWindows and Berkeley DB, overall and among authors with 0.5-2x each lead's words;
              also every pair / triple of the 204 build-stack keys the leads meet -> dd296d/census.json (counts only)
  prose       296a main() with LEADS = this group's units -> dd296d/prose_lookup.private.json; plus the per-query up-channel values of 295's new rows
              (up_new_raw.npz) for the same units
usage (box): python 296d_collect.py STAGE"""
import importlib.util, json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; SSD = Path(os.path.expanduser("~/satoshis_ssd"))
W = SSD / "dd296d"; RAW = W / "raw"; RAW.mkdir(parents=True, exist_ok=True); OUT = ROOT / "analysis/results/deep_dive_v86/D"; OUT.mkdir(parents=True, exist_ok=True)
ACCT = json.load(open(W / "accounts.private.json"))


def load(name, file):
    sp = importlib.util.spec_from_file_location(name, HERE / file); m = importlib.util.module_from_spec(sp); sys.modules[name] = m; sp.loader.exec_module(m); return m


def m280():
    M = load("d280", "280_dd2_collect.py"); acc = {u: tuple(v) for u, v in ACCT["slashdot"].items()}
    M.W = W; M.RAW = RAW; M.OUT = W / "out280"; M.OUT.mkdir(exist_ok=True); M.ACC = acc; M.HANDLES = tuple(h for _, h, _ in acc.values()); return M


def m276():
    st = W / "store"; st.mkdir(exist_ok=True)
    for v in ("usenet", "usenet2", "lists", "lists2"):
        p = st / v
        if not p.exists(): p.symlink_to(Path("/mnt/usb/satoshis_data/claude_ml/store") / v)
    M = load("d276", "276_sf77_mail.py"); M.ACC = dict(ACCT["mail"]); M.CODE = {s: "L-" + s[1:4] for s in ACCT["mail"]}; M.W = W; M.RAW = RAW
    M.OUT = W / "out276"; M.OUT.mkdir(exist_ok=True); M.STORE = st; M.SHARDS = dict(M.SHARDS); M.SHARDS["nntp"] = "~/satoshis_ssd/store_tmp"; return M


def hosts():
    keys = {k.lower(): s for s, k in ACCT["mail"].items() if "@" in k}; out = {s: [] for s in keys.values()}
    with open(SSD / "allhosts_msgroups8.jsonl", "rb") as fh:
        for line in fh:
            lo = line.lower()
            if not any(k.encode() in lo for k in keys): continue
            x = json.loads(line); fr = str(x.get("from") or "").lower()
            for k, s in keys.items():
                if k in fr: out[s].append(x)
    for s, rows in out.items():
        with open(RAW / f"{s}_hosts.jsonl", "w") as fo:
            for r in rows: fo.write(json.dumps(r, default=str) + "\n")
        print(s, len(rows), "header rows", flush=True)


def prose():
    import numpy as np
    A = load("d296a", "296a_prose_lookup.py"); A.LEADS = {c: list(u) for c, u in ACCT["prose"].items()}; A.OUT = W; A.main()
    z = np.load(SSD / "e2e295/up_new_raw.npz", allow_pickle=True); units = list(z["units"]); idx = {u: i for i, u in enumerate(units)}; res = {}
    for c, us in ACCT["prose"].items():
        for u in us:
            i = idx.get(u)
            if i is None: res[u] = None; continue
            res[u] = {k: float(z[k][i]) for k in z.files if k != "units"}
    json.dump(res, open(W / "prose_up_queries.private.json", "w"), indent=1); print(json.dumps(res, indent=1))


def m283():
    M = load("d283", "283_dd2_verifier.py"); M.ACC = {u: tuple(v) for u, v in ACCT["slashdot"].items()}; M.DD = W; M.VPP = W / "views"; M.VPP.mkdir(exist_ok=True)
    M.VEN = "dd296d_heldout"; M.OUT = W / "out283"; M.OUT.mkdir(exist_ok=True); return M


def census():
    import glob as G
    from multiprocessing import Pool
    M = m282(); P = {}
    with Pool(int(os.environ.get("NPROC", "6"))) as p:
        for i, r in enumerate(p.imap_unordered(M.peers_shard, sorted(G.glob(M.SHARDS)))): P.update(r); print("shard", i + 1, flush=True)
    stack = ("wxwidgets", "berkeley db", "openssl", "mingw", "vc6", "boost", "crypto++"); res = {"authors": len(P), "leads": {}}
    for u, (slug, h, code) in ACCT["slashdot"].items():
        key = f"{u}:{h}"; w0, s1, _ = P.get(key, (0, [], [])); own = sorted(set(s1) & set(stack)); band = [v for a, v in P.items() if a != key and w0 and 0.5 * w0 <= v[0] <= 2 * w0]
        combos = {}
        for r_ in range(2, len(own) + 1):
            import itertools
            for c in itertools.combinations(own, r_):
                combos["+".join(c)] = {"all_authors": sum(1 for v in P.values() if set(c) <= set(v[1])) - 1, "band_authors": len(band), "band_with": sum(1 for v in band if set(c) <= set(v[1]))}
        res["leads"][code] = {"pre_nov2008_words_ingest": w0, "stack_keys_ingest_pre": own, "all_sources_ingest_pre": sorted(s1), "combos": combos}
        print(code, json.dumps(res["leads"][code]), flush=True)
    json.dump(res, open(W / "census.json", "w"), indent=1)


def m282():
    M = load("d282", "282_dd2_battery.py"); M.ACC = {u: (v[0], v[1]) for u, v in ACCT["slashdot"].items()}; M.CODE = {v[0]: v[2] for v in ACCT["slashdot"].values()}
    M.DD = W; M.B = W / "b273"; (M.B / "raw").mkdir(parents=True, exist_ok=True); M.OUT = W / "out282"; (M.OUT / "b273").mkdir(parents=True, exist_ok=True); return M


if __name__ == "__main__":
    st = sys.argv[1]
    if st.startswith("sd_") and st != "sd_bat": M = m280(); getattr(M, st[3:])()
    elif st.startswith("mail_"): M = m276(); getattr(M, st[5:])(); (OUT / (st + ".private.json")).write_text((W / "out276" / {"collect": "collect_mail.json", "battery": "battery_mail.json", "stackrate": "stackrate_mail.json"}[st[5:]]).read_text())
    elif st == "sd_bat":
        M = m282(); md = sys.argv[2]
        if md in ("hits", "quotecheck", "battery"): getattr(M.m273(), md)()
        else: getattr(M, md)()
    elif st == "ver":
        M = m283(); md = sys.argv[2]
        if md == "eval": M.evaluate(sys.argv[3])
        else: getattr(M, md)()
    elif st == "census": census()
    elif st == "hosts": hosts()
    elif st == "prose": prose()
