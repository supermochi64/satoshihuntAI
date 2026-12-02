# Who was Satoshi Nakamoto? A disguise-aware, public-data search

**An open, reproducible attempt to identify the author of Bitcoin from public data alone, under the explicit assumption that the author disguised himself. Result: nobody is identified.**

[Website](docs/index.html) · [Paper (PDF)](docs/paper.pdf) · [Paper source](paper/) · [Ranking data](docs/data/candidates.json) · [Ethics](ETHICS.md) · [Data](DATA.md) · [Script index](analysis/scripts/README.md)

## Abstract

We ask whether the person or people who wrote as Satoshi Nakamoto (2008–2011) can be identified from public evidence: their prose, their C++ code, the timing of their activity, the Bitcoin blockchain, release artefacts and network traces. Our working assumption is that Satoshi deliberately disguised everything he could control, including spelling, spacing, code layout, posting hours, time zone and statements about himself. So no candidate is down-weighted on such features. Instead we use obfuscation-robust methods: a rank-calibrated, spelling- and vocabulary-free text match applied identically to every account with enough text (1,247,682 accounts), formatter- and rename-proof code views, server-side timestamps, on-chain records and physical alibis. Each method is calibrated on known authors and null populations. The evidence is fused in a likelihood-ratio model over a universe of 7,380,315 identities (forum, mailing-list, Usenet, Slashdot, Reddit, Hacker News and Stack Overflow accounts, code authors and publicly proposed candidates). Prose screens cover about 100,000 authors with at least 3,000 words, and a no-minimum phrase screen covers about 3.8 million identities. Code searches cover Debian, about 863,000 GitHub and Stack repositories, Stack Overflow, Usenet code and magazine discs. Satoshi's private C++ toolkit appears nowhere outside Bitcoin and its descendants. **No candidate stands out.** The main setting weights the project's own measurements. It does not include the external precursor assumption (PI = 0), and it sets soft opportunity items to LR 1. Every publicly proposed person is scored from their own public writing and code with the same scorers as every account. Under this setting the best posterior of any single identity is 0.148 % (log10 LR 4.36). That identity is a codenamed screen lead (`L-591`). The best publicly proposed candidate, Adam Back, ranks 20th at 0.0019 %. The model gives the largest share of probability, 0.48, to "none of the identities we hold" (`p_none`). The earlier precursor-weighted setting of 23 November (PI = 0.2, full opportunity factors) is kept as a sensitivity analysis. It puts Adam Back first at 0.75 %, with `p_none` 0.45. Neither setting identifies anyone. The published list has 158 entries: the top 100 by posterior, plus every other publicly proposed candidate. The current numbers are in [`docs/data/candidates.json`](docs/data/candidates.json) (`meta.p_none`, `meta.sensitivity_table`, `candidates[].posterior`), and that file supersedes any number quoted here.

> This ranking reports the output of a probabilistic model applied to public data under stated assumptions. A position in this list is not an accusation and is not evidence that anyone is Satoshi Nakamoto. No candidate's posterior exceeds a few per cent, and the model assigns the largest share of probability to people outside the list.

## Principles

- **Public data only.** Every input is a publicly archived text, code base, dataset or record. No leaked or hacked material is used. This includes the leaked Windows source trees inside some code datasets, which are explicitly filtered out. No CAPTCHA, login, bot check or rate limit was bypassed.
- **No outreach.** No person or organisation was contacted at any stage.
- **Always assume obfuscation.** Features the author could control can only *raise* a candidate's score, through a disguise mixture, and never lower it. These features are spelling, sentence spacing, word habits, code formatting and naming, hours, clock and time zone, and Satoshi's own statements. Evidence *against* a candidate must be uncontrollable: a dated physical presence elsewhere, a host or network trace, a dated artefact, or a robust-method score outside the calibrated range of true pairs. Even that last kind is weak evidence, not a rejection.
- **Privacy of private individuals.** The public ranking names only people publicly proposed as Satoshi before this work, with who proposed them and when. Precursor-design authors whom nobody proposed were listed only under the precursor prior. They have been removed from the main list and appear only in the sensitivity metadata. Every other identity, including every account found by our own screens, appears under a stable codename (`L-###`) with no handle, real name, URL, searchable quote or employer. See [ETHICS.md](ETHICS.md).

