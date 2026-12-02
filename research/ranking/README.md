# Publication ranking of Satoshi candidates: method note

26 Nov 2026. Builder: `analysis/scripts/240_publication_ranking.py`. This note gives the method, the definitions behind every field of the published ranking, each change made relative to the fusion runs of 23 and 24 Nov and the reason for it, the full list of publicly speculated names with their sources, and the codename policy.

**This is a ranking of weak leads, not an identification.** Live version v87 (2 Dec 2026, input change 14: deep-dive input fixes, nntp/mail duplicate merge and a full rating for every named candidate). At the main setting the best posterior is 0.148 % (Lead L-591), then L-564 0.097 % and L-349 0.063 %; the best publicly proposed candidate is Adam Back at 0.0019 % (rank 20), and P(Satoshi is none of the 7,380,315 identities) = 0.4805 against a prior of 0.5 (0.4802 in v86). Previous live versions are kept locally in `research/ranking/backup_pre_v87_2026-12-02/` (v86), `backup_pre_v86_2026-11-30/` (v84) and `backup_pre_v84_2026-11-29/` (v4 verifier), and on the box in `satoshis_ssd/fusion_pre_v87/`, `fusion_pre_v86/` and `fusion_pre_v84/`.

## 1. Files

| File | Content | Public? |
|---|---|---|
| `analysis/scripts/240_publication_ranking.py` | builder: a `stats` step (box) and a `build` / `check` step (laptop) | yes |
| `research/ranking/candidate_details.json` | hand-curated text for every named entry, meta text (channels, nulls, disclaimer, reported sensitivity table, codename policy), the list of input changes | yes (contains no private lead) |
| `research/ranking/universe_stats.json` | written by the `stats` step from `units.npz` on the box. It holds the universe LR sums per Q (with and without the idiolect family), a log10-LR histogram over all units, the top 50,000 log10 values, per-family LRs and Q sensitivity of the 1,070 fusion top units, and the idiolect raw LR of named candidates' member units | **local only**: it is keyed by private unit ids |
| `research/ranking/candidate_details.private.json` | codename salt and private hints for screen leads (generic public wording plus the real handle) | **local only** |
| `research/ranking/ranking_private.json`, `docs/data/candidates.private.js` | full ranking with real names and handles. The `.js` sets `window.SATOSHI_RANKING_PRIVATE` and then `window.SATOSHI_RANKING` to the same object, so loading it after the public file overrides it | **local only** |
| `docs/data/candidates.json`, `docs/data/candidates.js` | public ranking (`window.SATOSHI_RANKING = {...};`), screen leads codenamed | yes |
| `analysis/scripts/241_activity.py` | activity family (input change 11): Satoshi's series, every entry's series, size-matched population nulls, planted calibration, LRs and the universe correction; reads the entries at runtime from the private files and names nobody | yes |
| `analysis/results/activity/entries.json` | 241 output per entry (r, p, population, LRs, monthly / daily / yearly series), keyed by private unit ids | **local only** (gitignored with `analysis/results/**`) |
| `analysis/results/activity/calibration.json`, `satoshi.json` | 241 aggregates: per-source pool sizes, planted recovery, LR curves, E0 per family; Satoshi's own series | aggregate only (currently gitignored too; whitelisting is the polish agent's call) |
| `docs/data/activity.json`, `docs/data/activity.js` | public activity calendars (`window.SATOSHI_ACTIVITY`): Satoshi daily and monthly, named entries daily / monthly / yearly, codenamed leads only at quarterly 3-level resolution | yes |
| `docs/data/activity.private.js` | the same object at full resolution for every entry (`window.SATOSHI_ACTIVITY_PRIVATE`), merged by id | **local only** (`*.private.*`) |

The four local-only files must be listed in `.gitignore`. The polish agent owns that file; this note only flags it.

Run:
```
# box (read-only, about 1 min, 3 GB RAM):
cd ~/satoshis && .venv/bin/python analysis/scripts/240_publication_ranking.py stats > /dev/shm/universe_stats.json
# box, activity family (about 3.5 min, peak about 6 GB; needs research/ranking/{candidate_details,ranking_private,universe_stats}.json and
# analysis/results/fusion/named.json copied to the box mirror):
cd ~/satoshis && .venv/bin/python analysis/scripts/241_activity.py
# copy research/ranking/universe_stats.json and analysis/results/activity/*.json to the laptop, then on the laptop:
.venv/bin/python analysis/scripts/240_publication_ranking.py          # build: writes the four ranking outputs and the three activity files
.venv/bin/python analysis/scripts/240_publication_ranking.py check    # recompute, self-checks and leak check only
```


## 2. Weighting: "own-analysis" main setting (changed 26 Nov)

The user reviewed the first version and judged that it gave too much weight to precursor and opportunity, and too little to the project's own analysis. The main score changed in five ways. No new likelihood ratio was introduced; every number comes from the existing 215, 217 and 227 outputs.

1. **The precursor prior is off: PI = 0.** The precursor scenario is an external assumption, not a measurement. PI 0.05, 0.2 (the 23 Nov main value) and 0.5 remain as sensitivity columns.
2. **The idiolect-variant family (227, LEADS V60) counts.** It applies to universe units and to named candidates' own accounts. The column `no_idio` shows the score without it.
3. **Soft opportunity items are set to LR 1.** These are the 2014 death or custody conditional (Sassaman, Kleiman, Kaneko, Le Roux, Ulbricht, Aaron Swartz) and Dorsey's second-hand activity pairs. The column `opp_full` keeps the old factors (0.5 and 0.3). The hard items stay in the main score: the court finding against Wright (0.01), unsigned claims (0.1) and Finney's race alibi as sole operator (0.1).
4. **The 14 never-proposed precursor-slot authors are no longer listed.** They had been listed only because of the precursor prior: Haber, Stornetta, Bayer, Massias, Serret-Avila, Quisquater, Merkle, Rivest, Shamir, Dwork, Naor, Jakobsson, Juels and Brands. `meta.precursor_authors_removed` names them with their PI 0.2 score (log10 4.58 each). The 15 unlisted slots still enter the denominator of the PI columns. Chaum stays, because he was publicly proposed. The top 100 is refilled with universe units, all codenamed.
5. **The radar axes show only the project's own channels** (section 4). Precursor and opportunity move to a per-entry `context` field.

Q 0.8 and W 0.5 are unchanged. The exact 23 Nov setting is kept as the column `23nov_main` and still reproduces 217.

Since input change 11 the main setting is this own-analysis weighting **plus the activity family** (section 5, change 11). The own-analysis main without it is the column `no_activity`. The activity family moves the top 5 only slightly: L-591 3.96 (0.057 %), L-335 3.58, L-704 3.38, L-772 3.26 (it passes L-487), L-487 3.23. P(none) 0.4825 → 0.4822.

`meta.weighting_change` gives the old and new top 5:

| | Old (23 Nov main) | New (own-analysis main) |
|---|---|---|
| Top 5 | Back 4.92 (0.50 %), Dai 4.68, Szabo 4.64, Chaum 4.58, Finney 4.34; the 14 precursor authors tied with Chaum | L-591 3.88 (0.048 %), L-335 3.54, L-704 3.38, L-487 3.23, L-772 3.18 |
| P(none) | 0.460 | 0.482 |

The best publicly proposed candidate is now Adam Back at log10 2.38, rank 16. That score is proof-of-work topics in his own text (knowledge 62.5), the damped verifier (2.19) and the damped idiolect factor (1.77).

## 3. Method

The builder reuses the project's fusion model unchanged (`215_fusion.py`, `217_named_rank.py`; notes in `research/fusion_2026-11-22.md`, results in `analysis/results/fusion/`).

- **Hypotheses.** H_i: identity i is Satoshi. H_out: he is none of the M = 7,637,313 universe units.
- **Prior.** P(in data) C = 0.5, spread uniformly over the units.
- **Combining evidence.** Families multiply. Inside a family only the strongest item counts.
- **Controllable families** enter as max(1, (1 − Q)·LR + Q) with Q = 0.8: prose and habits, idiolect variants, timing, clock, robust code view, activity (241). They can raise a score but never lower it.
- **Knowledge** enters as max(1, (1 − W) + W·LR) with W = 0.5.
- **Address** (a posting host in Satoshi's Covad Los Angeles pool) counts only when present.
- **Hard two-sided items** are the court finding, the unsigned claim and Finney's race. The soft opportunity items appear only in `opp_full` and `23nov_main`.
- **Scenario items:**
  - precursor author, raw knowledge LR PI·M / 20 (PI columns only);
  - real legal name, EPS·M / 3 with EPS = 10⁻⁵ (Dorian Nakamoto).
- **Posterior.** P(H_i | E) = (C/M)·LR_i / D, with D = (C/M)·(E₀·S_universe + Σ_named (LR_n − 1) + 15·(E₀·LR_pre(PI) − 1)) + 1 − C. Without the activity family (E₀ = 1) this is 217's denominator. E₀ is the universe mean of the activity factor (change 11). S_universe is the sum of LR over all 7.6 M units at the column's Q, with or without the idiolect family. It is recomputed from `units.npz` and stored in `universe_stats.json`. P(none) = (1 − C)/D.
- **Named candidates in a column.** The family LRs are recombined from 217's result files: the controllable families from the file of the column's Q, knowledge from the file of its PI (knowledge does not depend on Q), and `other` from the file of its EPS. Then the soft items are divided out (unless the column is `opp_full`), and the idiolect factor of the candidate's own accounts is multiplied in. Where a column equals a 217 file exactly, the file value is used.
- **Screen leads** use their universe value at the column's Q, with or without the idiolect family. The pool is the union of `ranking.json` (top 1,000) and `ranking_idio.json` (top 300), minus named candidates' own accounts.
- **Selection and order.** All entries are sorted by posterior, then log10 LR, then name. The top 100 are listed, and every other publicly proposed entry follows with `beyond_top100: true`. Ties among screen leads at a cut are broken by a salted hash. `share_listed` is the posterior renormalised over the top 100; it is null beyond.
- **`universe_rank`** is 1 + the number of universe units with a higher main-setting log10 LR. It is exact within the top 50,000. LR 1 ties at 401,512, and a hard negative falls below every unit. It is null for groups.

### Self-check (printed by every run, stored in `meta.self_checks`)

All nine `named_rank*.json` files (23 Nov main, PI 0 / 0.05 / 0.5, Q 0.5 / 0.95, PI 0 with Q 0.5, EPS 10⁻⁴ / 10⁻⁶) are reproduced. P(none) and the top posterior match to five digits; for example the 23 Nov main gives 0.46008 and Back 0.00503. The family recombination used for the columns reproduces every candidate's 217 log10 LR to within 5 × 10⁻⁴, which is the rounding of the per-family LRs stored in the files. The `23nov_main` column, with the extra entries and splits of section 5, gives P(none) 0.46008 and Back 0.00503 with zero deviation. The universe sums reproduce `summary.json` (0.48361) and `summary_idio.json` (0.48249).

### Columns (`sensitivity` = absolute posterior; `sensitivity_log10_lr`)

| Key | Setting |
|---|---|
| `PI0.05`, `PI0.2`, `PI0.5` | main with the precursor prior on (PI0.2 = the 23 Nov PI) |
| `Q0.5`, `Q0.95` | main with less / more disguise |
| `EPS1e-4`, `EPS1e-6` | main with another real-name prior |
| `no_idio` | main without the idiolect-variant family |
| `opp_full` | main with the soft opportunity factors (2014 conditional 0.5, Dorsey 0.3) |
| `no_activity` | main without the activity family (the own-analysis main before change 11) |
| `activity_undamped` | main with the activity family treated as uncontrollable: max(1, raw LR), and E₀ of that factor |
| `23nov_main` | the exact 23 Nov setting (PI 0.2, no idiolect family, no activity family, full opportunity factors) |

Every other column counts the activity family damped at the column's own Q (with E₀ at that Q).

`meta.sensitivity_table.recomputed` gives P(none), the best entry and the best publicly proposed entry per column. `reported_23nov` repeats the table of the historical report. `meta.sensitivity_settings` lists the parameters of each column.

### Evidence ledger

`evidence` lists every family that moves the score. `log10_lr` is the effective contribution and `raw_lr` the undamped value. Items with `counts: false` are shown but not summed. These are the precursor term (title "sensitivity only: PI columns"; `log10_lr` is the increment it would add at PI 0.2) and the soft opportunity items (title "sensitivity only: opp_full"). The counted items sum to `log10_lr`, and the builder checks this for every entry. `against` holds only hard items; soft items are marked "Sensitivity only (opp_full column; LR 1 in the main score)". Controllable observations appear in `description`, each labelled "description only, not evidence".

## 4. Radar axes (`fit`) and `context`

Each axis is 0–1, computed mechanically from the main-setting effective LR of one of the project's own channels. The radar is a visual summary only; the posterior comes from the LR.

| Axis | Definition |
|---|---|
| prose | writing verifier and habit markers: clip(log10 LR_eff / 2) (LR 100 = 1) |
| idiolect | idiolect-variant family (224 / 227): clip(log10 LR_eff / 2) |
| knowledge | domain knowledge in pre-2009 text, without the precursor term: clip(log10 LR_eff / 2) |
| timing | timing and clock families together: clip(log10 (LR_timing · LR_clock) / 2) |
| code | robust code view (150): clip(log10 raw LR / 2), relative to its true-pair calibration (raw LR 1 = inside the range of true pairs and strangers) |
| hard_trace | Covad posting host, or a positive dated item such as the King / Oksman / Bry filing coincidence: clip(log10 LR / 3) (LR 1,000 = 1) |
| activity | activity family (241): clip(log10 of the damped factor / 2); `null` if not testable (fewer than 5 events in a held source with a population, groups, no data) |

- **Null axes.** An axis is `null` when not tested: `code` without compared code; prose, idiolect and timing for a named entry with no account in the universe; all axes for groups (`fit: null`).
- **`context`** is null for groups. Otherwise it is `{precursor: bool, precursor_work: str|null, precursor_log10_at_PI0.2: number (precursor candidates only), opportunity_note: str, opportunity_factor_full: number}`. The note lists every alibi, death, custody, court or claim item and says whether it is counted or sensitivity-only. `opportunity_factor_full` is the product of the physical exclusion factors under `opp_full`.

### Activity extensions (`analysis/scripts/248_activity_extend.py`; description and new-lead screens only)

The primary activity statistic is unchanged (Nov 2008 – Dec 2010, the 180 caches). No likelihood ratio and no ranking position changes through 248.

- **Reddit and Hacker News 2005–14** (publisher-verified dumps, 2011–14 newly held): monthly comment counts for every account of the 241 Reddit / HN caches, from one pass over the monthly files. The candidate cross-site links of `late_handle_links/` are not used. Per Reddit / HN entry, three `tests` rows, all description only:
  - the extended window Aug 2008 – Apr 2011, r and p among accounts with 0.5–2× its events;
  - after Satoshi: the monthly rate in 2011–14 relative to Nov 2008 – Dec 2010 and to Jan 2006 – Oct 2008, each with the share of size-matched accounts as high or higher;
  - a return-after-exit flag (≥ 3 comments in Jan–Jun 2011 at no less than twice the 2010 rate) with its base rate.

  The private activity file carries these accounts' 2005–14 monthly and yearly counts. The public file is unchanged for codenamed leads.
  - **Sampling.** The shared USB drive gave about 15–20 MB/s. Reddit is therefore read in full up to Jun 2011 and then one month per quarter (Feb, May, Aug, Nov) for Jul 2011 – Dec 2014: 82 of 109 months, 40 min. The 2011–14 rates use the held months, and the yearly counts for 2011–14 are scaled from them (`years_estimated`). HN is complete.
  - **Result.** 24 listed Reddit entries. In the extended window only L-617 is in the lower tail (r −0.22, p 0.03). After the exit the median account posts 0.40× its window rate. L-200 (75×, share as high 0.02), L-743 (20×, 0.03), L-921 (18×, 0.04) and L-349 (13×, 0.05) rose most, and 6 of the 24 meet the return flag, whose base rate is 23 %.
- **New-lead screens** (not in the universe, not in the ranking; results local, by user id only). Each uses the 241 statistic, size-matched null and planted calibration, plus the 242 time-zone fit:
  - MetaFilter Infodump: comment and post time stamps, server clock taken as US Pacific;
  - Server Fault and Super User: Stack Exchange dump. These sites start in 2009, so their window is shorter: Apr 2009 and Jul 2009 – Dec 2010.

  Each screen gives a shortlist of the 25 most complementary accounts. With thousands of testable accounts the best p is about what chance gives (`expected_at_best_p`), so a shortlisted account is a lead to read, not a finding.

### Timing profile and time zone (`analysis/scripts/242_timezone.py`; description only)

Posting hours, clocks and time zones are controllable. This estimate never enters a likelihood ratio, the posterior, a radar axis or a status, and a zone different from Satoshi's is not evidence against anyone. Each entry gets one `tests` row, "Timing profile and time zone (description)", with verdict "description only".

- **Events:** every dated event held for the entry, all years, UTC, one per minute, from the sources of 241. Slashdot comes from one pass over the full dump, with the dump clock + 11 h and ±1 h added uncertainty. Documents whose time stamp is flagged unreliable, or that carry a date only, are left out.
- **Template:** the local-hour profile of 12,051 Usenet authors (2005–10, the 186 clock cache) with a stable Date-header zone. Stable means ≥ 90 % of posts on one standard offset, daylight saving allowed, ≥ 200 posts, under 10 % Google Groups posts, and not a bare +0000 all year.
- **Fit:** the template is shifted over UTC−12 … +14. The multinomial likelihood of the entry's 24-bin UTC histogram is tempered by τ = 0.007, fitted by log loss on held-out authors because one person's posts come in bursts. The prior is uniform over the 24 distinct shifts; the pairs −12/+12, −11/+13 and −10/+14 cannot be told apart by hours. Reported: MAP, 68 % interval, label, region band (Americas −10…−3, Europe/Africa −2…+3, Asia-Pacific otherwise) and the top two modes.
- **Calibration** on 45,676 held-out Usenet authors with a known zone. MAP within ±1 h: 37 % at 30–100 events, 43 % at 100–300, 49 % at ≥ 300, and 51 % for Satoshi-sized samples of 954 events. The band is right in 68 %, 74 % and 80 % of cases. The 68 % interval covers the true zone in 74–89 %. On 2,182 mailing-list authors with a stable declared zone, MAP within ±1 h is 45 %, 53 % and 61 %, with a median signed error of 0 h. Below 30 events the entry is shown as "too few events".
- **Satoshi** (954 sent events): MAP UTC−6 (US Central). The 68 % interval is UTC−8 to UTC−3, with 77 % of the mass in the Americas band and 17 % in Europe/Africa. There is no separate second mode. 1.2 % of his events fall in his silent window 07–13 UTC.
- **Comparison per entry:** hour-profile r with Satoshi, share in his silent window, weekend share, circular difference of the MAPs, and Bhattacharyya overlap of the two posteriors.
- **Declared clock:** Date-header offsets of the entry's mail and Usenet posts, shown next to Satoshi's known clock facts (white-paper PDFs −07:00 and −06:00; a UK daylight-saving clock in his mail headers).
- **Files:** `docs/data/timezone.js` / `.json` (`window.SATOSHI_TIMEZONE`) and the gitignored `timezone.private.js`. In the public build a codenamed lead carries only the region band, the event-count bin (< 30, 30–100, 100–300, 300+), the hour-profile r, the silent-window share and the posterior overlap; a time zone is coarse location data about a private person. The leak check covers these files, including a whitelist of the fields a codenamed entry may carry.

## 5. Input changes relative to the 23–24 Nov fusion runs

1. **The idiolect-variant family (227) is applied to universe units and to named candidates' own accounts.** For universe units the sums per Q are recomputed from `units.npz`. The named-candidate side is new:
   - Back's list account: raw 4.83, a factor of 1.77 after damping, log10 +0.25;
   - May's account: raw 8.31, a factor of 2.46, log10 +0.39;
   - Dai and Grigg: raw below 1, so no change.

   The family is in the main score since change 10. Applying it to fusion units only would treat the two groups differently.
2. **One common denominator.** 215 and 227 computed posteriors over the universe alone, and 217 added the named and precursor terms. Every entry here uses 217's full denominator, which lowers fusion-lead posteriors by about 5 % at PI 0.2. At PI 0 the difference is negligible.
3. **King, Oksman and Bry are three entries**, each at 217's joint LR (log10 0.56). The phrase and date items are equally probable under each individual hypothesis. The denominator gets two more copies.
4. **The six self-claimants are separate entries**, each at LR 0.1.
5. **Publicly speculated names that 217 did not score are added at LR 1.** The exceptions are a documented own account already in the universe, or a hard item of 217's kind:
   - Kevin Hearn: the 215 person unit, log10 0.93;
   - David Schwartz: his documented Usenet address, log10 0.18;
   - Aaron Swartz: died in 2013, so the 2014 conditional applies, in `opp_full` only since change 10;
   - at LR 1: Michael Stokes, Vinnie Falco, John Marshall, Erik Westra, Michael Weber, John Nash, Gavin Wood and "Lachesis".

   Name-only matches in the universe were not linked, following 215's rule.
6. **Nine group and institutional theories are added** at LR 1, `unscored: true`, with the nominal prior of one unit.
7. **The precursor slots are explicit.** 217 counts 15 unnamed slots, and `named_candidates.json` names 14 people for them. Since change 10 none of them is listed, and all 15 enter only the denominator of the PI columns.
8. **Statuses follow the LEADS obfuscation status table of 21 Nov.** The older "REJECTED (stylometry / code)" rows of LEADS section B are void. Since change 10, Dorsey is OPEN: his activity pairs count only in `opp_full`.
9. **The post-fusion findings were reviewed and no LR was changed.** This covers LEADS V59–V66, the Holistic report and the 24 Nov deep dive on two Slashdot accounts:
   - V59 and V60 are shortlist screens.
   - V61's code view lies inside the true-pair range, a controllable family. Its knowledge correction concerns a battery that never entered the fusion.
   - V62, V65 and V66 identify Satoshi's 2010 circle, not candidates.
   - V63 and V64 are nulls.
   - The withdrawn 18 Jan 2010 storm-day corroboration never entered the fusion.
10. **The own-analysis main setting (user instruction, 26 Nov).** See section 2.
11. **The activity family (241; user decision 26 Nov after the deep dive on L-591).** The deep dive found L-591's monthly activity running against Satoshi's (1.5th percentile of 7,900 Slashdot accounts, Aug 2008 – Apr 2011). The user asked for the test on every listed entry, counted as an evidence family. Script `analysis/scripts/241_activity.py` (box, 3.5 minutes for all sources and 1,129 entries: the 1,070 fusion units of `universe_stats.json` and the 59 named entries, so that the re-sorted top 100 is fair).
   - **Satoshi's series.** Events he sent: forum posts, list e-mails, private e-mails sent by him, SVN commits; one per minute. 954 events, 938 in the window. Mails he received are dropped, as in 180.
   - **Window.** W = Nov 2008 – Dec 2010 (26 months). Wiki edits are held only for Jan 2009 – Oct 2010, so wiki entries use those 22 months. The extended window Aug 2008 – Apr 2011 is description only.
   - **Entry series.** Monthly counts in W, one event per minute, deduplicated across the entry's accounts and documents, in its *population source*: the held source with a population in which it has the most events. Posts in sources without a population (blogs, LessWrong, press) and in its other sources appear in the calendars only. Testable with ≥ 5 events; otherwise LR 1, and silence is description.
   - **Sources.** Slashdot: monthly counts of all 349,797 accounts from the full dump (`qb/pop/monthly.npz`). Reddit, Hacker News, Stack Overflow (posts and comments), Usenet (all text groups) and wiki: the 180 timing caches. Mailing lists: Date headers of the list corpora (crypto, P2P, digital-cash, toolchain, gmane) plus the metzdowd cryptography list of Oct 2008 – Dec 2010. BitcoinTalk: the 2009–12 bulk export. OSR: the developer-community posts. Named candidates: their held dated posts in `corpus/candidates/<name>/` plus their member accounts.
   - **Statistic and p.** Pearson r with Satoshi's monthly counts. p = (number of accounts with r ≤ the entry's + 1) / (N + 1), among the accounts of the population source with 0.5–2× the entry's events (the entry's own accounts and Satoshi's removed). The high-passed weekly r (214 method) is description only.
   - **Planted calibration.** Every population account (up to 300,000 per source, 4 draws each) is thinned month by month: a ~ U(0, 1), c′ = Binomial(c, 1 − a·S_m / max S). LR(p) = f_H / f₀ on fixed p bins (0, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.35, 0.5, 0.75, 1), where f_H is the density of the planted p′ against the same size-matched population and f₀ the population's own. The ratio is smoothed toward uniform (2 pseudo-counts), made non-increasing in p (that is, in r), and capped at the SBB bound 1/(−e·p·ln p) for p < 1/e.
   - **Calibration result.** Planted accounts reach p ≤ 0.05 in 7.6 % of draws (5 % under the null; by source 4.9 % BitcoinTalk to 9.2 % Slashdot). The time-budget signal is weak by construction, because Satoshi's workload is concentrated in a few months. The LR in the lowest p bin is 1.2 (OSR, BitcoinTalk) to 3.8 (Usenet), and about 1.3 at p = 0.05. The SBB cap binds for 57 testable entries, all with p ≥ 0.07: there the planted curve exceeds the bound, which trims it (largest case 2.24 → 1.91 at p 0.074). It does not bind for any entry with p < 0.07.
   - **Damping.** Activity is controllable, so the family enters as max(1, 0.2·LR + 0.8). It can only raise a score. Co-active entries (r > 0) get LR 1; this includes, for topical reasons, everyone tested on BitcoinTalk.
   - **Universe correction.** E₀ = the mean over all 7,637,313 units of the damped factor each unit would get (its own size band, same curve; units without ≥ 5 events in a held source count 1). E₀ = 1.00100 at Q 0.8 (1.00251 at Q 0.5, 1.00025 at Q 0.95, 1.00502 undamped). It multiplies S_universe and the unnamed precursor slots.
   - **Result.** 141 of 1,129 entries are testable, 60 of the 158 listed (Reddit 24, mailing lists 9, Slashdot 8, wiki 7, BitcoinTalk 5, Stack Overflow 4, Usenet 3). 21 listed entries gain. The largest factors are David Schwartz (r −0.40, p 0.009 among 330 list authors, raw LR 2.94, damped 1.39) and L-591 (r −0.40, p 0.018 among 11,462 Slashdot accounts, raw 1.98, damped 1.20). One codenamed unit enters the top 100 (L-950) and one leaves. P(none) 0.4825 → 0.4822.
   - **L-591 check.** 241 also runs the deep-dive protocol for every Slashdot account (Aug 2008 – Apr 2011, Satoshi series including received mails, population ≥ 100 comments in 2005–07). It reproduces the deep dive exactly (r −0.354, 1.5 %). The unified test gives r −0.395 and p 0.018. The calibrated raw LR is 1.98, not the 5.8 the deep dive took from the SBB bound, so the damped factor is 1.20 instead of 1.97.
   - **Description-only rows** per Slashdot entry: v0.1 API-identifier rank and double-spacing percentile, both against length-matched accounts (the `qb_ids.py` method).
   - **Not done.** The semantic idea echo (`qb_embed.py`) was not extended to other entries.

