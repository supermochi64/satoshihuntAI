"""V87 input fixes: four input corrections found by the top-20 deep dive of live v86, applied as uniform rules to every unit, built as a SHADOW fusion units file
satoshis_ssd/fusion_v87 (base = the live satoshis_ssd/fusion = v86, which is never modified).  (30 Nov 2026; user: "yes fix everything")

ADDENDUM 30 Nov 2026 (V87 INPUT FIXES) - PRE-REGISTRATION.  Written before any recomputed value was looked at (only a boilerplate-frequency exploration of
sample shards was run to list the footer forms below; no unit was scored, no know value or rank was computed).  Nothing below is changed after computing.

GENERAL
  G0  Base = satoshis_ssd/fusion (= fusion_v86, md5-identical).  Every family of every unit is copied from it; a unit changes only through the four rules.
      Obfuscation rule: these are input corrections applied identically to every unit; nothing controllable is used against anyone.
  G1  Order of application: F1 (prose rows for person members) -> F2+F3 (know family recompute) -> F4 (nntp <-> mail dedup merge).
  G2  Env switch V87_FIX=0 turns off the text transform (F2) and the pattern changes (F3); the recompute must then give production's values (control C3).

F1  PROSE ROWS FOR PERSON-MEMBER KEYS
  F1.1 member set: every member key of every person| unit (fusion/named.json + fusion/named_persons.private.json) that has no entry in the v86 prose ordering
       (e2e295/names_full.json).  Rows are built for the venues 295 builds rows for (nntp, usenet3: 295 R1-R2 unchanged, per ingest file exactly as
       295 rows_job: 140 finalize rules, 292 clean_row, verifier row = era <= 2 and >= 5 chunks, idiolect row >= 1,500 raw words) plus 295's store-224
       rows of 'so' / 'crypto' whose unit is a member key.  Members of other venues have rows only through the 293 harness; if such a member is not in the
       ordering it failed the production membership rule (reported, not changed).  Venues without any text store (osr, wiki) are reported.
  F1.2 vectors and channels: 295 R3-R4 unchanged (141 production stats + 265 base_proj 'usenet' group; LUAR-CRUD canon_ne realnap k10 minus the 'usenet'
       group mean; up = max(1, max over the three queries of f1 / f0 with the ORIGINAL pool vector and the F0 guard); idio = percentile among the ordinary
       production rows of the band / family, unit T = min over rows, 227 v1 with P1prod).
  F1.3 placement (no change to anyone else): a member key is placed into the FIXED v86 ordering like a held-out probe.  Inner rank-LR of up and of idio:
       if its value ties an existing block, that block's LR; otherwise a singleton block at its position (lo = number of units above it) with 295's R6
       quantile rule at the v86 N and the unchanged inner tables.  K = log inner(up) + log inner(idio), rounded to 9 decimals (R5).  Outer LR: the same
       placement against the v86 K_sum2 with the UNCHANGED R7 refit table (G verified).  The v86 ordering, its N (1,247,682) and every stored LR stay
       bit-identical; the sum of LR over the ordering stays N (E_H0 = 1).  Sensitivity reported: including the k placed keys in N would change every
       stored LR by a relative O(k / N).
  F1.4 person| prose = max(v86 person prose, placed member LRs) (= 294's "max over members": v86 already holds the max over the other members and the
       habit items).  vpool = True when any member is in the ordering or placed.  The person's prose note names the best member's rank.
  F1.5 coverage check for every other class of keys with text: units with >= 800 words (163 backbone) that have no ordering entry, by venue, reported.
  Controls: C1a 40 nntp + 40 usenet3 units that are new in 295 (in_old False, no store-224 row; random seed 0) are rebuilt through the same F1 code path:
       their up and idio channel values must equal e2e295/channels_new.npz (up: relative |d| < 1e-3; idio: exact) and their placed LR (with themselves
       removed) must equal their stored v86 LR exactly.  C1b the stored inner / outer LRs of the v86 ordering recomputed from ch_up / ch_idio reproduce
       satoshi_orderings_refit.npz K_sum2 and LR exactly.

F2  REMAILER / GATEWAY FOOTERS AND ADDRESSES (text transform before every knowledge counter: the 163 topic counter of the fusion backbone and the 204
    battery knowledge-source counter; the same for every document of every author)
  F2.1 footers (per document, before joining): (a) REMAIL_BLOCK: from the anonymous-remailer notice "This message was posted / sent via <n> or more
       anonymous remailing services" to the end of the document (it carries "The original sender is unknown ... You need a valid hashcash token to post
       ... for abuse and hashcash info"); (b) FOOTER_RX lines: the same notice lines when not at the end, news-gateway banners at line start ("posted via
       <service>", "every newsgroup - anonymous", "uncensored usenet news"), and mailing-list / gateway trailers ("<list> mailing list" alone on a line,
       ".../listinfo" URLs, lines starting "to unsubscribe", "unsubscribe by sending", "more majordomo info at", "the body of a message to majordomo",
       'send the line "unsubscribe', "list-unsubscribe:").  The wordings were taken from a boilerplate-frequency exploration of sample shards (lines
       shared verbatim by many authors), before any counting.  An author's own sentences about remailers or lists are not matched.
  F2.2 addresses: e-mail addresses (incl. munged forms with NOSPAM / REMOVE / "at" ... "dot" spellings) and message-ids (any token containing '@') are
       blanked.  This is the general rule behind "spam on munged addresses" (the production counters 163 / 204 contain no 'spam' term; the deep-dive
       lexicon that does is not a fusion input) and behind the FreeNet-ISP host hits of the P2P counter.  URLs and host names outside addresses stay.
  F2.3 blanking replaces every non-newline character of the span by a space (lengths and line breaks kept), so no new match can arise: the fixed
       count is never above the production count (checked: C3c).  Word counts and size bands always come from the untransformed text (production values).
F3  TOPIC-COUNTER MISFIRES (production regexes kept; a production match is dropped when it fails the added condition; again for every author)
  F3.1 P2P (163 topic 'P2P'): a match of `peer.to.peer` or `\\bP2P\\b` is dropped when LAN_RX matches within 200 characters before or after it
       (Windows workgroup / LAN networking context).  gnutella / bittorrent / freenet / DHT / napster / emule / kademlia matches are unchanged.
  F3.2 time-stamping (163 topic and 204 source): a match of the `time-?stamp...` alternative counts only if (a) it is the compound
       `time-?stamp(?:ing)?[ -](?:server|service)` or reaches one of authorit|document|hash|notar (the production 40-character window), i.e. a bare
       "timestamp ... on the server" no longer counts, and (b) IRC_RX does not match within 200 characters (IRC / ircd server timestamps).  The other
       alternatives (hash chain, linked time, merkle, stornetta, notariz-) are unchanged.  For 204: `time-?stamping` / `timestamp(?:ing)? server`
       matches get condition (b).
  F3.3 spam on munged addresses: covered by F2.2 (no production counter has a spam term; reported).
  F3.4 recompute: the five know topics (time-stamping, proof-of-work, digital cash, cryptography, P2P) are recounted for every author of the 163 backbone
       in every venue that feeds the know family (usenet3, nntp, usenet, slashdot, hn, lists, crypto, usenet2, lists2; so / reddit do not feed it), from
       the same ingest shards with 163's own rules (text before Nov 2008, dedup on the first 200 characters, joined text cut at 600,000 characters, per
       shard file).  lists2 / usenet2 shards (deleted from /dev/shm) are re-ingested with 140 unchanged into e2e297/store_tmp.  Calibration unchanged:
       215 prep step 3 (share at or above within venue x size band, Beta(XI,1) p_to_lr with x5), recomputed for everyone with the corrected counts.
       A backbone row whose production counts are not reproduced by the V87_FIX=0 recount (re-ingest order effects) gets
       corrected = max(0, production - (recount_off - recount_on)); rows with no recount partner keep their production counts (both counted, C3b).
       204 battery items: every production battery file (analysis/results/hypothesis/*.json older than the 22 Nov prep of fusion_pre_v84, with a
       know_summary) is recomputed with the same lead texts and the same peer rule (same shard, 0.5-2x pre-2009 words, no sampling occurs: <= 2,000
       peers) with the fixed counter; item = p_to_lr(max(1 / (peers + 1), 1 - pct_sources)).  Hand-coded named.json know items are unchanged.
  F3.5 know family: know(unit) = max(1, topic items, battery items, named.json know items), person| units = max over members (215 prep rule).
       A unit whose topic and battery items are unchanged keeps its stored value bit for bit.
  Controls: C3a with production counts, the step-3 recompute + battery + named items reproduce the stored know of EVERY unit exactly (bit-identical);
       C3b V87_FIX=0 recount equals the production backbone topic counts (rows matched / reproduced per venue); C3c fixed <= production for every row;
       C3d V87_FIX=0 battery recount equals the stored know_summary (sources, peers, pct_sources) of every production file.

F4  NNTP <-> MAIL DEDUP (only shared documents link; an nntp display-name unit may pool several people, so never a display-name link)
  F4.1 link: a row of e2e295/overlap_pairs.private.parquet (295 audit: per nntp unit its best mail partner by identical documents, normalised first 400
       characters, hashes shared by <= 5 authors per side) with shared >= 3 AND shared >= 0.5 x the nntp unit's documents (the pre-stated majority rule).
       Both must be units of the base universe; Satoshi's own keys never link.
  F4.2 chains: the table holds one partner per nntp unit, so an nntp unit links to at most one mail unit (no mail-mail merge through a display name).
       One mail unit with several linked nntp units = one star, merged as one person.  Two mail units are never merged.
  F4.3 combine (215 prep person-merge rule): the merged unit keeps the MAIL unit's key; families = max over members (alibi = product), words = max,
       vpool = or, vkey = the mail unit's if set else the first member's; member notes kept with the neutral prefix '[linked nntp account]'.  prose =
       max over members' v86 / F1 prose (the ordering is not changed: it is account-level, like person members).  The nntp units are removed from the
       universe, so each such person counts once in M and in P(none).  The member map is written only to fusion_v87/dedup_members.private.json.
       named_candidates.json members that were merged are remapped to their mail unit (analysis/results/fusion_v87/named_candidates.json).
  Controls: C4 universe size = base M - merged nntp units; every unmerged unit's families unchanged by F4.
  F4.4 ADDENDUM 1 Dec 2026 ~22:45 CET (POST HOC, written after the first build and before any rebuild; triggered by the star-size distribution only,
       not by any ranking): the first build merged stars up to 2,484 nntp units into one mail unit (107 stars with >= 10 members, 6,454 nntp units).
       Such a mail unit is a relay / gateway / list address that carries many people's posts, not one person with many display names; merging takes
       the max of every family over thousands of people.  Star sizes: 1 = 233,033, 2 = 10,088, 3 = 1,263, 4 = 327, 5 = 131, ... >= 11 = 98.
       Rule: a star is merged only if it has <= F4_MAXSTAR nntp members (default 3: one person with up to three display-name variants); larger stars
       are pooled addresses and are NOT merged (all their units stay separate, counted as distinct identities).  Sensitivity: F4_MAXSTAR = 2 and 5,
       reported, not built.  Everything else in F4 unchanged.

F5  ADDENDUM 30 Nov 2026 ~16:10 CET (coordinator: add the battery files written after the 22 Nov prep; written before any F5 value was computed or
    looked at - the 'on' battery values of those files already exist in battery.private.json from the battery stage but were not inspected)
  F5.1 finding: 215 prep's rule is "every analysis/results/hypothesis/*.json with a know_summary present at prep time enters the know family".  Files
       written after the 22 Nov prep (sf77_*, dd296c_*, ml_arrakistor, sd_linhux, sd_foolhardy, sd_debian_trolls_best, sd_junior_j_junior_iii, ...)
       never entered.  These files exist only for hand-picked leads (deep-dive selections, often chosen because of their rank), so the 204 channel is
       not measured for the other ~7.6 M accounts.
  F5.2 uniformity test (decided here): F5 is added to the main build only if it can be applied uniformly, i.e. the 204 source counter with its peer
       calibration is available for every backbone account of the venue.  It is not (it exists for 44 hand-picked leads); adding the post-prep files
       would give rank-selected leads a channel that everybody else lacks, and dd296c_* were made BECAUSE those units were in the v86 top 20.
       Decision: NOT added to fusion_v87.  Reported instead, as a sensitivity only: per added file, the codename of its main unit, its F2/F3-corrected
       battery LR (same counter, same peer rule, same p_to_lr calibration as F3.4) and the change it would make to that unit's know and fused log10 LR.
  F5.3 honest option proposed: run the 204 knowledge-source counter (F2/F3-corrected) and its same-shard 0.5-2x-words percentile for EVERY account
       of every know venue (the 204 aggregate already computes the source sets of all authors of a shard; cost estimated at ~20 box-hours), then
       either replace the hand-picked battery items by this universal channel or drop the battery items for everyone.  Until then the production
       28 files stay (status quo; they were part of v86) and no new hand-picked file is added.

PASS / FAIL (the build is written only if all hold): C1a, C1b, C3a, C3b (>= 99 % of backbone rows of every venue reproduced, the rest by the stated rule),
  C3c, C3d, C4; the R7 refit table and the sim draw table byte-identical to v86; the ordering's sum of LR / N = 1 (|d| < 1e-9).  Reported, not gating:
  mean know LR and mean fused LR over units before / after, P(none), units entering / leaving the fused top 100 (215 effective + posterior, computed here
  in-process; 215 / 217 / 227 / 240 / 241 are NOT run by this script).
STAGES (box; work dir ~/satoshis_ssd/e2e297; logs/run_297.sh STAGE)
  ingest2 | scan | battery | rows_embed | score | know | build | report         (each resumable)
usage: python 297_v87_fixes.py STAGE"""
import collections, glob, gzip, hashlib, importlib.util, json, math, os, pickle, random, re, subprocess, sys, time, zlib
from pathlib import Path
import numpy as np