## Repository layout

```
README.md, ETHICS.md, DATA.md, LICENSE, CITATION.cff, requirements.txt
docs/                      website (GitHub Pages: "deploy from branch, /docs")
  index.html               interactive ranking and method summary
  paper.pdf                compiled paper
  data/candidates.json     public ranking (codenamed); also candidates.js for the site
paper/                     LaTeX source of the paper (main.tex, refs.bib, figures/)
analysis/
  scripts/                 the analysis code; see analysis/scripts/README.md for the index
  artefact_tools/          small forensic readers (PDF /ID, PE, RAR, BMP)
  results/                 aggregate, non-identifying results only (calibrations, benchmarks,
                           null tests, simulation summaries); everything else stays local
research/                  method and background notes on public figures:
  methodology.md, satoshi_profile.md, dialect_analysis.md, literature_review.md,
  candidate_dossiers.md, network_traces_and_citations.md, data_sources_todo.md, ...
  ranking/README.md        how the publication ranking is built
reports/                   Historical Satoshi candidates ranked.md (publicly proposed names)
```

`corpus/` (about 69 GB of third-party text), `analysis/cache/`, most of `analysis/results/` and the internal working notes are not published. [DATA.md](DATA.md) lists every excluded path and the reason.

## Reproducing the analysis

