"""Derive address/hosting metadata and a unified activity-timestamp table.

Usage: python -I sup_build_metadata.py SUPPLEMENTARY_DIR
Reads:  private_emails.jsonl, commits.jsonl (supplementary), ../emails.jsonl, ../forum_posts.jsonl
Writes: metadata/satoshi_email_addresses.json, blockchain/satoshi_activity_timestamps.csv
"""
import csv
import email.utils
import json
import os
import re
import sys
from collections import Counter, defaultdict

SUP = sys.argv[1]
SAT = os.path.dirname(os.path.abspath(SUP.rstrip("/")))


def load(p):
    with open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


priv = load(os.path.join(SUP, "private_emails.jsonl"))
commits = load(os.path.join(SUP, "commits.jsonl"))
pub_emails = load(os.path.join(SAT, "emails.jsonl"))
forum = load(os.path.join(SAT, "forum_posts.jsonl"))

# ------------------------------------------------------------ addresses
addr = defaultdict(lambda: {"sent_count": 0, "received_count": 0, "first_seen_utc": None, "last_seen_utc": None,
                            "date_header_utc_offsets_on_sent_mail": Counter(), "x_mailer": Counter(),
                            "received_relays": Counter(), "message_id_domains": Counter(), "collections": Counter()})


def upd(a, d):
    if d:
        if not a["first_seen_utc"] or d < a["first_seen_utc"]:
            a["first_seen_utc"] = d
        if not a["last_seen_utc"] or d > a["last_seen_utc"]:
            a["last_seen_utc"] = d


for r in priv:
    sa = r.get("satoshi_address")
    if not sa:
        continue
    a = addr[sa]
    a["collections"][r["collection"]] += 1
    upd(a, r["date_utc"] or r.get("date_utc_assumed"))
    if r["to_or_from"] == "from_satoshi":
        a["sent_count"] += 1
        if r["date_raw"] and r["date_basis"].startswith("RFC822"):
            m = re.search(r"([+-]\d{4})", r["date_raw"])
            if m:
                a["date_header_utc_offsets_on_sent_mail"][m.group(1)] += 1
        h = r.get("headers")
        if isinstance(h, list):  # full RFC822 headers (Trammell mbox)
            for k, v in h:
                if k.lower() == "x-mailer":
                    a["x_mailer"][v] += 1
                if k.lower() == "received":
                    a["received_relays"][re.sub(r"\s+", " ", v)[:160]] += 1
                if k.lower() == "message-id":
                    mm = re.search(r"@([^>]+)>", v)
                    if mm:
                        a["message_id_domains"][mm.group(1)] += 1
        elif isinstance(h, dict) and "raw_header_block" in h:  # CoinDesk/Finney OCR headers
            blk = h["raw_header_block"]
            for mm in re.finditer(r"^X-Mailer: (.*)$", blk, re.M):
                a["x_mailer"][mm.group(1).strip()] += 1
            for mm in re.finditer(r"^Received: (.*(?:\n\s+.*)*)", blk, re.M):
                a["received_relays"][re.sub(r"\s+", " ", mm.group(1))[:160]] += 1
            for mm in re.finditer(r"^Message-ID: <[^@]*@([^>]+)>", blk, re.M):
                a["message_id_domains"][mm.group(1)] += 1
    else:
        a["received_count"] += 1

# public mailing-list posts (addresses visible in SNI data are obfuscated; record only counts by list)
out = {
    "_note": ("Derived only from downloaded email headers in private_emails.jsonl. 'date_header_utc_offsets_on_sent_mail' "
              "counts the UTC offset written in the Date: header of mail Satoshi sent (reflects the sending client/webmail "
              "timezone setting, not necessarily Satoshi's location). Context (secondary sources, not verified here): "
              "satoshi@anonymousspeech.com and satoshi@vistomail.com were services of AnonymousSpeech (Japan-registered, "
              "servers at 124.217.253.42 per headers); satoshin@gmx.com is a GMX (Germany) freemail account; "
              "bitcoin.org was registered 2008-08-18 via anonymousspeech.com (gwern.net/doc/bitcoin/2008-nakamoto). "
              "PGP key: metadata/satoshi_pgp_public_key.asc (DSA-1024 key 0x5EC948A1, created 2008-10-30T18:19:19Z, "
              "uid satoshin@gmx.com; byte-identical copies from bitcointalk.org, SNI, web.archive.org of bitcoin.org, and the "
              "copy Satoshi emailed to Martti Malmi on 2010-12-06 (malmi-email-243))."),
    "addresses": {k: {kk: (dict(vv) if isinstance(vv, Counter) else vv) for kk, vv in v.items()} for k, v in addr.items()},
    "public_list_posts_in_existing_corpus": dict(Counter(e.get("source") for e in pub_emails)),
}
os.makedirs(os.path.join(SUP, "metadata"), exist_ok=True)
with open(os.path.join(SUP, "metadata", "satoshi_email_addresses.json"), "w") as f:
    json.dump(out, f, indent=2, ensure_ascii=False)

# ------------------------------------------------------------ activity timestamps
rows = []
for e in pub_emails:
    rows.append(("public_email:" + str(e.get("source")), str(e.get("id")), e.get("date"), "SNI archive date (UTC)", "exact"))
for p in forum:
    rows.append(("forum_post", str(p.get("id")), p.get("date"), "SNI archive date (UTC)", "exact"))
for r in priv:
    if r["to_or_from"] != "from_satoshi":
        continue
    if r["date_utc"]:
        conf = "exact" if r["date_basis"].startswith(("RFC822", "Outlook")) else "assumed_tz"
        rows.append(("private_email:" + r["collection"], r["id"], r["date_utc"], r["date_basis"], conf))
    elif r.get("date_utc_assumed"):
        rows.append(("private_email:" + r["collection"], r["id"], r["date_utc_assumed"], r["date_basis"], "assumed_tz"))
for c in commits:
    rows.append(("svn_commit", f"r{c['svn_rev']}", c["date_utc"], "SourceForge SVN server time (UTC)", "exact"))
rows = [r for r in rows if r[2]]
rows.sort(key=lambda r: r[2])
os.makedirs(os.path.join(SUP, "blockchain"), exist_ok=True)
with open(os.path.join(SUP, "blockchain", "satoshi_activity_timestamps.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["source", "id", "timestamp_utc", "basis", "confidence"])
    w.writerows(rows)
print("activity rows:", len(rows), Counter(r[0].split(":")[0] for r in rows), Counter(r[4] for r in rows))
print("range:", rows[0][2], rows[-1][2])
for k, v in out["addresses"].items():
    print(k, v["sent_count"], v["received_count"], v["first_seen_utc"], v["last_seen_utc"],
          v["date_header_utc_offsets_on_sent_mail"], list(v["x_mailer"])[:2])
