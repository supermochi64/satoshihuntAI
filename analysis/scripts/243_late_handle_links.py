"""Candidate links from 2008-10 Usenet names to Reddit/HN handles in 2011-14.

This is an acquisition/indexing pass, not an identity assertion.  It derives
distinctive handle candidates from the already-built public Usenet timing
index, then streams every later Reddit/HN month and preserves public posts for
exact case-insensitive handle matches.  Ambiguous Usenet handles are retained
in the plan but are not matched.

Run on the box:
  python 243_late_handle_links.py plan
  python 243_late_handle_links.py hn
  python 243_late_handle_links.py reddit FILE.zst
  python 243_late_handle_links.py summarize

Outputs live under /mnt/usb/satoshis_data/late_handle_links/.  Reddit mode is
one-file-at-a-time and resumable, so several distinct months may be run in
parallel without sharing an output file.
"""
import collections
import calendar
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

BASE = Path("/mnt/usb/satoshis_data")
OUT = BASE / "late_handle_links"
PLAN = OUT / "usenet_handle_plan.json.gz"
NNTP = Path.home() / "satoshis_ssd/timing_cache/nntp.npz"
HN = BASE / "algorithm_data_expansion/hacker_news_2011_2014"
REDDIT = BASE / "algorithm_data_expansion/reddit_2011_2014"
SUBMISSIONS = REDDIT.with_name("reddit_submissions_2011_2014")
START = calendar.timegm((2008, 1, 1, 0, 0, 0))
END = calendar.timegm((2011, 1, 1, 0, 0, 0))
HANDLE = re.compile(r"^[a-z0-9][a-z0-9_.-]{6,31}$", re.I)
EMAIL = re.compile(r"(?i)([a-z0-9][a-z0-9_.+!-]{6,63})@(?:[a-z0-9-]+\.)+[a-z]{2,}")
GENERIC = {
    "anonymous", "anonymouscoward", "webmaster", "postmaster", "support",
    "administrator", "moderator", "newsletter", "usenet", "noreply",
}


def mounted():
    if not os.path.ismount("/mnt/usb"):
        raise SystemExit("USB is not mounted")
    OUT.mkdir(parents=True, exist_ok=True)


def candidates(name):
    """Return conservative exact handles plus their derivation."""
    raw = str(name).strip()
    found = []
    for m in EMAIL.finditer(raw):
        local = re.sub(r"\+.*$", "", m.group(1)).lower().strip("._-")
        if HANDLE.fullmatch(local):
            found.append((local, "email_localpart"))
    if HANDLE.fullmatch(raw):
        found.append((raw.lower(), "literal_handle"))
    # A display name sometimes becomes a site handle by simply removing spaces.
    # Keep this second tier explicit and require a longer value to reduce chance
    # collisions; it remains only a candidate link.
    words = re.findall(r"[A-Za-z0-9]+", raw)
    if 2 <= len(words) <= 4:
        joined = "".join(words).lower()
        if 10 <= len(joined) <= 32 and HANDLE.fullmatch(joined):
            found.append((joined, "display_name_joined"))
    return [(h, how) for h, how in dict.fromkeys(found) if h not in GENERIC]


def write_plan():
    z = np.load(NNTP, allow_pickle=True)
    # NpzFile reads are lazy.  Materialize each member once: indexing
    # z["names"] inside the author loop would decompress it on every iteration.
    timestamps = z["T"]
    authors = z["A"]
    names = z["names"]
    mask = (timestamps >= START) & (timestamps < END)
    counts = np.bincount(authors[mask], minlength=len(names))
    by = collections.defaultdict(list)
    for i in np.flatnonzero(counts):
        name = str(names[i])
        for handle, method in candidates(name):
            by[handle].append({
                "usenet_name": name,
                "method": method,
                "events_2008_2010": int(counts[i]),
            })
    rows = []
    for handle, sources in sorted(by.items()):
        names = {r["usenet_name"].casefold() for r in sources}
        rows.append({
            "handle": handle,
            "eligible": len(names) == 1,
            "sources": sources,
            "limitation": "Exact public-handle coincidence only; not verified same-person identity.",
        })
    payload = {
        "generated_utc": int(time.time()),
        "usenet_window": "2008-01-01 through 2010-12-31 UTC",
        "source": str(NNTP),
        "authors_with_events": int((counts > 0).sum()),
        "candidate_handles": len(rows),
        "eligible_unique_handles": sum(r["eligible"] for r in rows),
        "rows": rows,
    }
    part = PLAN.with_suffix(PLAN.suffix + ".part")
    with gzip.open(part, "wt", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)
    os.replace(part, PLAN)
    print(json.dumps({k: v for k, v in payload.items() if k != "rows"}))


def load_handles():
    with gzip.open(PLAN, "rt", encoding="utf-8") as f:
        data = json.load(f)
    return {r["handle"]: r for r in data["rows"] if r["eligible"]}


