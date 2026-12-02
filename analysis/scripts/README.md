# Script index

One line per script, taken from its docstring (or first comment). Scripts are numbered roughly in the order they were written; the number is not a pipeline order. Run them with the repository's `.venv/bin/python` from the repository root; most read `corpus/` or `analysis/cache/`, which are not published (see `../../DATA.md`).

**Main pipelines, in order:**

- *Writer verifier (obfuscation-robust prose):* `140_text_store.py` -> `141_views.py` -> `142_backend.py` -> `143_apply.py` (+ `144_neural_encoder.py`, `156_lr_table.py` for likelihood ratios, `229_adv_nap.py` for the disguise-robust variant, `223_rj_bench.py` / `197_obfuscation_bench.py` for benchmarks).
- *Code views (obfuscation-robust code):* `150_code_views.py` (with the toolkit search `74`-`82`, `164`, `187`, `198`).
- *On-chain:* `232_chain_parse.py` -> `233_chain_graph.py` -> `234_btalk_addresses.py` -> `235_onchain_satoshi.py` -> `236_onchain_query.py` (and `237`-`239`).
- *Fusion and ranking:* `215_fusion.py` -> `217_named_rank.py` (sensitivity runs via environment variables) -> `227_fusion_idio.py` -> `240_publication_ranking.py`.

**Withheld scripts.** 51 further scripts are not published because they hard-code the handles, addresses or names of private individuals (person-specific audits of screen leads, or defaults and docstrings that name one). They are listed by path in the repository's `.gitignore`; see `../../DATA.md`.

## 1. Data collection, corpus building and inventories

Fetchers and parsers for public archives. They write to `corpus/` (not in the repository; see `DATA.md`). All use an honest User-Agent and stop on 403/429.

