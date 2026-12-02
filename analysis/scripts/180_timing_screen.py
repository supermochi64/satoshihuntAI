"""Session-coincidence screen: whose activity elsewhere is coupled to Satoshi's own working sessions?   (no text, no style, no subject needed)
Idea: Satoshi's public acts are time-stamped to the second (forum posts, list and private e-mails he sent, SVN commits; about 900 events Jan 2009 - Oct 2010, in
bursts with long silences).  If the same person kept using another account in those two years, that account's posts cluster around his sessions: he is at the keyboard
on the same evenings, away on the same days.  A stranger in the same time zone shares only the daily and weekly rhythm.
Statistic per account and window W (5 min, 30 min, 3 h, 12 h):  C = number of the account's events within +-W of a Satoshi event.
Null: the same count against Satoshi's events shifted by k whole weeks (k = +-1..+-8), which keeps hour-of-day and weekday but breaks the link to the actual days.
z = (C - mean_null) / sd, sd = sqrt(max(var over the 16 shifts, mean_null, 1)).  Also the share of the account's events in his silent hours (07-13 UTC).
Sources (exact UTC times): reddit (RC_2008-11 .. 2010-12), hn, so (Stack Overflow posts).   Satoshi events used: 2009-01-01 .. 2010-10-25 (so every shift stays inside the data).
usage: PYTHONPATH=<libs> python 180_timing_screen.py [reddit] [hn] [so]   -> analysis/results/timing/coincidence_<source>.json   (CPU pool for reading, GPU for the counting)"""
import calendar, glob, gzip, json, multiprocessing as mp, os, re, subprocess, sys, time
from pathlib import Path
import numpy as np, torch
ROOT = Path(__file__).resolve().parents[2]; USB = Path("/mnt/usb/satoshis_data"); OUT = ROOT / "analysis/results/timing"; OUT.mkdir(parents=True, exist_ok=True)
DEV = "cuda" if torch.cuda.is_available() else "cpu"; ts = lambda s: calendar.timegm(time.strptime(s[:19], "%Y-%m-%dT%H:%M:%S"))
T0, T1 = ts("2008-11-01T00:00:00"), ts("2011-01-01T00:00:00"); S0, S1 = ts("2009-01-01T00:00:00"), ts("2010-10-25T00:00:00"); WEEK = 604800; WINS = (300, 1800, 10800); SHIFTS = [k for k in range(-8, 9) if k]
RA = re.compile(rb'"author":"([^"]+)"'); RT = re.compile(rb'"created_utc":"?(\d+)'); RU = re.compile(rb'"user_id": "(\d+)"'); RD = re.compile(rb'"datetime_utc": "([0-9T:\-]{19})')


def satoshi():
    ev = []
    for f, k in (("forum_posts.jsonl", "date"), ("emails.jsonl", "date"), ("supplementary/commits.jsonl", "date_utc"), ("supplementary/private_emails.jsonl", "date_utc")):
        if os.environ.get("SAT_NO_FORUM") and f == "forum_posts.jsonl": continue           # for the BitcoinTalk pool: people answering his posts within minutes are coupled to his FORUM events by conversation
        for l in open(ROOT / "corpus/satoshi" / f):
            x = json.loads(l)
            if "from" in x and "satoshi" not in str(x["from"]).lower(): continue
            if x.get(k): ev.append(ts(x[k]))
    ev = np.unique(np.array(ev, np.int64)); return ev[(ev >= S0) & (ev < S1)]


def pack(names, times):
    u, inv = np.unique(np.array(names, dtype=object), return_inverse=True); return u, inv.astype(np.int32), np.array(times, np.int64)


def rd_reddit(f):
    names, times = [], []; p = subprocess.Popen(["zstd", "-dc", "--long=31", f], stdout=subprocess.PIPE, bufsize=1 << 22)
    for l in p.stdout:
        a = RA.search(l); t = RT.search(l)
        if a and t and a.group(1) != b"[deleted]": names.append(a.group(1).decode("utf-8", "replace")); times.append(int(t.group(1)))
    p.wait(); return pack(names, times)


def rd_hn(f):
    import pyarrow.parquet as pq
    t = pq.read_table(f, columns=["by", "time"]); by = t.column("by").to_pylist(); tm = t.column("time").to_pylist(); names, times = [], []
    for x, y in zip(by, tm):
        if x is None or y is None: continue
        names.append(str(x)); times.append(int(y) if isinstance(y, (int, float)) else calendar.timegm(y.utctimetuple()))
    return pack(names, times)


