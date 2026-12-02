"""Build Satoshi commit + code-comment datasets.

Inputs (all previously downloaded, untrusted data, read-only):
  downloads/extracted/sf_revisions/all_rev_summary.txt   SourceForge `svn log -v` (r1..r252)
  downloads/extracted/sf_revisions/diff_rev_N.txt        `svn diff -r N-1:N`
  downloads/bitcoin_bare.git                             bitcoin/bitcoin git (blob-less clone)
  code/<snapshots>/                                      source snapshots copied from downloads

Outputs (in supplementary/):
  commits.jsonl                 Satoshi's SVN commits (author s_nakamoto), one per revision
  code/svn_revisions_all.jsonl  every SVN revision (all authors) for context
  code/git_mirror_satoshi_attributed.jsonl  git commits with author "Satoshi Nakamoto" (git-era mirror dups)
  code/satoshi_svn_diffs/       copies of diff_rev_N.txt for Satoshi's revisions
  code_comments.txt             prose-like comments by Satoshi (boilerplate / commented-out code excluded)
  code/code_comments_all.jsonl  every extracted comment with flags

Usage: python -I sup_build_code.py SUPPLEMENTARY_DIR
"""
import json
import os
import re
import shutil
import subprocess
import sys

SUP = sys.argv[1]
DL = os.path.join(SUP, "downloads")
SF = os.path.join(DL, "extracted", "sf_revisions")
GIT = os.path.join(DL, "bitcoin_bare.git")
CODE = os.path.join(SUP, "code")

# ---------------------------------------------------------------- SVN log
rev_re = re.compile(r"^r(\d+) \| (\S+) \| (\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) ([+-]\d{4}) \(.*?\) \| (\d+) lines?$")
revs = []
with open(os.path.join(SF, "all_rev_summary.txt"), encoding="utf-8", errors="replace") as f:
    blocks = f.read().split("-" * 72 + "\n")
for b in blocks:
    lines = b.split("\n")
    if not lines or not lines[0].startswith("r"):
        continue
    m = rev_re.match(lines[0])
    if not m:
        continue
    rev, author, dt, tz, nlines = m.groups()
    assert tz == "+0000", tz
    paths = []
    i = 1
    if i < len(lines) and lines[i].startswith("Changed paths:"):
        i += 1
        while i < len(lines) and lines[i].startswith("   "):
            paths.append(lines[i].strip())
            i += 1
    # blank line, then message (nlines lines)
    if i < len(lines) and lines[i] == "":
        i += 1
    msg = "\n".join(lines[i:i + int(nlines)]).rstrip("\n")
    revs.append({
        "svn_rev": int(rev), "author": author,
        "date_utc": dt.replace(" ", "T") + "Z", "message": msg, "changed_paths": paths,
    })
revs.sort(key=lambda r: r["svn_rev"])

# ---------------------------------------------------------------- git mapping
def git(*args):
    return subprocess.run(["git", "-C", GIT, *args], capture_output=True, text=True, check=True).stdout

log = git("log", "--all", "--format=%H%x1f%an%x1f%ae%x1f%cn%x1f%aI%x1f%cI%x1f%B%x1e", "--until=2011-06-01")
gitc = []
for rec in log.split("\x1e"):
    rec = rec.strip("\n")
    if not rec:
        continue
    h, an, ae, cn, ad, cd, body = rec.split("\x1f")
    gitc.append(dict(hash=h, an=an, ae=ae, cn=cn, ad=ad, cd=cd, body=body.strip()))

def to_utc_iso(s):
    # git %aI like 2010-08-25T00:05:37+00:00
    from datetime import datetime, timezone
    return datetime.fromisoformat(s).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

svn_git = {}
for g in gitc:
    m = re.search(r"git-svn-id: \S+@(\d+) ", g["body"])
    if m:
        svn_git.setdefault(int(m.group(1)), set()).add(g["hash"])
# fallback match by (author-date, svn author)
by_date = {}
for g in gitc:
    by_date.setdefault((to_utc_iso(g["ad"]), g["an"]), set()).add(g["hash"])

