"""Write corpus/candidates/<slug>/SOURCES.md from stats.json + docs.jsonl (run after cand_core_build.py)."""
import json
from collections import Counter, defaultdict

ROOT = str(__import__('pathlib').Path(__file__).resolve().parents[2] / "corpus/candidates")
RETRIEVED = "2026-11-11"

SRC_DESC = {
    "cypherpunks (venona dump)": (
        "Cypherpunks mailing list 1992-1998, yearly mbox dumps cyp-YYYY.txt from Ryan Lackey's archive "
        "(https://cypherpunks.venona.com/raw/; site currently down, fetched via Wayback Machine `id_` captures). "
        "Raw: `_shared/raw/cypherpunks/`. Attribution: exact From-address match (see list below); remailer/'nobody' "
        "senders and multi-address From lines excluded; display name must be consistent. Duplicate Message-IDs dropped. "
        "TIMESTAMPS: the dumps rewrote many Date headers. 1995-1998 headers ending '+0800' are the archive's delivery "
        "time (0-6 h after sending, verified against Message-ID timestamps), so for those `datetime_utc` comes from the "
        "Message-ID timestamp when one exists (sendmail GMT ids, Exeter GMT ids, Pine local-Pacific ids for eskimo.com) "
        "and is null otherwise (`archive_delivery_utc` kept). PST/PDT headers (1992-1997) agree with Message-ID GMT stamps "
        "to the hour in >90% of checkable cases but may be list-server rewrites (UK senders show PDT), so the author's "
        "own UTC offset is unknown there (`tz_offset_minutes` null); if the header is >15 min later than a sendmail "
        "Message-ID stamp the Message-ID time is used (`*_header_delayed`)."),
    "cryptography@metzdowd.com": (
        "Perry Metzger's cryptography list, Mailman pipermail monthly archives 2001-2015 "
        "(https://www.metzdowd.com/pipermail/cryptography/YYYY-Month.txt.gz). Raw: `_shared/raw/metzdowd_cryptography/`. "
        "Original Date headers (with sender's UTC offset) preserved. Pipermail replaced non-ASCII characters with '?'."),
    "extropy-chat@lists.extropy.org": (
        "extropy-chat list, pipermail monthly archives 2003-2014 (https://lists.extropy.org/pipermail/extropy-chat/YYYY-Month.txt). "
        "Raw: `_shared/raw/extropy_chat/`. Original Date headers."),
    "extropians mailing list (hypermail, extropians.weidai.com)": (
        "Extropians list 1996-2003, hypermail HTML archive hosted at http://extropians.weidai.com/ (per-quarter folders). "
        "Only messages listed under the candidate's name in the author indexes were fetched (1 req / 3 s); attribution "
        "re-verified from the email address in each page's hypermail metadata. `sent` (original Date header) used. "
        "Raw: `_shared/raw/extropians_lucifer/`."),
    "SL4 mailing list (hypermail, sl4.org/archive)": (
        "SL4 list (2000-2010s) hypermail archive http://sl4.org/archive/; messages under the candidate's name in the author "
        "index fetched, attribution re-verified by email address. Raw: `_shared/raw/sl4/`."),
    "bitcoin-dev / bitcoin-development mailing list": (
        "bitcoin-dev (and its SourceForge predecessor bitcoin-development) via the public-inbox mirror "
        "https://gnusha.org/pi/bitcoindev/ (search `f:adam@cypherspace.org`, mbox.gz download). Raw: `adam_back/raw/bitcoin_dev/`. "
        "Original Date headers; MIME decoded to text/plain."),
    "mail-archive.com cryptography@c2.net": (
        "Perry Metzger's moderated cryptography@c2.net list (1998-2001) via www.mail-archive.com (search by sender "
        "display name, message pages saved; raw: `_shared/raw/mail_archive_com/`). Attribution: exact display name AND "
        "the (Cloudflare-obfuscated, decoded) Message-ID domain matches the candidate's known host (best.com for Szabo, "
        "eskimo.com for Wei Dai). The archive's Date is a moderation/relay time, so `datetime_utc` comes only from "
        "calibrated Message-ID stamps (eskimo.com mutt ids = Pacific local time) and is null for Szabo's Eudora ids "
        "(local time, unknown zone)."),
    "mail-archive.com everything-list@googlegroups.com": (
        "Wei Dai's 'everything' list (founded by him in 1998) via www.mail-archive.com (the googlegroups address also "
        "holds the eskimo.com-era archive). Unmoderated: a doc is kept only if the decoded Message-ID domain is "
        "eskimo.com / weidai.com. Timestamps from calibrated eskimo.com mutt Message-IDs (Pacific local) when "
        "available, else null."),
    "mail-archive.com cryptography@wasabisystems.com": (
        "Successor moderated cryptography list (2001-2002) via www.mail-archive.com; same method as c2.net. All matches "
        "turned out to duplicate posts already present from metzdowd and were dropped as duplicates."),
    "mail-archive.com cypherpunks@minder.net": (
        "Cypherpunks CDR node minder.net (2000-2005) via www.mail-archive.com. Unmoderated, so a doc is kept only if the "
        "decoded Message-ID domain matches the candidate's own host (finney.org / eskimo.com / cypherspace.org, off.net, exeter for Adam Back). Archive dates are relay "
        "times (+1..+214 min vs. Hal's Message-IDs) so `datetime_utc` is taken from calibrated Message-ID stamps "
        "(finney.org Postfix ids = UTC, verified exact on 454 metzdowd/extropy-chat messages; Adam's cake.off.net / "
        "cypherspace.org ids = UTC, 160/162 exact; otherwise null)."),
    "bitcointalk.org": (
        "bitcointalk.org profile 'Show Posts' pages (guest view, 20 posts/page, 1 req / 3 s). Raw: `raw/bitcointalk/`. "
        "Guest view prints times in UTC (checked: Hal's msg26835 shows 07:15:13 PM = SNI's 2010-12-04T19:15:13Z). "
        "Quotes (div.quote/quoteheader) removed; code blocks kept (as in the Satoshi corpus); '&nbsp;' -> space so "
        "double spaces survive."),
    "LessWrong": (
        "LessWrong GraphQL API (https://www.lesswrong.com/graphql), comments by userId (view allRecentComments, "
        "cursor-paginated with `before`), HTML converted to text, <blockquote> removed. Raw: `raw/lesswrong/`."),
    "LessWrong (imported Overcoming Bias comment)": (
        "Same API; comments originally posted on Overcoming Bias 2006-2009 and imported into LessWrong. Their timestamps "
        "end in .000Z and the timezone handling of the import is unverified (`datetime_source` = "
        "lesswrong_api_ob_import_tz_uncertain) - treat time-of-day with caution."),
    "LessWrong post": ("LessWrong posts by the user (GraphQL `userPosts`), HTML -> text, blockquotes removed."),
    "Unenumerated (unenumerated.blogspot.com)": (
        "Nick Szabo's blog, Blogger JSON feed (https://unenumerated.blogspot.com/feeds/posts/default?alt=json, all 351 posts). "
        "Only posts whose author is Blogger profile 16820399856274245684 (Nick Szabo). `published` timestamp with its "
        "UTC offset. <blockquote> removed; long inline quotations without blockquote markup may remain. Raw: `raw/blog/`."),
    "Unenumerated blog comments": (
        "Blog comment feed (1508 comments). docs.jsonl holds only comments by the authenticated Blogger profile "
        "16820399856274245684. Comments signed with the unauthenticated name 'nick'/'Nick Szabo' (no profile link) are "
        "very probably his replies on his own blog (2009-2016, replying in his own threads) but cannot be verified: they carry the "
        "generic Blogger item class pid-385843116 shared by all Name/URL and anonymous commenters (897 comments), whereas "
        "the verified profile comments carry pid-2074739928. They are in docs_probable.jsonl, NOT docs.jsonl."),
    "Satoshi Nakamoto Institute library": (
        "Markdown transcriptions from the local clone of the Satoshi Nakamoto Institute repo "
        "(server/content/library/*.en.md, single-author items only). Dates are often year-only (kept in `date_approx`, "
        "`date` null). Markdown transcription does not preserve original whitespace. Items whose text duplicates a "
        "mailing-list post already in the corpus were dropped in favour of the dated email."),
    "weidai.com": (
        "Text pages linked from Wei Dai's home page https://www.weidai.com/ (b-money, PipeNet, attacks, short essays). "
        "Undated except b-money (1998-11, in `date_approx`) and the everything-list announcement (1998-01-15). Raw: `raw/weidai_com/`."),
    "hashcash.org papers (pdftotext)": (
        "Adam Back's single-author papers from http://www.hashcash.org/papers/ (hashcash.pdf, amortizable.pdf), "
        "pdftotext extraction, reference list removed. Raw: `raw/papers/`."),
    "rpow.net (Wayback Machine, 2004-2005 captures)": (
        "Hal Finney's RPOW website pages (Wayback captures 2004-2005), navigation column and licence boilerplate removed. "
        "Raw: `raw/rpow_net/`."),
}