def rd_so(f):
    names, times = [], []
    for l in gzip.open(f, "rb"):
        a = RU.search(l); d = RD.search(l)
        if a and d and d.group(1)[:4] in (b"2008", b"2009", b"2010"): names.append(a.group(1).decode()); times.append(ts(d.group(1).decode()))
    return pack(names, times)


def rd_soc(f):
    names, times = [], []; p = subprocess.Popen(["7z", "x", "-so", f], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=1 << 22); rc = re.compile(rb'CreationDate="(20(?:08|09|10)[0-9T:\-]{15})'); ru = re.compile(rb' UserId="(\d+)"')
    for l in p.stdout:
        d = rc.search(l)
        if d:
            a = ru.search(l)
            if a: names.append(a.group(1).decode()); times.append(ts(d.group(1).decode()))
    p.wait(); return pack(names, times)


SRC = {"soc": (rd_soc, lambda: [str(USB / "algorithm_data_expansion/stackoverflow/stackoverflow.com-Comments.7z")]),
       "reddit": (rd_reddit, lambda: [f for f in sorted(glob.glob(str(USB / "claude_ml/raw/reddit/RC_*.zst"))) if "2008-11" <= f[-11:-4] <= "2010-12"]),
       "hn": (rd_hn, lambda: sorted(glob.glob(str(USB / "claude_ml/raw/hn/**/*.parquet"), recursive=True)) or sorted(glob.glob(str(ROOT / "corpus/population/hacker_news_2006_2010/*.parquet")))),
       "so": (rd_so, lambda: [str(USB / "algorithm_data_expansion/stackoverflow_normalized/posts_2008_2014.jsonl.gz")])}


CACHE = Path(__import__('os').path.expanduser('~') + "/satoshis_ssd/timing_cache")


def load(src):
    """events of one source as (account ids, times, names); cached on the SSD after the first read"""
    f = CACHE / f"{src}.npz"
    if src == "soall" and not f.exists():                                            # Stack Overflow posts and comments of the same user id together
        (Aa, Ta, Na), (Ab, Tb, Nb) = load("so"), load("soc"); ids = {x: i for i, x in enumerate(Na)}; m = np.array([ids.setdefault(x, len(ids)) for x in Nb], np.int32); A = np.concatenate([Aa, m[Ab]]); T = np.concatenate([Ta, Tb]); names = np.array(list(ids), dtype=object); np.savez(f, A=A, T=T, names=names); return A, T, names
    if src == "slashdot" and f.exists():                                             # cache written from the laptop extract; site clock -> UTC with SLASH_OFFSET hours (calibrated with `control hn slashdot`)
        z = np.load(f, allow_pickle=True); so_ = os.environ.get("SLASH_OFFSET", "0"); T = z["T"].copy()
        if so_.startswith("dst"):                                                    # "dst:W:S" = +W hours in US standard time, +S hours in US daylight time (site clock follows a US zone)
            _, w_, s_ = so_.split(":"); dst = np.zeros(len(T), bool)
            for a_, b_ in (("2008-03-09T10:00:00", "2008-11-02T09:00:00"), ("2009-03-08T10:00:00", "2009-11-01T09:00:00"), ("2010-03-14T10:00:00", "2010-11-07T09:00:00")): dst |= (T + int(float(s_) * 3600) >= ts(a_)) & (T + int(float(s_) * 3600) < ts(b_))
            T = T + np.where(dst, int(float(s_) * 3600), int(float(w_) * 3600))
        else: T = T + int(float(so_) * 3600)
        k = (T >= T0) & (T < T1); return z["A"][k], T[k], z["names"]
    if src == "btalk" and not f.exists():                                            # other BitcoinTalk accounts 2009-2010 (figshare bulk export, forum clock = UTC; checked against his own posts)
        names, times = [], []
        for y in ("2009", "2010"):
            for l in gzip.open(USB / f"bitcointalk_bulk/early_posts/posts_{y}.jsonl.gz", "rt"):
                x = json.loads(l)
                if x.get("author_handle") and x.get("datetime_source"): names.append(str(x["author_handle"])); times.append(ts(x["datetime_source"].replace(" ", "T")))
        u, A, T = pack(names, times); CACHE.mkdir(parents=True, exist_ok=True); np.savez(f, A=A, T=T, names=u); return A, T, u
    if f.exists(): z = np.load(f, allow_pickle=True); return z["A"], z["T"], z["names"]
    fn, files = SRC[src]; fs = files(); ids = {}; A, T = [], []
    with mp.Pool(int(os.environ.get("NPROC", "2"))) as pool:
        for u, inv, t in pool.imap_unordered(fn, fs):
            m = np.array([ids.setdefault(x, len(ids)) for x in u], np.int32); k = (t >= T0) & (t < T1); A.append(m[inv][k]); T.append(t[k])
    A = np.concatenate(A); T = np.concatenate(T); names = np.array(list(ids), dtype=object); CACHE.mkdir(parents=True, exist_ok=True); np.savez(f, A=A, T=T, names=names); return A, T, names