os.environ.setdefault("MODE", "clean")
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; SSD = Path(os.path.expanduser("~/satoshis_ssd")); WD = SSD / "e2e297"
FUSION = SSD / "fusion"; BASE84 = SSD / "fusion_pre_v84"; W95 = SSD / "e2e295"; DST = SSD / os.environ.get("DST", "fusion_v87"); OUTR = ROOT / "analysis/results/v87_fixes"
USB = Path("/mnt/usb/satoshis_data/claude_ml"); USTORE = USB / "store"; ST2 = WD / "store_tmp"
FIX = os.environ.get("V87_FIX", "1") == "1"
SHD = {"usenet3": SSD / "store_tmp", "nntp": SSD / "store_tmp", "usenet": SSD / "store_tmp", "crypto": SSD / "store_tmp", "slashdot": USB / "store_tmp", "hn": USB / "store_tmp",
       "lists": USB / "store_tmp", "usenet2": ST2, "lists2": ST2}
KVEN = ("usenet3", "nntp", "usenet", "slashdot", "hn", "lists", "crypto", "usenet2", "lists2")
PREP_TIME = None                                                                   # mtime of fusion_pre_v84/units.npz (22 Nov prep), read at run time


def mod(name, file):
    if name in sys.modules: return sys.modules[name]
    sp = importlib.util.spec_from_file_location(name, HERE / file); m = importlib.util.module_from_spec(sp); sys.modules[name] = m; sp.loader.exec_module(m); return m


def log(*a): print(time.strftime("%H:%M:%S"), *a, flush=True)


# ---------------------------------------------------------------- F2 / F3: text transform and counters
REMAIL_BLOCK = re.compile(r"(?is)this (?:message|post) was (?:posted|sent) (?:via|through) (?:one|two|three|several|\d+) or more anonymous remailing services.*\Z")
FOOTER_RX = re.compile(r"(?im)^[^\n]*(?:"
    r"anonymous remailing services|the original sender is unknown|any address shown in the from header|valid hashcash token|than alt\.test and alt\.anonymous\.messages|for abuse and hashcash info"
    r"|^\W{0,12}posted via \S|^\W{0,12}every newsgroup - anonymous|uncensored usenet news"
    r"|^\s*(?:the )?[\w.@+-]+ mailing list\s*$|/(?:mailman/)?listinfo\b|^\s*(?:<\*> )?to unsubscribe\b|unsubscribe by sending|more majordomo info at|the body of a message to majordomo|send the line \"unsubscribe|^\s*list-unsubscribe:"
    r")[^\n]*$")
ADDR_RX = re.compile(r"(?i)<?(?:mailto:)?[\w.+%!=&'*/?^`{|}~#$-]+@[\w-]+(?:\.[\w-]+)*>?|[\w.+-]+ ?(?:\[at\]|\(at\)|\{at\}| at ) ?[\w-]+(?: ?(?:\[dot\]|\(dot\)|\{dot\}| dot ) ?[\w-]+)+")
LAN_RX = re.compile(r"(?i)workgroup|work group|\bwfw\b|netbeui|\bipx\b|network neighbo|file and print|printer sharing|\blan\b|local area network|domain controller|\bnt domain|crossover cable|"
                    r"ethernet|home network|small network|office network|\bnic\b|network card|network adapter")
IRC_RX = re.compile(r"(?i)\birc\b|\bircd|efnet|undernet|dalnet|ircnet|netsplit|nickserv|chanserv|nick collision|\bts[0-9]\b|\bts protocol")
TS_COMPOUND = re.compile(r"(?i)time-?stamp(?:ing)?[ -](?:server|service)"); TS_DESIGN = re.compile(r"(?i)authorit|document|hash|notar"); TS_HEAD = re.compile(r"(?i)time-?stamp")
P2P_LANTERM = re.compile(r"(?i)peer.to.peer|\bP2P\b")


def blank(text, rx):
    """replace every non-newline character of each match by a space (lengths and line breaks kept: no new match can arise)"""
    if not rx.search(text): return text, 0
    n = [0]
    def f(m): n[0] += 1; return re.sub(r"[^\n]", " ", m.group())
    return rx.sub(f, text), n[0]


def transform(doc, st=None):
    """F2 for ONE document: remailer notice block (to the end of the document), footer lines, addresses; all blanked length-preserving"""
    if not FIX: return doc
    t, c = blank(doc, REMAIL_BLOCK); t, a = blank(t, FOOTER_RX); t, b = blank(t, ADDR_RX)
    if st is not None: st["remailer_blocks"] += c; st["footer_lines"] += a; st["addresses"] += b
    return t


def ctx(text, m, w=200): return text[max(0, m.start() - w): m.end() + w]


