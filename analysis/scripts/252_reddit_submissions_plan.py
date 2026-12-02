"""Build a revision-pinned plan for all 48 Reddit submission months in 2011–14."""
import json
import os
import re
from urllib.parse import quote

from algorithm_data_plan import BASE, get


def main():
    if not os.path.ismount("/mnt/usb"):
        raise RuntimeError("USB is unmounted")
    repo = "https://huggingface.co"
    dataset = "Avni2110/pushshift-reddit"
    api = f"{repo}/api/datasets/{dataset}"
    revision = get(api, "reddit_submissions_repo")["sha"]
    rows = get(f"{api}/tree/{revision}/original_dump/submissions?limit=1000",
               "reddit_submissions_2011_2014")
    files = []
    for row in rows:
        name = row["path"].rsplit("/", 1)[-1]
        if not re.fullmatch(r"RS_201[1-4]-(?:0[1-9]|1[0-2])\.zst", name):
            continue
        files.append(dict(kind="reddit_submissions", host="huggingface",
                          path=f"reddit_submissions_2011_2014/{name}",
                          url=f"{repo}/datasets/{dataset}/resolve/{revision}/{quote(row['path'])}?download=true",
                          size=row["size"], hashes={"sha256": row["lfs"]["oid"]},
                          source_revision=revision))
    files.sort(key=lambda row: row["path"])
    if len({row["path"] for row in files}) != 48 or len(files) != 48:
        raise RuntimeError("Expected exactly 48 submission months")
    total = sum(row["size"] for row in files)
    path = BASE / "reddit_submissions_plan.json"
    tmp = path.with_suffix(".part")
    tmp.write_text(json.dumps(dict(files=files, bytes=total), indent=2) + "\n")
    tmp.replace(path)
    print(json.dumps(dict(files=len(files), bytes=total, path=str(path))))


if __name__ == "__main__":
    main()
