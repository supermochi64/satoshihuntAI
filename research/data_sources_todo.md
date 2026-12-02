# Uncrawled public data that could identify Satoshi (13 Nov 2026)

**1 Dec 2026 coverage audit:** the current prose gap register and acquisition
order are in `research/prose_source_gap_audit_2026-12-01.md`. The leading
omissions are the anti-state.com population, P2P Foundation Ning population,
post-level parsing of the held early-BitcoinTalk WARC, Freedomain's historical
population, Two Plus Two's live legacy Software archives, the restored Mises
Community, and ingestion of already-held blog comments. “Raw held,”
“post-level,” “store” and “ranked” are tracked separately. A new Freedomain
sitemap inventory has 13,042 current topics; it does not yet contain bodies.

**26 Nov 2026 update:** see `research/data_collection_campaign_2026-11-26.md`
for the new collection round. Server Fault, Super User and the official
MetaFilter timing/user tables are now acquired; arXiv cs.CR metadata, PokerAI
Wayback payloads, SourceForge releases and the Reddit/HN ↔ 2008–10 Usenet
candidate-link index are active or queued. The complete public C Board static
archive is a newly identified route. Same-handle links are not verified
identities. Software Heritage mass coverage requires an Athena join, not abuse
of its point API, and paid queries need explicit approval.

Already covered (not repeated here): 624 Usenet groups (all uk.*, microsoft.public.*, comp.lang.c++*, comp.os.ms-windows.*, sci.crypt, alt.privacy/security, rec.gambling.*, shareware, visa/immigration), cypherpunks, cryptography (metzdowd, c2net), coderpunks, extropy, e-lang, p2p-hackers/research, hashcash, anonp2p, dbs, e-gold-list/tech, bitcoin-list, Gmane toolchain lists (boost.user, mingw.user, openssl.user, wxwidgets.devel, pokersource), Wikipedia anon and registered-editor data, Tor consensuses Dec 2008–Mar 2009, official Tor exit lists Feb 2010–Dec 2011, public Bitcoin IRC from September 2010 onward, Satoshi's posts, public emails, published private emails, SVN and code, blocks 0–120,000, BritishExpats, original release archives/binaries and derived PE/archive/build-machine forensics, the public Bryan Bishop Bitcoin/Satoshi preservation tree, and public COPA/court records plus the 232-document-path derived trial-text set.

Profile the sources are chosen for: Windows MFC-era C++, LA Covad DSL, -ize spelling plus British forms (Canadian / Oxford English), double spacing, UK-DST clock, reads primary papers, Crypto++ SHA-256, wxWidgets/wxFormBuilder, Berkeley DB, poker stubs in v0.1, e-gold awareness, Tor user from Feb 2009, libertarian tone.

