"""Fetch LessWrong comments and posts for a user via the public GraphQL API.

Usage: cand_core_fetch_lesswrong.py <userId> <outdir>
Writes raw JSON pages to outdir (comments_XXXX.json, posts_XXXX.json).
Polite: 2s between requests, stops on non-200.
"""
import json
import os
import sys
import time

import requests

URL = "https://www.lesswrong.com/graphql"
UA = "Mozilla/5.0 (research corpus collection; polite)"

COMMENT_Q = """query($uid:String,$limit:Int,$before:String){ comments(input:{terms:{view:"allRecentComments",userId:$uid,limit:$limit,before:$before}}){ results { _id postedAt userId user{username displayName} postId post{title slug} pageUrl parentCommentId contents{ html markdown } } } }"""
POST_Q = """query($uid:String,$limit:Int,$offset:Int){ posts(input:{terms:{view:"userPosts",userId:$uid,limit:$limit,offset:$offset,sortedBy:"old",includeRelatedQuestions:true}}){ results { _id postedAt userId user{username} title pageUrl isEvent draft contents{ html markdown } } } }"""


def run(q, uid, offset, limit, before=None):
    v = {"uid": uid, "limit": limit}
    if before is None:
        v["offset"] = offset
    else:
        v["before"] = before
    r = requests.post(URL, json={"query": q, "variables": v},
                      headers={"User-Agent": UA}, timeout=120)
    if r.status_code != 200:
        print("HTTP", r.status_code, r.text[:300]); sys.exit(1)
    return r.json()


def main():
    uid, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    before = sys.argv[3] if len(sys.argv) > 3 else "2100-01-01"
    for kind, q, limit in (("posts", POST_Q, 100),):
        off = 0
        while True:
            fn = os.path.join(out, f"{kind}_{off:05d}.json")
            if os.path.exists(fn):
                d = json.load(open(fn))
            else:
                d = run(q, uid, off, limit)
                json.dump(d, open(fn, "w"))
                time.sleep(2)
            res = (d.get("data") or {}).get(kind, {}).get("results") or []
            print(kind, off, len(res), flush=True)
            if len(res) < limit:
                break
            off += limit
    # comments: cursor pagination on postedAt (offset is capped server-side at 2000)
    seen = set()
    page = 0
    while True:
        fn = os.path.join(out, f"commentsc_{page:04d}.json")
        if os.path.exists(fn):
            d = json.load(open(fn))
        else:
            d = run(COMMENT_Q, uid, 0, 250, before=before)
            json.dump(d, open(fn, "w"))
            time.sleep(2)
        res = (d.get("data") or {}).get("comments", {}).get("results") or []
        new = [x for x in res if x["_id"] not in seen]
        seen.update(x["_id"] for x in res)
        print("comments page", page, "before", before, len(res), len(new), flush=True)
        if not new:
            break
        before = min(x["postedAt"] for x in res)
        page += 1


if __name__ == "__main__":
    main()
