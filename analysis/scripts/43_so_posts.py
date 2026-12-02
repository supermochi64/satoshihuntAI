"""Fetch pre-2011 Stack Overflow posts (questions+answers, with body) for early users in corpus/stackoverflow/users_early.jsonl
via the public Stack Exchange API (no key: ~300 requests/day/IP; honour 'backoff' and quota_remaining).
Order: LA-area users first, then UK/Canada users by reputation.  Resumable.  -> corpus/stackoverflow/posts.jsonl"""
import gzip, json, re, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "corpus/stackoverflow"
UA = {"User-Agent": "satoshi-research/1.0", "Accept-Encoding": "gzip"}
TO = 1293840000   # 2011-01-01


def call(path, **p):
    p.update(site="stackoverflow", filter="withbody", pagesize=100, todate=TO)
    r = urllib.request.urlopen(urllib.request.Request(f"https://api.stackexchange.com/2.3/{path}?" + urllib.parse.urlencode(p), headers=UA), timeout=60)
    raw = r.read()
    d = json.loads(gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw)
    if d.get("backoff"): time.sleep(d["backoff"] + 1)
    return d


if __name__ == "__main__":
    us = [json.loads(l) for l in open(D / "users_early.jsonl")]
    us.sort(key=lambda u: (u["tag"] != "la", -u["rep"]))
    us = [u for u in us if u["tag"] == "la" or u["rep"] >= 50]
    done = set((D / "done_users.txt").read_text().split()) if (D / "done_users.txt").exists() else set()
    todo = [u for u in us if str(u["id"]) not in done]
    print("users to fetch:", len(todo), flush=True)
    with open(D / "posts.jsonl", "a") as fo, open(D / "done_users.txt", "a") as fd:
        for i in range(0, len(todo), 100):
            seen = set(); batch = todo[i:i + 100]; ids = ";".join(str(u["id"]) for u in batch); page = 1; since = 1199145600; last = since
            while True:
                if page > 20: since, page = last, 1          # anonymous API refuses deep pages: slide the date window
                try: d = call(f"users/{ids}/posts", page=page, sort="creation", order="asc", fromdate=since)
                except urllib.error.HTTPError as e:
                    if e.code in (400, 429, 502, 503):
                        print("quota/throttle", e.code, "sleeping 1h", flush=True); time.sleep(3600); continue
                    raise
                for it in d.get("items", []):
                    if it["post_id"] in seen: continue
                    last = max(last, it["creation_date"]); seen.add(it["post_id"])
                    fo.write(json.dumps({"uid": it["owner"].get("user_id"), "name": it["owner"].get("display_name"), "type": it["post_type"],
                                         "id": it["post_id"], "created": it["creation_date"], "title": it.get("title"), "body": it.get("body"),
                                         "tags": it.get("tags")}) + "\n")
                fo.flush()
                q = d.get("quota_remaining", 0)
                if not d.get("has_more"): break
                page += 1; time.sleep(2)
                if q < 5: print("quota exhausted, sleeping 6h", flush=True); time.sleep(6 * 3600)
            for u in batch: fd.write(f"{u['id']}\n")
            fd.flush(); print("batch", i // 100, "quota", d.get("quota_remaining"), flush=True); time.sleep(2)