def sessions(S, gap=1800):
    """session id of every event of the query person: a new session starts after a silence of more than `gap` seconds"""
    return np.concatenate([[0], np.cumsum(np.diff(S) > gap)]).astype(np.int64)


def score(a, t, nA, S, sid, W):
    """per account: number of DISTINCT query sessions with an account event within +-W, for the real times and for the 16 week shifts and 16 day shifts.
    One burst of ten comments next to one session counts once, so the count is a sum of nearly independent yes/no trials."""
    St = torch.from_numpy(S).to(DEV); sd = torch.from_numpy(sid).to(DEV); ns = int(sid.max()) + 1
    def cnt(shift):
        out = torch.zeros(nA, device=DEV); Sx = St + shift
        for s in range(0, len(t), 1 << 23):
            tt = t[s:s + (1 << 23)]; aa = a[s:s + (1 << 23)]; i = torch.searchsorted(Sx, tt).clamp(1, len(Sx) - 1); dl = (tt - Sx[i - 1]).abs(); dr = (Sx[i] - tt).abs(); j = torch.where(dl <= dr, i - 1, i); ok = torch.minimum(dl, dr) <= W
            out += torch.bincount(torch.unique(aa[ok] * ns + sd[j[ok]]) // ns, minlength=nA).float()
        return out
    C = cnt(0); Z = {}
    for nm, unit in (("weeks", WEEK), ("days", 86400)):
        N = torch.stack([cnt(k * unit) for k in SHIFTS]); mu = N.mean(0); s_ = torch.sqrt(torch.maximum(torch.maximum(N.var(0), mu), torch.ones_like(mu))); Z[nm] = ((C - mu) / s_, mu, N, s_)
    return C, Z


if __name__ == "__main__":
    args = sys.argv[1:]; MINE = int(os.environ.get("MIN_EVENTS", "100")); TOP = int(os.environ.get("TOP", "25"))
    if args and args[0] == "control":
        # positive control: people with the same (>= 7 character) name on Hacker News and Reddit.  The HN account plays "Satoshi" (at most 829 of its events, his
        # date range); where does the Reddit account of the same name rank among all Reddit accounts?   usage: 180 control [N]
        qs, tsrc = (args[1], args[2]) if len(args) > 2 and not args[1].isdigit() else ("hn", "reddit"); nm = lambda x: str(x).split(":", 1)[-1].lower()
        Ah, Th, Nh = load(qs); Ar, Tr, Nr = load(tsrc); nA = len(Nr); a = torch.from_numpy(Ar.astype(np.int64)).to(DEV); t = torch.from_numpy(Tr).to(DEV); n = torch.bincount(a, minlength=nA); idx = torch.nonzero(n >= MINE)[:, 0]
        rpos = {nm(x): i for i, x in enumerate(Nr)}; nh = np.bincount(Ah, minlength=len(Nh)); rng = np.random.default_rng(0); order = np.argsort(Ah, kind="stable"); st = np.concatenate([[0], np.cumsum(nh)])
        cand = [i for i in np.flatnonzero(nh >= 300) if len(nm(Nh[i])) >= 7 and nm(Nh[i]) in rpos and int(n[rpos[nm(Nh[i])]]) >= MINE]; cand = [cand[i] for i in rng.permutation(len(cand))[:int(args[-1]) if args[-1].isdigit() else 150]]
        print(f"control pairs (same name on {qs} and {tsrc}, {qs} >= 300 events, {tsrc} >= {MINE}; SLASH_OFFSET {os.environ.get('SLASH_OFFSET', '0')}): {len(cand)} | {tsrc} accounts ranked: {len(idx)}", flush=True); out = []
        for W in ((1800,) if os.environ.get("QUICK") else WINS):
            ranks = []
            for i in cand:
                S = np.sort(Th[order[st[i]:st[i + 1]]]); S = np.unique(S[(S >= S0) & (S < S1)])
                if len(S) < 200: continue
                if len(S) > 829: S = np.sort(rng.choice(S, 829, replace=False))
                C, Z = score(a, t, nA, S, sessions(S), W); z = torch.minimum(Z["weeks"][0], Z["days"][0]); j = rpos[nm(Nh[i])]; ranks.append(int((z[idx] > z[j]).sum()) + 1); out.append({"W": W, "name": str(Nh[i]), "z": float(z[j]), "rank": ranks[-1]})
            r = np.array(ranks); print(f"   window +-{W // 60} min: pairs {len(r)} | twin is rank 1: {np.mean(r == 1) * 100:.0f} % | top 10: {np.mean(r <= 10) * 100:.0f} % | top 100: {np.mean(r <= 100) * 100:.0f} % | top 1 %: {np.mean(r <= len(idx) / 100) * 100:.0f} % | median rank {int(np.median(r))} of {len(idx)}", flush=True)
        json.dump(out, open(OUT / f"control_{qs}_{tsrc}.json", "w")); sys.exit()
    Sx = satoshi(); sid = sessions(Sx); print(f"Satoshi events {len(Sx)} between 2009-01-01 and 2010-10-25 | sessions {int(sid.max()) + 1} | active days {len(np.unique(Sx // 86400))} | share in 07-13 UTC {np.mean((Sx % 86400 // 3600 >= 7) & (Sx % 86400 // 3600 < 13)):.3f}", flush=True)
    for src in args or ["hn", "reddit", "so"]:
        A, T, names = load(src); nA = len(names); print(f"\n{src}: events {len(T)} | accounts {nA}", flush=True)
        a = torch.from_numpy(A.astype(np.int64)).to(DEV); t = torch.from_numpy(T).to(DEV); n = torch.bincount(a, minlength=nA).float(); h = (t % 86400) // 3600; slp = torch.zeros(nA, device=DEV).index_add_(0, a, ((h >= 7) & (h < 13)).float()) / n.clamp(min=1)
        idx = torch.nonzero(n >= MINE)[:, 0]; awake = torch.nonzero((n >= MINE) & (slp <= 0.05))[:, 0]; print(f"   accounts with >= {MINE} events: {len(idx)} | of these with <= 5 % of events in his silent hours: {len(awake)}", flush=True); res = {}
        for W in WINS:
            C, Z = score(a, t, nA, Sx, sid, W); z = torch.minimum(Z["weeks"][0], Z["days"][0]); zb = z[idx].cpu().numpy(); N = Z["days"][2]; s_ = Z["days"][3]
            zn = torch.cat([((N[j] - (N.sum(0) - N[j]) / (len(SHIFTS) - 1)) / s_)[idx] for j in range(len(SHIFTS))]).cpu().numpy()
            print(f"\n   window +-{W // 60} min | z (smaller of the two nulls) over accounts: 99 % {np.quantile(zb, .99):.2f}, 99.9 % {np.quantile(zb, .999):.2f}, max {zb.max():.2f} | day-shift null on itself: 99 % {np.quantile(zn, .99):.2f}, 99.9 % {np.quantile(zn, .999):.2f}, max {zn.max():.2f}", flush=True); rows = []
            for title, pool_ in (("all", idx), ("awake like him", awake)):
                print(f"      -- {title}:", flush=True)
                for i in pool_[torch.argsort(-z[pool_])][:TOP].cpu().numpy():
                    rows.append({"list": title, "account": str(names[i]), "events": int(n[i]), "sessions_hit": int(C[i]), "null_mean_days": round(float(Z['days'][1][i]), 2), "z_days": round(float(Z['days'][0][i]), 2), "z_weeks": round(float(Z['weeks'][0][i]), 2), "silent_hours_share": round(float(slp[i]), 3)})
                    print(f"      z days {float(Z['days'][0][i]):5.2f} weeks {float(Z['weeks'][0][i]):5.2f} | {str(names[i])[:28]:28s} events {int(n[i]):6d} his sessions hit {int(C[i]):4d} null {float(Z['days'][1][i]):6.1f} / {float(Z['weeks'][1][i]):6.1f} | silent hours {float(slp[i]) * 100:4.1f} %", flush=True)
            res[str(W)] = rows
        json.dump(res, open(OUT / f"coincidence_{src}.json", "w"), indent=1); del a, t; torch.cuda.empty_cache()