def diff_stats(rev):
    p = os.path.join(SF, f"diff_rev_{rev}.txt")
    if not os.path.exists(p):
        return None, None, []
    add = rem = 0
    files = []
    with open(p, encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("Index: "):
                files.append(line[7:].strip())
            elif line.startswith("+") and not line.startswith("+++"):
                add += 1
            elif line.startswith("-") and not line.startswith("---"):
                rem += 1
    return add, rem, files

THIRD_PARTY_HINT = re.compile(
    r"\b(thanks|gavin|tcatm|jgarzik|garzik|laszlo|blackeye|fredrik|roubert|sirius|martti|lachesis|"
    r"xunie|devrandom|teknohog|dooglus|bluematt|ArtForz|nanotube|knightmb|patch|contributed|'s)\b",
    re.I)

os.makedirs(os.path.join(CODE, "satoshi_svn_diffs"), exist_ok=True)
with open(os.path.join(CODE, "svn_revisions_all.jsonl"), "w") as fa, \
        open(os.path.join(SUP, "commits.jsonl"), "w") as fs:
    n_sat = 0
    for r in revs:
        add, rem, files = diff_stats(r["svn_rev"])
        hashes = svn_git.get(r["svn_rev"]) or by_date.get((r["date_utc"], r["author"])) or set()
        rec = {
            "hash": sorted(hashes)[0] if hashes else None,
            "git_hashes_all": sorted(hashes),
            "svn_rev": r["svn_rev"], "date_utc": r["date_utc"], "author": r["author"],
            "message": r["message"], "changed_paths": r["changed_paths"],
            "lines_added": add, "lines_removed": rem,
            "source": "https://sourceforge.net/p/bitcoin/code/ (svn log -v, via github.com/lugaxker/nakamoto-archive src/sourceforge-bitcoin-code-revisions.tgz)",
        }
        fa.write(json.dumps(rec) + "\n")
        if r["author"] == "s_nakamoto":
            rec2 = dict(rec)
            rec2["message_mentions_others_or_patch"] = bool(THIRD_PARTY_HINT.search(r["message"]))
            fs.write(json.dumps(rec2) + "\n")
            n_sat += 1
            src = os.path.join(SF, f"diff_rev_{r['svn_rev']}.txt")
            if os.path.exists(src):
                shutil.copy(src, os.path.join(CODE, "satoshi_svn_diffs", f"diff_rev_{r['svn_rev']:03d}.txt"))
print("svn revisions:", len(revs), "satoshi:", n_sat)

# git-era commits attributed to "Satoshi Nakamoto" (mirror re-commits by Gavin Andresen)
sat_msgs = {r["message"].strip(): r for r in revs if r["author"] == "s_nakamoto"}
seen = set()
with open(os.path.join(CODE, "git_mirror_satoshi_attributed.jsonl"), "w") as f:
    for g in sorted(gitc, key=lambda g: g["ad"]):
        if "Satoshi" not in g["an"] or g["an"] == "s_nakamoto":
            continue
        key = (g["ad"], g["body"])
        if key in seen:
            continue
        seen.add(key)
        msg = g["body"].strip()
        match = sat_msgs.get(msg)
        f.write(json.dumps({
            "hash": g["hash"], "author_raw": f"{g['an']} <{g['ae']}>", "committer": g["cn"],
            "date_utc": to_utc_iso(g["ad"]), "message": msg,
            "matches_svn_rev": match["svn_rev"] if match else None,
            "svn_date_utc": match["date_utc"] if match else None,
        }) + "\n")
print("git 'Satoshi Nakamoto'-attributed commits:", len(seen))

# ---------------------------------------------------------------- comments
def extract_comments(text):
    """Return list of (line_no, kind, text) for // and /* */ comments, skipping string/char literals."""
    out = []
    i, n, line = 0, len(text), 1
    while i < n:
        c = text[i]
        if c == "\n":
            line += 1
            i += 1
        elif c in "\"'":
            q = c
            i += 1
            while i < n and text[i] != q and text[i] != "\n":
                i += 2 if text[i] == "\\" else 1
            i += 1
        elif text.startswith("//", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            out.append((line, "line", text[i + 2:j]))
            i = j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j
            body = text[i + 2:j]
            out.append((line, "block", body))
            line += body.count("\n")
            i = j + 2
        else:
            i += 1
    return out

def clean_comment(lines):
    out = []
    for l in lines:
        l = l.rstrip()
        if re.fullmatch(r"\s*[/*=\-#]{3,}\s*", l):
            continue  # separator rule
        l = re.sub(r"^/+", "", l)       # '///' continuation slashes
        l = re.sub(r"^\s?\*? ?", "", l) if l.lstrip().startswith("*") else l
        out.append(l[1:] if l.startswith(" ") else l)
    while out and not out[0].strip():
        out.pop(0)
    while out and not out[-1].strip():
        out.pop()
    return out


def group_line_comments(cmts):
    """Merge consecutive // comments on adjacent lines into one block."""
    groups = []
    for ln, kind, t in cmts:
        if kind == "line" and groups and groups[-1]["kind"] == "line" and groups[-1]["end"] == ln - 1:
            groups[-1]["lines"].append(t)
            groups[-1]["end"] = ln
        else:
            groups.append({"kind": kind, "start": ln, "end": ln, "lines": [t] if kind == "line" else t.split("\n")})
    return groups

BOILER = re.compile(r"Copyright \(c\)|Distributed under the MIT|opensource\.org/licenses|file license\.txt", re.I)
CODEY = re.compile(r"(;\s*$|^\s*[{}]\s*$|^\s*(if|for|while|return|else|printf|#)\b|\w+\(.*\)\s*;?\s*$|==|->|::)")

def classify(text):
    lines = [l.strip() for l in text.split("\n") if l.strip() and not re.fullmatch(r"[/*=\-\s]+", l.strip())]
    if not lines:
        return "empty"
    if BOILER.search(text):
        return "boilerplate"
    codey = sum(1 for l in lines if CODEY.search(l))
    if codey / len(lines) >= 0.5:
        return "commented_out_code"
    return "prose"

# third-party / generated files to exclude from Satoshi attribution
EXCLUDE_FILE = re.compile(r"(^|/)(sha\.cpp|sha\.h|uibase\.cpp|uibase\.h|cryptopp/.*|json/.*|strlcpy\.h|sha256\.cpp)$")

snapshots = [
    ("prerelease_2008-11", "Nov 2008 pre-release code sent to Ray Dillinger/Hal Finney/James Donald, published by Ray Dillinger (bitcointalk topic 382374)"),
    ("v0.1.0_2009-01-08", "Bitcoin v0.1.0 release source"),
    ("v0.1.3_2009-01-12", "Bitcoin v0.1.3 source"),
    ("svn_r1_v0.1.5_2009-08-30", "SourceForge SVN r1 (v0.1.5 code, committed by sirius-m, written by Satoshi)"),
]
records = []
seen_text = set()
for snap, desc in snapshots:
    root = os.path.join(CODE, snap)
    for dp, _, fns in os.walk(root):
        for fn in sorted(fns):
            if not fn.endswith((".cpp", ".h")):
                continue
            rel = os.path.relpath(os.path.join(dp, fn), root)
            if EXCLUDE_FILE.search(rel):
                continue
            with open(os.path.join(dp, fn), encoding="latin-1") as f:
                txt = f.read().replace("\r\n", "\n")
            for g in group_line_comments(extract_comments(txt)):
                body = "\n".join(clean_comment(g["lines"]))
                norm = re.sub(r"\s+", " ", body).strip()
                dup = norm in seen_text
                seen_text.add(norm)
                records.append({"source": snap, "file": rel, "line": g["start"], "kind": g["kind"],
                                "class": classify(body), "duplicate_of_earlier": dup, "text": body})

# comments in lines added by Satoshi's SVN commits
for r in revs:
    if r["author"] != "s_nakamoto":
        continue
    p = os.path.join(SF, f"diff_rev_{r['svn_rev']}.txt")
    if not os.path.exists(p):
        continue
    cur = None
    added = {}
    with open(p, encoding="latin-1") as f:
        for line in f:
            if line.startswith("Index: "):
                cur = line[7:].strip()
                added[cur] = []
            elif cur and line.startswith("+") and not line.startswith("+++"):
                added[cur].append(line[1:].rstrip("\n").rstrip("\r"))
            elif cur:
                added[cur].append(None)  # break in added run
    for fn, lines in added.items():
        if not fn.endswith((".cpp", ".h")) or EXCLUDE_FILE.search(fn):
            continue
        # split into runs of consecutive added lines
        runs, run = [], []
        for l in lines:
            if l is None:
                if run:
                    runs.append(run)
                run = []
            else:
                run.append(l)
        if run:
            runs.append(run)
        for run in runs:
            for g in group_line_comments(extract_comments("\n".join(run))):
                body = "\n".join(clean_comment(g["lines"]))
                norm = re.sub(r"\s+", " ", body).strip()
                dup = norm in seen_text
                seen_text.add(norm)
                records.append({"source": f"svn_r{r['svn_rev']}", "file": fn, "line": None, "kind": g["kind"],
                                "class": classify(body), "duplicate_of_earlier": dup, "text": body,
                                "commit_date_utc": r["date_utc"],
                                "commit_message_mentions_others": bool(THIRD_PARTY_HINT.search(r["message"]))})

with open(os.path.join(CODE, "code_comments_all.jsonl"), "w") as f:
    for rec in records:
        f.write(json.dumps(rec) + "\n")

prose = [r for r in records if r["class"] == "prose" and not r["duplicate_of_earlier"]]
words = 0
with open(os.path.join(SUP, "code_comments.txt"), "w") as f:
    f.write("# Code comments written by Satoshi Nakamoto (prose-like comments only; license boilerplate,\n"
            "# commented-out code and exact duplicates removed; third-party files sha.cpp/sha.h (Crypto++),\n"
            "# cryptopp/, json/ and wxFormBuilder-generated uibase.* excluded).\n"
            "# Full set with flags: code/code_comments_all.jsonl. Comments from SVN diffs whose commit message\n"
            "# credits another person are marked [CREDITS-OTHERS] -- authorship of those may not be Satoshi's.\n\n")
    for r in prose:
        tag = f"{r['source']} {r['file']}" + (f":{r['line']}" if r["line"] else "")
        if r.get("commit_date_utc"):
            tag += f" ({r['commit_date_utc']})"
        if r.get("commit_message_mentions_others"):
            tag += " [CREDITS-OTHERS]"
        f.write(f"### {tag}\n{r['text']}\n\n")
        words += len(r["text"].split())
from collections import Counter
print("comments total:", len(records), Counter(r["class"] for r in records))
print("prose unique:", len(prose), "words:", words)
print("by source:", Counter(r["source"].split('_')[0] if r['source'].startswith('svn_r') and not r['source'].startswith('svn_r1_') else r['source'] for r in prose))