### Environment

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt     # core; GPU/neural extras are commented in the file
```

- **Python.** Developed on CPython 3.14; 3.11 or newer should work.
- **GPU.** The GPU parts (the writer verifier, the neural views and the GPU stylometry) were run with PyTorch and CuPy on a consumer NVIDIA card with 8 GB of memory. Most other scripts run on a CPU.
- **Command-line tools.** Some scripts call `zstd`, `xz`, `7z`, `bsdtar`, `unrar`, `curl`, `git` and `pdftotext`.
- **Paths.** Several bulk-processing scripts contain absolute paths to the compute machine's scratch disk (for example `.../satoshis_ssd/...` or `/mnt/usb/satoshis_data/...`). Adjust these constants, or the environment variables the scripts read, to your own storage.

### Data

No third-party corpus is redistributed here. [DATA.md](DATA.md) lists the public sources, their terms and how to fetch each one. The full inventories with item IDs and hashes are `research/data_sources_todo.md` and the project's corpus catalogue, summarised in DATA.md. Start with Satoshi's own texts and code, then add the populations you want to screen.

### Pipeline (key scripts, in order)

The script numbers record the order in which the scripts were written, not a pipeline order. [`analysis/scripts/README.md`](analysis/scripts/README.md) indexes all published scripts by stage. The main chains are:

1. **Satoshi reference data.** `01_extract_satoshi.py` (Nakamoto Institute dump), `sup_build_code.py`, `sup_build_metadata.py`, `sup_build_blockchain.py`, `50_release_forensics.py`, `226_svn_fsfs.py` (public SVN history).
2. **Populations and text store.** The collectors (`pop*`, `cand_*`, `31`, `53`, `54`, `168`, `algorithm_*`, `bitcointalk_*`), then `140_text_store.py`, which builds one de-duplicated per-author store.
3. **Obfuscation-robust text match.** The writer verifier `141_views.py` → `142_backend.py` → `143_apply.py` (with `229_adv_nap.py` and the benchmarks `197_obfuscation_bench.py` and `223_rj_bench.py`) and the idiolect view `224` are combined into one rank-calibrated text match: `291` (end-to-end calibration harness), `292` (text cleaning), `293`/`294` (rank ordering and table), `295_prose_full.py` (every account, F0 guard, refitted table), `297_v87_fixes.py` (footer blanking, counter fixes, Usenet/mail duplicate merge) and `298_named_full.py` (publicly proposed people scored from their own writing and code).
4. **Code.** The toolkit search uses `74`–`82` (Usenet, Stack Overflow, GitHub, The Stack), `88`/`194` (discs), `164`/`167` (whole-program code) and `198_clone_search.py`. The robust code views are `150_code_views.py` and `187_code_micro.py`.
5. **Timing.** `02_temporal.py`, `34_zone_rhythm_calibration.py`, `35_holiday_calibration.py`, `180_timing_screen.py`, `199_miner_outages.py`, `200_absence_screen.py`, `206_timing_calibration.py` and `209_timed_record.py`.
6. **On-chain.** `232_chain_parse.py` → `233_chain_graph.py` → `234_btalk_addresses.py` → `235_onchain_satoshi.py` → `236_onchain_query.py`, then `237`–`239`.
7. **Fusion and ranking.** `215_fusion.py` (one LR and posterior per identity) → `217_named_rank.py` (publicly proposed candidates; sensitivity settings through environment variables) → `241_activity.py` (activity family) → `240_publication_ranking.py` (merge into `docs/data/candidates.json`).

The model's main ("own-analysis") setting is as follows:
- P(in data) C = 0.5, uniform over M = 7,380,315 units;
- the disguise mixture max(1, (1−Q)·LR + Q) with Q = 0.8, and knowledge with W = 0.5;
- the precursor prior PI = 0 and EPS = 10⁻⁵ for using one's real name;
- the text family as a rank-calibrated match whose two views are the writer verifier and the idiolect variants;
- the activity family (241), damped like every controllable channel;
- soft opportunity items (the 2014 death or custody conditional, second-hand activity pairs) at LR 1, while the hard items stay: a court finding, unsigned claims and a physical race alibi.

The sensitivity columns are PI 0.05, 0.2 and 0.5; Q 0.5 and 0.95; EPS 10⁻⁴ and 10⁻⁶; with the full opportunity factors; without the activity family or with it undamped; and the 23 November setting. See `research/ranking/README.md` (section 2) and the paper for the full specification.

## Limitations

- **Coverage.** Satoshi need not have left any surviving public writing or code under another name. The fusion universe is large but far from complete: much pre-2009 web content, private forums and closed-source code are unreachable. Some sources are blocked for automated access, for example the Wayback Machine from our machines, Google Code and parts of SourceForge. A null result therefore has limited power. The planted-author simulations quantify this (`analysis/results/fusion/simulation*.json`).
- **The disguise assumption cuts both ways.** Because controllable features may not count against anyone, many weak positives remain unresolved.
- **Calibration under disguise.** The robust methods are calibrated on natural cross-venue pairs and on public obfuscation and imitation corpora (Brennan–Greenstadt, Riddell–Juola). A determined, skilled disguise may still defeat them.
- **The likelihood ratios are model outputs.** The fusion assumes approximate independence between evidence families and caps each one. Priors (C, PI, Q, W) drive the absolute posteriors, which is why every posterior is shown with its sensitivity range.
- **Single team, no external replication yet.** All results should be treated as preliminary until they are independently reproduced.

## How to cite

See [`CITATION.cff`](CITATION.cff). Suggested form:

> Satoshi Identification Project (2026). *Who was Satoshi Nakamoto? A disguise-aware, public-data search.* Code, data summaries and paper. Version 1.1, 2 December 2026.

## Licence

The code (`analysis/`, scripts and tools) is licensed under the **MIT License**. The text, figures and result summaries (`docs/`, `paper/`, `research/`, `reports/`, `analysis/results/`, the Markdown files) are licensed under **CC BY 4.0**. See [LICENSE](LICENSE). Third-party data is not included and keeps its own terms (see [DATA.md](DATA.md)).

## Responsible use

This repository is a research record, not a list of suspects. Please do not use it to harass, dox, contact or speculate publicly about any individual, including the publicly proposed candidates, who have repeatedly been harmed by such attention. Do not try to de-anonymise the codenamed leads: they are, with overwhelming probability, ordinary people who happened to score above a threshold. If you believe an entry concerns you and want it reviewed or removed, follow the procedure in [ETHICS.md](ETHICS.md#removal-requests).
