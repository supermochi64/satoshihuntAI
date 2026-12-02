"""Pre-registered same-minute test for one person's dated record against Satoshi's events.  (deep-dive pass, 22 Nov 2026; registered in research/deep_dive_2026-11-22.md
before the data were looked at)
  input   JSONL with either `date` (RFC 2822 header, e.g. 205's author_hosts files) or `time_utc` (ISO); rows deduplicated by `message-id` when present;
          FROM=regex keeps rows whose `from` or `username` matches (case-insensitive); window START..END (ISO dates, default 2008-11-01 .. 2010-06-01)
  primary Satoshi events e with some record minute t (UTC, truncated) such that t <= e < t + 60; null: each UTC day of the record moved by a random whole number
          of weeks (+-1..4), NULL draws (default 2000); one-sided p = share of draws >= observed
  second  Satoshi events within 1 / 5 / 30 / 60 min of a record minute (same null), reported whatever comes out
usage: FROM=regex python3 213_same_minute.py LABEL FILE.jsonl [MORE.jsonl ...]     (START END NULL)"""
import bisect, importlib.util, json, os, random, re, sys
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
HERE = Path(__file__).parent; ROOT = HERE.parents[1]
sp = importlib.util.spec_from_file_location("b203", HERE / "203_build_times.py"); B = importlib.util.module_from_spec(sp); sp.loader.exec_module(B)
START = datetime.fromisoformat(os.environ.get("START", "2008-11-01")).replace(tzinfo=timezone.utc).timestamp()
END = datetime.fromisoformat(os.environ.get("END", "2010-06-01")).replace(tzinfo=timezone.utc).timestamp()
NULL = int(os.environ.get("NULL", "2000")); FROM = re.compile(os.environ.get("FROM", "."), re.I); random.seed(11)
WK = [k * 604800 for k in range(-4, 5) if k]; M = (0, 1, 5, 30, 60)


def stamp(x):
    if x.get("time_utc"): d = datetime.fromisoformat(x["time_utc"])
    else: d = parsedate_to_datetime(x["date"])
    return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp()


def load(paths):
    seen = {}
    for p in paths:
        for l in open(p):
            try: x = json.loads(l)
            except Exception: continue
            if not FROM.search(x.get("from") or x.get("username") or ""): continue
            try: t = stamp(x)
            except Exception: continue
            if START <= t < END: seen[x.get("message-id") or (x.get("from"), t)] = t
    return sorted(set(int(t // 60) * 60 for t in seen.values()))


def main(label, paths):
    E = sorted(e.timestamp() for e in B.satoshi_events())
    T = load(paths)

    def count(ts, m):                                               # Satoshi events within m minutes of some record minute [t, t + 60)
        ts = sorted(ts); n = 0
        for e in E:
            i = bisect.bisect_right(ts, e) - 1                       # last minute start <= e
            d = 1e18
            if i >= 0: d = max(0.0, e - (ts[i] + 60) + 1e-9) if e >= ts[i] + 60 else 0.0
            if i + 1 < len(ts): d = min(d, ts[i + 1] - e)
            if d <= m * 60: n += 1
        return n

    obs = {m: count(T, m) for m in M}; days = sorted(set(int(t // 86400) for t in T)); N = {m: [] for m in M}
    for _ in range(NULL):
        mv = {d: random.choice(WK) for d in days}; S = [t + mv[int(t // 86400)] for t in T]
        for m in M: N[m].append(count(S, m))
    out = {"label": label, "files": paths, "from": FROM.pattern, "window": [datetime.fromtimestamp(START, timezone.utc).date().isoformat(), datetime.fromtimestamp(END, timezone.utc).date().isoformat()],
           "record_minutes": len(T), "satoshi_events_in_window": sum(1 for e in E if START <= e < END), "null_draws": NULL}
    for m in M:
        mu = sum(N[m]) / NULL
        out[f"w{m}"] = {"obs": obs[m], "null_mean": round(mu, 2), "p_more": round(sum(x >= obs[m] for x in N[m]) / NULL, 4), "p_fewer": round(sum(x <= obs[m] for x in N[m]) / NULL, 4)}
    out["matches_w0"] = [datetime.fromtimestamp(e, timezone.utc).isoformat() for e in E if count(T, 0) and any(t <= e < t + 60 for t in T[max(0, bisect.bisect_right(T, e) - 1):bisect.bisect_right(T, e)])]
    f = ROOT / "analysis/results/hypothesis/same_minute.json"; allr = json.load(open(f)) if f.exists() else {}; allr[label] = out; json.dump(allr, open(f, "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