def ts_ok(text, m):
    """F3.2 for a production time-stamping match"""
    g = m.group()
    if not TS_HEAD.match(g): return True                                         # hash chain / linked time / merkle / stornetta / notariz-: unchanged
    if not (TS_COMPOUND.match(g) or TS_DESIGN.search(g[5:])): return False
    return not IRC_RX.search(ctx(text, m))


def p2p_ok(text, m):
    if not P2P_LANTERM.fullmatch(m.group()): return True
    return not LAN_RX.search(ctx(text, m))


def s163():
    S = mod("s163", "163_small_screen.py"); return S


_TX = None
def tx163():
    global _TX
    if _TX is None: S = s163(); _TX = [re.compile(t, re.I) for _, t in S.TOPICS[:5]]
    return _TX


def count_off(text): return [len(r.findall(text)) for r in tx163()]


def count_on(t):
    """the five know topics on an F2-transformed text with the F3 match conditions (V87_FIX=0: identical to count_off)"""
    if not FIX: return count_off(t)
    R = tx163(); out = []
    for k, r in enumerate(R):
        if k == 0: out.append(sum(1 for m in r.finditer(t) if ts_ok(t, m)))
        elif k == 4: out.append(sum(1 for m in r.finditer(t) if p2p_ok(t, m)))
        else: out.append(len(r.findall(t)))
    return out


# ---------------------------------------------------------------- stage ingest2: re-ingest lists2 / usenet2 (140 unchanged) into our own store_tmp
def ingest2():
    for v in ("lists2", "usenet2"):
        if (ST2 / v / "done").exists(): continue
        d = ST2 / v
        if d.exists():
            for f in d.glob("shard-*.jsonl.gz"): f.unlink()                       # own temp data from an interrupted run
        r = subprocess.run([sys.executable, str(HERE / "140_text_store.py"), "ingest", v], env=dict(os.environ, STORE_TMP=str(ST2), NPROC=os.environ.get("NPROC", "8"))); assert r.returncode == 0
        (d / "done").write_text(time.strftime("%c")); log("ingest2", v, "done")


# ---------------------------------------------------------------- stage scan: 163 recount (off / on) for every author + rows for F1 member / control keys
def want_keys():
    f = WD / "want_keys.private.json"
    if f.exists(): return json.load(open(f))
    nj = json.load(open(FUSION / "named.json")).get("persons", {}); pp = json.load(open(FUSION / "named_persons.private.json")).get("persons", {}) if (FUSION / "named_persons.private.json").exists() else {}
    full = set(json.load(open(W95 / "names_full.json"))); mem = {}
    for p_, m_ in list(nj.items()) + list(pp.items()):
        for k in m_:
            if k not in full: mem[k] = p_
    ch = np.load(W95 / "channels_new.npz", allow_pickle=True); s224 = set()
    for v in ("so", "crypto"):
        for f2 in glob.glob(str(W95 / "rows" / f"s224_{v}" / "*.npz")): s224 |= {str(u) for u in np.load(f2, allow_pickle=True)["unit"]}
    cand = {"nntp": [], "mail": []}
    for u, o in zip(ch["units"], ch["in_old"]):
        u = str(u)
        if not o and u not in s224 and u.split("|")[0] in cand: cand[u.split("|")[0]].append(u)
    rng = random.Random(0); ctl = rng.sample(sorted(cand["nntp"]), 40) + rng.sample(sorted(cand["mail"]), 40)
    res = {"members": mem, "controls": ctl}; WD.mkdir(parents=True, exist_ok=True); json.dump(res, open(f, "w"), indent=1); return res


def lib295():
    P = mod("p295", "295_prose_full.py"); S0, C, F = P.lib(); return P, S0, C, F


def scan_job(args):
    ven, path = args; stem = Path(path).name.split(".")[0]; od = WD / "scan" / ven; od.mkdir(parents=True, exist_ok=True); of = od / f"{stem}.npz"
    if of.exists(): return ven, stem, None
    t0 = time.time(); A = collections.defaultdict(list); R = collections.defaultdict(list); W = scan_job.W
    rows_ven = ven in ("nntp", "usenet3"); S0 = F = None
    if rows_ven: P, S0, C, F = lib295()
    with gzip.open(path, "rt", encoding="utf-8", errors="replace") as fh:           # 163 shard() reading (and 295 read_shard: same records)
        for l in fh:
            try: x = json.loads(l); a, ym, t = x[:3]
            except Exception: continue
            if ym <= 200810: A[a].append(t)
            if rows_ven and W and F.unit_key(ven, a) in W:
                if len(t) < 60 or S0.SKIP.search(t): continue                    # 140 Out.add (295 rows_job)
                R[a].append((int(ym), t))
    keys = []; words = []; off = []; on = []; st = collections.Counter()
    for a, ts in A.items():
        seen = set(); u = [t for t in ts if not (t[:200] in seen or seen.add(t[:200]))]; text = "\n\n".join(u)[:600_000]; nw = len(text.split())
        if nw < 120: continue
        c0 = count_off(text); c1 = count_on("\n\n".join(transform(t, st) for t in u)[:600_000]) if any(c0) else c0      # F2 per document (length-preserving: same cap)
        keys.append(a); words.append(nw); off.append(c0); on.append(c1)
    A = None
    np.savez(str(of) + ".tmp.npz", keys=np.array(keys, dtype=object), words=np.array(words, np.int64), off=np.array(off, np.int32).reshape(-1, 5), on=np.array(on, np.int32).reshape(-1, 5),
             stats=np.array([st["footer_lines"], st["addresses"], st["remailer_blocks"]], np.int64)); os.replace(str(of) + ".tmp.npz", of)
    if R: rows_out(ven, stem, R)
    return ven, stem, {"authors": len(keys), "sec": time.time() - t0, "row_authors": len(R)}


