# Data

This repository publishes **code, method notes and aggregate results**. It does **not** redistribute the corpora the analysis ran on. They total about 69 GB locally, plus about 160 GB of streamed dumps. Almost all of it is third-party copyrighted text, and much of it is the writing of private individuals. This file lists:

- the public sources, with their terms as we understand them;
- how to obtain each one;
- exactly what was left out of the repository, and why.

The terms below are a summary for orientation, not legal advice. Check each source's current terms before you download or redistribute anything.

## 1. Sources

### Satoshi Nakamoto's own material

| Source | Used for | How to obtain | Terms |
|---|---|---|---|
| Satoshi Nakamoto Institute (nakamotoinstitute.org): e-mails, forum posts, white paper; also its public Git repository | reference prose, timestamps (`01_extract_satoshi.py`) | clone the Institute's public repository or download its pages | the Institute's site terms; the texts are Satoshi's public writing |
| Bitcoin v0.1.0 (Jan 2009) and later releases; the SourceForge `bitcoin` SVN repository | code reference, toolkit, release forensics (`50`, `226`, `sup_build_code.py`) | public release archives (e.g. the Nakamoto archive mirrors on GitHub); SVN via SourceForge's documented rsync backup `svn.code.sf.net::p/bitcoin/code/` | MIT licence (Bitcoin source) |
| Published correspondence (e.g. e-mails released by their recipients) | timestamps, dialect | the recipients' own public releases, as cited in `research/satoshi_profile.md` | the publishers' terms |
| Bitcoin blockchain, heights 0–216,000 | Patoshi timing, on-chain tracing (`232`–`239`) | a Bitcoin Core node syncing over P2P (`-blocksxor=0`); blocks 0–120,000 metadata cross-checked against mempool.space | public ledger |

**Recommended fetch procedure for Satoshi's texts.** Do not commit them. Clone the Nakamoto Institute repository into `corpus/satoshi/`. Then run `01_extract_satoshi.py` to produce `satoshi_all_clean.txt`, `emails.jsonl` and `forum_posts.jsonl`, and the `sup_build_*.py` scripts to produce the supplementary commit, code-comment, metadata and early-block tables. The scripts expect the layout described in their docstrings.

### Writing populations (prose)

| Source | Scale used | How to obtain | Terms |
|---|---|---|---|
| Reddit comments and submissions 2005–2014 (Pushshift-format monthly `.zst` dumps) | 2005–2010 screens; 2011–2014 verifier | public monthly dump archives (academic torrents / Internet Archive mirrors) | Reddit's terms; the dumps are distributed for research |
| Hacker News 2006–2014 (monthly Parquet partitions of the public HN API) | full | public HN data dumps (e.g. on Hugging Face) | Y Combinator / HN API terms |
| Slashdot, 35 million comments | full | Internet Archive item `35-million-slashdot-comments` | archive item terms |
| Kuro5hin diaries and comments | partial snapshot | Internet Archive item `kr5ddit_kuro5hin_partial_diary_snapshot_2015` | archive item terms |
| Usenet 1995–2010 | 526 programming groups, regional and UK hierarchies; all text Usenet 2002–2010 for timing | Giganews mbox dumps on the Internet Archive (`usenet-*` items); the Hugging Face dataset `nyuuzyou/nntp-text-387m` | archive / dataset terms; authors keep copyright |
| Mailing lists: cypherpunks, coderpunks, cryptography (metzdowd), p2p-hackers, e-lang, e-gold, extropy, bitcoin-list, bitcoin-dev, DBS, toolchain lists (wxWidgets, MinGW, Boost, OpenSSL, Crypto++, BDB …) | all posters | public pipermail / MHonArc / mail-archive.com archives; Gmane NNTP (`news.gmane.io`); the "where-is-satoshi" public author files | list archives' terms; authors keep copyright |
| BitcoinTalk 2009–2014 | full | public figshare dataset 26305093 (`BitcoinTalkThreads.tar.gz`) | see the figshare record |
| Stack Overflow / Stack Exchange data dump (posts, comments, users) | Jul 2008 – 2014 | Internet Archive `stackexchange` items | CC BY-SA (2.5 / 3.0 / 4.0, by post date) |
| Wikipedia edit metadata (anonymous and registered editors of e-cash / crypto articles; edit times 2009–2010) | timing and IP-edit screens | MediaWiki API; public dumps | CC BY-SA (content); public metadata |
| Digital Mars newsgroups; Joel on Software forums; BritishExpats; blog comment sections | targeted screens | `news.digitalmars.com` (anonymous NNTP); Internet Archive WARC `warc_discuss_joelonsoftware_com_20160513`; Wayback Machine captures | site terms |
| Bitcoin IRC logs (`#bitcoin-dev`, `#bitcoin-otc`, …) | nick decoding, timing | public log archive | archive terms |