## 6. Discrepancies found with the earlier reports and files

- **None in the numbers.** All named-candidate posteriors and P(none) values of the historical report reproduce exactly (`23nov_main` column).
- **Per-family LRs in `named_rank*.json` are rounded to 4 decimals.** Recombining families across files is therefore exact only to about 5 × 10⁻⁴ in log10, which changes no printed digit.
- **Fusion-lead posteriors in `ranking.json` and `ranking_idio.json` use a universe-only denominator.** The common denominator differs slightly (change 2).
- **Precursor slots.** The historical report speaks of "15 remaining precursor slots", but `named_candidates.json` names 14 authors. The 15th slot has no author.
- **217's denominator approximation.** 217 adds a named candidate's excess on top of a universe sum that already contains his member units. The double count is at most the members' own LR (for Back about 140 against a universe sum of about 8.2 million) and changes no printed digit. It is kept for exact reproduction.
- **LEADS section B is stale** relative to its own obfuscation status table. This ranking follows the table.
- **Trammell's 25 BTC.** It is dated 14 Jan 2009 in `research/new_candidate_leads.md` and 15 Jan in the on-chain ledger. The ranking uses the ledger.
- **The evidence lists in `ranking_idio.json` are truncated to 8 items.** Per-family LRs are taken from `units.npz` via `universe_stats.json`.