| Script | Purpose |
|---|---|
| `01_extract_satoshi.py` | Extract Satoshi Nakamoto's own writing from the Satoshi Nakamoto Institute data dump. |
| `03_build_distractors.py` | Build a genre- and era-matched distractor corpus: every non-Satoshi author who posted in the same 2009-2011 BitcoinTalk/P2PFoundation threads as Satoshi (from the SNI dump). |
| `03b_build_dev_controls.py` | Genre-matched NEGATIVE CONTROLS: Bitcoin developers who are certainly not Satoshi, writing in the same venue/register as the Bitcoin-developer candidates (bitcoin-development / bitcoin-dev list). |
| `19_usenet_extract_authors.py` | Extract all posts (headers + own text, quotes removed, whitespace preserved) of selected Usenet authors from Giganews mbox.gz dumps, streaming in parallel. |
| `19b_usenet_extract_named.py` | Extract all posts (headers + own text, quotes removed, whitespace preserved) of selected Usenet authors from Giganews mbox.gz dumps, streaming in parallel. |
| `23_usenet_plan.py` | Build a download plan: for every newsgroup in selected archive.org Giganews items, keep the LARGEST snapshot (.mbox.gz) only; filter groups by relevance patterns; report total size. |
| `31_gmane_toolchain.py` | Satoshi-toolchain population from Gmane NNTP (public mailing-list archives). |
| `38_bx_wayback_crawl.py` | Crawl archived BritishExpats.com (2003-2009) from the Wayback Machine, respecting archive.org's rate limit. |
| `38b_bx_parse.py` | vBulletin-3 thread-page parser for archived BritishExpats pages. |
| `40_usenet_hier_dl.py` | Stream-download Giganews Usenet mbox.gz files for the items in corpus/usenet/hier_plan.json from archive.org, keeping only messages dated 2000-2010 (saves disk). |
| `43_so_posts.py` | Fetch pre-2011 Stack Overflow posts (questions+answers, with body) for early users in corpus/stackoverflow/users_early.jsonl via the public Stack Exchange API (no key: ~300 requests/day/IP; honour 'backoff' and quota_rem |
| `47_collect_public_records.py` | Collect high-value public records with provenance, checksums and resumability. |
| `48_inventory_corpus.py` | Create a reproducible inventory and SHA-256 manifest for every corpus artifact. |
| `49_digitalmars_nntp.py` | Harvest pre-2009 articles from the public Digital Mars NNTP server (news.digitalmars.com, anonymous read access). |
| `51_resume_gmane_all.py` | Resume every planned Gmane body shard with four bounded concurrent connections. |
| `52_extract_public_records.py` | Extract searchable text from collected public-record PDFs without altering originals. |
| `53_collect_hn_early.py` | Download the complete monthly Hacker News partitions from inception through 2010. |
| `54_collect_reddit_early.py` | Download and verify the complete public Reddit comments/submissions for 2005-2010. |
| `55_discover_archive_sources.py` | Search Internet Archive metadata for still-missing public source families. |
| `56_plan_archive_downloads.py` | Resolve exact Internet Archive file lists for newly discovered source items. |
| `57_download_archive_context.py` | Download and verify high-value public context corpora from Internet Archive. |
| `58_wayback_capture_census.py` | Census public Wayback captures for identity-relevant sites through 2011. |
| `59_collect_sourceforge_public.py` | Snapshot surviving public SourceForge Bitcoin project metadata and posts. |
| `60_download_wayback_census.py` | Download every public capture in the targeted Wayback census, resumably. |
| `62_index_archive_context.py` | Create searchable, integrity-checked listings for newly collected archives. |
| `63_collect_public_aggregators.py` | Snapshot public Satoshi research aggregators for completeness comparison. |
| `64_collect_timeline_sources.py` | Download every unique public source cited by the SatoshiTimeline dataset. |
| `65_normalize_timeline.py` | Normalize the archived SatoshiTimeline JavaScript dataset to JSONL. |
| `66_manifest_bitcoin_institute.py` | Build a reproducible manifest for the public Bitcoin Institute mirror. |
| `67_index_copa_hf.py` | Build a unique source-document index for the public COPA text dataset. |
| `68_collect_tor_exit_lists.py` | Collect official TorDNSEL exit-list archives overlapping Satoshi's era. |
| `69_index_tor_exit_lists.py` | Stream official TorDNSEL archives into a compact searchable event index. |
| `70_manifest_diyhpl_archive.py` | Inventory the public diyhpl.us Bitcoin/Satoshi preservation mirror. |
| `71_collect_canadian_usenet.py` | Download and verify every mbox ZIP in IA's public usenet-can umbrella item. |
| `72_collect_regional_usenet.py` | Run the verified IA mbox collector for high-priority regional hierarchies. |
| `73_collect_early_commoncrawl.py` | Collect exact early Common Crawl ARC records for identity-relevant targets. |
| `87_collect_codeguru_context.py` | Preserve selected public pre-2009 technical forum discussions. |
| `88_collect_sourceforge_history.py` | Acquire public FLOSSmole SourceForge metadata snapshots from 2004–2008. |
| `89_index_sourceforge_cpp.py` | Build the C/C++ project union with row-level historical date evidence. |
| `90_sourceforge_source_pilot.py` | Acquire dated wxFormBuilder source releases and scan archive members safely. |
| `91_sourceforge_bulk_catalog.py` | Durable, polite SourceForge release acquisition for the historical C/C++ union. |
| `95_style_samples.py` | Collect a small text sample per author for neural style embeddings (no 3000-word minimum: >= MINDOCS comments of 40-300 words). |
| `97_extract_keep.py` | Export every pre-CUTOFF comment of a short list of accounts as corpus/leads/<prefix>_<slug>/docs.jsonl (for 05b stylometry). |
| `98_wxforum_recovery.py` | Public wxFormBuilder forum archive discovery; preserve responses and failures. |
| `99_download_wxforum.py` | Resumable, paced retrieval of publicly archived wxFormBuilder forum output. |
| `100_wxforum_inventory.py` | Summarize forum coverage and check independent public archive indexes. |
| `104_pgpid_release_sources.py` | Collect independent public release records and source-location inventories. |
| `115_wxforum_independent_archives.py` | Check independent public crawl indexes for historical forum copies. |
| `140_text_store.py` | Uniform, de-duplicated per-author text store on the external drive: built once, read by every feature / neural experiment. |
| `153_wayback_fetch.py` | Polite Wayback Machine collector for dead or changed public pages of shortlisted accounts. |
| `165_gmane_wide.py` | Wider Gmane pass (NNTP news.gmane.io, public list archives): every list near Satoshi's profile that was not yet held, messages dated before 2009 only. |
| `168_nntp_ingest.py` | All of text Usenet 2002-2010 for the small-sample screen (163) and later the verifier: public Hugging Face dataset nyuuzyou/nntp-text-387m (386.6 M messages, 159,345 newsgroups, 256 parquet files, 204 GB; e-mail addresse |
| `169_blog_comments.py` | Comment sections of the blogs Satoshi's readers read, before Nov 2008 (public pages, one request per 1.5 s, stops on 403/429). |
| `170_wxforum_live.py` | wxWidgets Discussion Forum (forums.wxwidgets.org, phpBB, opened 2004): the user forum of the GUI toolkit Bitcoin v0.1 is written with. |
| `171_misc_to_shards.py` | Small collections of the 19 Nov 2026 acquisition round -> ingest shards for the small-sample screen (163) (venue `misc`, author keys prefixed by source). |
| `172_devforums_parse.py` | Parse the Wayback captures of corpus/wayback/devforums (153 list mode) into comment rows for 171. |
| `174_jos_warc.py` | Joel on Software discussion groups (joel, biz, design, dotnet, interview; 2004-2012) from the public archive.org item warc_discuss_joelonsoftware_com_20160513 (collection warczone, 75 GB of WARC). |
| `178_wb_parse.py` | Parse the Wayback payloads of two sources fetched with `153_wayback_fetch.py list`: fc : Financial Cryptography entries 685-1450 (corpus/wayback/fc_wb) -> appended to corpus/population/blog_comments/financialcryptography |
| `243_late_handle_links.py` | Candidate-link acquisition: derive conservative exact handles from Usenet names active in 2008–10 and preserve every matching Reddit/HN post in the held 2011–14 raw corpora. Same handles are explicitly unverified identities. |
| `244_collect_gap_sources.py` | Resumable official-source collector for Server Fault/Super User Stack Exchange dumps, MetaFilter timing/user infodumps and arXiv cs.CR OAI-PMH metadata. |
| `245_wayback_pokerai.py` | Recover public PokerAI forum/wiki/article payloads from the held 14,494-capture Wayback census, with pacing and CDX digest verification. |
| `246_normalize_gap_sources.py` | Stream Server Fault/Super User XML directly from verified 7z dumps and normalize the official MetaFilter timing tables. |
| `247_cboard_reference_archive.py` | Inventory C Board and collect its complete pre-2009 static archive for reference/search only; payloads are excluded from model input and AI training. |
| `248_gamedev_sitemap_index.py` | Preserve GameDev forum sitemap metadata at the required five-second delay without fetching topic content under its restrictive AI-use license. |
| `249_wayback_forum_census.py` | Resumable Wayback CDX metadata census for Oracle Berkeley DB, legacy/social MSDN and CodeGuru. |
| `algorithm_archive_catalog.py` | Resolve existing public forum crawl files and the published Cypherpunks corpus. |
| `algorithm_checkpoint.py` | Publish a dataset manifest from verified receipts, without bulk rereads. |
| `algorithm_commoncrawl.py` | Collect public Common Crawl indexes and technical pages; no live-site crawl. |
| `algorithm_commoncrawl_offline.py` | Use documented public ZipNum index files instead of the shared query API. |
| `algorithm_commoncrawl_pack.py` | Retrieve independently public ARC captures into sequential, indexed data packs. |
| `algorithm_corpus_audit.py` | Coverage audits without printing public authors' contact fields or text. |
| `algorithm_data_acquire.py` | Resumable, checksum-verified acquisition from an explicit public-data plan. |
| `algorithm_data_plan.py` | Resolve the priority public corpus manifests, without private credentials. |
| `algorithm_export_checkpoint.py` | Stream only small, explicitly selected acquisition manifests to the laptop. |
| `algorithm_forum_extend.py` | Export the already-held public BitcoinTalk 2013–2014 records without refetching. |
| `algorithm_forum_ranges.py` | Select technical forum/early-article captures from existing public crawl indexes. |
| `algorithm_gmane_expand.py` | Acquire retained pre-2009 public list articles using four paced NNTP sessions. |
| `algorithm_hn_audit.py` | Validate all 2011–2014 HN partitions and inventory public author labels. |
| `algorithm_legacy_catalog.py` | Catalog every public archived snapshot of the requested Usenet group families. |
| `algorithm_monthly_mail.py` | Preserve every linked pre-2009 Metzdowd mbox, respecting host robots rules. |
| `algorithm_stack_extract.py` | Stream public Stack Overflow XML into minimal author labels and 2008–2014 text. |
| `algorithm_status.py` | Summarize explicit acquisition plans without reading bulk message bodies. |
| `bitcointalk_archive_indexes.py` | Acquire public crawl indexes, then inventory topic pages without profile scraping. |
| `bitcointalk_bulk_acquire.py` | Download the public Figshare v1 BitcoinTalk scrape onto the mounted box USB. |
| `bitcointalk_bulk_audit.py` | Stream a verified public thread archive; export 2009–2012 posts and coverage. |
| `bitcointalk_export_validate.py` | Validate our early-year exports and clarify publisher-side preprocessing. |
| `bitcointalk_warc_ranges.py` | Preserve indexed early-topic WARC records using coalesced public byte ranges. |
| `bitcointalk_warc_verify.py` | Verify indexed WARC response records and preserve their local byte locators. |
| `pop2_bitcoin_list.py` | bitcoin-list@lists.sourceforge.net: full population. |
| `pop2_dbs.py` | dbs@philodox.com (Digital Bearer Settlement list, Robert Hettinga / Philodox, founded March 1998): the only public archive found is the 'Quail' web archive at www.philodox.com/dbs-archive/ (196 messages, 15 Mar - 8 Apr 1 |
| `pop2_egold.py` | Build e-gold-list and e-gold-tech populations from www.mail-archive.com pages (downloaded by: pop2_mailarchive.py download <list> <slug> ...). |
| `pop2_extropy_chat.py` | extropy-chat (lists.extropy.org) 2004-2010: full population from pipermail .txt month files already downloaded by the candidate-corpus work (corpus/candidates/_shared/raw/extropy_chat/, from http://lists.extropy.org/pipe |
| `pop2_gmane.py` | Download whole newsgroups from the Gmane NNTP archive (news.gmane.io, the revived Gmane) and parse them. |
| `pop2_mailarchive.py` | Harvest ALL messages of a list archived at www.mail-archive.com by walking msgNNNNN.html pages. |
| `pop2_p2p_hackers.py` | p2p-hackers mailing list (zgp.org 2001-2006, lists.zooko.com 2006-2015): full population. |
| `pop2_wb_pipermail.py` | Generic: harvest a Mailman/pipermail list's monthly .txt/.txt.gz archives from the Wayback Machine. |
| `pop_coderpunks_build.py` | Build corpus/population/coderpunks/messages.jsonl (coderpunks@toad.com, all authors). |
| `pop_cryptography_build.py` | Build corpus/population/cryptography/messages.jsonl -- Perry Metzger's cryptography list, all authors. |
| `pop_cypherpunks_build.py` | Build corpus/population/cypherpunks/messages.jsonl (all authors). |
| `sup_build_code.py` | Build Satoshi commit + code-comment datasets. |
| `sup_build_metadata.py` | Derive address/hosting metadata and a unified activity-timestamp table. |
| `sup_build_private_emails.py` | Build supplementary/private_emails.jsonl from downloaded primary/secondary sources. |
| `sup_build_staff_posts.py` | Parse Satoshi's posts in the BitcoinTalk staff-forum print pages (bitcointalk.org/first_topics/{1,2,4}.pdf). |

## 2. Population screens (prose habits, topics, knowledge traces)

Wide screens over whole populations. Several score controllable features (spelling, spacing, hours); under the obfuscation rule these may only add names to a shortlist, never remove one.

| Script | Purpose |
|---|---|
| `09_population_screen.py` | Open-population screen: score EVERY author on harvested mailing lists against Satoshi's profile. |
| `09b_population_screen_lowmem.py` | Open-population screen, low-memory GPU version (same pre-registered lenses and LR rules as 09_population_screen.py; see that file's docstring). |
| `12_citation_traces.py` | Knowledge-trace lens: who, before Nov 2008, mentioned the obscure works Satoshi cited or used? |
| `13_extract_leads.py` | Extract the top population-screen leads into corpus/leads/<slug>/docs.jsonl (same schema as candidates) so the full validated stylometry pipeline can be run on them. |
| `21_profile_match.py` | Combined profile screen (traits fixed from Satoshi's own data before running): T1 '-ize' spelling (A -ise share < 0.5) T2 British B-class (-our/-ll-/grey/cheque) share >= 0.5 T3 uses 'gotten' (North American) T4 double s |
| `22_msgroups_profile.py` | Profile screen over ALL authors of the Microsoft developer newsgroups (Giganews mbox.gz), streaming. |
| `27_uk_expat_screen.py` | British-expat-in-LA screen over UK / British-culture newsgroups (streaming, 4 processes, low memory). |
| `29_wiki_topic_anons.py` | Anonymous (IP) edits 2006-2011 to e-cash / crypto articles Satoshi cited or would read, across en/de/ja/fr wiki. |
| `30_citation_cocite.py` | Co-citation fingerprint of the Bitcoin whitepaper's reference list (public data: OpenAlex). |
| `36_content_brit_la_dev.py` | Content screen: authors who, in their OWN text (quotes removed), say they are British/UK and live/work in LA/SoCal and do software work. |
| `37_britishexpats_screen.py` | Screen BritishExpats.com-gateway authors (and all other authors) in the visa/immigration/independent-dev dumps. |
| `39_toolchain_body_screen.py` | Screen toolchain-list authors (Pacific or London clock, bodies from Gmane) for Satoshi's dialect markers and prepare stylometry leads. |
| `41_wiki_registered.py` | Registered (logged-in) Wikipedia editors of e-cash / crypto / p2p articles before 2009-01-01 (MediaWiki API, polite). |
| `44_population_screen.py` | Dialect/spacing screen over the new harvests (13 Nov 2026): gmane2 (corpus/population/gmane2/*.jsonl), BritishExpats forum (corpus/bx_forum/posts.jsonl), Stack Overflow pre-2011 posts (corpus/stackoverflow/posts.jsonl), |
| `45_hier_screen.py` | [45: copy of 37 for corpus/usenet/raw_hier, two-pass: KEEP=<file of authors> stores texts only for those] Screen BritishExpats.com-gateway authors (and all other authors) in the visa/immigration/independent-dev dumps. |
| `50_crypt_screen.py` | Screen sci.crypt (+ .research, .random-numbers) and other crypto/PGP Usenet groups, 1988 - Oct 2008. |
| `51_dm_screen.py` | Screen the Digital Mars newsgroups (corpus/digitalmars/*.jsonl from 49; C/C++/D programmers, many on Windows, 2001-2008). |
| `53_slashdot_screen.py` | Slashdot 35M comments (archive.org 35-million-slashdot-comments, downloaded + md5-verified by Codex 13 Nov 2026). |
| `54_k5_screen.py` | Kuro5hin (K5) diaries + comments, 'sw' format (archive.org kr5ddit_kuro5hin_partial_diary_snapshot_2015, Codex download 13 Nov 2026). |
| `59_wis_screen.py` | Screen the 'where-is-satoshi' mailing-list corpora (Codex download 13 Nov 2026; per-author .txt files with @_date/@_author/@_subject records) lists: cypherpunks (venona, cpunks1, marc, testlist), cryptography, gnupg-user |
| `60_wis_post2009.py` | Post-2009 where-is-satoshi corpora: r/Bitcoin comments (7.5M, 2009-2019, per-author files) + bitcoin-dev + cypherpunks-cpunks2 (2010s). |
| `61_deep_candidates.py` | Deep-dive on the highest-scoring stylometry leads (05b GI >= 0.10) with tests independent of the impostors method. |
| `89_rare5_population.py` | Rare Satoshi 5-grams at population scale, NO word minimum (inverted-index screen; complements the >=3000-word stylometry screens). |
| `90_list_combined_screen.py` | Combined no-minimum screen of a mailing-list JSONL directory (31_gmane_toolchain format: name, addr, date, text, group). |
| `91_list_leads_export.py` | Export habit-triad / rhythm leads found by 90_list_combined_screen.py as corpus/leads/ml_<slug>/docs.jsonl for 05b stylometry. |
| `92_idea_precursors.py` | Topic screen (not style): who was publicly thinking about the Bitcoin problem before the whitepaper? |
| `93_usenet_rare5_topic.py` | Usenet (Giganews mbox.gz on archive.org), no word minimum: rare Satoshi 5-grams (89) + idea-precursor topic hits (92) per poster. |
| `94_patent_screen.py` | US patent applications filed 2004-2008 (HUPD dataset, streamed year tarballs): who was patenting the Bitcoin problem space? |
| `96_style_embed.py` | Neural style-embedding screen (AnnaWegmann/Style-Embedding, content-controlled authorship representation) on per-author samples from 95. |
| `98_list_precursors.py` | Idea-precursor topic screen over the mailing-list corpora (messages.jsonl + gmane2/gmane3 JSONL), text before 2008-11-01. |
| `131_wxforum_screen.py` | Screen the recovered wxFormBuilder forum (SMF pages collected by Codex's script 99 on the external drive) against Satoshi's fingerprint. |
| `151_shortlist_battery.py` | Run the full U9-style battery on every account that the writer verifier puts as close to Satoshi as U9 (public posts only; nothing personal). |
| `163_small_screen.py` | Wide screen that works on SMALL samples: every author of any size (from ~150 words), not only the >= 800-word authors of the text store. |
| `176_habit_recall.py` | How often would the small-sample habit screen (163) find a person's EARLIER writing? |
| `177_doc_screen.py` | Document-level screen: single posts on Satoshi's subjects, ranked by his habits, whoever (or nobody) signed them. |
| `181_idea_screen.py` | Idea screen: who said the same THINGS as Satoshi before Bitcoin, in whatever words? |
| `182_stable_habits.py` | Habit screen with markers weighted by how well they survive the years (follow-up of 176: the plain sum of 163 finds only 35-59 % of a person's earlier writing). |
| `183_merge_identities.py` | Merge split identities and rescore (one person = several keys: changed hosts, munged addresses, Gmane-obfuscated addresses, display name in one archive and e-mail address in another, the same user name on several sites). |
| `191_fuse_nntp.py` | Three independent channels crossed on Usenet 2002-2010 display names: habits x hours x subjects (and the clock). |
| `195_debiased_control.py` | De-biased planted test of the habit channel: what is left of the recall of 188 when the hidden account has ANOTHER address and/or lies years earlier? |
| `196_score_text.py` | Score one person's text against Satoshi's habit model (the 188 variants) and place it among all ranked authors of the same size band. |
| `216_phrase_rate.py` | Base rate of a phrase in the text store, per venue and era (named-candidate pass, 23 Nov 2026). |
| `221_idiolect_screen.py` | Idiolect-leakage screen: low-awareness word-formation habits and real-word errors of Satoshi, searched across the text store. |
| `224_variant_profile.py` | Automatic idiolect-variant profiles: the calibrated successor of 221 (23 Nov 2026, deobfuscation). |
| `231_problem_echo.py` | Problem-echo screen: who wrote about the exact rare library features Satoshi started using, in the days just before he started using them? |

## 3. Stylometry and the obfuscation-robust writer verifier

Classic stylometry (04-11) and the spelling- and vocabulary-free verifier v4-v7 (133-144, 156-160, 197, 223, 229) with its calibration benchmarks.

| Script | Purpose |
|---|---|
| `04_markers.py` | Idiosyncratic-marker lens. |
| `04b_hyphenation.py` | Hyphenation lens (tests the NYT 2026 'shared hyphenation quirks' claim in a size/topic-controlled way). |
| `05_stylometry.py` | Computational stylometry lens (v2 – size-equalised). |
| `05b_stylometry_gpu.py` | GPU stylometry engine (same design as 05_stylometry.py, but fast). |
| `11_rare_markers.py` | Shared-rare-idiosyncrasy lens (forensic 'idiolect' markers). |
| `11b_rare_markers_calibration.py` | Cross-genre calibration of the rare-marker lens: treat a KNOWN author's post-2009 Bitcoin-era writing as the 'query' (like Satoshi's), derive markers with exactly the same rules, and see where that author's OWN pre-2009 |
| `133_style_features.py` | Spelling-agnostic, topic-poor style features per author and era (for a cross-decade authorship test calibrated on real people). |
| `134_cross_era_verify.py` | Cross-decade, spelling-agnostic authorship ranking, calibrated on real people. |
| `135_robust_features.py` | Obfuscation-resistant style features, v2 (superset of 133). |
| `136_robust_verify.py` | Obfuscation-resistant authorship verifier (v2): learned on real cross-era pairs, tested under simulated obfuscation and across genres. |
| `137_fast_features.py` | Obfuscation-resistant style features, v3: same five families as 135 but computed from ONE tokenisation pass and vectorised numpy (about 10x faster than the 125-regex version; all 16 cores; nothing is re-read). |
| `138_cross_venue_verify.py` | Cross-venue verifier for e-mail-like text (mailing lists <-> Usenet), with per-venue standardisation and GPU scoring. |
| `141_views.py` | Style views v4: GPU-hashed n-grams over two spelling- and vocabulary-independent token streams, one vector per ~1,000-word chunk. |
| `142_backend.py` | Verification backend v4 (all linear algebra on the GPU), modelled on speaker-recognition practice: slot vector = mean of ~1,000-word chunk vectors (per view S / L from 141) -> per-venue mean/variance normalisation -> LDA |
| `143_apply.py` | Apply the v4 verifier: (1) reality check on named people across genres and eras, (2) rank every pre-Nov-2008 profile against Satoshi. |
| `144_neural_encoder.py` | Neural style encoder (third view "N"): a convolutional network over the same spelling- and vocabulary-free token streams as 141 (S: function words + shape classes, L: layout), trained contrastively so that two profiles o |
| `158_style_embed_pilot.py` | Pilot: do pretrained style-embedding models add cross-venue signal to the hashed-n-gram verifier? |
| `159_fuse_pilot.py` | Does a pretrained style embedding ADD to the verifier? |
| `160_style_view.py` | Third verifier view "N": a pretrained content-independent style embedding (StyleDistance/styledistance, a standard public sentence-transformers checkpoint) per profile, written in the layout 142 expects, so that it gets |
| `197_obfuscation_bench.py` | Do our writing methods survive DELIBERATE human obfuscation? |
| `223_rj_bench.py` | Our writing methods on the Riddell-Juola replication corpus, which has the same-topic control group the Brennan-Greenstadt corpus lacked. |
| `229_adv_nap.py` | Disguise-robust verifier: nuisance attribute projection (NAP) learned from deliberately disguised writing. |

## 4. Dialect and variety of English

Description of Satoshi's English. Controllable: reported as description, never used as evidence against anyone.

| Script | Purpose |
|---|---|
| `20_spelling_classes.py` | Spelling-variety test: separate the two independent dimensions of English spelling. |
| `26_unconscious_usage.py` | Unconscious-usage dialect tests (calibrated on authors of known variety). |
| `56_dialect_ref.py` | Reference dialect corpora from regional Usenet (runs on the box). |
| `56a_satoshi_dialect.py` | Satoshi's dialect feature counts per source (forum, public email, private email from Satoshi, whitepaper, code comments) + KWIC contexts of every non-zero feature for manual verification. |
| `57_dialect_model.py` | Dialect attribution of Satoshi's prose against labelled reference writers (runs on the box). |
| `58_dialect_knn.py` | Nonparametric check: which labelled reference writers have a dialect profile closest to Satoshi's? |
| `161_dialect.py` | Which national variety of English does Satoshi's SYNTAX belong to? |
| `219_layer_split.py` | Layer split of Satoshi's English by medium: where does each dialect / notation choice appear? |
| `220_typos.py` | Non-word typo inventory of Satoshi's own text, by medium (23 Nov 2026, deobfuscation pass). |
| `225_effort_decay.py` | Effort-decay split: do Satoshi's controllable choices slip where his effort was low? |
| `228_variety_panel.py` | Spelling-neutralised variety panel: is the grammar and punctuation under Satoshi's British-type spelling British or American? |
| `228b_variety_sensitivity.py` | Leave-one-marker-out sensitivity of the 228 variety panel (24 Nov 2026). |

## 5. Code idiolect, toolkit search and code views

Satoshi's private C++ toolkit searched in public code, and the formatter-, rename- and linter-proof code views (150).

| Script | Purpose |
|---|---|
| `08_codestyle.py` | quantitative C/C++ code-style comparison: Satoshi's original Bitcoin code. |
| `42_psc_code.py` | Planet Source Code archive (github.com/Planet-Source-Code, 16.6k repos, one per submission, name <author>-<title>__<lang>-<id>). |
| `55_psc_iso_scan.py` | Planet Source Code C/C++ CD volumes (2002C, C_Volume2, C_Volume3; archive.org PSC-JUMBO_RESOURCE_CDS, Codex download 13 Nov 2026). |
| `62_code_idiolect_screen.py` | Persona-independent screen: Satoshi's C++ idiolect in code people pasted into toolchain/crypto/p2p mailing lists (gmane2), with NO minimum word count (script 39 dropped authors < 3000 words, i.e. |
| `74_code_idiolect_usenet.py` | Stream one Giganews mbox.gz from stdin; per author accumulate Satoshi code-idiolect features over code they posted (unquoted lines only) dated 1995-01-01..2008-12-31 (Bitcoin source was first published 2009-01-09). |
| `75_code_idiolect_rank.py` | Aggregate analysis/cache/codeid/*.json.gz (script 74) per author and rank against Satoshi's code fingerprint. |
| `76_so_dump_code_scan.py` | Stream the Stack Overflow data dump Posts.7z (archive.org 'stackexchange') without storing it: the 7z holds one LZMA2 stream starting at byte 32 (header read via range request: coder 0x21, prop 0x14). |
| `77_code_tree_scan.py` | Scan a directory tree of source code (extracted CD/DVD/ISO, project dumps) for Satoshi's code idiolect. |
| `78_iso_code_runner.py` | Download archive.org disc images one at a time into a self-cleaning RAM temp dir, extract with 7z, run 77_code_tree_scan. |
| `79_github_code_scan.py` | Scan codeparrot/github-code (HF, 1126 parquet shards, GitHub snapshot) for Satoshi's C++ idiolect outside Bitcoin. |
| `80_so_rank.py` | Rank Stack Overflow users (2008-07..2011-06; analysis/cache/so/so_users.json.gz from script 76) against Satoshi's code fingerprint. |
| `81_github_rank.py` | Aggregate script-79 shards (analysis/cache/ghcode/shard_*.json.gz). |
| `82_stack_code_scan.py` | The Stack dedup v1 (bigcode/the-stack-dedup, data/cpp + data/c; gated, token in ~/.cache/huggingface/token). |
| `88_binary_toolkit_scan.py` | Binary/resource trace of Satoshi's private toolkit on old software discs (archive.org cover discs / shareware CDs). |
| `92_scan_sourceforge_archives.py` | Scan acquired SourceForge C/C++ members without extraction or execution. |
| `132_sf_releases_scan.py` | Run the toolkit-literal / rc-bitmap / Satoshi-identifier scan of script 88 over the pre-2009 SourceForge release archives that Codex collected on the external drive (read-only; archives are unpacked into a self-cleaning |
| `150_code_views.py` | Obfuscation-robust code-style views (formatter-, naming- and linter-proof), for comparing programmers. |
| `154_so_code.py` | Stack Overflow C/C++ code per user, 2008-2012: the population in which the same person has prose (text store venue 'so', key 'so:<id>') and code written in the years Bitcoin was written. |
| `155_sf_solo.py` | Whole-program code population: pre-2009 SourceForge C++ projects for Windows with one or two developers (the registration profile of the bitcoin project itself: C++, '32-bit MS Windows (NT/2000/XP)', one developer). |
| `157_gh_early.py` | Whole-program code population 2: public GitHub C++ repositories (not forks) whose last push is before 2011, i.e. |
| `164_idiom_screen.py` | Naming-dialect and toolkit screen over whole-program code populations (GitHub early, SourceForge solo Windows C++). |
| `166_psc_fetch.py` | Planet Source Code archive on GitHub (organisation Planet-Source-Code, 16,662 repositories = one per submission, author name is the first part of the repository name, the suffix __<world>-<id> gives the language world: 1 |
| `167_gcode_screen.py` | Naming-dialect screen (164) over the whole Google Code archive: public Hugging Face dataset nyuuzyou/google-code-archive (488,618 projects, 65.8 M files, 71 parquet files, 50 GB; C++ 5.1 M and C 4.2 M files). |
| `173_post_code_screen.py` | Naming-dialect screen (the regexes of 164) over code posted in messages: every author of a text venue gets the counts of Satoshi's prefix habits in the code lines of his posts (bool fX, int nX, string strX, vector vX / v |
| `175_post_code_wide.py` | Type-agnostic prefix screen over code posted in messages (companion of 173). |
| `187_code_micro.py` | Code micro-dialect, third pass: the conventions in Bitcoin v0.1 that do not depend on his private toolkit or on the type system. |
| `190_artifact_scan.py` | Shipped-artefact scan: needles from his release files that are NOT his invented toolkit names (which scan 88 used and which probably date from 2007-08). |
| `194_disc_artifacts.py` | Second pass over the cover / shareware / developer discs (the item lists of scan 88) with the needles of 190: what a closed-source Windows developer ships. |
| `198_clone_search.py` | Renaming- and formatting-proof clone search: does any other program contain code that Bitcoin v0.1 also contains? |

## 6. Timing, clocks and activity

Hour, daylight-saving and co-activity tests. Hours and clocks are controllable; only server-side timestamps and physical records can count as hard evidence.

| Script | Purpose |
|---|---|
| `02_temporal.py` | Temporal lens: when did Satoshi write? |
| `02b_dst_test.py` | DST test. If Satoshi lived in a zone observing daylight-saving time, his activity profile in UTC should shift ~1 h earlier during DST months. |
| `16_irc_nick_scan.py` | Scan every corpus for Bitcoin IRC bootstrap nicknames ('u'/'x' + Base58Check(ip,port)) and decode them. |
| `17_lunch_dip.py` | Lunch-dip time-zone test (chronotype-independent). |
| `18_usenet_ip_scan.py` | Usenet posting-host scan (Giganews dumps on archive.org). |
| `28_dst_regime_test.py` | Which daylight-saving calendar did Satoshi live by? |
| `32_ukclock_pacific_rhythm.py` | Screen: 'London clock + Pacific rhythm' (hypothesis A: Briton in LA keeping UK time on his PC). |
| `33_usenet_ukclock_rhythm.py` | 'London clock + Pacific rhythm' screen over all Usenet dumps (headers only -> fast). |
| `34_zone_rhythm_calibration.py` | Empirical P(Satoshi's hour histogram / home time zone), from real Usenet authors 2004-2010. |
| `35_holiday_calibration.py` | Cultural-calendar test, calibrated on Usenet authors 2004-2010. |
| `46_team_vs_one.py` | One person or a team? |
| `130_activity_displacement.py` | Timeline test: whose public activity falls away while Satoshi is active and comes back after he leaves? |
| `180_timing_screen.py` | Session-coincidence screen: whose activity elsewhere is coupled to Satoshi's own working sessions? |
| `184_nntp_times.py` | Exact post times of all text Usenet Nov 2008 - Dec 2010 for the timing screen (180), without downloading the 204 GB again. |
| `185_ukclock_screen.py` | UK clock, American hours: Usenet posters 2002-2010 whose Date header follows British time (+0100 in summer, +0000 in winter) but who are silent when Britain is awake at work (07-13 UTC) and busy in the British night (00- |
| `186_clock_change.py` | Clock-change screens on Usenet Date headers 2005-2010 (no text used; one pass over nyuuzyou/nntp-text-387m as 184/185). |
| `193_wiki_times.py` | English Wikipedia edit times Jan 2009 - Oct 2010 for the timing screen (180): a population of exact UTC timestamps never screened. |
| `199_miner_outages.py` | The miner's outage diary: when was Satoshi's own mining machine switched off, and what does that say about where he was? |
| `200_absence_screen.py` | Absence screen: which account goes quiet exactly when Satoshi's mining machine goes quiet? |
| `206_timing_calibration.py` | How often does an ordinary account of the same size show the co-activity with Satoshi that a lead shows? |
| `208_silence_bracket.py` | Silence bracket test (hypothesis passes, 22 Nov 2026): how often does an account that was active before 2009 go completely silent across Satoshi's public period and come back afterwards, and how often does the silence st |
| `209_timed_record.py` | Timing battery for any external record with real (server-side) timestamps: Wikipedia edits, forum posts, archive posts, tweets. |
| `213_same_minute.py` | Pre-registered same-minute test for one person's dated record against Satoshi's events. |

## 7. On-chain, release artefacts and build trail

Blockchain parsing (232-239), Patoshi timing, release-file forensics and the public SVN history.

| Script | Purpose |
|---|---|
| `07_patoshi.py` | Blockchain-forensics lens: Patoshi mining timing. |
| `50_release_forensics.py` | Extract identity-relevant metadata from the original Bitcoin release artifacts. |
| `52_blocks_120k.py` | Blocks 0..120,000 (mempool.space dump added 13 Nov 2026; untrusted -> verified here). |
| `61_build_blockchain_120k.py` | Verify and normalize public block/coinbase metadata for heights 0..120,000. |
| `83_build_trail_evidence.py` | Extract dated build-trail evidence from public toolchain message corpora. |
| `84_manifest_build_sources.py` | Hash the small original-source build-trail collection. |
| `85_collect_boost_build_threads.py` | Preserve original build discussions around the Boost 1.37 release. |
| `86_extract_boost_build_window.py` | Extract searchable message bodies and exact identifier hits from Boost HTML. |
| `226_svn_fsfs.py` | Read the public Bitcoin Subversion repository (SourceForge rsync copy, FSFS format 3) without Subversion tools. |
| `231b_buyer_trace.py` | Who was the 2010 coin buyer 1PYYjU95... |
| `231c_smf_signatures.py` | 2010-11 BitcoinTalk (bitcoin.org/smf) topic pages from the Wayback Machine -> (poster, address, where: signature / post, topic, capture date). |
| `232_chain_parse.py` | parse Bitcoin Core block files (blk*.dat, written with -blocksxor=0) into flat numpy arrays for heights 0..MAXH (main chain only). |
| `233_chain_graph.py` | build the transaction / address graph from 232's parts and cluster addresses. |
| `234_btalk_addresses.py` | every Bitcoin address posted on BitcoinTalk 2009-2012 (public figshare dump, quotes removed by the publisher), validated with Base58Check, with poster handle, id and date. |
| `235_onchain_satoshi.py` | Satoshi-attributable coins, where they went, and links to BitcoinTalk addresses. |
| `236_onchain_query.py` | read-only queries on the graph built by 233 (for hand inspection). |
| `237_outages_vs_records.py` | do Satoshi's miner outages line up with dated public power-outage / storm records of any region? |
| `238_prerelease_scan.py` | transactions and coinbases that show a client mechanic BEFORE the public release that shipped it (so they were made by an SVN/development build: Satoshi or one of the few trunk builders). |
| `239_early_miners.py` | non-Patoshi miners of Jan-Feb 2009 by extranonce run, to judge whether the never-moved first-week coins (Satoshi's 12 Jan 2009 test payments, ledger rows 2-5; the block-360 miner) could be a second |
| `sup_build_blockchain.py` | Build the early-block dataset (heights 0..49,999) with Patoshi labels. |
| `sup_fetch_coinbase.py` | Politely fetch early-block header fields + coinbase scriptSig from mempool.space. |

## 8. Named public candidates

Corpus builders and targeted tests for people publicly proposed as Satoshi.

| Script | Purpose |
|---|---|
| `10_fetch_hearn_wine.py` | Fetch Mike Hearn's PRE-BITCOIN mailing-list writing (2003-2008, mainly wine-devel) from marc.info, to test whether his stylometric closeness to Satoshi is intrinsic or acquired by accommodation. |
| `10b_parse_hearn_wine.py` | Parse Mike Hearn's pre-Bitcoin wine list messages (bodies from marc.info author index, so authorship is given by the index; date = marc id prefix, a Unix timestamp). |
| `15_hal_coactivity.py` | One-typist / co-activity test for the Hal Finney hypothesis. |
| `24_hal_hosts.py` | Detective test for the Hal Finney hypothesis (streaming over all Usenet dumps, 4 processes): (1) every post whose From contains 'finney' -> date, From, posting host/IP (which ISPs did Hal use?); (2) every Covad host stri |
| `25_hal_markers_in_satoshi.py` | Reverse idiolect test for the Hal hypothesis. |
| `25b_hal_markers_cryptoonly.py` | Reverse idiolect test for the Hal hypothesis. |
| `47_hal_network.py` | Hal Finney's public correspondence circle (mailing-list archives only; no private/family data). |
| `48_hal_second_degree.py` | People who may have known Hal Finney WITHOUT direct correspondence (public list archives; no private/family data). |
| `218_candidate_code.py` | Toolkit scan of named candidates' own pre-2009 source code (23 Nov 2026, named-candidate pass). |
| `cand_core_build.py` | Build docs.jsonl for the four core cypherpunk candidates from raw downloads. |
| `cand_core_fetch_bitcointalk.py` | Fetch a bitcointalk user's 'Show Posts' pages (guest view), saving raw HTML. |
| `cand_core_fetch_extropians.py` | Fetch extropians list messages (1996-2003 hypermail archive at extropians.weidai.com) for the core candidates, using the per-quarter author.html indexes already downloaded. |
| `cand_core_fetch_lesswrong.py` | Fetch LessWrong comments and posts for a user via the public GraphQL API. |
| `cand_core_fetch_mailarchive.py` | Fetch messages from www.mail-archive.com list archives by sender display name. |
| `cand_core_sources_md.py` | Write corpus/candidates/<slug>/SOURCES.md from stats.json + docs.jsonl (run after cand_core_build.py). |
| `cand_other_bitcoindev.py` | Extract Peter Todd / Gavin Andresen / Mike Hearn messages from the bitcoin-dev mailing list archive. |
| `cand_other_bram_cohen.py` | Bram Cohen corpus: LiveJournal blog bramcohen.livejournal.com (2004-2020). |
| `cand_other_btc_blogs.py` | Blog posts for Gavin Andresen, Peter Todd, Mike Hearn. |
| `cand_other_btc_finalize.py` | Merge part files for peter_todd / gavin_andresen / mike_hearn into docs.jsonl and write SOURCES.md. |
| `cand_other_btc_sources_md.py` | Write SOURCES.md for peter_todd, gavin_andresen, mike_hearn from docs.jsonl + summary.json. |
| `cand_other_btt.py` | BitcoinTalk 'Show Posts' fetcher/parser for Peter Todd (u=2546, formerly 'retep'), Gavin Andresen (u=224), Mike Hearn (u=2700). |
| `cand_other_cpera_build.py` | Build mailing-list part of the corpus for one cypherpunk-era author. |
| `cand_other_cpera_finalize.py` | Merge the part files of the cypherpunk-era authors into docs.jsonl and write SOURCES.md stats. |
| `cand_other_craig_wright.py` | Craig S. Wright corpus (NEGATIVE CONTROL: COPA v Wright [2024] EWHC 1198 (Ch) held he is not Satoshi and found many of his documents forged/back-dated). |
| `cand_other_craig_wright_blog.py` | Craig Wright corpus, part 1: blog 'Cracked, inSecure and Generally Broken' (gse-compliance.blogspot.com) from Internet Archive Wayback captures only (the blog itself was deleted; COPA v Wright [2024] EWHC 1198 (Ch) found |
| `cand_other_dave_kleiman.py` | Dave Kleiman corpus: his posts to SecurityFocus mailing lists archived on seclists.org (Security Basics; plus funsec / pen-test / full-disclosure where found). |
| `cand_other_dorian_nakamoto.py` | Dorian S. Nakamoto: the only verifiable written own-text found is his signed 17 March 2014 statement (released through attorney Ethan Kirschner; scan archived by Cryptome). |
| `cand_other_ian_grigg_blog.py` | Parse financialcryptography.com posts (raw/fc_blog/*.html) written by Ian Grigg ("Posted by iang"). |
| `cand_other_ian_grigg_blog_dl.py` | Download financialcryptography.com Movable Type posts by numeric id (polite, cached). |
| `cand_other_james_a_donald_blog.py` | James A. Donald's blog (blog.jim.com), 2008-2011, from Internet Archive Wayback captures of the monthly archive pages (each page carries the full text of the month's posts). |
| `cand_other_jed_mccaleb.py` | Jed McCaleb corpus: BitcoinTalk posts. |
| `cand_other_len_sassaman_seul.py` | Fetch Len Sassaman's posts from archives.seul.org MHonArc archives (or-talk, or-dev, mixminion-dev). |
| `cand_other_paul_le_roux.py` | Paul Le Roux corpus. Sources (all under corpus/candidates/paul_le_roux/raw/): e4m_github/ E4M 2.00 / 2.01 source zips (github.com/SophiaAtkinson/E4M mirror of the original e4m.net downloads) - doc/manual.html (user manua |
| `cand_other_pipermail_dl.py` | Download monthly pipermail .txt / .txt.gz archives of a mailing list (polite, cached). |
| `cand_other_seclists.py` | Scrape seclists.org mailing-list archives (MHonArc) for posts by given authors. |
| `cand_other_sni_essays.py` | Essays by Tim May and Ian Grigg from the local Satoshi Nakamoto Institute repo clone (server/content/library), sole-authored only (front-matter authors list has exactly one entry). |
| `cand_other_sources_md.py` | Write SOURCES.md for the fork-built authors (craig_wright, paul_le_roux, dave_kleiman, dorian_nakamoto, bram_cohen, jed_mccaleb): narrative + statistics computed from docs.jsonl. |

## 9. Evidence fusion and ranking

One likelihood ratio and posterior per identity (215), the named-candidate ranking (217), sensitivity variants and the publication merge (240).

| Script | Purpose |
|---|---|
| `06_bayes.py` | Bayesian synthesis. Hypotheses: H_c = 'candidate c is (the principal author behind) Satoshi', for every candidate, plus H_0 = 'someone not on the list'. |
| `152_fit_model.py` | Best-fit ranking as an optimisation problem: one learned score that combines the writer verifier with the small fixed writing habits. |
| `156_lr_table.py` | Calibrated evidence table: turn verifier scores into likelihood ratios and posteriors, so 'is there a stand-out?' gets a number instead of a rank. |
| `179_summed_rank.py` | One summed ranking instead of hard cuts (follow-up of the recall measurement 176). |
| `188_planted_rank.py` | Where would a planted true account rank? |
| `189_shortlist.py` | Shortlist at the reading depth the planted-account test (188) justifies, ordered by an INDEPENDENT channel. |
| `215_fusion.py` | Holistic evidence fusion: one likelihood ratio and one posterior for every identity the project holds. |
| `217_named_rank.py` | Publicly proposed Satoshi candidates inside the holistic fusion (215): one likelihood ratio, rank and posterior per named candidate. |
| `227_fusion_idio.py` | Fusion sensitivity variant with the calibrated idiolect-variant family of 224 added (24 Nov 2026). |
| `240_publication_ranking.py` | Publication ranking: merge the fusion model's outputs into one ranked candidate list for the website and the paper. |

## 10. Shared modules and utilities

Imported by other scripts.

| Script | Purpose |
|---|---|
| `cand_core_mbox.py` | Shared helpers for parsing mailing-list dumps (venona cypherpunks dumps, pipermail txt.gz). |
| `cand_other_common.py` | Shared helpers for building secondary-candidate / impostor corpora (cand_other_* scripts). |
| `cand_other_fix_nbsp.py` | Post-process: replace U+00A0 (from &nbsp;) with a plain space in docs.jsonl 'text', preserving all other whitespace (so '&nbsp; ' double spaces after periods survive as two spaces). |
| `cand_other_mail_extract.py` | Mail-archive iterators shared by cand_other_{len_sassaman,tim_may,james_a_donald,ian_grigg}.py Each iterator yields dicts: {msg (email.message.Message), raw (str), url, src} Sources: * cryptoanarchy.wiki generator repo ( |
| `code_idiolect.py` | Shared code-idiolect features (Satoshi C++ fingerprint). |
| `common.py` | Shared loaders for all corpora. |
| `dialect_features.py` | Dialect feature inventory for English varieties (shared by 56/57 and the Satoshi scorer). |
| `gpu_pick.py` | Pick the compute device on the shared box: the GPU is also used by the owner's render / TTS jobs, so wait for free memory, then fall back to CPU threads. |
| `merge_gmane_jsonl.py` | Merge an interrupted Gmane JSONL shard into its canonical shard, keyed by article number. |
| `pop2_common.py` | Shared helpers for the pop2_* scripts: complete author populations of mailing lists. |
| `pop2_sample.py` | Print a random sample of records of a population list for eye verification. |
| `pop_authors.py` | Per-author summary of a population list: authors.json + AUTHORS.md, and add 'author_id' to messages.jsonl. |
| `pop_common.py` | Shared helpers for the population harvest (pop_* scripts). |
| `pop_fetch_urls.py` | Polite bulk downloader for population harvesting (pop_* scripts). |
| `pop_mailarchive_bisect.py` | Find mail-archive.com message-number boundaries for given dates (binary search; ~2 s/request). |
| `pop_stats.py` | Coverage statistics for a population list (used to write SOURCES.md). |

## Added 27 Nov – 2 Dec 2026

Activity and time-zone families, gap sources, the code metric, the rank-calibrated text match (291–295), the deep-dive collectors (296), the version-1.1 input fixes (297) and the named full rating (298). Scripts that hard-code handles of private screen leads are withheld (see DATA.md).

| Script | Purpose |
|---|---|
| `241_activity.py` | Activity family: does an entry's posting activity run against Satoshi's own activity? (time-budget test, 26 Nov 2026; spec research_notes/Publication package/activity_spec.md) … |
| `242_timezone.py` | Timing profile and time-zone estimate for every entry of the publication ranking, compared with Satoshi. DESCRIPTION ONLY. (26 Nov 2026; spec research_notes/Publication package/timezone_spec.md section 1) … |
| `248_activity_extend.py` | Activity family extensions (26 Nov 2026; user-approved coordinator task). Description and new-lead screens only: the primary activity statistic of 241 (Nov 2008 - Dec 2010) is unchanged, so no likelihood ratio and no ran … |
| `250_oracle_bdb_wayback.py` | Recover Oracle Berkeley DB forum index pages and linked public threads. |
| `251_se_ingest.py` | Server Fault and Super User (public Stack Exchange data dumps, publisher-hash-verified by 244) as text-store venues `sf` and `su` for the writer verifier. |
| `252_backend_extend.py` | Production verifier backend (142, unchanged) plus extra venues that are projected but take no part in training. |
| `252_reddit_submissions_plan.py` | Build a revision-pinned plan for all 48 Reddit submission months in 2011–14. |
| `253_se_apply.py` | Satoshi against the Server Fault + Super User pool (venues sf, su; 2009-10) with the production verifier (S+L, WL=0.3, no neural view), the 143 way. |
| `254_problem_echo_terms.py` | Problem-echo term lists from v0.1 and size-matched null lists from held unrelated pre-2009 code. (26 Nov 2026) Pre-registration: research_notes/New sources screens/problem_echo_poker_cboard.md, section 1. (a) procedure P … |
| `254_swh_sourceforge_origins.py` | Filter the public Software Heritage origin ORC export one shard at a time. |
| `255_developer_forum_replay.py` | Recover public MSDN and CodeGuru discussion pages from the CDX inventories. |
| `255_pokerai_parse.py` | Parse PokerAI phpBB3 (subsilver2 / prosilver) Wayback captures into de-duplicated posts. (26 Nov 2026) Reads the manifest and payloads written by 245_wayback_pokerai.py (read only; that job is never touched). viewtopic p … |
| `256_problem_echo_forum_score.py` | Problem-echo author scoring for a forum, with the pre-registered held-code null. (26 Nov 2026) Pre-registration: research_notes/New sources screens/problem_echo_poker_cboard.md, section 1 (windows, score, null, decision  … |
| `257_arxiv_fulltext.py` | Full texts of the pre-Nov-2008 arXiv cs.CR papers (records from 244_collect_gap_sources.py arxiv), for the paper-genre comparison with the white paper (258). |
| `257_sourceforge_svn_backups.py` | Collect selected public SourceForge SVN repositories via documented rsync. |
| `258_arxiv_verify.py` | The white paper against the pre-Nov-2008 arXiv cs.CR papers (full texts from 257), in the paper genre, with a same-author calibration. |
| `258_swh_sourceforge_snapshots.py` | Build a resumable SourceForge origin-to-snapshot index from filtered SWH shards. |
| `260_code_metric.py` | Code metric upgrade, step 1: FILE-level obfuscation-robust features for the whole-program populations (27 Nov 2026). |
| `261_code_metric_bench.py` | Code metric upgrade, step 2: deduplication, training-pair construction, linear metric variants, score normalisation and the pre-registered benchmarks (protocol: research_notes/Identification upgrade/code.md, section 1).  … |
| `262_code_metric_mlp.py` | Code metric upgrade, step 3: a learned nonlinear metric (variant c of research_notes/Identification upgrade/code.md). |
| `263_code_metric_query.py` | Code metric upgrade, step 4: the real query with the chosen (validated) configuration only. |
| `265_prose_bench.py` | Prose-verifier upgrade, part 1: benchmark harness, baseline reproduction and the score-normalisation grid (variant V1). (27 Nov 2026) Pre-registered benchmarks (research_notes/Identification upgrade/prose.md, section 1): … |
| `266_luar_embed.py` | Prose-verifier upgrade, part 2: LUAR author embeddings, re-implemented locally (no remote code), on four input variants. (27 Nov 2026) LUAR (Rivera-Soto et al., EMNLP 2021; models rrivera1849/LUAR-MUD and LUAR-CRUD, trai … |
| `267_luar_eval.py` | Prose-verifier upgrade, part 3: LUAR as a verifier view (alone and fused with S+L), its LDA projection, and learned score fusion. (27 Nov 2026) Reads the LUAR embeddings of 266 ($PU_DIR/luar/{model}_{variant}.full.npy +  … |
| `268_synth_disguise.py` | Prose-verifier upgrade, part 4: disguise-invariance learned from SYNTHETIC disguise, evaluated only on REAL human disguise (EBG / Riddell-Juola) and the named cross-genre check. (27 Nov 2026, pre-registered variant V9 of … |
| `269_satoshi_rerun.py` | Prose-verifier upgrade, part 5: Satoshi's queries with the validated variant only, with likelihood ratios and null percentiles. (27 Nov 2026) The variant is given as a JSON spec (chosen by the pre-registered adoption rul … |
| `270_poolpath_named.py` | Named cross-genre check without the provenance artefact: hidden targets are POOL-PATH rows. (27 Nov 2026, follow-up of 265-269) Why: in 143's named check (B2) the hidden target is itself a named slot. Named slots come fr … |
| `271_fusion_input.py` | Prepared (NOT switched) fusion input for the upgraded prose verifier. (27 Nov 2026, follow-up of 265-270) 215_fusion.py prep reads the production verifier's Satoshi score vectors from satoshis_ssd/fusion/v4run/analysis/r … |
| `286_dd2_code.py` | Top-2 deep dive (27 Nov 2026), step 7: the upgraded code metric (263, chosen linear configuration) for the only C code tied to the two accounts. L-335: no code (3 code-like lines in its comments). L-704: no code in its c … |
| `291_prose_e2e.py` | End-to-end calibration harness for the PROSE evidence of the fusion ranking (verifier 142/143 + idiolect 224/227/290). (28 Nov 2026) … |
| `292_prose_hygiene.py` | Phase 3 of the prose e2e harness, part 1: ONE uniform text-hygiene rule for every account, and the recompute of every row whose text it changes. (28 Nov 2026) … |
| `293_prose_phase3.py` | Phase 3 of the prose e2e harness, part 2: the harness on CLEANED text (292), with two new channels and a pre-registered combined ordering. (28 Nov 2026) … |
| `294_prose_rank_build.py` | Build the fusion units with the rank-calibrated prose family (phase 3, cleaned, K_sum2) in place of the f1/f0 verifier LRs. (29 Nov 2026, user request: "yes build it we want the most honest version live") … |
| `295_prose_full.py` | Full-universe pass of the rank-calibrated prose channel (293 K_sum2, cleaned text): every fusion unit that has text is ranked with the same method. (29 Nov 2026, user: "we want all accounts that we have ranked properly.  … |
| `296a_battery.py` | Top-20 deep dive v86, group A (30 Nov 2026), step 3: description + knowledge + toolkit + timeline battery over every document we hold for each group-A lead (296a_collect raw files and the existing corpus/leads docs of ea … |
| `296a_code.py` | Top-20 deep dive v86, group A (30 Nov 2026), step 4: the upgraded whole-program code metric (263, chosen linear configuration, as 286) for the code tied to group-A leads. 263 and 286 are imported / copied, never edited.  … |
| `296a_collect.py` | Top-20 deep dive v86, group A (30 Nov 2026), step 2: collect every document we hold for the group-A units that 295 newly scored (nntp / usenet3 ingest shards) plus the verifier text store rows of every venue for the same … |
| `296a_prose_lookup.py` | Top-20 deep dive v86, group A (30 Nov 2026), step 1: read-only lookup of the v86 prose ordering (295 refit) and the nntp <-> mail shared-document overlap for the group-A leads. Nothing is recomputed; 295 outputs are only … |
| `296a_slots.py` | Top-20 deep dive v86, group A (30 Nov 2026), step 5: split / held-out slots for the two new mail / nntp leads, built exactly as `named` venue rows (the path of research_notes/Gallatin and Culver/scripts/cb_named_rows.py, … |
| `296b_code.py` | Top-20 deep dive v86 (30 Nov 2026), group B: code material of the five leads for the robust code views (150) and the toolkit strings. files per codename: the code-looking lines (code_idiolect.code_text, the line filter 1 … |
| `296b_dd_mail.py` | Top-20 deep dive v86 (30 Nov 2026), group B: data collection and standard battery for L-834, L-847, L-522 (mail units, new in v86) and the members of the two linked persons L-223 and L-772 (already studied in V48 / V50 / … |
| `296b_split.py` | Top-20 deep dive v86 (30 Nov 2026), group B: split-half replication of the v86 up channel (295 verifier: 141 S / L views + LUAR U view, production combiner and normalisation) for the three new mail units L-834, L-847, L- … |
| `296c_battery.py` | Top-20 deep dive v86, group C (30 Nov 2026), step 2: knowledge, toolkit, code lines, Bitcoin mentions and timeline for the five group-C leads, from the texts collected by 296c_collect.py. Lexicons are imported from 204 ( … |
| `296c_collect.py` | Top-20 deep dive v86, group C (30 Nov 2026), step 1: collect every public text we hold for the five group-C leads. Leads (codenames; real unit keys only in the private ranking and in the LOCAL work dir): L-487, L-465, L- … |
| `296c_s1.py` | Top-20 deep dive v86, group C (30 Nov 2026), step 3: where the group-C units sit in 295's pre-registered S1 sensitivity (ordering restricted to units of >= 4,640 words, the smallest calibrated true unit) and in the live  … |
| `296d_collect.py` | Top-20 deep dive v86, group D (30 Nov 2026), step 1: collect every public text we hold for the five group-D leads and read their v86 prose values. Leads (codenames public; real unit keys only in the LOCAL accounts file a … |
| `297_v87_fixes.py` | V87 input fixes: four input corrections found by the top-20 deep dive of live v86, applied as uniform rules to every unit, built as a SHADOW fusion units file satoshis_ssd/fusion_v87 (base = the live satoshis_ssd/fusion  … |
| `298_named_full.py` | Named public candidates rated on every dimension with the universe's own methods (30 Nov 2026; user: "why are the public candidates mostly not rated properly with prose etc. They should also all be properly rated for eac … |
| `298b_named_items.py` | 298 laptop stages `items` and `audit` (imported by 298_named_full.py; rules in 298's docstring, pre-registered 30 Nov 2026 ~18:15). |
| `300_bitcointalk_warc_parse.py` | Parse the verified low-topic BitcoinTalk WARC into post-level JSONL. |
| `301_bitcointalk_warc_dedupe.py` | Collapse parsed BitcoinTalk WARC snapshots to stable unique post IDs. |
| `302_forum_payload_parse.py` | Parse downloaded Mises Discourse or Freedomain Invision payloads to posts. |

## Artefact tools (`../artefact_tools/`)

Small forensic readers for Satoshi's release artefacts (PDF, PE, RAR, bitmaps). Third-party OpenOffice.org sources used by the PDF /ID oracle are not redistributed.

| Tool | Purpose |
|---|---|
| `docchk.py` | Print a PDF's trailer /ID and /DocChecksum and test which byte range the checksum covers. |
| `img.py` | Header, palette and hash dump of BMP/ICO resources (the `rc/` bitmaps of v0.1.0). |
| `pdfdump.py` | Dump a PDF's header, trailer and /Info object. |
| `pdffonts.py` | List a PDF's font objects and embedded font streams. |
| `pdf_id_oracle.py` | Reference (CPU) implementation of the OpenOffice.org 2.4 PDF /ID computation, used to test the white-paper PDF's creation time. |
| `pdfid_search.c` | Fast OpenMP search for the same /ID computation. |
| `peparse.py` | Windows PE header, link-time and resource-table parser for the release binaries. |
| `rarparse.py` | RAR 2.x/3.x header parser: host OS and DOS timestamps of archive members. |
| `textstat.py` | Line-ending, BOM, indentation and trailing-whitespace statistics of a text file. |

_Generated from the scripts' docstrings on 2026-11-26; section "Added 27 Nov – 2 Dec 2026" on 2026-12-02._