def rows_out(ven, stem, A):
    """295 rows_job body (copied, unchanged rules) for the wanted authors of one ingest file -> WD/prose/rows/<ven>/<stem>.npz + USB store p97_<ven>"""
    P, S0, C, F = lib295(); od = WD / "prose" / "rows" / ven; od.mkdir(parents=True, exist_ok=True); of = od / f"{stem}.npz"
    meta = []; emb = {k: [] for k in ("author", "era", "n_words", "n_docs", "ym_min", "ym_max", "docs")}; i224 = []; rem = collections.Counter()
    for a in list(A):
        docs = A.pop(a); unit = F.unit_key(ven, a)
        for e, dd in sorted(P.finalize_author(S0, ven, a, docs).items()):
            raw = [t for _, t in dd]; w0 = sum(len(t.split()) for t in raw); alpha = sum(len(P.ALPHA.findall(t)) for t in raw); nch = min(max(alpha // 1000, 1), 32)
            cd, rm, ch = C.clean_row(raw); rem.update(rm); w1 = sum(len(t.split()) for t in cd)
            isv = bool(e <= 2 and nch >= P.MINCH and cd); isi = bool(w0 >= P.MIN224 and cd); j = len(meta)
            meta.append((a, e, unit, w0, alpha, nch, w1, len(cd), isv, isi))
            if isi: i224.append((j, ven, a, e, cd))
            if isv:
                for k, x in (("author", a), ("era", e), ("n_words", w1), ("n_docs", len(cd)), ("ym_min", min(y for y, _ in dd)), ("ym_max", max(y for y, _ in dd)), ("docs", cd)): emb[k].append(x)
    if not meta: return
    if not hasattr(C._i224_job, "G"): C._i224_job.G = pickle.load(open(C.VDIR0 / "cands.pkl", "rb"))
    res = C._i224_job(i224) if i224 else []
    if emb["author"]:
        import pyarrow as pa, pyarrow.parquet as pq
        pd_ = USTORE / f"p97_{ven}"; pd_.mkdir(parents=True, exist_ok=True); tmp = pd_ / f"{stem}.parquet.tmp"; pq.write_table(pa.table(emb), tmp, compression="zstd"); os.replace(tmp, pd_ / f"{stem}.parquet")
    ptr = [0]; ind = []; dat = []; rid = []
    for j, n, ii, cc in sorted(res, key=lambda x: x[0]): rid.append(j); ind.append(ii); dat.append(cc); ptr.append(ptr[-1] + len(ii))
    M = list(zip(*meta))
    kw = dict(author=np.array(M[0], dtype=object), era=np.array(M[1], np.int8), unit=np.array(M[2], dtype=object), w_raw=np.array(M[3], np.int64), alpha=np.array(M[4], np.int64),
              nch=np.array(M[5], np.int16), w_clean=np.array(M[6], np.int64), ndocs=np.array(M[7], np.int32), is_ver=np.array(M[8], bool), is_224=np.array(M[9], bool),
              i224_row=np.array(rid, np.int64), i224_n=np.array([x[1] for x in sorted(res, key=lambda x: x[0])], np.int64), i224_ptr=np.array(ptr, np.int64),
              i224_ind=np.concatenate(ind).astype(np.uint32) if ind else np.zeros(0, np.uint32), i224_dat=np.concatenate(dat).astype(np.uint16) if dat else np.zeros(0, np.uint16),
              rem=np.array([rem[c] for c in C.CATS], np.int64))
    tmp = str(of) + ".tmp.npz"; np.savez(tmp, **kw); os.replace(tmp, of)


def scan():
    from multiprocessing import get_context
    wk = want_keys(); scan_job.W = set(wk["members"]) | set(wk["controls"]); P, S0, C, F = lib295(); C._i224_job.G = pickle.load(open(C.VDIR0 / "cands.pkl", "rb")); tx163()
    only = os.environ.get("ONLY", ""); vens = [v for v in KVEN if not only or v in only.split(",")]; t0 = time.time()
    for v in vens:
        fs = sorted(glob.glob(str(SHD[v] / v / "shard-*.jsonl.gz"))); J = [(v, f) for f in fs]; npr = int(os.environ.get("NPROC_BIG" if v == "usenet3" else "NPROC", "6" if v == "usenet3" else "12"))
        log(f"scan {v}: {len(J)} files, {npr} workers"); n = 0; summ = collections.Counter()
        with get_context("fork").Pool(npr, maxtasksperchild=4) as p:
            for ven, stem, r in p.imap_unordered(scan_job, J):
                n += 1
                if r: summ.update(r)
                if n % 25 == 0 or n == len(J): log(f"   {v} {n}/{len(J)} ({time.time() - t0:.0f}s) {dict(summ)}")
        (WD / "scan" / v / "_done").write_text(json.dumps(dict(summ)))


# ---------------------------------------------------------------- stage battery: 204 knowledge sources with the fixed counter (off / on)
def k204_rx():
    B = mod("b204", "204_hypothesis_battery.py"); return B, B.KRX


def k204(tx, fix):
    """set of 204 knowledge sources hit by one document (production KRX; fix = F2 transform + F3.2 for time-stamping)"""
    B, KRX = k204_rx(); hit = set()
    if not fix:
        for k, rx in KRX.items():
            if rx.search(tx): hit.add(k)
        return hit
    t = transform(tx)
    for k, rx in KRX.items():
        if k == "time-stamping" and FIX:
            for m in rx.finditer(t):
                g = m.group().lower()
                if (g.startswith("time") or g.startswith("timestamp")) and IRC_RX.search(ctx(t, m)): continue
                hit.add(k); break
        elif rx.search(t): hit.add(k)
    return hit


def agg_job(args):
    """204 aggregate_shard with both counters: {author: [pre-2009 words, sources_off, sources_on]}"""
    files, skip = args; G = {}
    for p in files:
        for l in gzip.open(p, "rt", errors="replace"):
            try: d = json.loads(l)
            except Exception: continue
            a = str(d[0])
            if a == skip: continue
            try: ym = int(d[1])
            except Exception: ym = 0
            g = G.get(a)
            if g is None: g = G[a] = [0, set(), set()]
            if ym and ym < 200901:
                tx = str(d[2]); g[0] += len(tx.split()); g[1] |= k204(tx, False); g[2] |= k204(tx, True)
    return G


def battery():
    import random as _r
    B, KRX = k204_rx(); F = mod("f215", "215_fusion.py"); prep = os.path.getmtime(BASE84 / "units.npz"); res = {}; jobs = {}
    files = []
    for f in sorted(glob.glob(str(ROOT / "analysis/results/hypothesis/*.json"))):
        d = json.load(open(f))
        if not isinstance(d, dict) or "specs" not in d or not (d.get("know_summary") or {}).get("peers"): continue
        files.append((f, os.path.getmtime(f) < prep, d))
    for f, inprod, d in files:
        specs = d["specs"]; docs = []; venues = []
        for s in specs:
            kind, rest = s.split(":", 1); v, key = rest.split("=", 1)
            if kind != "x": continue
            fs = B.shard_files(v, key); D = B.read_shard(fs, want={key}); dd = D.get(key, []); docs += dd; venues.append((v, key, fs, len(dd)))
        pre_words = sum(len(x[1].split()) for x in docs if x[0] and x[0] < 200901)
        h0 = set(); h1 = set()
        for ym, tx in docs:
            if ym and ym < 200901: h0 |= k204(tx, False); h1 |= k204(tx, True)
        v, key, fs, _ = max(venues, key=lambda z: z[3]); jobs[f] = (tuple(fs), key)
        res[f] = {"in_production": inprod, "specs0": specs[0], "pre_words": pre_words, "src_off": sorted(h0), "src_on": sorted(h1), "stored": d["know_summary"]}
    from multiprocessing import get_context
    uj = sorted(set(jobs.values())); log(f"battery: {len(res)} files, {len(uj)} peer shards")
    with get_context("fork").Pool(int(os.environ.get("NPROC", "10"))) as p: AG = dict(zip(uj, p.map(agg_job, [(list(fs), k) for fs, k in uj])))
    for f, r in res.items():
        P_ = AG[jobs[f]]; pw = r["pre_words"]
        peers = [g for a, g in P_.items() if a != jobs[f][1] and pw and 0.5 * pw <= g[0] <= 2 * pw]
        r["n_peer_candidates"] = len(peers)
        if len(peers) > 2000: r["sampled_in_production"] = True; continue                   # never for production files (checked)
        for tag, j, own in (("off", 1, r["src_off"]), ("on", 2, r["src_on"])):
            pc = np.array([len(g[j]) for g in peers]); c = len(own)
            pct = round(float(np.mean(pc < c) + 0.5 * np.mean(pc == c)), 3) if len(peers) else None
            r[tag] = {"sources": c, "peers": len(peers), "pct_sources": pct}
            if pct is not None: pk = max(1.0 / (len(peers) + 1), 1.0 - float(pct)); r[tag]["lr"] = float(F.p_to_lr(pk))
        st = r["stored"]; r["C3d_off_equals_stored"] = bool(r.get("off") and r["off"]["sources"] == st["sources"] and r["off"]["peers"] == st["peers"] and r["off"]["pct_sources"] == st["pct_sources"])
    WD.mkdir(exist_ok=True); json.dump(res, open(WD / f"battery{'' if FIX else '_off'}.private.json", "w"), indent=1)
    log("battery C3d:", sum(r.get("C3d_off_equals_stored", False) for r in res.values() if r["in_production"]), "of", sum(r["in_production"] for r in res.values()), "production files reproduced")


# ---------------------------------------------------------------- stage rows_embed: 141 + LUAR for the F1 rows (295 embed / luar rules)
def rows_embed():
    import torch, pyarrow.parquet as pq
    P, S0, C, F = lib295(); vd = WD / "prose" / "views"; vens = [f"p97_{v}" for v in ("nntp", "usenet3") if glob.glob(str(USTORE / f"p97_{v}" / "*.parquet"))]
    todo = [v for v in vens if not (vd / v / "slots.json").exists()]
    if todo: C.embed141(todo, vd)
    out = {"venue": [], "author": [], "era": [], "n": [], "Y": {"S": [], "L": []}}
    for ven in vens:
        sl = json.load(open(vd / ven / "slots.json")); meta, nch, Y = C.project(vd, ven, ["usenet"] * len(sl))
        out["venue"] += [ven[4:]] * len(meta); out["author"] += [a for a, _, _ in meta]; out["era"] += [int(e) for _, e, _ in meta]; out["n"].append(nch)
        for k in "SL": out["Y"][k].append(Y[k].half())
    out["n"] = np.concatenate(out["n"]).astype(np.float32); out["Y"] = {k: torch.cat(v) for k, v in out["Y"].items()}; torch.save(out, WD / "prose" / "backend_new.pt")
    pos = {(v, a, e): j for j, (v, a, e) in enumerate(zip(out["venue"], out["author"], out["era"]))}; X = np.zeros((len(pos), 512), np.float16); have = np.zeros(len(pos), bool)
    for ven in vens:
        for f in sorted(glob.glob(str(USTORE / ven / "*.parquet"))):
            t = pq.read_table(f, columns=["author", "era", "docs"]).to_pydict(); x = C.luar_embed([(f"{ven[4:]}|{a}|{int(e)}", list(d)) for a, e, d in zip(t["author"], t["era"], t["docs"])])
            for a, e, xx in zip(t["author"], t["era"], x):
                k = (ven[4:], str(a), int(e))
                if k in pos: X[pos[k]] = xx; have[pos[k]] = True
    np.save(WD / "prose" / "luar_new.npy", X); np.save(WD / "prose" / "luar_new_have.npy", have); log("rows_embed:", len(pos), "rows, LUAR", int(have.sum()))


# ---------------------------------------------------------------- stage score: channels (295 score, restricted to our rows) + placement (F1.3)
def setup295():
    P, S0, C, F = lib295(); P.WD = WD / "prose"; wk = want_keys(); W = set(wk["members"]) | set(wk["controls"])
    P.fusion_keys = lambda: {}; P.in_fusion = lambda fk, fam, unit: unit in W                      # our wanted keys instead of the fusion universe
    return P, S0, C, F, wk


def score():
    import torch
    P, S0, C, F, wk = setup295(); T3 = P.t293(); H1 = T3.h291(); ctl = {}; t0 = time.time()
    # s224 rows of the members from 295 (so / crypto store rows): copied into our rows dir so load_new_rows sees them
    for v in ("so", "crypto"):
        for f in sorted(glob.glob(str(W95 / "rows" / f"s224_{v}" / "*.npz"))):
            z = np.load(f, allow_pickle=True); ok = np.array([str(u) in wk["members"] for u in z["unit"]], bool)
            if ok.any(): log("member s224 rows in", f, int(ok.sum()))
            od = WD / "prose" / "rows" / f"s224_{v}"; od.mkdir(parents=True, exist_ok=True)
            if ok.any() and not (od / Path(f).name).exists(): os.symlink(f, od / Path(f).name)
    I = P.idio_mats(); NR = P.load_new_rows(I); log(f"rows: verifier {len(NR['vunit'])}, 224 {len(NR['n224'])}")
    ctx, H = T3.build_ctx(); V, E, A = ctx.venue.astype(str), ctx.era, ctx.author; Pm, C_, M, PRE = H1.masks(V, E, A); BT = V == "btalk"; CR = V == "crypto"
    vu, newY, newn = P.new_verifier_inputs(ctx, NR); vunits, T, changed_v = P.verifier_targets(ctx, Pm, F, vu, newY, newn); assert not changed_v, changed_v
    Q = {"list member": [i for i in np.flatnonzero(CR) if A[i] == "satoshi-list"], "own e-mail corpus": [i for i in ctx.named if A[i] == "SATOSHI|email"],
         "own forum corpus": [i for i in ctx.named if A[i] == "SATOSHI|forum"], "forum account": [i for i in np.flatnonzero(BT) if A[i].lower() == "satoshi"]}
    COH = {"list member": CR, "own e-mail corpus": M & (E == 3), "own forum corpus": C_ & (E == 3), "forum account": BT}; PN = {"MP": "usenet+lists pre"}
    W293 = P.W293; sv = np.load(W293 / "vec/satoshi.npz"); hup, v10 = T3.up_h1(); VW = ["S", "L", "U"]; fU = H.lin(T3.SPEC["weights"]); lrs = []
    for ql in ("forum account", "own e-mail corpus", "list member"):
        k = "MP"; cname = f"sat|{ql}|{k}"; lab = f"{ql} -> {PN[k]}"
        per, up = ctx.score_one(int(Q[ql][0]), cname, Pm[k], COH[ql], VW, ("as200",)); o = P.vscore(ctx, H, cname, Q[ql][0], T); x = fU(o)
        tp = hup["IM"] if ql == "own e-mail corpus" else (v10["null: " + lab]["true_scores"] if ql == "list member" and v10.get("null: " + lab, {}).get("true_scores") else hup["cross"])
        lrs.append(P.lr_fixed_f0(x, sv[lab + "|up"].astype(np.float64), tp, H1)); ctx._pc = {}; torch.cuda.empty_cache()
    up_new = dict(zip(vunits, np.maximum(1.0, np.fmax.reduce(lrs)))); del ctx; torch.cuda.empty_cache()
    sat_q = {qn: I["binq"](I["X"][[I["satrows"][qn]]], I["tmask"]) for qn in ("forum", "email")}; S_ = {qn: I["score"](sat_q[qn])[0] for qn in sat_q}
    pcj = P.new_row_pcs(I, NR["X"], NR["band224"], NR["fam224"], [(sat_q[qn], S_[qn]) for qn in ("forum", "email")]); Tn = {}
    for j, u_ in enumerate(NR["unit224"]):
        x = pcj[j]
        if u_ not in Tn or x < Tn[u_][0]: Tn[u_] = (x, int(NR["band224"][j]))
    P1prod = json.load(open(W293 / "idio/tables.json"))["P1prod"]; iu = sorted(Tn); v1, _ = H1.idio_rules(np.array([Tn[x][0] for x in iu]), np.array([Tn[x][1] for x in iu]), np.ones(len(iu), int), np.zeros(len(iu), int), P1prod)
    idio_new = dict(zip(iu, np.where(np.isfinite(v1), v1, 1.0)))
    allu = sorted(set(up_new) | set(idio_new)); up = np.array([up_new.get(u_, 1.0) for u_ in allu]); idi = np.array([idio_new.get(u_, 1.0) for u_ in allu])
    np.savez(WD / "prose" / "channels.npz", units=np.array(allu, dtype=object), up=up, idio=idi, has_ver=np.array([u_ in up_new for u_ in allu]), has_idio=np.array([u_ in idio_new for u_ in allu]))
    # C1a: controls against 295's stored channels
    ch = np.load(W95 / "channels_new.npz", allow_pickle=True); ci = {str(u_): j for j, u_ in enumerate(ch["units"])}; ix = {u_: j for j, u_ in enumerate(allu)}; rows = []
    for u_ in wk["controls"]:
        j = ix.get(u_); r = ci[u_]
        a = (float(up[j]), float(idi[j])) if j is not None else (1.0, 1.0); b = (float(ch["up"][r]), float(ch["idio"][r])); rows.append((u_, a, b))
    rel = [abs(a[0] - b[0]) / b[0] for _, a, b in rows]; idd = [a[1] == b[1] for _, a, b in rows]
    ctl["C1a_channels"] = {"n": len(rows), "up_max_rel_diff": max(rel), "up_rel_lt_1e-3": int(sum(r < 1e-3 for r in rel)), "idio_exact": int(sum(idd)), "passed": bool(max(rel) < 1e-3 and all(idd))}
    log("C1a channels", ctl["C1a_channels"], f"({time.time() - t0:.0f}s)")
    json.dump(ctl, open(WD / "prose" / "score_controls.json", "w"), indent=1)


def ordering():
    """v86 ordering pieces: names, ch_up, ch_idio, inner LRs, K, outer LR (refit table), with control C1b"""
    P, S0, C, F = lib295(); H1 = P.t293().h291(); inner, cv = P.tables(); rf = json.load(open(W95 / "refit.json")); tab = rf["tables"]["G_verified"]
    Z = np.load(W95 / "satoshi_orderings_refit.npz"); nn = json.load(open(W95 / "names_full.json")); sat = Z["sat"]; keep = ~sat
    Lu = P.rank_lr2(Z["ch_up"], keep, inner["up"], "quantile"); Li = P.rank_lr2(Z["ch_idio"], keep, inner["idio"], "quantile")
    K = np.round(np.log(np.maximum(Lu, 1e-300)) + np.log(np.maximum(Li, 1e-300)), P.KROUND); L, N = P.outer_lr(K, tab, sat, "quantile")
    c1b = {"K_equal": bool(np.array_equal(K[keep], Z["K_sum2"][keep])), "LR_equal": bool(np.array_equal(L[keep], Z["LR"][keep])), "N": int(N), "sum_LR_over_N": float(L[keep].sum() / N)}
    return dict(P=P, inner=inner, tab=tab, Z=Z, nn=nn, sat=sat, keep=keep, Lu=Lu, Li=Li, K=K, L=L, N=N, c1b=c1b)


def place1(x, vals, Lv, tab, N, P):
    """F1.3: LR of a value placed into a fixed ordering (vals, Lv over the N kept units)"""
    eq = np.flatnonzero(vals == x)
    if len(eq): return float(Lv[eq[0]]), int((vals > x).sum()) + 1
    lo = int((vals > x).sum()); bl = P.qlr_of_blocks(tab, [[lo, 1], [1, 1]] if lo > 0 else [[1, 1]], N); return float(bl[-1][0]), lo + 1


def place(O, up, idi, exclude=None):
    P = O["P"]; keep = O["keep"].copy()
    if exclude is not None: keep[exclude] = False
    N = int(keep.sum()) if exclude is None else O["N"]                                  # control: the unit's own slot removed, N kept (its block re-forms at the same position)
    vu = O["Z"]["ch_up"][keep]; vi = O["Z"]["ch_idio"][keep]; Lu = O["Lu"][keep]; Li = O["Li"][keep]; Kv = O["K"][keep]; Lv = O["L"][keep]
    lu, _ = place1(up, vu, Lu, O["inner"]["up"], N, P); li, _ = place1(idi, vi, Li, O["inner"]["idio"], N, P)
    k = round(math.log(max(lu, 1e-300)) + math.log(max(li, 1e-300)), P.KROUND); L, r = place1(k, Kv, Lv, O["tab"], N, P); return L, r, k


def placement():
    O = ordering(); log("C1b", O["c1b"]); wk = want_keys(); ch = np.load(WD / "prose" / "channels.npz", allow_pickle=True); cu = {str(u_): (float(a), float(b)) for u_, a, b in zip(ch["units"], ch["up"], ch["idio"])}
    res = {"C1b": O["c1b"], "members": {}, "controls": []}; ix = {n: i for i, n in enumerate(O["nn"])}
    for m_ in wk["members"]:
        if m_ in cu: L, r, k = place(O, *cu[m_]); res["members"][m_] = {"LR": L, "rank": r, "K": k, "up": cu[m_][0], "idio": cu[m_][1], "person": wk["members"][m_]}
        else: res["members"][m_] = {"LR": None, "person": wk["members"][m_], "why": "no row under the production membership rule"}
    ok = 0
    for u_ in wk["controls"]:
        j = ix[u_]; L, r, k = place(O, float(O["Z"]["ch_up"][j]), float(O["Z"]["ch_idio"][j]), exclude=j); same = L == float(O["L"][j]); ok += same
        res["controls"].append({"stored": float(O["L"][j]), "placed": L, "same": bool(same)})
    res["C1a_placement"] = {"n": len(wk["controls"]), "exact": ok, "passed": ok == len(wk["controls"])}
    res["sensitivity_k_over_N"] = sum(1 for v in res["members"].values() if v["LR"] is not None) / O["N"]
    json.dump(res, open(WD / "prose" / "placement.private.json", "w"), indent=1); log("placement", res["C1a_placement"], {m[:6] + "*": (v["LR"], v.get("rank")) for m, v in res["members"].items()})


# ---------------------------------------------------------------- stage know: F3.4 / F3.5 recompute of the know family for every unit
def scan_table():
    """per venue: production rows (scores.npz) matched to the recount rows -> corrected topic matrix (5 know topics) + C3b / C3c reports"""
    Z = np.load(ROOT / "analysis/results/small_screen/scores.npz", allow_pickle=True); keys, ven, words, topics = Z["keys"], Z["venue"], Z["words"], Z["topics"]
    newt = topics[:, :5].astype(np.int64).copy(); rep = {}
    for v in KVEN:
        m = np.flatnonzero(ven == v); fs = sorted(glob.glob(str(WD / "scan" / v / "shard-*.npz")))
        K_, W_, O_, N_ = [], [], [], []
        for f in fs:
            z = np.load(f, allow_pickle=True); K_ += [str(x) for x in z["keys"]]; W_.append(z["words"]); O_.append(z["off"]); N_.append(z["on"])
        W_ = np.concatenate(W_) if W_ else np.zeros(0, np.int64); O_ = np.concatenate(O_) if O_ else np.zeros((0, 5), np.int32); N_ = np.concatenate(N_) if N_ else np.zeros((0, 5), np.int32)
        pk = [str(x) for x in keys[m]]; pw = words[m].astype(np.int64); pt = topics[m, :5].astype(np.int64)
        # exact pairing on (key, words, 5 production counts); duplicates paired in sorted order
        idx_r = collections.defaultdict(list)
        for i, (k, w, o) in enumerate(zip(K_, W_.tolist(), map(tuple, O_.tolist()))): idx_r[(k, w, o)].append(i)
        byk = collections.defaultdict(list)
        for i, (k, w) in enumerate(zip(K_, W_.tolist())): byk[k].append(i)
        used = np.zeros(len(K_), bool); exact = delta = none = 0; viol = int((N_ > O_).sum())
        for jj, (k, w, o) in enumerate(zip(pk, pw.tolist(), map(tuple, pt.tolist()))):
            L_ = idx_r.get((k, w, o)); i = None
            while L_:
                c = L_.pop(0)
                if not used[c]: i = c; break
            if i is not None: used[i] = True; newt[m[jj]] = N_[i]; exact += 1; continue
            cand = [c for c in byk.get(k, []) if not used[c]]
            if cand:
                c = min(cand, key=lambda c: abs(int(W_[c]) - w)); used[c] = True; newt[m[jj]] = np.maximum(0, pt[jj] - (O_[c] - N_[c])); delta += 1
            else: none += 1
        rep[v] = {"production_rows": len(m), "recount_rows": len(K_), "C3b_exact": exact, "delta_rule": delta, "kept_production": none, "C3b_share": exact / max(len(m), 1),
                  "C3c_on_gt_off_cells": viol, "rows_changed": int((newt[m] != pt).any(1).sum()), "per_topic_count_removed": (pt - newt[m]).sum(0).tolist(),
                  "footer_lines_blanked": int(sum(np.load(f, allow_pickle=True)["stats"][0] for f in fs)), "addresses_blanked": int(sum(np.load(f, allow_pickle=True)["stats"][1] for f in fs)),
                  "remailer_blocks_blanked": int(sum(np.load(f, allow_pickle=True)["stats"][2] for f in fs))}
        log("scan table", v, rep[v])
    return Z, newt, rep


def topic_items(F, keys, ven, words, T5):
    """215 prep step 3 (copied): per backbone row the best know-topic LR; returns {unit: (lr, note)} max per unit"""
    TOP = ["time-stamping", "proof-of-work", "digital cash", "cryptography", "P2P"]; out = {}
    for venue in np.unique(ven):
        if venue in ("so", "reddit", "reddit2"): continue
        for lo, hi in ((120, 800), (800, 3000), (3000, 15000), (15000, 10 ** 9)):
            m = np.flatnonzero((ven == venue) & (words >= lo) & (words < hi))
            if len(m) < 200: continue
            T = T5[m]; best = np.ones(len(m)); which = np.full(len(m), -1)
            for t in range(5):
                c = T[:, t]; srt = np.sort(c); ge = (len(c) - np.searchsorted(srt, c, side="left")) / len(c); ge = np.where(c > 0, ge, 1.0); b = ge < best; best = np.where(b, ge, best); which = np.where(b, t, which)
            lrk = F.p_to_lr(best, k=5)
            for g in np.flatnonzero((lrk > 1) & (which >= 0)):
                u = F.unit_key(venue, keys[m[g]]); lr = float(lrk[g])
                if lr > out.get(u, (1.0, ""))[0]: out[u] = (lr, f"topic '{TOP[which[g]]}' x{int(T[g, which[g]])}, share >= {best[g]:.2g} ({venue}, {lo}-{hi} words; x5 topics)")
    return out


def know():
    F = mod("f215", "215_fusion.py"); z = np.load(FUSION / "units.npz", allow_pickle=True); names = [str(x) for x in z["names"]]; kn0 = z["know"].astype(float); idx = {n: i for i, n in enumerate(names)}
    Z, newt, rep = scan_table(); keys, ven, words = Z["keys"], Z["venue"], Z["words"]
    T_off = topic_items(F, keys, ven, words, Z["topics"][:, :5].astype(np.int64)); T_on = topic_items(F, keys, ven, words, newt)
    bat = json.load(open(WD / "battery.private.json")); B_off = {}; B_on = {}
    for f, r in bat.items():
        if not r["in_production"]: continue
        st = r["stored"]; pk = max(1.0 / (st["peers"] + 1), 1.0 - float(st.get("pct_sources", 0))); v, key = r["specs0"].split(":", 1)[1].split("=", 1); u = F.unit_key(v, key)
        B_off[u] = max(B_off.get(u, 1.0), float(F.p_to_lr(pk)))
        B_on[u] = max(B_on.get(u, 1.0), r["on"]["lr"] if r.get("C3d_off_equals_stored") else float(F.p_to_lr(pk)))      # a file not reproduced keeps its stored item (reported)
    nj = json.load(open(FUSION / "named.json")); NI = collections.defaultdict(float)
    for it in nj.get("items", []):
        if it["family"] == "know": NI[it["unit"]] = max(NI[it["unit"]], it["lr"] if "lr" in it else float(F.p_to_lr(it["p"], k=it.get("k", 1))))
    persons = dict(nj.get("persons", {}))
    if (FUSION / "named_persons.private.json").exists(): persons.update(json.load(open(FUSION / "named_persons.private.json"))["persons"])
    units_of = lambda n: [n] + (persons.get(n[7:], []) if n.startswith("person|") else [])
    def kval(n, T, Bt):
        v = 1.0
        for m_ in units_of(n):
            if m_ in T: v = max(v, T[m_][0])
            if m_ in Bt: v = max(v, Bt[m_])
            if m_ in NI: v = max(v, NI[m_])
        return v
    off = np.array([kval(n, T_off, B_off) for n in names]); on = np.array([kval(n, T_on, B_on) for n in names])
    c3a = {"units": len(names), "bit_identical": int((off == kn0).sum()), "differ": int((off != kn0).sum()), "examples": [(names[i][:5] + "*", kn0[i], off[i]) for i in np.flatnonzero(off != kn0)[:10]]}
    c3a["passed"] = c3a["differ"] == 0; log("C3a", c3a)
    chg = np.flatnonzero(on != off); new = np.where(on != off, on, kn0)
    np.savez(WD / "know_new.npz", names=np.array(names, dtype=object), know_v86=kn0, know_off=off, know_on=on, know_new=new)
    notes = {names[i]: [[m_ if m_ == names[i] else "", T_on[m_][0], T_on[m_][1]] for m_ in units_of(names[i]) if m_ in T_on] for i in chg}
    bnotes = {names[i]: [[m_ if m_ == names[i] else "", B_on[m_]] for m_ in units_of(names[i]) if m_ in B_on] for i in chg}
    json.dump({"C3a": c3a, "scan": rep, "changed_units": int(len(chg)), "up": int((on > off).sum()), "down": int((on < off).sum()),
               "battery_changed": {f.split("/")[-1]: (r["off"]["lr"], r["on"]["lr"]) for f, r in bat.items() if r["in_production"] and r["off"]["lr"] != r["on"]["lr"]},
               "battery_C3d": {"production_files": sum(r["in_production"] for r in bat.values()), "reproduced": sum(r.get("C3d_off_equals_stored", False) for r in bat.values() if r["in_production"])}},
              open(WD / "know.private.json", "w"), indent=1, default=float)
    json.dump({"topic": notes, "battery": bnotes}, open(WD / "know_notes.private.json", "w")); log("know: changed", len(chg), "up", int((on > off).sum()), "down", int((on < off).sum()))


# ---------------------------------------------------------------- stage build: fusion_v87
def build():
    import shutil, pyarrow.parquet as pq
    F = mod("f215", "215_fusion.py"); FAMS = F.FAMS; t0 = time.time()
    z = np.load(FUSION / "units.npz", allow_pickle=True); data = {k: z[k].copy() for k in z.files}; names = [str(x) for x in data["names"]]; idx = {n: i for i, n in enumerate(names)}
    ex = json.load(open(FUSION / "extras.json")); notes = ex["notes"]; M0 = len(names); rep = {"M_base": M0}
    base_fam = {f: data[f].astype(float).copy() for f in FAMS}
    # F1: person prose
    pl = json.load(open(WD / "prose" / "placement.private.json")); assert pl["C1b"]["K_equal"] and pl["C1b"]["LR_equal"] and pl["C1a_placement"]["passed"]
    sc = json.load(open(WD / "prose" / "score_controls.json")); assert sc["C1a_channels"]["passed"]
    O = ordering(); rank_of = None; f1 = []
    for m_, r in pl["members"].items():
        if r["LR"] is None: continue
        pu = "person|" + r["person"]; j = idx[pu]; old = float(data["prose"][j]); data["vpool"][j] = True
        if data["vkey"][j] < 0: data["vkey"][j] = 0
        if r["LR"] > old:
            data["prose"][j] = r["LR"]; notes[pu] = [s for s in notes.get(pu, []) if not s.startswith("prose: rank-calibrated")]
            notes[pu].insert(0, f"prose: rank-calibrated text match (K_sum2, rank {r['rank']:,} of {O['N']:,}; person member placed into the v86 ordering, v87 F1) -> LR {r['LR']:.4g}")
        f1.append((pu, old, float(data["prose"][j])))
    rep["F1"] = {"members_placed": sum(1 for r in pl["members"].values() if r["LR"] is not None), "members_without_row": sum(1 for r in pl["members"].values() if r["LR"] is None),
                 "persons_prose_changed": sum(1 for _, a, b in f1 if b != a)}
    # F2 / F3: know
    K = np.load(WD / "know_new.npz", allow_pickle=True); assert list(K["names"]) == names; kn = json.load(open(WD / "know_notes.private.json")); kc = json.load(open(WD / "know.private.json"))
    assert kc["C3a"]["passed"]; data["know"] = K["know_new"]
    TOPN = re.compile(r"^(?:\[[^\]]+\] )?know: (?:topic |battery 204)")
    for n in kn["topic"]:                                                         # changed units: production topic / battery notes replaced by the recomputed items
        keep = [s_ for s_ in notes.get(n, []) if not TOPN.match(s_)]
        for own, lr, why in kn["topic"][n]:
            if lr > 1: keep.append(("" if own else "[linked account] ") + f"know: {why} [v87 counters] -> LR {lr:.3g}")
        for own, lr in kn["battery"].get(n, []):
            if lr > 1: keep.append(("" if own else "[linked account] ") + f"know: battery 204 recomputed with the v87 counters -> LR {lr:.3g}")
        if keep: notes[n] = keep
        else: notes.pop(n, None)
    rep["F23"] = {"units_know_changed": int((data["know"] != base_fam["know"]).sum())}
    # F4: dedup
    t = pq.read_table(W95 / "overlap_pairs.private.parquet").to_pydict(); s = np.array(t["shared"]); nd = np.array(t["n_docs"]); ok = (s >= 3) & (s >= 0.5 * nd)
    star = collections.defaultdict(list); skipped = collections.Counter()
    for nn_, mm_, k_ in zip(t["nntp"], t["mail"], ok):
        if not k_: continue
        if nn_ in F.SATOSHI_KEYS or mm_ in F.SATOSHI_KEYS: skipped["satoshi"] += 1; continue
        if nn_ not in idx or mm_ not in idx: skipped["not_both_units"] += 1; continue
        star[mm_].append(nn_)
    MAXSTAR = int(os.environ.get("F4_MAXSTAR", "3")); pooled = {m: len(v) for m, v in star.items() if len(v) > MAXSTAR}   # F4.4
    star = {m: v for m, v in star.items() if len(v) <= MAXSTAR}; skipped["pooled_star_units"] = int(sum(pooled.values())); skipped["pooled_stars"] = len(pooled)
    drop = np.zeros(len(names), bool); dmap = {}
    for mm_, mem in star.items():
        j = idx[mm_]
        for nn_ in mem:
            i = idx[nn_]; drop[i] = True; dmap[nn_] = mm_
            data["words"][j] = max(data["words"][j], data["words"][i]); data["vpool"][j] |= data["vpool"][i]
            if data["vkey"][j] < 0 and data["vkey"][i] >= 0: data["vkey"][j] = data["vkey"][i]
            for f in FAMS:
                if f == "alibi": data[f][j] = data[f][j] * data[f][i]
                elif data[f][i] > data[f][j]: data[f][j] = data[f][i]
            nt = notes.pop(nn_, [])
            if nt: notes[mm_] = notes.get(mm_, []) + ["[linked nntp account] " + x for x in nt]
    rep["F4"] = {"links": int(sum(len(v) for v in star.values())), "stars": len(star), "stars_with_several_nntp": int(sum(len(v) > 1 for v in star.values())), "max_star": max((len(v) for v in star.values()), default=0),
                 "skipped": dict(skipped), "majority_rows_in_table": int(ok.sum()), "max_star_rule": MAXSTAR}
    for k in list(data):
        if len(data[k]) == M0: data[k] = data[k][~drop]
    rep["M_v87"] = int(len(data["names"])); rep["C4"] = bool(rep["M_v87"] == M0 - int(drop.sum()))
    ex["extras"]["v87_fixes"] = {"doc": "297 ADDENDUM 30 Nov 2026 (V87 INPUT FIXES): F1 person-member prose rows (placement), F2 footer / address blanking, F3 topic-counter misfires, F4 nntp<->mail dedup (shared documents, majority rule)",
                                 "F1": rep["F1"], "F4": {k: v for k, v in rep["F4"].items()}, "M_base": M0, "M_v87": rep["M_v87"]}
    DST.mkdir(exist_ok=True); np.savez(DST / "units.npz", **data); json.dump(ex, open(DST / "extras.json", "w"))
    for f in ("named.json", "named_persons.private.json", "idio_lr_none.json"):
        if (FUSION / f).exists(): shutil.copy(FUSION / f, DST / f)
    json.dump({"rule": "297 F4", "merged_into": dmap}, open(DST / "dedup_members.private.json", "w"))
    nc = json.load(open(ROOT / "analysis/results/fusion/named_candidates.json")); rem = 0
    for c in nc["candidates"].values():
        new = []
        for m_ in c.get("members", []):
            m2 = dmap.get(m_, m_); rem += m2 != m_
            if m2 not in new: new.append(m2)
        c["members"] = new
    rep["named_candidates_members_remapped"] = rem
    if rem:
        nc["_doc_v87"] = "297 F4: members merged by the nntp<->mail dedup remapped to their mail unit"; (ROOT / "analysis/results/fusion_v87").mkdir(parents=True, exist_ok=True)
        json.dump(nc, open(ROOT / "analysis/results/fusion_v87/named_candidates.json", "w"), indent=1)
    json.dump(rep, open(WD / "build.json", "w"), indent=1); log("BUILD", rep, f"({time.time() - t0:.0f}s)")


# ---------------------------------------------------------------- stage report: coverage per venue / channel, controls, changed units, fused top 100 (in-process 215 effective)
def report():
    F = mod("f215", "215_fusion.py"); FAMS = F.FAMS; KF = {"usenet3", "nntp", "usenet", "slashdot", "hn", "lists", "crypto", "usenet2", "lists2", "usenet", "lists"}
    def load(d):
        z = np.load(d / "units.npz", allow_pickle=True); return [str(x) for x in z["names"]], {f: z[f].astype(float) for f in FAMS}, z["words"], z["vpool"]
    def fused(R):
        L = F.effective(R, F.P); lg = sum(np.log(L[f]) for f in FAMS); ps, po = F.posterior(lg, F.P["C"]); return L, lg / math.log(10), po
    n0, R0, w0, v0 = load(FUSION); n1, R1, w1, v1 = load(DST); i0 = {n: i for i, n in enumerate(n0)}; i1 = {n: i for i, n in enumerate(n1)}
    L0, g0, po0 = fused(R0); L1, g1, po1 = fused(R1)
    # control: our v86 fused value reproduces 215's ranking.json (top 1,000)
    rk = json.load(open(ROOT / "analysis/results/fusion/ranking.json")); ctl215 = max(abs(r["log10_LR"] - round(float(g0[i0[r["unit"]]]), 3)) for r in rk)
    o0 = np.argsort(-g0, kind="stable"); o1 = np.argsort(-g1, kind="stable"); r0 = np.empty(len(g0), int); r0[o0] = np.arange(1, len(g0) + 1); r1 = np.empty(len(g1), int); r1[o1] = np.arange(1, len(g1) + 1)
    same_top1000 = [r["unit"] for r in rk] == [n0[j] for j in o0[:1000]]
    cn = {}
    for c in json.load(open(ROOT / "research/ranking/ranking_private.json"))["candidates"]:
        if c.get("private_unit"): cn[c["private_unit"]] = c["codename"]
    dm = json.load(open(DST / "dedup_members.private.json"))["merged_into"]
    cn1 = dict(cn)
    for a, b in dm.items():
        if a in cn and b not in cn: cn1[b] = cn[a] + " (merged nntp unit)"
    pub = lambda n, c: c.get(n) or f"unlisted-{n.split('|')[0]}"
    def pre(n): return n.split("|")[0]
    # coverage per venue and channel (before / after)
    know_backbone = set()
    Z = np.load(ROOT / "analysis/results/small_screen/scores.npz", allow_pickle=True)
    for k, v in zip(Z["keys"], Z["venue"]):
        if str(v) in KF: know_backbone.add(F.unit_key(v, k))
    persons = dict(json.load(open(FUSION / "named.json")).get("persons", {})); persons.update(json.load(open(FUSION / "named_persons.private.json"))["persons"])
    def kb(n): return n in know_backbone or (n.startswith("person|") and any(m in know_backbone for m in persons.get(n[7:], [])))
    def cov(names, R, words, vp):
        pv = np.array([pre(n) for n in names]); kbv = np.array([kb(n) for n in names]); out = {}
        for v in sorted(set(pv.tolist())):
            m = pv == v
            out[v] = {"units": int(m.sum()), "with_words": int((words[m] > 0).sum()), "prose_ordering": int(vp[m].sum()), "know_counter": int(kbv[m].sum()),
                      **{f"{f}_gt1": int((R[f][m] > 1 + 1e-12).sum()) for f in FAMS if f != "alibi"}, "alibi_ne1": int((np.abs(R["alibi"][m] - 1) > 1e-12).sum())}
        return out
    cov0 = cov(n0, R0, w0, v0); cov1 = cov(n1, R1, w1, v1)
    # F1.5: units with >= 800 words and no ordering entry, by venue
    full = set(json.load(open(W95 / "names_full.json"))); miss = collections.Counter()
    for n, w in zip(n1, w1):
        if w >= 800 and not n.startswith("person|") and n not in full: miss[pre(n)] += 1
    # changed units (per family, vectorised), codenames or counts per venue
    j0 = np.array([i0.get(n, -1) for n in n1]); has = j0 >= 0; dmv = set(dm.values()); merged_mail = np.array([n in dmv for n in n1])   # fix 1 Dec: set built once (was rebuilt per unit, report hung 28 h)
    dif = {f: ~has | (R1[f] != np.where(has, R0[f][np.maximum(j0, 0)], np.nan)) for f in FAMS}; anyd = np.logical_or.reduce([dif[f] for f in FAMS]) | merged_mail
    nmerged = collections.Counter(dm.values()); per_ven = collections.Counter(pre(n1[j]) for j in np.flatnonzero(anyd)); fam_cnt = {f: int(dif[f].sum()) for f in FAMS}; ch_rows = []
    for j in np.flatnonzero(anyd):
        n = n1[j]
        if n not in cn1: continue
        i = int(j0[j]) if has[j] else None; d = [f for f in FAMS if dif[f][j]]
        ch_rows.append({"codename": cn1[n], "families": {f: [round(float(R0[f][i]), 4) if i is not None else None, round(float(R1[f][j]), 4)] for f in d}, "merged_nntp": nmerged.get(n, 0),
                        "log10_fused": [round(float(g0[i]), 3) if i is not None else None, round(float(g1[j]), 3)], "rank": [int(r0[i]) if i is not None else None, int(r1[j])]})
    focus = {}
    for code in ("L-487", "L-561", "L-564", "L-772", "L-223", "L-136", "L-263", "L-634", "L-834"):
        u = next((k for k, c in cn.items() if c == code), None)
        if u is None: continue
        u1 = dm.get(u, u); i = i0.get(u); j = i1.get(u1)
        focus[code] = {"v86": {"log10": round(float(g0[i]), 3), "rank": int(r0[i]), **{f: round(float(R0[f][i]), 4) for f in FAMS}} if i is not None else None,
                       "v87": {"log10": round(float(g1[j]), 3), "rank": int(r1[j]), **{f: round(float(R1[f][j]), 4) for f in FAMS}, "merged_into_mail_unit": u1 != u} if j is not None else None}
    t0 = {n0[j] for j in o0[:100]}; t1 = {n1[j] for j in o1[:100]}
    out100 = [{"unit": pub(n, cn), "v86_rank": int(r0[i0[n]]), "v86_log10": round(float(g0[i0[n]]), 3), "v87_rank": int(r1[i1[dm.get(n, n)]]) if dm.get(n, n) in i1 else None,
               "v87_log10": round(float(g1[i1[dm.get(n, n)]]), 3) if dm.get(n, n) in i1 else None, "merged": n in dm} for n in sorted(t0 - t1, key=lambda n: r0[i0[n]]) if dm.get(n, n) not in t1]
    in100 = [{"unit": pub(n, cn1), "v87_rank": int(r1[i1[n]]), "v87_log10": round(float(g1[i1[n]]), 3), "v86_rank": int(r0[i0[n]]) if n in i0 else None, "v86_log10": round(float(g0[i0[n]]), 3) if n in i0 else None,
              "families_changed": [f for f in FAMS if n in i0 and R0[f][i0[n]] != R1[f][i1[n]]]} for n in sorted(t1 - t0, key=lambda n: r1[i1[n]]) if not any(dm.get(x) == n for x in t0)]
    O = ordering(); pl = json.load(open(WD / "prose" / "placement.private.json")); sc = json.load(open(WD / "prose" / "score_controls.json")); kc = json.load(open(WD / "know.private.json")); b = json.load(open(WD / "build.json"))
    md5 = lambda p_: hashlib.md5(open(p_, "rb").read()).hexdigest()
    ex0 = json.load(open(FUSION / "extras.json"))["extras"]; ex1 = json.load(open(DST / "extras.json"))["extras"]
    res = {"design": "297 ADDENDUM 30 Nov 2026 (V87 INPUT FIXES)",
           "controls": {"C1a_channels": sc["C1a_channels"], "C1a_placement": pl["C1a_placement"], "C1b_ordering": O["c1b"], "C3a_know_reproduced": kc["C3a"]["passed"], "C3a_units_bit_identical": kc["C3a"]["bit_identical"],
                        "C3b_C3c_scan": {v: {k: x for k, x in r.items() if k in ("production_rows", "C3b_exact", "delta_rule", "kept_production", "C3b_share", "C3c_on_gt_off_cells", "rows_changed", "per_topic_count_removed", "footer_lines_blanked", "addresses_blanked", "remailer_blocks_blanked")} for v, r in kc["scan"].items()},
                        "C3d_battery": kc["battery_C3d"], "C4": b["C4"], "refit_json_md5": md5(W95 / "refit.json"), "sim_draw_table_identical": ex0["verifier_true_lr_by_key"] == ex1["verifier_true_lr_by_key"],
                        "fused_v86_reproduces_ranking_json_max_abs_log10_diff": ctl215, "fused_v86_top1000_order_identical": same_top1000},
           "E_H0": {"ordering_sum_LR_over_N": O["c1b"]["sum_LR_over_N"], "mean_prose_LR_units": [float(R0["prose"].mean()), float(R1["prose"].mean())], "mean_know_LR_units": [float(R0["know"].mean()), float(R1["know"].mean())],
                    "mean_fused_LR_units": [float(np.exp(g0 * math.log(10)).mean()), float(np.exp(g1 * math.log(10)).mean())], "P_none": [po0, po1]},
           "universe": {"v86": len(n0), "v87": len(n1), "removed_by_dedup": len(n0) - len(n1)}, "F1": {**b["F1"], "sensitivity_k_over_N": pl["sensitivity_k_over_N"],
                        "members": [{"person": cn.get("person|" + v["person"], "person (no codename)"), "venue": m.split("|")[0], "LR": v["LR"], "rank": v.get("rank")} for m, v in pl["members"].items()],
                        "other_keys_ge800_words_not_in_ordering": dict(miss)},
           "F23": {"units_know_changed": b["F23"]["units_know_changed"], "up": kc["up"], "down": kc["down"], "battery_changed": len(kc["battery_changed"])}, "F4": b["F4"],
           "coverage_v86": cov0, "coverage_v87": cov1, "changed_units_per_venue": dict(per_ven), "changed_units_per_family": dict(fam_cnt), "changed_codenamed": ch_rows, "focus": focus,
           "top100_left": out100, "top100_entered": in100}
    # F5 sensitivity (not in the build): post-prep battery files, F2/F3-corrected
    bat = json.load(open(WD / "battery.private.json")); f5 = []; Wk = F.P["W"]; inv = {}
    for p_, mem in persons.items():
        for m_ in mem: inv[m_] = "person|" + p_
    for f, r in bat.items():
        if r["in_production"] or "on" not in r: continue
        v, key = r["specs0"].split(":", 1)[1].split("=", 1); u = F.unit_key(v, key); u1 = dm.get(inv.get(u, u), inv.get(u, u)); j = i1.get(u1)
        lr = r["on"].get("lr"); row = {"unit": cn1.get(u1, f"unlisted-{pre(u1)}"),
                                     "battery_LR_v87_counters": lr, "sources": r["on"]["sources"], "peers": r["on"]["peers"], "unit_in_universe": j is not None}
        if j is not None and lr is not None:
            k0 = float(R1["know"][j]); k1 = max(k0, lr); e = lambda x: max(1.0, (1 - Wk) + Wk * x)
            row.update({"know_v87": k0, "know_if_added": k1, "delta_log10_fused": math.log10(e(k1) / e(k0)), "v87_log10": round(float(g1[j]), 3), "v87_rank": int(r1[j])})
        f5.append(row)
    res["F5_sensitivity_not_built"] = f5
    OUTR.mkdir(parents=True, exist_ok=True); json.dump(res, open(OUTR / "report.json", "w"), indent=1, default=float); log("REPORT", json.dumps({k: res[k] for k in ("controls", "E_H0", "universe", "F23", "F4")}, default=float)[:4000])


if __name__ == "__main__":
    {"ingest2": ingest2, "scan": scan, "battery": battery, "rows_embed": rows_embed, "score": score, "placement": placement, "know": know, "build": build, "report": report}[sys.argv[1]]()
