"""Collect independent public release records and source-location inventories."""
import importlib.util
import urllib.parse
from pathlib import Path

spec = importlib.util.spec_from_file_location("m", Path(__file__).with_name("98_wxforum_recovery.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
m.OUT = m.ROOT / "corpus/population/dem_public_technical"


def main():
    m.OUT.mkdir(parents=True, exist_ok=True)
    jobs = [
        ("pgpid_release_04", "https://marc.info/?l=freshmeat-news&m=119041479003781&w=2"),
        ("pgpid_release_02_lwn", "https://lwn.net/Articles/70655/"),
        ("pgpid_release_03_lwn", "https://lwn.net/Articles/77123/"),
        ("sf_pgpid_metadata", "https://sourceforge.net/rest/p/pgpid"),
        ("sf_pgpid_files", "https://sourceforge.net/projects/pgpid/files/"),
        ("freecode_pgpid", "https://freecode.com/projects/pgpid"),
        ("pgpid_availability", "https://archive.org/wayback/available?url=pgpid.sourceforge.net&timestamp=20041024"),
        ("pgpid_freshmeat_availability", "https://archive.org/wayback/available?url=freshmeat.net/projects/pgpid/&timestamp=20041024"),
        ("pgpid_sf_files_availability", "https://archive.org/wayback/available?url=sourceforge.net/projects/pgpid/files/&timestamp=20081231"),
    ]
    blocked = set()
    for label, url in jobs:
        host = urllib.parse.urlsplit(url).netloc
        if host in blocked:
            continue
        result = m.fetch(label, url)
        if any(s in result.get("error", "") for s in ("HTTP Error 403", "HTTP Error 429")):
            blocked.add(host)


if __name__ == "__main__":
    main()