FROMS = {
    "hal_finney": "hfinney@shell.portal.com, 74076.1041@CompuServe.COM ('Hal'), hal@rain.org, ghsvax!hal@uunet.UU.NET, "
                  "hal@alumni.cco.caltech.edu, hal@finney.org",
    "adam_back": "aba@dcs.ex.ac.uk, aba@dcs.exeter.ac.uk, aba@atlas.ex.ac.uk, aba@exe.ex.ac.uk, A.Back@exeter.ac.uk, "
                 "adam@cypherspace.org",
    "nick_szabo": "szabo@netcom.com, szabo@techbook.com",
    "wei_dai": "weidai@eskimo.com, weidai@weidai.com",
}

GAPS = {
    "nick_szabo": [
        "Genre-matched informal email is thin: only cypherpunks 1993-1996 (~20k words). No Szabo posts found in "
        "metzdowd cryptography (2001-2015), extropians hypermail (1996-2003), extropy-chat, SL4 or e-lang (sampled). "
        "His early-1990s Extropians-list and Usenet posts are not available as bulk archives.",
        "No informal writing 1997-2004 (between cypherpunks and the blog); that period is covered only by formal essays "
        "(SNI library, mostly year-only dates).",
        "Blog comments: only 74 profile-verified comments (2005-2007); ~190 more probable-but-unverified comments are in "
        "docs_probable.jsonl.",
        "Twitter not collected (out of genre).",
    ],
    "hal_finney": [
        "No Hal Finney posts after 2013 (ALS). bitcointalk coverage 2010-11 to 2013-08 (his whole account).",
        "Extropians hypermail (1996-2003): 1813 of 1959 indexed candidate messages fetched; the server returned HTTP 503 "
        "(throttling) and fetching was stopped as required - ~146 Hal Finney messages (mostly 1998-1999) not downloaded "
        "(rerun cand_core_fetch_extropians.py later to resume; it skips existing files). extropy-chat: Hal posted 2003-2006.",
        "Hal's 2009 bitcoin-list (SourceForge) emails not found separately; his Bitcoin emails on metzdowd are included.",
        "Hal's ~374 everything-list posts (mail-archive.com everything-list@googlegroups.com, 1998-2000s) were NOT "
        "collected (corpus already large); available if more 1998-2003 material is wanted.",
        "Overcoming Bias comments only where they were imported into LessWrong (timezone of imported timestamps uncertain).",
    ],
    "adam_back": [
        "No cypherpunks archive for 1999-2012 (the distributed-list era has no bulk archive); metzdowd covers 2001-2014 "
        "only sparsely (~170 posts).",
        "Twitter / reddit not collected. bitcoin-dev and bitcointalk posts after 2015-12-31 excluded by the date cutoff "
        "(still in raw/).",
        "Co-authored papers (e.g. Freedom/ZKS papers, sidechains) deliberately excluded.",
    ],
    "wei_dai": [
        "Informal email: cypherpunks 1994-1998, cryptography@c2.net 1998-2000, cypherpunks@minder.net 2000-2001, "
        "extropians 1997-2003, everything-list (mail-archive.com, domain-verified subset), SL4 2004-2008, metzdowd. "
        "everything-list messages whose Message-ID host could not be verified were dropped.",
        "Bulk of the corpus is LessWrong 2009-2015 comments/posts (comment-style forum writing, much later than "
        "2008-2011 and on philosophical topics).",
        "Crypto++ code comments not collected (later versions were edited by other maintainers; attribution "
        "per-line is unclear).",
        "LessWrong material after 2015-06 not downloaded / after 2015-12-31 excluded by the cutoff.",
    ],
}


