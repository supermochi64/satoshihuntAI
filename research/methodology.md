# Methodology: how to build the best possible evidence on who Satoshi Nakamoto was

## 1. What "proof" can and cannot mean here

Only one kind of evidence would be decisive. That is a cryptographic signature made with a key provably controlled by Satoshi in 2009–2010: a coinbase key from the early (Patoshi) blocks, the block 9 → 170 key, or Satoshi's 2008 PGP key. Equivalent would be movement of those coins by a person who also identifies themselves. Nobody has produced such a signature. Craig Wright's attempts were shown to be fabricated (COPA v Wright, 2024).

Everything else is **circumstantial and probabilistic**. The scientifically honest output is therefore:

* a **posterior probability distribution** over a defined candidate set plus an explicit
  "someone else / unknown" category;
* the **likelihood ratios** of each independent line of evidence, so readers can plug in their own priors;
* the **error rates** of each method, measured empirically on authors whose identity is known;
* a list of **falsifiable predictions** (what would change the conclusion).

## 2. Known pitfalls in previous work, and how we address them

| Pitfall | Example | Our countermeasure |
|---|---|---|
| Closed candidate set ("Satoshi must be one of these 5") | Most stylometry articles | An explicit "unknown" hypothesis; the impostor method with 37 same-era authors; the prior keeps a large mass on "unlisted person" |
| Genre/topic confound | Comparing Satoshi's forum posts with Szabo's essays | Text distortion (topic masking); genre-restricted runs; cross-genre known-author calibration (e.g. Finney's 1990s list posts → his 2009 BitcoinTalk posts) |
| Unequal corpus sizes | Large blog vs. few emails | Words capped per author; chunking; resampling |
| Unvalidated methods | Single similarity score, no baseline | Positive control (held-out Satoshi); calibration accuracy on known authors; negative control (Craig Wright, found by a court not to be Satoshi) |
| Deliberate disguise | Satoshi may have altered spelling/time | Weight subconscious features (function words, punctuation, spacing) above conscious ones (spelling, the claimed Japanese identity) |
| Confirmation bias / post-hoc features | Picking quirks that fit a favourite | Feature lists fixed *before* looking at candidate results (scripts versioned); every candidate gets the identical pipeline |
| Double counting correlated evidence | Spelling and stylometry both measure orthography | The Bayesian combination uses only conditionally (approximately) independent evidence blocks, with conservative LR caps |

## 3. Lenses (independent evidence streams)

1. **Computational stylometry** (`analysis/scripts/05_stylometry.py`): Burrows' Delta; char-4-gram cosine on raw and topic-masked text; General Impostors verification; unmasking. Includes a positive control, calibration and cross-genre tests.
2. **Idiosyncratic markers** (`04_markers.py`): British vs American spelling, double spacing after full stops, characteristic words, punctuation and emoticons, sentence length. Population base rates come from same-era BitcoinTalk authors.
3. **Temporal behaviour** (`02_temporal.py`, `02b_dst_test.py`): the diurnal profile of Satoshi's posts (moderated list timestamps excluded) gives an inferred UTC offset × chronotype. A DST-shift test. Candidates' own diurnal profiles. Point alibis: dated public activity of a candidate that is incompatible with Satoshi's activity.
4. **Technical / coding profile**: Bitcoin 0.1 is Windows-first C++ (MSVC, wxWidgets, Hungarian notation, Berkeley DB, OpenSSL). Each candidate's documented programming history is compared with this.
5. **Knowledge and idea lineage**: what Satoshi knew and did not know (citations, admitted ignorance of b-money until told), compared with each candidate's known knowledge. The prediction is that a candidate who would certainly have known X, yet "Satoshi" did not, loses support.
6. **Biographical fit**: age, location, availability in 2008–2011, health, life events (deaths, illness), wealth behaviour (the ~1.1M BTC never moved), and the end of activity in April 2011.
7. **Blockchain forensics**: the Patoshi mining pattern and its timing. Whether it links to known people.
8. **Behavioural and social evidence**: denials, the plausibility of sustained secrecy, statements by Satoshi's correspondents.

## 4. Synthesis

* A Bayesian log-odds combination (`06_bayes.py`) over candidates + "unknown".
* Prior: a non-uniform but deliberately flat-ish prior. The "unknown/unlisted" category gets ≥ 50%, because the true author need not be among the publicly discussed names.
* Each lens produces a likelihood ratio per candidate, capped in [1/20, 20], so no single noisy lens can dominate.
* A sensitivity analysis varies the priors, drops one lens at a time, and doubles or halves the LRs.

## 5. Reproducibility

All corpora live under `corpus/` with `SOURCES.md` provenance files, and all scripts under `analysis/scripts/`. Results are written to `analysis/results/`. Re-running the scripts in numeric order reproduces every number in the report.