## Tier 1: direct traces of Satoshi or the most targeted populations
1. **DONE 2026-11-13: binary and archive forensics of the Bitcoin 0.1.x releases.** `corpus/satoshi/supplementary/release_forensics/` now contains archive hashes/listings, all extracted-file hashes/timestamps, PE COFF link times, and identity-relevant embedded strings. No executable was run. Continue only with resource/version/debug-directory parsing or reproducible-build comparisons.
   - https://sourceforge.net/projects/bitcoin/files/Bitcoin/
   - the bitcoin-0.1.0.rar attachment on the metzdowd list (https://www.metzdowd.com/pipermail/cryptography/2009-January/)
   - https://github.com/benjiqq/bitcoinArchive and the nakamoto archives we already cloned
2. **PARTIAL 2026-11-14: court and trial disclosures, which may include full email headers.** `corpus/public_records/` contains the current judiciary judgments and every PDF linked from Bitcoin Legal Defense Fund's case index (122 PDFs; one stale 404 retained in the manifest). It now also contains the complete public 1,179-chunk Hugging Face COPA extraction covering 232 distinct trial-document paths in 11 folders, with a path index and pinned repository metadata. Original COPA trial-bundle PDFs not linked publicly and the CourtListener set remain gaps.
   - COPA v Wright, UK High Court 2024: judgment and published trial documents. https://www.judiciary.uk (search "COPA v Wright"); https://opencryptoalliance.org
   - Kleiman v. Wright, S.D. Fla. 9:18-cv-80176: CourtListener RECAP exhibits. https://www.courtlistener.com/?q=%22Kleiman%22+%22Wright%22
   - Martti Malmi's published Satoshi emails: https://mmalmi.github.io/satoshi/
   - Check every header for Received lines, X-Originating-IP, Message-ID host and client date offset.
3. **PARTIAL 2026-11-13: Crypto++ users list.** The Gmane Crypto++ population is collected as 5,396 JSONL messages in `corpus/population/gmane2/gmane.comp.encryption.cryptopp.jsonl`. Google Groups and any older `cryptopp-list@eskimo.com` messages absent from that Gmane series remain to be reconciled.
   - https://groups.google.com/g/cryptopp-users
   - older cryptopp-list@eskimo.com copies via Wayback or mail-archive.com
4. **DONE FOR ALL RESOLVED UMBRELLAS 2026-11-14: Canadian, LA, and Commonwealth Usenet hierarchies.** Completed locally all 109 original archives in the 2.16 GB `usenet-can` umbrella, plus every original archive in `usenet-la`, `usenet-ca`, `usenet-tor`, `usenet-ont`, `usenet-bc`, `usenet-ab`, `usenet-qc`, and `usenet-ie` (145 files / 4.07 GB). Completed remotely every original archive in `usenet-ott`, `usenet-nz`, and `usenet-aus` (271 files / 7.57 GB). All publisher MD5/SHA-1 and ZIP CRC checks pass. No exact `usenet-socal` umbrella was found. Remote manifests and publisher metadata are mirrored locally under `analysis/results/remote_collections/regional_hierarchies/`.
   - Canada: https://archive.org/details/usenet-can, usenet-tor, usenet-ont, usenet-bc, usenet-ott, usenet-ab, usenet-qc
   - LA and California: usenet-la, usenet-ca
   - Commonwealth controls: usenet-aus, usenet-nz, usenet-ie
5. **DONE for requested public raw dump files, 2026-11-16: Stack Overflow Posts, Comments, Users.** All three archives (31,014,582,280 bytes) downloaded and publisher hashes verified on the box. Public ID/display-name export complete (22,484,235 rows); Comments 2008–2014 export complete (29,532,598 rows), Posts export running. Keep stable IDs, later-edit/editor/license metadata and mutable-name ambiguity; minimal normalized labels omit location/biography/contact fields. See `research/algorithm_data_expansion.md`. https://archive.org/details/stackexchange
6. **PARTIAL 2026-11-16: wxWidgets user community.** Historical wx-users acquired: 62,480 retained pre-2009/undated IDs; wx-devel 109,002 resolved. Four additional wxWindows Usenet archives (180,809,708 bytes) checksum-verified. Public forum database remains a gap.
   - Correct historical wx-users group: **gmane.comp.lib.wxwindows.general**; similarly named wxwidgets.general is nearly empty.
   - https://forums.wxwidgets.org/ (phpBB, 2004+)
   - wxFormBuilder forum and tracker: https://sourceforge.net/projects/wxformbuilder/ and the Wayback copy of wxformbuilder.org forum
7. **Pre-2009 Windows C++ code by named authors (code-fingerprint lens).** Look for fX bools, vch, CRITICAL_BLOCK, `#define  X` with two spaces, loop macro, apps-Hungarian.
   - Planet Source Code archive: https://github.com/Planet-Source-Code
   - CodeProject articles and source zips via Wayback only (live site has a bot check): https://web.archive.org/cdx/search/cdx?url=codeproject.com/KB/*
   - CodeGuru articles and forums: https://www.codeguru.com/ , https://forums.codeguru.com/
   - Google Code Archive: https://code.google.com/archive/
   - Software Heritage, which holds all of SourceForge CVS/SVN: https://archive.softwareheritage.org/api/1/
8. **PARTIAL: Wikipedia registered editors of e-cash, crypto and p2p articles before 2009.** A targeted set of 77 registered-editor corpora is present in `corpus/population/wiki_registered/`, alongside the anonymous-edit population. A systematic dump-wide pass over every related article and talk page remains a gap. Covers Hashcash, B-money, Digital gold currency, Electronic money, Proof-of-work, Merkle tree, Byzantine fault tolerance, E-gold, Timestamping.
   - Dumps (stub-meta-history plus talk pages for stylometry): https://dumps.wikimedia.org/enwiki/

## Tier 2: populations that fit parts of the profile
9. **Financial Cryptography blog comments, 2004–2009 (Ian Grigg et al.).** https://financialcryptography.com/mt/archives/
10. **Nick Szabo's Unenumerated comments,** including bit gold 2005 and 2008. https://unenumerated.blogspot.com/
11. **Joel on Software and Business of Software forums.** These had many self-employed Windows micro-ISV developers. Via Wayback: discuss.joelonsoftware.com
12. **Tor, Freenet and I2P user lists,** for LA or Commonwealth-spelling posters.
    - or-talk: https://archives.seul.org/or/talk/
    - Freenet pipermail (Wayback)
    - forum.i2p (Wayback)
    - Gmane tor groups
13. **PARTIAL 2026-11-13: Digital-gold-currency Yahoo Groups.** Resolved 66 candidate WARC/CDX payloads by exact filename, size, SHA-1 and MD5. Internet Archive exposes the metadata but the payloads require authentication or return 403, so no access control was bypassed. Crowsnest produced no pre-2011 distinct-digest CDX captures under the tested domain.
14. **Poker-software developer forums.** v0.1 contains poker stubs, and the author was on the pokersource list.
    - pokerai.org (Wayback)
    - Two Plus Two software forum: https://forumserver.twoplustwo.com/
15. **Berkeley DB community.**
    - Oracle Berkeley DB forum (2006+) via Wayback
    - gmane.comp.db.berkeley* if present
    - comp.databases.berkeley-db (Usenet)
16. **DONE 2026-11-13: other Gmane groups near the toolchain.** All 33 planned group shards now reconcile exactly: 186,365 planned article IDs and 186,365 stored JSONL messages, zero unaccounted IDs. The repaired collector tolerates malformed MIME charsets, preserves unusual multipart text, flushes per article, and logs server-unavailable responses.
    - openssl.devel
    - wxwidgets.general
    - mingw-w64
    - boost.devel
    - (msys)
17. **DONE 2026-11-13: Hacker News 2006–2010.** All 51 monthly Parquet partitions from site inception through December 2010 are in `corpus/population/hacker_news_2006_2010/` (448,035,098 bytes), with a URL/size/SHA-256 manifest. Source: the `open-index/hacker-news` monthly mirror of the public HN archive/BigQuery corpus.
18. **DONE 2026-11-13: Reddit 2005–2010.** The complete monthly public comments and submissions corpus is in `corpus/population/reddit_2005_2010/`: 128 Zstandard files, 8,663,510,424 bytes. Every file's computed SHA-256 matches its published Hugging Face LFS SHA-256; the manifest preserves both values and source URLs. This uses the ArcticShift/Pushshift historical mirror, since the former Pushshift host is gone.
19. **DONE 2026-11-13: Slashdot and Kuro5hin comments.** Downloaded the 5,049,530,680-byte 35-million-comment Slashdot JSON/XZ corpus and 74 high-value original Kuro5hin text/archive/index objects (3,706,476,709 bytes), all verified against Internet Archive publisher hashes.
20. **Libertarian and Austrian-economics venues.**
    - Mises.org blog and forum (Wayback)
    - Usenet alt.politics.libertarian, talk.politics.libertarian, sci.econ, misc.invest.*
21. **Other British-in-LA and Canadian-in-LA venues.**
    - expatforum.com
    - "Brits in LA" Meetup pages (Wayback)
    - Telegraph expat forum (Wayback)

## Tier 3: small, cheap checks on Satoshi's own infrastructure
22. **PARTIAL 2026-11-13: SourceForge account/project traces.** Snapshotted the eight surviving public Bitcoin project, code, activity, news, and discussion API endpoints under `corpus/satoshi/supplementary/downloads/sourceforge_public_api/`. The `s_nakamoto` profile/API now returns 404, and non-public account subscriptions or login metadata are out of scope. https://sourceforge.net/u/s_nakamoto/profile/ ; Allura REST https://sourceforge.net/rest/u/s_nakamoto/profile
23. **Early bitcoin.org and the SourceForge forum on Wayback:** HTML generator tags, server headers, file paths. https://web.archive.org/cdx/search/cdx?url=bitcoin.org*&to=2010
24. **p2pfoundation Ning profile:** sign-up date, profile fields, friends. Wayback http://p2pfoundation.ning.com/profile/SatoshiNakamoto
25. **Seed IPs in the v0.2/0.3 source and early bitcointalk debug.log pastes.** Look for 68.164.x and other Satoshi-node addresses.
26. **DONE 2026-11-14: Tor exit lists overlapping the Satoshi era.** Downloaded all 23 official TorDNSEL monthly archives from the first available month (February 2010) through December 2011. All XZ integrity checks pass. A streamed index preserves 22,523,252 address observations from 16,069 snapshots, covering 231,889 unique exit addresses and 40,209 relay fingerprints with every relevant timestamp. https://collector.torproject.org/archive/exit-lists/
27. **DONE THROUGH HEIGHT 120,000 2026-11-13: blockchain beyond block 50k.** Heights 0–120,000 are present with header and coinbase metadata. All 120,001 reconstructed header hashes, chain links, genesis, and proof-of-work checks pass. Full transaction bodies remain a separate, much larger potential extension.
28. **Historical WHOIS and passive DNS** for bitcoin.org, vistomail.com and anonymousspeech.com. Wayback captures of whois pages; free tiers of DNS-history services.
29. **PARTIAL 2026-11-14: public Bitcoin IRC logs.** Preserved the complete downloadable `diyhpl.us` aggregate containing `#bitcoin-dev` from 22 September 2010, `#bitcoin-otc` from 4 June 2011, and `#bitcoin-core-dev` from 1 March 2016 through 30 June 2018. Earlier logs, other channels, private messages, and anything never publicly logged remain unavailable and are not inferred from this archive.

## Blocked by CAPTCHA or bot check (I don't bypass these; the user can open them in their own browser)
- Google Scholar "cited by" (Massias 1999, HS97)
- CodeProject live
- BritishExpats live
- Semantic Scholar API (429)
- Experts-Exchange (paywall)

## BitcoinTalk early-post gap — acquisition update, 16 November 2026

**Public bulk corpus acquired; completeness still partial.** Figshare `BitcoinTemporalGraph` v1 provides 14,067,713 observed posts, November 2009–January 2024; 817,657 dated 2009–2012 exported separately. Full archive MD5 verified. Independent archived raw responses for 199,986 low-numbered topics downloaded via 25 coalesced WARC ranges (2.92 GB); both source CDX indexes checksum-verified. See `research/bitcointalk_bulk_acquisition.md` and `analysis/results/bitcointalk_bulk/`; bulk on `/mnt/usb/satoshis_data/bitcointalk_bulk/` on the box. Remaining: audit omitted/deleted/long-topic coverage, parse/deduplicate raw response messages, validate publisher text normalization before writer-verifier ingestion. A forum-wide database dump and original 2009–2012 snapshots are not claimed.

## Algorithm collection checkpoint — 16 November 2026

The detailed, current coverage register is `research/algorithm_data_expansion.md`; small machine-readable manifests are in `analysis/results/algorithm_data_expansion/`. **All 48 Reddit comment months and all 48 HN monthly partitions for 2011–2014, and Stack Overflow Posts/Comments/Users, are downloaded and publisher-hash verified (99 files / 157.35 GB).** BitcoinTalk 2013–2014 exports add 2,761,141 observed posts. All 249 requested/related Usenet archives are hash-verified. Thirteen Gmane groups resolved 447,164 selected retained IDs; Metzdowd 95 monthly objects and both Zenodo Cypherpunks CSV variants complete.

Remaining gaps: complete developer-forum databases not found; tested ArchiveBot payloads require authentication (401). Independent Common Crawl selected 339,380 public captures, but only **933 payloads acquired**; explicit HTTP503 SlowDown persisted after cooldown and a one-worker/two-second retry, so collection stopped. No further automatic retry active. wx forum database still missing. Usenet/list retention gaps remain; no literal full lifetime coverage claimed. U9 strict pre-Nov-2008 text is 24,707 raw words (24,637 after exact-text deduplication), below 30k, with no changed verdict. Stack Overflow comments export completed (29,532,598 rows, 2008–2014); Posts normalization still runs independently of completed raw acquisition. Matching handles are unverified links, not training ground truth.

## Additional compiler-list acquisition — 16 November 2026, 22:04 UTC

Online public technical recovery under the already documented U9 posting identifiers added **220 distinct message IDs**: 178 pre-2009, including 168 pre-Nov-2008 / 15,407 raw technical words; 42 later technical messages separate. Seven compiler mirrors checked, all 222 selected retained IDs recovered, one uncertain match excluded and one strict crosspost deduplicated. Combined strict pre-November source collection now 481 records / 40,114 raw words (480 exact-text-unique / 40,044 words). This closes the earlier **raw-word-count** shortfall, while prose/code/quote cleanup and method validation remain separate. No new score or model change. Actual public 2005 BFD patch, maintainer acceptance and official binutils 2.16.1 source collected. Report `research/u9_public_technical_online.md`; data `analysis/results/u9_public_technical_online/`, bulk on box. Slower official monthly-index sweep remains partial/running. No personal-life investigation or new external identity links.

## Not public (out of reach by rule)
- Covad subscriber records
- anonymousspeech, GMX and vistomail logs
- SourceForge login IPs
- Freenode server logs
- Gavin Andresen's and other unreleased private correspondence

## Wide acquisition round — 19 November 2026 (Claude)

Goal: every public source that could hold Satoshi's other writing or code and was not yet held. Scripts 165–170; all polite (stop on 403/429), public pages and public datasets only.
State at 13:30; update the status column when a stream finishes.

| # | Source | What | Where | Script | Status |
|---|---|---|---|---|---|
| W1 | Hugging Face `nyuuzyou/google-code-archive` (public) | whole Google Code archive: 488,618 projects, 65.8 M files (C++ 5.1 M, C 4.2 M), 50 GB | counts only: `analysis/cache/gcode/part_*.json` (box); projects pulled on demand to `satoshis_ssd/gcode/src` | `167_gcode_screen.py scan/rank/pull` | RUNNING (naming-dialect screen 164 per project) |
| W2 | Hugging Face `nyuuzyou/ms-codeplex-archive` (public) | CodePlex 2006–17: 38,087 projects, 5.0 M files, 3.8 GB | same as W1 | 167 with other URL | QUEUED after W1 |
| W3 | Hugging Face `nyuuzyou/nntp-text-387m` (public) | all text Usenet 2002–2026: 386.6 M messages, 159,345 groups, 204 GB; addresses redacted, display names and Message-IDs kept | filtered (2002–2010, English hierarchies, own text ≥ 20 words; about 30 % kept) to `satoshis_ssd/store_tmp/nntp/` | `168_nntp_ingest.py`, then `reshard` | RUNNING |
| W4 | archive.org Giganews collection, everything technical/political/regional not yet ingested | 10,545 mbox files, 138 GB: all of comp, sci, misc, talk, news, the rest of microsoft.public, borland.public, aus, nz, can, gnu, chosen alt (with full addresses, 1990–2012) | streamed to `satoshis_ssd/store_tmp/usenet3/`; plan `analysis/cache/usenet3_plan.tsv` | `140_text_store.py ingest usenet3` | RUNNING |
| W5 | Gmane NNTP, 38 more lists | GnuPG, cryptlib, libtom, OpenPGP/PKIX/TLS/CFRG/S-MIME/SAAG, Mozilla crypto, MUTE, WASTE, Dev-C++, MSVC, gcc-help, Subversion/TortoiseSVN users, Inno Setup, SQLite, Bugtraq, game developers; before 2009 | `corpus/population/gmane4/` (box) | `165_gmane_wide.py` | RUNNING |
| W6 | forums.wxwidgets.org (phpBB, live) | partial historical holding: 16,876 topic IDs / 68,380 posts; prose and code blocks separate | `corpus/population/wxforum_live/posts.jsonl` (box) | `170_wxforum_live.py` | STOPPED / POLICY-CLOSED 1 Dec 2026: current robots/content signals disallow ChatGPT/AI-agent access and AI training. Do not resume bodies without permission. |
| W7 | Planet Source Code on GitHub (organisation Planet-Source-Code, 16,662 repositories) | Windows hobby/shareware submissions; C/C++ world = suffix `__3-` | list `analysis/cache/sfpop/psc_list_*.json`; code to `satoshis_ssd/psc/` | `166_psc_fetch.py list/fetch` | LISTING (60 requests/h per machine) |
| W8 | Schneier on Security comments Oct 2004–Dec 2008 | security/cryptography readers | `corpus/population/blog_comments/schneier.jsonl` (laptop) | `169_blog_comments.py schneier` | RUNNING |
| W9 | Unenumerated (Nick Szabo) comments, all | 1,508 comments | `…/blog_comments/unenumerated.jsonl` | `169 blogger HOST` | DONE |
| W10 | Financial Cryptography blog comments | entries 1–684 (2003–2006) from the live site (403 from 685 on, not retried); **entries 685–1450 from the Wayback Machine** (`analysis/cache/wb_fc.tsv`, timestamp 2013 = nearest capture) | `…/blog_comments/financialcryptography.jsonl`; raw Wayback pages `corpus/wayback/fc_wb/` (laptop) | `169 fc`; `153_wayback_fetch.py list fc_wb …` | RUNNING via Wayback (parser for the Wayback payloads still to write: same Movable Type markup as `169 fc`) |
| W11 | Freedom to Tinker comments 2002–2008 | security/policy readers | `…/blog_comments/freedom_to_tinker.jsonl` | `169 citp` | RUNNING |
| W12 | Overcoming Bias / early LessWrong comments before 2009 | public GraphQL API; Hal Finney and Wei Dai wrote there | `…/blog_comments/overcomingbias_lw.jsonl` | `169 lw` | RUNNING |
| W13 | Wayback: The Old New Thing 2003–08 (2,280 posts with comments); old Joel on Software forum (10,614 pages) | Win32 veterans; self-employed Windows developers | `corpus/wayback/devforums/` (laptop); list `analysis/cache/wb_devs2.tsv` (ONT first, then old JoS) | `153_wayback_fetch.py list devforums …`, parser `172_devforums_parse.py` | QUEUED behind W10 on the one Wayback stream (765 ONT pages done) |
| W14 | archive.org item `warc_discuss_joelonsoftware_com_20160513` (public, collection warczone, 75 GB WARC) | Joel on Software discussion groups 2004–2012 (joel, biz, design, dotnet, interview): 48,358 topics. Only the thread records are read, by HTTP range at the offsets of the item's CDX (0.5 GB) | `corpus/population/devforums/jos_warc.jsonl` (box); index `satoshis_ssd/jos/{jos.cdx.gz,sel.cdx}` | `174_jos_warc.py` | RUNNING (about 120 pages/min, 4 connections) — replaces the Wayback route for the new JoS forum |
| W15 | IETF mailing-list archive, official rsync `rsync.ietf.org::mailman-archive` | 1,331 lists, 21,002 monthly mboxes 1990s–2010, 7.6 GB, full addresses (protocol/security/P2P engineers; not held before) | `satoshis_ssd/ietf/<list>/<yyyy-mm>.mail` (box) | rsync; ingest in `171_misc_to_shards.py` (source `ietf`) | DOWNLOADING |
| W16 | CodeProject articles via Wayback (site offline since March 2026) | C++/Windows sections of the 2007–2011 `/KB/<section>/<name>.aspx` scheme (60 sections; `cpp` alone 1,465 articles); prose + `<pre>` code + author per article; source zips linked relatively | list `analysis/cache/wb_cp_raw.tsv` (built by scratch `cp_index.py`, CDX per section); pages to `corpus/wayback/codeproject/` | `153_wayback_fetch.py list codeproject …` | INDEXING; fetch queued on the Wayback stream |
| W17 | CodeGuru forums/articles via Wayback | Visual C++ forum threads | — | — | TODO after W16 (no bulk copy exists; live site 403, not retried) |
| W18 | Bitcoin SourceForge Subversion repository, official rsync `svn.code.sf.net::p/bitcoin/code/` (SourceForge's documented backup method) | all 253 revisions with revprops, incl. the 13 branch/tag revisions missing from the trunk git mirror (Satoshi's r29–r31 `branches/multiplatform`, tags r50/r98) | `satoshis_ssd/svn_bitcoin/repo` (box, 4.9 MB); extracted `corpus/satoshi/supplementary/code/svn_branch_r29_r31/`, `svn_rsync_all_revprops.json` | `226_svn_fsfs.py` (pure-Python FSFS/svndiff reader) | DONE 23 Nov 2026 |
| W19 | Google Code archive (public buckets `storage.googleapis.com/google-code-archive/v2/code.google.com/<p>/project.json`, `downloads-page-1.json`; `google-code-archive-source/.../source-archive.zip`; `google-code-archive-downloads/.../<file>`) and Wayback CDX + `id_` playback from the laptop | per-project metadata, full svn/hg history, release files; a 403 on `project.json` means the project does not exist | `corpus/leads/sd_foolhardy_deep/` (UlimitNT) | curl, User-Agent `satoshi-research/1.0` | WORKS 24 Nov 2026 (used for V61; no bulk crawl) |
| W20 | Full Bitcoin blockchain to height 216,000 (Jan 2013) via Bitcoin Core 31.2 P2P sync on the box (release hash and guix signatures verified; listen=0, blocksonly, no wallet) | all transactions 2009-2012, self-verifying | `~/satoshis_ssd/onchain/` (node 5.7 GB, parsed 2.5 GB, graph 2.7 GB) | `232`-`236` | DONE 24 Nov 2026 (LEADS V62) |

Notes 24 Nov 2026: the Google Code archive buckets refuse anonymous listing (single projects by name work), so a pre-2009 Google Code scan needs a third-party project list. The Wayback CDX server returned 504 all afternoon for bitcoin.org domain queries; the image-metadata check of the 2009 bitcoin.org pages is still open.

Checked and not available: CodeProject live (bot check; offline since March 2026 → W16), CodeGuru forums (403 → W17), archive.org Yahoo Groups collection `archiveteam_yahoogroups` (8,271 items, all access-restricted; see item 13 above), second JoS WARC item (empty metadata), `archiveteam_archivebot…joelonsoftware` (restricted), discuss.fogcreek.com live (no connection), Light Blue Touchpaper (no connection), DSLReports (503),
Hugging Face `OwnedByDanes/Usenet-Corpus-1980-2013-*` (gated, authors redacted). Already held: Planet Source Code CDs (`internet_archive_context/psccd.-7z`, `PSC-JUMBO_RESOURCE_CDS`).

## Gap-source collection round — 26 Nov 2026 (status as reported, verified on the box 17:58)
| Source | Status | Where |
|---|---|---|
| Server Fault, Super User dumps | DONE, publisher MD5/SHA-1 verified (0.86 / 1.29 GB) | `/mnt/usb/satoshis_data/gap_sources/stackexchange/` |
| MetaFilter Infodump (user-level timestamps, no text) | DONE, 7 official files, SHA-256 receipts | `gap_sources/metafilter_infodump/` |
| MetaFilter Corpus frequency tables | DONE 1 Dec: complete publisher directory, 179 ZIPs / 938,106,602 bytes, per-file SHA-256 receipts; aggregate frequencies only, not author prose | `gap_sources/metafilter_corpus_freq/` |
| MetaFilter / AskMeFi / MetaTalk public prose | ACQUIRING: 46 ArchiveBot WARCs inventoried (35.93 GB; 163.19 MB CDX); early Common Crawl selection complete at 492,135 content versions / 5.858 GB compressed, accelerated coalesced resumable range fetch active | `prose_gap_campaign_2026-12-01/{archivebot_manifest.jsonl,commoncrawl_offline/,commoncrawl_public_prose_content/}` |
| arXiv cs.CR | DONE: 715 pre-Nov-2008 papers (metadata + abstracts) of 54,934 examined | `gap_sources/arxiv_cs_cr/` |
| Reddit + HN raw 2011–14 | DONE, publisher hashes verified | `algorithm_data_expansion/reddit_2011_2014/`, `hacker_news_2011_2014/` |
| Usenet → Reddit/HN handle links (243) | HN DONE (6,750,924 rows; 300,632 records / 6,215 handles); Reddit RUNNING (12/48 monthly receipts, four workers). Privacy concern raised; **user decision 26 Nov 2026: let it run as is**. Matched posts are unverified candidates, stay on the box and out of public output | `late_handle_links/` |
| PokerAI forum via Wayback (245) | STOPPED 18:58 (partial): 839 of 12,214 captures. The script stopped itself after four consecutive failures (web.archive.org refusing connections from the box: 21 refused, 5 resets, 1 timeout); per rule, left alone. Resumable later by its owner session. Only topic-list pages so far, no post pages. Problem-echo design pre-registered: `research_notes/New sources screens/problem_echo_poker_cboard.md`; scripts 254–256 ready, 256 not yet run | `pokerai_wayback/` |
| SourceForge release archives (91) | RUNNING: 2,061 held; bounded passes, 110 GB free-space stop | `sourceforge_pre2009/` |
| C Board (cprogramming.com) | RUNNING: 100,658 pre-2009 threads, exact ID/date boundary, 2 s pacing; reference/search only, never model input/training | `gap_sources/cboard_reference/` |
| GameDev.net legacy forums | RUNNING METADATA ONLY: 283 topic sitemaps, 5 s delay; topic bodies prohibited from AI use without written license | `gap_sources/gamedev_search_metadata/` |
| MSDN forums, CodeGuru and control communities | Common Crawl static-index pass complete: 708/708 blocks, 1,474,280 coordinates, zero failures; 1,024,258 public-prose versions / 8.164 GB selected across 17 venues, content fetch queued behind priority corpus | `prose_gap_campaign_2026-12-01/commoncrawl_offline/control_*` |
| Berkeley DB | Usenet + Gmane held; Oracle OTN forum IDs 271–273 CDX census RUNNING (ID 271: 24 index captures) | `gap_sources/wayback_forum_census/` |
| wxFormBuilder | already substantially covered; not duplicated | — |