## 7. Codename policy

- **Named, with the proposer and year:** people publicly proposed as Satoshi by media, books, papers, prominent commentators, public studies or markets before this work, and the self-claimants. Since 26 Nov the never-proposed precursor authors are not listed at all; they appear only in `meta.precursor_authors_removed`.
- **Codenamed `L-###`:** every account or person that entered through the project's own screens, even if they have a public profession.
  - The number is int(sha256(salt + "|" + private unit id)[:12], 16) mod 900 + 100, with collisions probed in hash order.
  - The salt is in the local-only private details file, so a codename cannot be checked against a guessed handle.
  - Codenames are assigned to the listed leads only and are stable while that set is stable. The reweighting changed the listed set, so earlier codenames of leads still listed are kept where no collision moved them.
- **What a public lead entry gives:** the venue, the period of the store, the kind of evidence and the scores.
- **What it never gives:** a handle, real name, user id, e-mail address, URL, employer or searchable quote.
- **Activity calendars.** In `docs/data/activity.*` a codenamed lead gets only `quarterly3` (the 9 window quarters at levels 0 = none, 1 = below its own median non-zero quarter, 2 = at or above) plus r, p, population size and LRs. A finer posting-time series could be matched back to the account in public dumps. Named candidates, claimants and Satoshi get monthly, yearly and daily series. The private file has full resolution for everyone.
- **Leak check.** The builder refuses to write if any private unit id, handle, Slashdot or Stack Overflow uid, e-mail local part or domain, surname token of a linked person, or hand-entered private term appears in the public JSON. It also refuses if any URL or e-mail address appears in a codenamed entry, or any e-mail address appears anywhere in the public file. The same check covers `docs/data/activity.json`, together with a structural check that no codenamed entry there carries a monthly, daily or yearly series. Named candidates' own e-mail addresses from 217's evidence strings are stripped.