def run_hn():
    import pyarrow.parquet as pq
    handles = load_handles()
    dest = OUT / "hn_2011_2014_matches.jsonl.gz"
    if dest.exists():
        raise SystemExit(f"preserving completed output: {dest}")
    part = dest.with_suffix(dest.suffix + ".part")
    n = matched = 0
    seen = collections.Counter()
    with gzip.open(part, "wt", encoding="utf-8", compresslevel=3) as out:
        for path in sorted(HN.glob("*.parquet")):
            table = pq.read_table(path, columns=["id", "by", "time", "type", "text", "title"])
            for row in table.to_pylist():
                n += 1
                handle = str(row.get("by") or "").casefold()
                if handle not in handles:
                    continue
                row["time"] = row["time"].isoformat() if row.get("time") else None
                out.write(json.dumps({
                    "platform": "hn", "handle": handle,
                    "candidate_link": handles[handle], "record": row,
                }, ensure_ascii=False) + "\n")
                matched += 1
                seen[handle] += 1
    os.replace(part, dest)
    write_receipt(dest, n, matched, seen)


AUTHOR = re.compile(rb'"author"\s*:\s*"([^"\\]+)"')


def run_reddit(path):
    path = Path(path)
    prefix = {REDDIT: "RC", SUBMISSIONS: "RS"}.get(path.parent)
    if not prefix or not re.fullmatch(rf"{prefix}_20(?:11|12|13|14)-(?:0[1-9]|1[0-2])\.zst", path.name):
        raise SystemExit("Reddit input must be one held 2011-14 monthly file")
    handles = load_handles()
    dest = OUT / "reddit" / (path.stem + ".matches.jsonl.gz")
    dest.parent.mkdir(exist_ok=True)
    if dest.exists():
        print(json.dumps({"state": "already_complete", "path": str(dest)}))
        return
    part = dest.with_suffix(dest.suffix + ".part")
    n = matched = bad = 0
    seen = collections.Counter()
    proc = subprocess.Popen(["zstd", "-dc", "--long=31", str(path)], stdout=subprocess.PIPE)
    with gzip.open(part, "wt", encoding="utf-8", compresslevel=3) as out:
        for line in proc.stdout:
            n += 1
            m = AUTHOR.search(line)
            if not m:
                continue
            handle = m.group(1).decode("utf-8", "replace").casefold()
            if handle not in handles:
                continue
            try:
                row = json.loads(line)
            except Exception:
                bad += 1
                continue
            out.write(json.dumps({
                "platform": "reddit", "handle": handle,
                "candidate_link": handles[handle], "record": row,
            }, ensure_ascii=False) + "\n")
            matched += 1
            seen[handle] += 1
    if proc.wait() != 0:
        raise SystemExit(f"zstd failed for {path}")
    os.replace(part, dest)
    write_receipt(dest, n, matched, seen, {"json_errors_on_matching_rows": bad, "source": str(path)})


def write_receipt(dest, records, matches, seen, extra=None):
    h = hashlib.sha256()
    with open(dest, "rb") as f:
        while block := f.read(8 * 1024 * 1024):
            h.update(block)
    receipt = {
        "state": "complete", "output": str(dest), "bytes": dest.stat().st_size,
        "sha256": h.hexdigest(), "source_records": records,
        "matched_records": matches, "matched_handles": len(seen),
        "posts_per_handle": dict(seen),
        "limitation": "Same-handle candidate links are unverified and may be collisions.",
    }
    if extra:
        receipt.update(extra)
    dest.with_suffix(dest.suffix + ".receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({k: v for k, v in receipt.items() if k != "posts_per_handle"}))


def summarize():
    receipts = sorted(OUT.glob("**/*.receipt.json"))
    rows = [json.loads(p.read_text()) for p in receipts]
    comments = {Path(r["output"]).name[:10] for r in rows if "/reddit/RC_" in r["output"]}
    submissions = {Path(r["output"]).name[:10] for r in rows if "/reddit/RS_" in r["output"]}
    hn_complete = any("hn_2011_2014" in r["output"] for r in rows)
    summary = {
        "state": "complete" if len(comments) == len(submissions) == 48 and hn_complete else "partial",
        "reddit_months": len(comments), "reddit_submission_months": len(submissions),
        "hn_complete": hn_complete,
        "source_records": sum(r["source_records"] for r in rows),
        "matched_records": sum(r["matched_records"] for r in rows),
        "receipts": [str(p) for p in receipts],
        "limitation": "Counts are candidate handle coincidences, not verified identities.",
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary))


if __name__ == "__main__":
    mounted()
    mode = sys.argv[1]
    if mode == "plan":
        write_plan()
    elif mode == "hn":
        run_hn()
    elif mode == "reddit":
        run_reddit(sys.argv[2])
    elif mode == "summarize":
        summarize()
    else:
        raise SystemExit("mode must be plan|hn|reddit|summarize")