### Code populations

| Source | Scale | How to obtain | Terms |
|---|---|---|---|
| codeparrot/github-code | 296,592 C/C++ repositories | Hugging Face dataset | per-repository open-source licences |
| The Stack dedup v1 (bigcode), `data/cpp`, `data/c` | 567,151 C/C++ repositories | Hugging Face (gated; accept the terms with your own account) | The Stack terms of use; permissively licensed code only. Leaked proprietary trees found inside it are excluded by name in `81_github_rank.py` |
| Google Code archive | 488,618 projects | Hugging Face dataset `nyuuzyou/google-code-archive` | per-project licences |
| Planet Source Code | 16,662 submissions + CD volumes | GitHub organisation `Planet-Source-Code`; Internet Archive `PSC-JUMBO_RESOURCE_CDS` | submission terms |
| SourceForge, pre-2009 | metadata of all projects; releases of Windows C++ projects | FLOSSmole metadata snapshots; public release downloads | FLOSSmole terms; per-project licences |
| Early GitHub C++ (last push before 2011) | whole programs | public GitHub clones | per-repository licences |
| Debian | all of Debian | Debian Code Search (manual queries) | per-package licences |
| Magazine and shareware discs (Dr. Dobb's, C/C++ Users Journal, Game Developer, cover CDs) | ~1,300 disc images | Internet Archive | archive item terms |

### Other public records

| Source | Used for | Terms |
|---|---|---|
| COPA v Wright [2024] EWHC 1198 (Ch) and trial records | hard negative for one claimant | court publications (Open Justice Licence where applicable) |
| US patent applications 2004–2008 (HUPD) | patent screen (`94`) | CC BY-SA 4.0 |
| OpenAlex | co-citation fingerprint of the white paper's references (`30`) | CC0 |
| Tor Project TorDNSEL exit lists 2010–2011 | Tor/non-Tor checks | Tor Project CollecTor terms |
| Public power-outage and storm records (US EIA OE-417, NOAA storm events) | miner-outage comparison (`237`) | US government public data |
| Authorship benchmark corpora: Brennan–Greenstadt (obfuscation/imitation), Riddell–Juola, Google Code Jam solutions | calibration only | as distributed by their authors |

### Sources that were blocked or are not public

The following were not used: web.archive.org playback and CDX from our machines (connections refused), Common Crawl 2008–12 range requests (rate-limited), parts of SourceForge, ArchiveTeam crawls behind authentication, grep.app, live CodeProject, Google Scholar and the Semantic Scholar API. We did not try to work around any of them. ISP, mail-provider and forum server logs, and unreleased private correspondence, are not public and were never sought.

## 2. What is not in this repository, and why

The boundary is implemented in [`.gitignore`](.gitignore). The reasons are of three kinds:

- **(S) size.**
- **(C) third-party copyright.** We have no right to redistribute the material.
- **(P) privacy.** The material names, quotes or profiles private individuals, which conflicts with the codename policy in [ETHICS.md](ETHICS.md).

| Path | Reason | Notes |
|---|---|---|
| `corpus/` (entire) | S, C, P | ~69 GB of third-party text and code. Includes `corpus/leads/`: the collected writing of about 2,800 screen leads, who are private individuals. |
| `analysis/cache/` | S, C, P | ~3.7 GB of per-author feature caches and intermediate dumps. |
| `analysis/results/` except the whitelist below | S, P | ~720 files / ~670 MB. Most contain per-author handles, e-mail addresses, scores, top lists or text snippets of private forum, list and Usenet accounts: verifier top lists, lead exports, screen tables, fusion rankings with raw unit IDs, per-lead result folders. Logs and `.exit` bookkeeping are excluded too. |
| `analysis/artefact_tools/ooo_src/` | C | OpenOffice.org source files, consulted for the PDF /ID oracle. Fetch them from the OpenOffice.org history. |
| 55 scripts in `analysis/scripts/` (listed by number in `.gitignore`) | P | Person-specific audits of individual screen leads, or scripts whose defaults or docstrings hard-code a private individual's handle, address or name. Withheld until redacted. The fusion and ranking scripts themselves (`215`, `217`, `227`, `240`) are published. |
| `analysis/scripts/data/` | P | Source notes for the candidate corpora. They contain the personal e-mail addresses of several publicly proposed candidates. |
| `research/LEADS_MASTER.md`, `research/patterns_log.md`, `research/HANDOVER_CODEX.md` | P | Internal lead register, research log and hand-over notes. They name every screen lead and contain machine names and local paths. |
| Other `research/*` notes not on the whitelist (about 25 files) | P | Per-lead audits and timelines, shortlist reviews, deep dives, hypothesis passes, the new-candidate lead list, the fusion working note, the method-review note, the notes on Hal Finney's professional circle, and the acquisition logs (machine paths). All of them name private screen leads or private people. |
| `research/ranking/*` except `README.md` and `candidate_details.json`; `docs/data/shadow_*/` (internal test builds of the site data) | P | Ranking intermediates with raw unit IDs. The private ranking (`ranking_private.json`, `*.private.*`) stays local. The public, codenamed ranking is `docs/data/candidates.json`. |
| `research_notes/` | P | Internal working notes and agent specifications. |
| `reports/*` except `Historical Satoshi candidates ranked.md`; `report/REPORT.md` | P | Earlier reports and deep dives that name private screen leads. |
| `.claude/`, `.agents/`, `AGENTS.md`, `run_wxforum_*` (root) | P | Agent configurations and one-off job helpers. They contain machine names, local paths and process IDs. |
| `.venv/`, `__pycache__/` | S | Local environment. |

### What is published from `analysis/results/`

Only aggregate files that name no private individual (the whitelist in `.gitignore`):

- **Fusion model:** `fusion/simulation*.json` (planted-author recovery under four settings) and `fusion/summary_idio.json` (`p_none`, top-10 and top-100 posterior mass).
- **Writer verifier:**
  - `verifier_v4/bench_minch5.json` and `verifier_v4/nap/bench_minch5_napS10.json` (cross-venue benchmarks);
  - `verifier_v4/lr_cal_wl0.0.json` and `lr_cal_wl0.3.json` (likelihood-ratio calibration);
  - `verifier_v4/v7/null_wl*.json` (null tests);
  - `robust_verify/cross_venue.json` (publicly proposed candidates and calibration pairs only).
- **Obfuscation benchmarks:** `deobf/rj_bench.json` and `deobf/adv_nap.json`.
- **Code views:** `code_views/bench_gcj.json` (Google Code Jam benchmark) and the three `*_selftest.json` files.
- **Timing calibration:** `temporal/dst_test.json`, `holiday_calibration.json`, `zone_rhythm_calibration.json` and `patoshi.json`, plus `satoshi_temporal.png`.
- **Dialect model:** `dialect/satoshi_features.json` and `dialect_model.json`.
- **On-chain:** `blockchain/blocks_120k.json` and `onchain/patoshi_list_corrections.json`.
- **Artefacts:** `pdfid_synthetic_selftest.json`.

The per-candidate numbers shown on the website come from `docs/data/candidates.json`, which `240_publication_ranking.py` builds with codenames already applied.

## 3. Rebuilding the corpora

1. Create `corpus/` (it is gitignored) and fetch the sources you need from section 1. Use the collector scripts listed in [`analysis/scripts/README.md`](analysis/scripts/README.md), stage 1. They are resumable, paced, identify themselves honestly and verify publisher hashes where these exist.
2. Store bulk dumps on a separate disk. Several bulk scripts read absolute paths or environment variables that point at a scratch disk (`.../satoshis_ssd/...`, `/mnt/usb/satoshis_data/...`); adjust them.
3. For gated datasets (for example The Stack), accept the terms with your own account. Keep your access token outside the repository, for example in the standard `~/.cache/huggingface/token` file with mode 600. Never put it on a command line.
4. Run `48_inventory_corpus.py` to produce a SHA-256 manifest of what you hold, so that your results can be compared with ours.