def main():
    for slug in ("nick_szabo", "hal_finney", "adam_back", "wei_dai"):
        st = json.load(open(f"{ROOT}/{slug}/stats.json"))
        docs = [json.loads(l) for l in open(f"{ROOT}/{slug}/docs.jsonl")]
        name = docs[0]["author"]
        L = [f"# {name} — candidate corpus sources", "",
             f"Built {RETRIEVED} by `analysis/scripts/cand_core_build.py` (fetchers: `analysis/scripts/cand_core_fetch_*.py`; "
             "shell `curl` loops for Wayback/pipermail/feeds, documented below). Every document is the candidate's own text: "
             "quoted text, attribution lines, signatures, PGP armour, list footers and forwarded blocks are removed; "
             "messages that embed another message's header block (forwards/reposts) are dropped entirely. Whitespace inside "
             "lines is preserved exactly (double spaces after periods kept; HTML `&nbsp;` -> space). Date cutoff: "
             "2015-12-31. Near-duplicate texts (>80% shared 8-word shingles) are kept once, preferring the timestamped "
             "informal version (`duplicates` field lists dropped ids).", "",
             "## Totals by genre", "", "| genre | docs | words | date range | docs with datetime_utc |", "|---|---:|---:|---|---:|"]
        for g, v in sorted(st["by"].items(), key=lambda kv: (kv[0] != "ALL", kv[0])):
            if g.startswith("source:"):
                continue
            L.append(f"| {g} | {v['docs']} | {v['words']:,} | {v['min_date'] or 'undated'} – {v['max_date'] or 'undated'} | {v['with_datetime']} |")
        L += ["", "## Sources", "", "| source | docs | words | date range | with datetime |", "|---|---:|---:|---|---:|"]
        for g, v in sorted(st["by"].items()):
            if g.startswith("source:"):
                L.append(f"| {g[7:]} | {v['docs']} | {v['words']:,} | {v['min_date'] or 'undated'} – {v['max_date'] or 'undated'} | {v['with_datetime']} |")
        L += [""]
        for g in sorted(k[7:] for k in st["by"] if k.startswith("source:")):
            L += [f"### {g}", "", SRC_DESC.get(g, ""), ""]
        L += ["Verified From addresses used for mailing-list attribution: " + FROMS[slug], ""]
        L += ["## Words per year", "", "| year | words |", "|---|---:|"]
        for y, w in st["words_by_year"].items():
            L.append(f"| {y} | {w:,} |")
        import re
        ds = defaultdict(lambda: [0, 0])
        for d in docs:
            ds[d["source"]][0] += len(re.findall(r"[.?!]  [A-Z]", d["text"]))
            ds[d["source"]][1] += len(re.findall(r"[.?!] {1,2}[A-Z]", d["text"]))
        L += ["", "## Whitespace check: share of sentence boundaries followed by two spaces", "",
              "Platform-normalised sources (LessWrong HTML, SNI markdown, PDF extraction) cannot show double spaces "
              "even if the author typed them; compare this feature only within raw-preserving sources "
              "(mail archives, bitcointalk, Blogger).", "", "| source | two-space / all boundaries |", "|---|---:|"]
        for k, (a, b) in sorted(ds.items()):
            L.append(f"| {k} | {a}/{b} ({(a / b if b else 0):.0%}) |")
        L += ["", "## Timestamp provenance (`datetime_source`)", "", "| datetime_source | docs |", "|---|---:|"]
        for k, v in sorted(st["datetime_source"].items(), key=lambda kv: -kv[1]):
            L.append(f"| {k} | {v} |")
        L += ["", "`datetime_utc` is null when no trustworthy send time exists. `tz_offset_minutes` is the sender's own "
              "UTC offset from an original Date header / Blogger timestamp, null when unknown or possibly rewritten.", ""]
        if st.get("probable_docs"):
            L += ["## docs_probable.jsonl", "",
                  f"{st['probable_docs']} docs, {st['probable_words']:,} words of probable-but-unverified attribution "
                  "(see the blog-comments note). Not part of docs.jsonl; use only for robustness checks.", ""]
        L += ["## Gaps and caveats", ""] + [f"- {g}" for g in GAPS[slug]] + [
            "- Forwarded articles pasted without quote markers cannot always be detected; obvious forwards are dropped.",
            "- Code snippets inside posts are kept (as in the Satoshi corpus).", "",
            "## Record fields", "",
            "`id, author, title, date, datetime_utc, genre, source_url, text, words, source` plus, where applicable: "
            "`datetime_source, tz_offset_minutes, date_header, from_header, message_id, archive_delivery_utc, date_approx, "
            "attribution, note, duplicates, forum_user_id`. `words` = count of [A-Za-z0-9']+ tokens.", ""]
        open(f"{ROOT}/{slug}/SOURCES.md", "w").write("\n".join(L))
        print("wrote", slug)


if __name__ == "__main__":
    main()