## 8. Publicly speculated names included, with source

Every name that the historical report (including its "Two dozen other names" section), `research/candidate_dossiers.md`, `research/candidates.json`, `research/new_candidates.json`, `research/literature_review.md` and LEADS section B give as publicly proposed is included, together with the group theories. The rank is the position in the published list (1–100 = top 100); log10 LR and posterior are at the main setting.

| Rank | Name | Kind | Proposed by (year) | Source in the repo | log10 LR | Posterior |
|---|---|---|---|---|---|---|
| 16 | Adam Back | public_candidate | John McAfee (2018); Barely Sociable (YouTube); Charles Hoskinson (2020); John Carreyrou and Dylan Freedman, The New York Times (2026) | NYT, 8 Apr 2026 (via secondary sources); reports/Historical Satoshi candidates ranked.md; research/literature_review.md, study 16; research_notes/Historical Satoshi candidates ranked/other_candidates_census.md (via Wikipedia) | 2.38 | 1.53e-05 |
| 101 | Dorian Nakamoto | public_candidate | Leah McGrath Goodman, Newsweek (2014) | research/literature_review.md, study 8 | 1.41 | 1.61e-06 |
| 102 | Ray Dillinger | public_candidate | Jan Carnogursky, ULC Legal (Burrows' Delta funnel) (2026) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 1.32 | 1.33e-06 |
| 103 | Tim May | public_candidate | Michael Chon, Towards Data Science stylometry (final four) (2017) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 1.27 | 1.17e-06 |
| 104 | Paul Le Roux | public_candidate | Evan Ratliff, Wired (2019) | reports/Historical Satoshi candidates ranked.md | 0.97 | 5.84e-07 |
| 105 | Kevin Hearn | public_candidate | whowrotebitcoin.com (code-analysis page, secondary) (2026) | research/new_candidate_leads.md section 2.1 | 0.93 | 5.33e-07 |
| 106 | Isamu Kaneko | public_candidate | Japanese forums and tech press (2013); Bitcoin Institute entry (2026) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 0.93 | 5.31e-07 |
| 107 | Jed McCaleb | public_candidate | Vice (2013); Aston University stylometry pool (2014) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 0.93 | 5.31e-07 |
| 108 | Phil Zimmermann | public_candidate | candidate listicles (never seriously proposed in his own right) | research/candidate_dossiers.md (Phil Zimmermann) | 0.79 | 3.89e-07 |
| 109 | Nick Szabo | public_candidate | Skye Grey, LikeInAMirror blog (2013); Aston University 'Project Bitcoin' (Jack Grieve and students) (2014); Bitcoin Institute reanalysis of van Dorst's corpus (2026) | reports/Historical Satoshi candidates ranked.md; research/literature_review.md, study 11; research/literature_review.md, study 7 | 0.68 | 3.04e-07 |
| 110 | Bram Cohen | public_candidate | Mark Essien (2018) | reports/Historical Satoshi candidates ranked.md | 0.65 | 2.84e-07 |
| 111 | Charles Bry | public_candidate | Adam Penenberg, Fast Company (2011) | reports/Historical Satoshi candidates ranked.md | 0.56 | 2.27e-07 |
| 112 | Neal King | public_candidate | Adam Penenberg, Fast Company (2011) | reports/Historical Satoshi candidates ranked.md | 0.56 | 2.27e-07 |
| 113 | Vladimir Oksman | public_candidate | Adam Penenberg, Fast Company (2011) | reports/Historical Satoshi candidates ranked.md | 0.56 | 2.27e-07 |
| 114 | James A. Donald | public_candidate | Gerald Votta (Quantum Economics) (2021); Benjamin Wallace, The Mysterious Mr. Nakamoto (lead suspect) (2025) | reports/Historical Satoshi candidates ranked.md; research/literature_review.md, study 21 | 0.39 | 1.53e-07 |
| 115 | Len Sassaman | public_candidate | Evan Hatch (Medium) (2021); Polymarket HBO market favourite (2024); Finding Satoshi documentary (with Hal Finney) (2026) | reports/Historical Satoshi candidates ranked.md; research/literature_review.md, study 20; research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 0.30 | 1.27e-07 |
| 116 | Ian Grigg | public_candidate | Michael Chon, Towards Data Science (2017); Graham Smith, Bitcoin.com (2019) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 0.23 | 1.08e-07 |
| 117 | David Schwartz | public_candidate | July 2025 social-media 'Ripple Satoshi' theory (reported by Forbes, 5 Jul 2025) (2025) | research/new_candidate_leads.md section 2.2 | 0.18 | 9.50e-08 |
| 118 | Hal Finney | public_candidate | Juola & Associates for Forbes (Andy Greenberg) (2014); Finding Satoshi documentary (with Len Sassaman) (2026); Benjamin Wallace, The Mysterious Mr. Nakamoto (leaning: involved, likely in a group) (2025) | reports/Historical Satoshi candidates ranked.md; research/literature_review.md, study 10; research/literature_review.md, study 32 | 0.11 | 8.15e-08 |
| 119 | Wei Dai | public_candidate | perennial list entry; Aston University stylometry pool (Jack Grieve) (2014); Michael Chon, Towards Data Science (final four) (2017) | research/literature_review.md, study 13; research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 0.10 | 7.87e-08 |
| 120 | Martti Malmi | public_candidate | BitcoinTalk thread 'I think Sirius (Martti Malmi) is Satoshi Nakamoto' (2013) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 0.00 | 6.36e-08 |
| 121 | A small group of developers (composite Satoshi) | group | Benjamin Wallace, The Mysterious Mr. Nakamoto; DHS agent Rana Saoud's 2019 'four people in California' claim (hearsay) (2025) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 0.00 | 6.32e-08 |
| 122 | Aaron Swartz | public_candidate | fringe theory (original proposer not recorded in the repo) | research/new_candidate_leads.md section 4 | 0.00 | 6.32e-08 |
| 123 | Benelux cryptography ecosystem | group | Jens Ducree, arXiv:2206.10257 (2022) | research/literature_review.md | 0.00 | 6.32e-08 |
| 124 | 'Corporate Satoshi' / Blockstream | group | HBO 'Money Electric' (as noted in the literature review) (2024) | research/literature_review.md | 0.00 | 6.32e-08 |
| 125 | Dave Kleiman | public_candidate | Wired and Gizmodo (with Craig Wright) (2015) | research/literature_review.md, study 12 | 0.00 | 6.32e-08 |
| 126 | David Chaum | public_candidate | CoinMarketCap, 'Satoshi Files' (2023) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 0.00 | 6.32e-08 |
| 127 | Dustin Trammell | public_candidate | implicitly, Dorit Ron and Adi Shamir's transaction-graph paper (retracted) (2013); Aston University stylometry pool (2014) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 0.00 | 6.32e-08 |
| 128 | Elon Musk | public_candidate | Sahil Gupta, Medium (2017) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 0.00 | 6.32e-08 |
| 129 | Erik Westra | public_candidate | decashed.eth.loan (Jack Dorsey theory) (2024) | research/new_candidate_leads.md section 2.4 | 0.00 | 6.32e-08 |
| 130 | 'European computer collective' | group | International Business Times (2013) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 0.00 | 6.32e-08 |
| 131 | Finney and Sassaman as a pair | group | Finding Satoshi documentary (2026) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 0.00 | 6.32e-08 |
| 132 | Gavin Andresen | public_candidate | Vice (2013); 'Doxer' (goldmonkey21, GitHub) stylometry (2021) | research/literature_review.md, study 19; research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 0.00 | 6.32e-08 |
| 133 | Gavin Wood | public_candidate | Polymarket HBO market outcome (no published argument) (2024) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 0.00 | 6.32e-08 |
| 134 | Jack Dorsey | public_candidate | Sean Murray (deBanked) (2025); Matthew Sigel (VanEck) (2025) | research/literature_review.md, study 34; research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 0.00 | 6.32e-08 |
| 135 | John Marshall ('swabby') | public_candidate | whowrotebitcoin.com (code-analysis page, secondary) (2026) | research/new_candidate_leads.md section 2.7 | 0.00 | 6.32e-08 |
| 136 | John Nash | public_candidate | Steemit 'Nash is Satoshi' campaign (author later disowned it); Bryan Solstin (podcast) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 0.00 | 6.32e-08 |
| 137 | 'Lachesis' (BitcoinTalk handle) | public_candidate | 'Doxer' (goldmonkey21, GitHub) stylometry: classified as Satoshi by 9 of 13 models (2021) | research/literature_review.md, study 19 | 0.00 | 6.32e-08 |
| 138 | Mark Karpeles | public_candidate | forum rumour (BitcoinTalk) (2020) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 0.00 | 6.32e-08 |
| 139 | Michael Clear | public_candidate | Joshua Davis, The New Yorker (2011) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 0.00 | 6.32e-08 |
| 140 | Michael Stokes | public_candidate | Adam Fisk, whowrotebitcoin.com (code-trait scorecard, 11 of 12) (2026) | research/literature_review.md, study 38 and section 3.24 | 0.00 | 6.32e-08 |
| 141 | Michael Weber | public_candidate | Business Insider (as excerpted; original not fetched) and forum threads (2014) | research/new_candidate_leads.md section 2.5 | 0.00 | 6.32e-08 |
| 142 | Mike Hearn | public_candidate | second-hand BitcoinTalk / Steemit theorist (2017) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 0.00 | 6.32e-08 |
| 143 | NSA / US government | group | 1996 NSA paper 'How to Make a Mint'; Vice 2013; viral 2023 post; Nic Carter's 'lab leak' variant (2013) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 0.00 | 6.32e-08 |
| 144 | Peter Todd | public_candidate | Cullen Hoback, HBO 'Money Electric' (2024); Eric Jackson, EventHorizonIQ (rank 1 of 12) (2026) | research/literature_review.md, study 30; research/literature_review.md, study 39 | 0.00 | 6.32e-08 |
| 145 | Ripple founders (Britto, Schwartz, Bougalis) | group | July 2025 social-media theory (reported by Forbes) (2025) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 0.00 | 6.32e-08 |
| 146 | Ross Ulbricht | public_candidate | Dorit Ron and Adi Shamir (retracted) (2013) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 0.00 | 6.32e-08 |
| 147 | Samsung-Toshiba-Nakamichi-Motorola | group | meme (tweeted by Elon Musk, 9 Mar 2022) (2022) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 0.00 | 6.32e-08 |
| 148 | Shinichi Mochizuki | public_candidate | Ted Nelson (2013) | reports/Historical Satoshi candidates ranked.md | 0.00 | 6.32e-08 |
| 149 | Vili Lehdonvirta | public_candidate | Joshua Davis, The New Yorker (2011) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 0.00 | 6.32e-08 |
| 150 | Vinnie Falco | public_candidate | Adam Fisk, whowrotebitcoin.com (code-trait scorecard, 9 of 11) (2026) | research/new_candidate_leads.md section 2.3 | 0.00 | 6.32e-08 |
| 151 | Wright, Kleiman and Wilson as a trio | group | Phil Wilson (self-claim) (2017) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | 0.00 | 6.32e-08 |
| 152 | Bilal Khalid | claimant | self-claim (2019) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | -1.00 | 6.32e-09 |
| 153 | Debo Jurgen Etienne Guido | claimant | self-claim (2019) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | -1.00 | 6.32e-09 |
| 154 | Jorg Molt | claimant | self-claim (2019) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | -1.00 | 6.32e-09 |
| 155 | Phil Wilson ('Scronty') | claimant | self-claim (2016) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | -1.00 | 6.32e-09 |
| 156 | Ronald Keala Kua Maria | claimant | self-claim (2018) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | -1.00 | 6.32e-09 |
| 157 | Stephen Mollah | claimant | self-claim (2024) | research_notes/Historical Satoshi candidates ranked/other_candidates_census.md | -1.00 | 6.32e-09 |
| 158 | Craig Wright | claimant | Wired and Gizmodo (2015); himself ('Big Reveal') (2016) | reports/Historical Satoshi candidates ranked.md; research/literature_review.md, study 12 | -2.00 | 6.32e-10 |

### Precursor-slot authors removed from the list (26 Nov)

Haber, Stornetta, Bayer, Massias, Serret-Avila, Quisquater, Merkle, Rivest, Shamir, Dwork, Naor, Jakobsson, Juels and Brands were never publicly proposed. Until 26 Nov they were listed only because of the precursor prior, at log10 4.58 each (0.23 % each at PI 0.2). At PI 0 their LR is exactly 1. They are documented in `meta.precursor_authors_removed` and stay in the denominator of the PI columns.

### Names considered and not listed

- **Jameson Lopp:** no public proposal found; he debunks other candidates.
- **Jim Blasko:** did not claim to be Satoshi.
- **Brian Armstrong:** endorsed an investigation's answer; he was not himself proposed.
- **Arthur Britto and a second Ripple engineer (surname only in the repo):** named only within the 2025 "Ripple founders" theory, which is covered by that group entry. David Schwartz is listed individually.
- **The other stylometric finalists of the ULC Legal and NYT funnels (2026):** finalists of a line-up, not proposals.
- **People flagged only by the project's own screens or dossiers, without an outside proposer:** listed only if they reach the top 100, and then only by codename.

## 9. Shadow runs

Added 27 Nov 2026. A shadow run rebuilds the whole chain (215 → 217 → 227 → 240 stats → 240 build, plus 241 where entries change) from changed
inputs **without touching anything published**. Every override below is an environment variable. Its default is the production value, so a run without
them behaves exactly as before. Checked: `240 check` with no override reproduces the published ranking (L-591 log10 3.96, P(none) 0.4822, leak check clean).

| script | variable | meaning (default) |
|---|---|---|
| 215 | `FUDIR` | units.npz / extras.json dir under satoshis_ssd (existing; `fusion`) |
| 215 | `VROOT` | verifier dump read by `prep` step 4 (`satoshis_ssd/fusion/v4run/analysis/results/verifier_v4`) |
| 215 | `PROSE_LR_FLOOR` | `median`: verifier LR = 1 below each key's pool median, also for `sim`'s true-pair LRs (off) |
| 215, 217, 227 | `FUSION_OUT` | output dir for ranking / summary / simulation, named_rank, ranking_idio / summary_idio (`analysis/results/fusion`) |
| 215, 217, 227 | `TAG` | file-name suffix (existing in 215 / 217; added to 227's two output names; `""`) |
| 217 | `NC_FILE` | named-candidate file (`analysis/results/fusion/named_candidates.json`) |
| 240 | `RANK_FUSION_DIR` | input dir for ranking.json, ranking_idio.json, named_rank*.json, named_candidates.json, named.json (`analysis/results/fusion`); also used by `stats` |
| 240 | `RANK_STATS` | universe_stats.json to read (`research/ranking/universe_stats.json`) |
| 240 | `RANK_ACT` | activity dir (`analysis/results/activity`) |
| 240 | `RANK_OUT` | dir for ranking_private.json (`research/ranking`) |
| 240 | `DOCS_OUT` | dir for candidates.*, activity.*, timezone.* (`docs/data`) |
| 241 | `ACT_FUSION_DIR`, `ACT_RANKING`, `ACT_STATS`, `ACT_OUT`, `UNITS_NPZ` | named-candidate / named.json dir, ranking_private.json, universe_stats.json, output dir, units.npz (production paths) |

Safety:
- If any 240 override is set, 240 refuses to start unless `RANK_OUT` and `DOCS_OUT` both point away from `research/ranking` and `docs/data`.
- `candidate_details(.private).json` are always read from `research/ranking`, read-only. The leak check runs unchanged.
- Shadow outputs go to `analysis/results/fusion_<tag>/`, `satoshis_ssd/fusion_<tag>/`, `research/ranking/shadow_<tag>/`, `docs/data/shadow_<tag>/` and
  `analysis/results/activity_<tag>/`.
- `research/ranking/*` is gitignored. Check `docs/data/shadow_*` before any commit; it holds only codenamed public files and `*.private.*` files, which are
  gitignored.
- A shadow input change, e.g. an edited named-candidate item, is made in a copy under `analysis/results/fusion_<tag>/`, never in the production file.

Run v77 (27 Nov 2026):
- Upgraded prose verifier (fusion input `analysis/results/prose_upgrade/fusion_input/verifier_v4/`, LEADS V77).
- Two code items in `analysis/results/fusion_v77/named_candidates.json` (V76): Wei Dai 2.0 → 1.0, Paul Le Roux 1.5 → 1.0.
- A control run `v77ctl` uses the production verifier dump and production inputs; it measures any drift of the other 215 inputs since 22 Nov.
- Commands and results: `research_notes/Identification upgrade/prose.md`, section 12.

Runs v77s / v77b (27 Nov 2026):
- v77s = v77 + the sf77 battery files of 204.
- v77b = v77s + two verifier keys ("list member -> comment sites pre" and "list member -> usenet+lists pre", from
  `analysis/results/prose_upgrade/fusion_input_v77b/verifier_v4/`).
- Results: prose.md section 13.

Run v77c (27 Nov 2026) = v77b plus two calibration fixes, both off by default:
- `LISTCAL_ERA3=1` in `271 dump`: list-member true pairs from era-3 list members only (no self-matches).
- `PROSE_LR_FLOOR=median` in `215 prep`: verifier LR = 1 below each key's pool median.
- Results: prose.md section 14.


## 12. Input change 12: rank-calibrated prose channel (v84, live since 29 Nov 2026)

User instruction 29 Nov: "yes build it we want the most honest version live".
- **Why.** The end-to-end harness (291, 28 Nov) showed the v4/v6 verifier LRs (f1/f0) over-claim for strangers (mean stranger LR 1.37 for prose queries, 4.3 for mail queries, where 1 is correct; calibration slope 1.63-1.70) and that the published top prose values sat at chance level.
- **What.** Prose family = max(production habit-marker items, rank LR of the 293 ordering K_sum2 on cleaned text). K_sum2 = sum of inner rank-LR logs of the upgraded verifier and the idiolect view. Every account's text is cleaned the same way (292). The LR of a rank is N x P1(rank bin) / bin width, fitted on 32 verified cross-genre same-person pairs (round 3 method), so the stranger mean is 1 by construction. Named candidates' own pre-Nov-2008 corpora were added to the pool (293 `*_named`, 30 units, 18 people; positive controls exact).
- **Idiolect (227)** is set to 1 for everyone, because it is inside K_sum2: `analysis/results/fusion/live_config.json` points 227 and 240 at `idio_lr_none.json` (`{}`), so default runs reproduce the live version.
- **Gates (held-out pairs).** Not all pass: plain cross-genre slope 1.14 [1.04, 1.24] (under-claims slightly); disguised text passes; two within-venue classes fail on a dev -> test venue shift. Treat the channel as weak.
- **Simulation (215 sim).** Planted Satoshi among units with >= 800 words: P(rank 1) 0.12 % (was 0.25 %, partly circular before), top 1,000 2.5 % (was 4.9 %).
- **Build.** Box: `294_prose_rank_build.py` with `NAMED=1` -> `satoshis_ssd/fusion_v84n` (copied to `satoshis_ssd/fusion`), `215 fuse/sim` (+ sbb, q05, q0), `217` (all sensitivity tags, `named_candidates.json` with one rank-LR prose item per named candidate), `227`, `240 stats`, `241`. Laptop: `240 build` / `240 check` with no overrides. Shadow copy: `analysis/results/fusion_v84`, `research/ranking/shadow_v84`, `docs/data/shadow_v84`.
- **Result.** Top 5: L-591 4.18, L-349 4.04, L-223 3.46, L-772 3.26, L-487 3.10; P(none) 0.4824; leak check clean; all self-checks pass.


## 13. Input change 13: prose channel over the full universe (v86, live 30 Nov - 2 Dec 2026)
- **Why.** Rank-everyone rule (user, 29 Nov 2026): v84's text match covered 311,455 accounts; Usenet by-name accounts, most mail authors and many Stack Overflow users had no prose value.
- **What.** `295_prose_full.py` scores every account that meets the v84 membership rule with the unchanged v84 scorers (1,247,682 accounts). Two pre-registered corrections (docstring addenda):
  - F0 guard: the stranger density is floored at the smallest density the calibration sample assigns to its own scores. 106 artefact units were neutralised, and all 240,588 previously scored units are bit-identical.
  - R7 refit: the transferred table failed the pre-registered check in one bin (on the cautious side), so the table was refitted at the enlarged N on the 32 verified pairs. Cross-fitted slope 1.14 [1.07, 1.23], every bin inside its Poisson interval, sum of LR = N.
- **Effect.** P(none) at the main setting 0.482 → 0.480 (the 0.456 quoted earlier on 30 Nov was the 23 Nov setting, PI 0.2, which was 0.457 in v84 too). 13 accounts entered the published top 100 on the prose channel alone (LEADS_MASTER V86); L-143 fell from 9 to 288.
- **Build.** Box: `295 … build` -> `satoshis_ssd/fusion_v86` (copied to `satoshis_ssd/fusion`), `215 fuse/sim` (+ variants), `217` (all tags), `227`, `240 stats`, `241`. Laptop: `240 build` with no overrides, identical to shadow `research/ranking/shadow_v86` / `docs/data/shadow_v86`.
- **Known open issue.** About 108,000 nntp ↔ mail unit pairs share most of their documents (likely the same person counted twice); no dedup rule applied yet.

## 14. Input change 14: deep-dive input fixes, duplicate merge, named full rating (v87, live since 2 Dec 2026)

- **Why.** The top-20 deep dive (LEADS_MASTER V87-A..D) found knowledge points produced by remailer, gateway and list footers, P2P and time-stamping counters firing on workgroup or chat wording, person accounts without their own prose row, and the same writer counted twice as a Usenet and a mail account. Named candidates were rated on fewer dimensions than ordinary accounts.
- **Fixes (297, applied to every account).** F1 person prose rows placed into the fixed v86 ordering; F2 remailer/gateway footer, list trailer and address blanking before the knowledge counters; F3 P2P near LAN/workgroup terms dropped, time-stamping only in compound forms or away from IRC, spam not a production counter; F4 nntp↔mail dedup (shared ≥ 3 and ≥ 50 % of the nntp unit's documents, star merge), F4.4 stars with more than 3 nntp members are pooled gateway addresses and are not merged (747 stars, 9,698 units kept separate).
- **Named full rating (298).** Every named candidate is scored from their own public writing and code with the same scorers and calibration as every account (prose 16 → 30 named people, code 7 → 13). Each radar axis is measured or carries `fit_status` with the reason (no public data, non-English text, code language not covered, group entry). Six entries switch from a fixed LR 1 to the 217 named score. 240 reads this by default when `live_config.json` has `"named_full": true`.
- **Gates.** C1a, C1b, C3a (7,637,313 pre-merge units bit-identical where no fix applies), C3b ≥ 99.6 %, C3c 0, C4 all pass; refit and simulation tables unchanged; leak check clean.
- **Effect.** P(none) at the main setting 0.4802 → 0.4805; universe 7,637,313 → 7,380,315 after the merge. (The shadow figure 0.489 quoted on 1 Dec was wrong: 240 had the universe size hard-coded at 7,637,313, which spread the prior over 257k merged-away identities; 240 now reads it from `universe_stats.json`, and all ten self-checks against 217 match exactly.) Top 3 unchanged (L-591 4.36, L-564 4.17, L-349 3.98). L-487 11 → about 293 (remailer footer), L-698 to neutral (freenet address), L-136 merged and renamed L-796 (rank 4), Adam Back 29 → 20.
- **Build.** Box: `297` → `satoshis_ssd/fusion_v87` (copied to `satoshis_ssd/fusion`, v4run symlink), `215`/`217`/`227`, `240 stats`, `241`. Laptop: `240 build` with no overrides; scores, activity and time zone identical to shadow `research/ranking/shadow_v87` / `docs/data/shadow_v87` (production additionally carries the late Reddit/HN, MetaFilter and Stack Exchange description rows that v86 already had).
