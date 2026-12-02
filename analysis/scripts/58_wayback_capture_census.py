"""Census public Wayback captures for identity-relevant sites through 2011."""
from __future__ import annotations

import concurrent.futures as cf
import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "analysis/results/source_discovery/wayback_capture_census.json"
TARGETS = {
    # Direct Satoshi/project infrastructure.
    "bitcoin_org": ("bitcoin.org/*", "2008", "2011"),
    "bitcoin_sourceforge": ("bitcoin.sourceforge.net/*", "2008", "2011"),
    "sourceforge_bitcoin_project": ("sourceforge.net/projects/bitcoin/*", "2008", "2011"),
    "sourceforge_s_nakamoto": ("sourceforge.net/u/s_nakamoto/*", "2008", "2012"),
    "p2pfoundation_satoshi": ("p2pfoundation.ning.com/profile/SatoshiNakamoto*", "2008", "2012"),
    "p2pfoundation_bitcoin": ("p2pfoundation.ning.com/*bitcoin*", "2008", "2011"),
    "anonymousspeech": ("anonymousspeech.com/*", "2007", "2010"),
    "vistomail": ("vistomail.com/*", "2007", "2010"),
    # High-signal communities and author populations.
    "wxformbuilder": ("wxformbuilder.org/*", "2005", "2011"),
    "wxwidgets_forums": ("forums.wxwidgets.org/*", "2004", "2010"),
    "financial_cryptography": ("financialcryptography.com/mt/archives/*", "2004", "2010"),
    "unenumerated": ("unenumerated.blogspot.com/*", "2004", "2010"),
    "or_talk": ("archives.seul.org/or/talk/*", "2001", "2010"),
    "freenet_lists": ("freenetproject.org/pipermail/*", "1999", "2010"),
    "pokerai": ("pokerai.org/*", "2004", "2010"),
    "crowsnest_dgc": ("crowsnest.ws/*", "2000", "2010"),
    "cryptopp_mailarchive_users": ("mail-archive.com/cryptopp-users@googlegroups.com/*", "2005", "2010"),
    "cryptopp_mailarchive_eskimo": ("mail-archive.com/cryptopp-list@eskimo.com/*", "1999", "2010"),
    "codeguru_forums": ("forums.codeguru.com/*", "1999", "2010"),
    "joel_software_forums": ("discuss.joelonsoftware.com/*", "2000", "2010"),
    "mises_forum": ("mises.org/Community/forums/*", "2004", "2010"),
    "i2p_forum_de": ("forum.i2p2.de/*", "2003", "2010"),
    "i2p_forum_net": ("forum.i2p.net/*", "2003", "2010"),
    "freenet_lists_alt": ("lists.freenetproject.org/pipermail/*", "1999", "2010"),
    "tor_devel": ("archives.seul.org/or/dev/*", "2001", "2010"),
    "twoplustwo_forum": ("forumserver.twoplustwo.com/*", "2004", "2010"),
    "wxwidgets_wiki": ("wiki.wxwidgets.org/*", "2004", "2010"),
    "wxformbuilder_sourceforge": ("sourceforge.net/p/wxformbuilder/*", "2005", "2011"),
    "advogato_diaries": ("advogato.org/person/*/diary.html", "1999", "2010"),
}
FIELDS = "timestamp,original,mimetype,statuscode,digest,length"


def census(item: tuple[str, tuple[str, str, str]]) -> dict:
    label, (url, start, end) = item
    params = urllib.parse.urlencode({
        "url": url,
        "from": start,
        "to": end,
        "output": "json",
        "fl": FIELDS,
        "filter": "statuscode:200",
        "collapse": "digest",
        "showResumeKey": "true",
    })
    endpoint = "https://web.archive.org/cdx/search/cdx?" + params
    req = urllib.request.Request(endpoint, headers={"User-Agent": "satoshi-public-corpus/1.0 (capture census)"})
    try:
        with urllib.request.urlopen(req, timeout=300) as response:
            data = json.load(response)
        header = data[0] if data and isinstance(data[0], list) else FIELDS.split(",")
        rows = [dict(zip(header, row)) for row in data[1:] if isinstance(row, list)]
        resume = next((x for x in reversed(data) if isinstance(x, str)), None)
        return {"label": label, "pattern": url, "from": start, "to": end,
                "endpoint": endpoint, "captures": rows, "count": len(rows),
                "resume_key": resume, "error": None}
    except Exception as exc:
        return {"label": label, "pattern": url, "from": start, "to": end,
                "endpoint": endpoint, "captures": [], "count": 0,
                "resume_key": None, "error": repr(exc)}


def main() -> None:
    prior = {}
    if OUT.exists():
        try:
            prior = {row["label"]: row for row in json.loads(OUT.read_text()).get("targets", [])}
        except Exception:
            prior = {}
    with cf.ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(census, TARGETS.items()))
    # A transient CDX refusal must never erase a previously successful census.
    results = [prior[row["label"]] if row.get("error") and prior.get(row["label"], {}).get("count", 0) else row
               for row in results]
    results.sort(key=lambda x: x["label"])
    payload = {"generated_at": datetime.now(timezone.utc).isoformat(), "targets": results}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    for row in results:
        print(row["label"], row["count"], row["resume_key"], row["error"], flush=True)


if __name__ == "__main__":
    main()
