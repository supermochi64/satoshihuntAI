# Hal Finney: targeted tests of "Hal = Satoshi" (11 Nov 2026)

The goal was to find every test where the Hal hypothesis makes a specific, checkable prediction, and to report the results whichever way they point.

## For Hal (supporting evidence)

| Evidence | Strength | Source |
|---|---|---|
| His own 2005–2013 hourly posting profile correlates 0.86 with Satoshi's; only about 3% of same-era authors fit as well | strong for the time zone | `02_temporal.py`, `06_bayes.py` |
| One of only two people (with Szabo) who discussed 4 of Satoshi's sources (b-money, bit gold, hashcash-as-money, RPOW) before 2008 | moderate | `12_citation_traces.py` |
| RPOW (2004): the closest working prior art | moderate | literature |
| His double spacing (95–99%) matches Satoshi's (96%) until Aug 2007. The switch to single spaces is abrupt, on the same address and list, and his Gmail-sent posts were always single-spaced, so it is likely a mail-client artifact | removes a negative | `15_hal_coactivity.py`, SQLite store |
| Stylometry: best-ranked of the cypherpunk candidates (topic-masked impostor rank about 5–8 of 36–62; Delta rank 6 in the 2004–2013 run) | weak positive, far below true-author level | `05b_stylometry_gpu.py` |
| California resident; Satoshi's Jan 2009 node 68.164.57.219 was reportedly in California (location not yet independently verified) | weak to moderate | Lopp's debug.log; decode verified |

## Against Hal (contrary evidence)

| Evidence | Strength | Source |
|---|---|---|
| **On-chain alibi, verified here.** On 18 Apr 2009 Satoshi returned Hearn's 32.51 BTC plus 50 BTC from Satoshi's address 1PhUXucRd8FzQved2KGK3g1eKfTHPGjgFu, spending Patoshi coinbase 5326. The transactions are absent from Patoshi block 11,407 (08:28:18 PDT) and present in Patoshi block 11,408 (08:55:19 PDT), so Satoshi pressed "Send" in the GUI (v0.1 had no RPC or scripting) between about 08:28 and 08:55 PDT. Hal ran the Santa Barbara 10-miler from 08:00 to about 09:18 (bib 591, photos from two sources). This needs no email time-zone assumption. | **strong** (LR about 0.1; it survives only with an accomplice or a contrived delayed broadcast) | `early_blocks_0_49999.csv`, mempool.space |
| Jan 10, 2009 debug.log: Satoshi's node (IRC operator nick u4rfwoe8g3w5Tai → 68.164.57.219:8333, checksum verified) was on a different ISP from Hal's node (uCeSAaG6R9Qidrs → 207.71.226.132, Silicon Beach Communications) | moderate (two lines are possible) | Lopp's log; our decode |
| Code style: RPOW is Unix C (tabs, `/* */`, snake_case, goto). Distance to Satoshi is 1.51, worse than unrelated Windows projects | moderate | `08_codestyle.py` |
| "Satoshi" behaved as if he did not know b-money (he guessed its date as "2006?"), yet Hal had discussed b-money publicly in 2002. Satoshi never cited bit gold, which Hal discussed in 2005–2007 | moderate (feigned ignorance is possible) | `12_citation_traces.py` |
| ALS diagnosed Aug 2009, while Satoshi's busiest coding period was mid-2010 | weak to moderate | biography |
| Satoshi used British spelling 46% of the time; Hal about 16% | weak to moderate | `04_markers.py` |

## Neutral tests

| Test | Result |
|---|---|
| Satoshi's ≥7-day silences vs Hal's activity (2009–2010) | Hal's posting rate is the same inside and outside the silences (0.190 vs 0.186 posts/day): no coupling |
| Near-coincidences within 15 min | 8 observed vs 3.8 expected (p ≈ 0.10). Mostly the two talking in the same BitcoinTalk threads. On 11 Dec 2009 Hal posted on LessWrong at 17:57:57 UTC and Satoshi on BitcoinTalk at 17:58:57: possible for one fast typist, so not decisive |
| Email headers | No client IPs (anonymousspeech server only) |

## Net assessment
- **Hal alone as Satoshi:** about 5% posterior in the base case (range about 2–24%). The on-chain alibi is the single most powerful piece of evidence in the whole investigation against any named candidate.
- **A Finney + partner team** (for example the 2026 Finney–Sassaman theory) is the only way to keep Hal in the picture. It costs parsimony: one writing voice and one code style run throughout 2008–2011, and someone else would have had to operate Satoshi's wallet and email that morning.
- **What would still nail it:** a decoded 2009 location of 68.164.57.219 that matches Hal's home; a message signed with a Patoshi key from Hal's estate; or evidence that the race timing is wrong.

## Code-fingerprint search on GitHub (11 Nov 2026, via the user's logged-in browser)
- **Query:** `"CRITICAL_BLOCK"`, with Bitcoin identifiers excluded (`NOT CTransaction NOT CBlock NOT uint256 NOT CNode …`). This returned 16.4k files.
- **Every genuine C++ `CRITICAL_BLOCK(cs)` hit is a Bitcoin descendant:** bitcoin-seeder (sipa and its forks), Potcoin-Seeder, Orbits-Network and similar.
- **The other hits are unrelated:** case-insensitive word matches such as libtorrent `pick_time_critical_block`, the GCC Fortran parser and game enums.
- **The only independent analogous idiom** is a lowercase `critical_block(mutex) {…}` macro in libplctag, from the 2010s, so the lock-in-a-for-loop idiom is not unique.
- **Limits:** the GitHub index has no date filter, only covers current files, and is swamped by Bitcoin forks. Pre-2009 code would more likely sit on SourceForge or CodeProject, which this search does not reach.
- **Result:** no pre-2009 independent occurrence found. This is a dead end with GitHub's tooling.

## Test of the "family member helped" variant (11 Nov 2026)

**Hearn's email clock is pinned by the blockchain.** His email "I sent you 32.51 coins" shows 3:08 PM in his Gmail, and his payment is in block 11,395 at 06:08:22 PDT, which is 15:08 Zurich time. So his Gmail shows Zurich time, which confirms Lopp's conversion.

**Verified timeline, 18 Apr 2009 (PDT)**

| Time | Event | Where Hal was |
|---|---|---|
| 06:08 | Hearn pays 32.51 BTC and emails Satoshi | |
| 08:00 | Start of the Santa Barbara Chardonnay 10-Miler | starting |
| 08:28–08:55 | Satoshi's GUI sends: 32.51 + 50 BTC back to Hearn (blocks 11,407 → 11,408) | running |
| 09:16 | Satoshi's email: "I sent back 32.51 and 50.00", plus an original technical explanation (EC-DSA can't encrypt the way RSA can, so there are no comments on indirect transfers), written with Satoshi's double spacing | running |
| 09:20:42 | PhotoCrazy finish-line photo; file ID `P090418092042433ab` encodes the date and time | at the finish |

- **Official result:** 1:17:40, bib 591, 98th of 462.
- **Fran Finney was at the race.** She took the waterfront course photo, which by its location was taken late in the race (Stearns Wharf in the background).
- **What a helper would have needed to do:**
  - press "Send" in the v0.1 GUI between 08:28 and 08:55;
  - write and send a fluent, technically original reply in Satoshi's voice and typing habits at 09:16.

  The only escape is pre-composition. But the coins could then simply have been sent before the race, and no Satoshi transaction appears between 06:08 and 08:28.
- **A Finney + Sassaman team does not fix this.** 09:16 PDT was 18:16 in Belgium, but Sassaman single-spaced (0%) and is stylometrically far from Satoshi, while the 09:16 email double-spaces.
- **Fran Finney's statements:** in 2014 she reported that Hal denied it; in the 2026 documentary she said he "probably played a role". The second fits "helped build" theories, not a family member operating the wallet. The filmmakers state that she has no access to the keys.
- **Hal's own 10 Jan 2009 bug report:** "running on an up to date version of XP, SP3 … I'll try building it, although it looks like it would take me a while to acquire all the dependencies". As himself, he lacked Satoshi's build setup.

**Conclusion:** the family-helper variant requires a second person who could write as Satoshi in real time. It is no better than "Satoshi was someone else" and is less parsimonious. No change to the posterior.

**Sources:** blog.lopp.net (results screenshot, photos, debug log, saved under `corpus/hal_extra/raw/`); bitbo.io and gncrypto.news (2026 documentary); medium.com/@tgof137; news.ycombinator.com/item?id=26232584 (Forbes 2014 quote).

## Node location (added after the network-trace research, 11 Nov 2026)
- **Satoshi's node** (68.164.57.219) resolved as `h-68-164-57-219.lsanca54.dynamic.covad.net`: Covad home DSL, LA hub, home router. That is Southern California, Hal's region.
- **Hal's own node** was 207.71.226.132 (Silicon Beach Communications, Santa Barbara). For Hal to be Satoshi, he would have needed a **second home internet line** with a different ISP.
- **Likelihood ratio:** conditional on Satoshi's hours, about 10% of plausible people lived in SoCal, and P(this | Hal) is about 0.25 (second line), giving an LR of about 2.5.
- **Net:** Hal is at about 13% (range 4–29%; 50% in the data-only run). He is the best-supported named candidate, but the race-morning alibi still requires an accomplice who could write as Satoshi.
- **The decisive future test:** any 2009 record linking a Covad DSL account in the Santa Barbara area to the Finney household, for example old email headers from Hal's family, Usenet posts or web logs showing 68.164.x addresses.

## Detective round: "Assume it was Hal". What would have to be true? (11 Nov 2026, night)

### New tests run
| Test | Result | Effect on the Hal case |
|---|---|---|
| Covad hub geography (all Usenet Covad hosts) | Covad had only 4 California hubs: lsanca54, snvacaid, sndacagl, snfccasy. None is in Santa Barbara or the Central Coast, so an SB Covad line would most likely be aggregated at **LA**. | **Helps Hal:** the LA hostname is compatible with a Santa Barbara line |
| Hal's own posting hosts (Usenet 2004) | NetLojix, Santa Barbara (205.254.224.3); earlier rain.org (SB); in 2009 Silicon Beach (SB, static, hosted his website). Never Covad. | Neutral to slightly against: would need a second, Covad-branded dynamic line |
| Hal's rare idiolect in Satoshi, all Hal pre-2009 text (1.3M words, 1,325 markers) | Satoshi z = −0.19 (rank 655/1417). Positive controls: Hal post-2009 z = +4.2, Hal aliases z = +5.5 / +6.4 | **Against** |
| Same test, Hal's crypto-list writing only (323k words, 127 markers; topic-matched) | Satoshi z = −0.10 (rank 567/1417); shares only "rpow" and "cheater". Hal's alias z = +16.8; post-2009 z = +2.2 | **Against:** Hal's habitual rare words ("contrariwise", "payor", "parallelizable", "linkability", "unblind") never appear in 93k words of Satoshi |
| Word-by-word spelling | Hal favour:favor 1:162, neighbour 0:41, defence 0:72, labour 0:91, grey 2:70. Satoshi favour 4:0, neighbour 5:0, defence 2:0, grey 3:0, cheque 2:0, also in private emails and code comments | **Strongly against** |

### The full case for "Hal = Satoshi" requires ALL of the following
1. **An accomplice who wrote as Satoshi in real time on 18 Apr 2009.** This means the GUI sends between 08:28 and 08:55 PDT plus a technical email at 09:16 while Hal was running; his wife was at the race.
2. **A second, Covad-branded dynamic DSL line at home**, besides his static Silicon Beach line (Jan 2009).
3. **A consistent British-spelling persona** (favour, neighbour, defence, grey, cheque), sustained in private emails and in his own code comments, against 15+ years of the opposite habit (favor 162:1).
4. **Complete suppression of his own idiolect** across 93k words, including private ones.
5. **A switch of programming style**, from Unix C (tabs, `/* */`, snake_case, goto) to MFC-style apps-Hungarian C++ with Microsoft release habits.
6. **Feigned ignorance of b-money** (Hal discussed it publicly in 2002) and of bit gold.
7. **A different typing environment that preserved double spaces**, while his own mail switched to single spaces in Aug 2007 (plausible: a client artefact).
8. **Sustained heavy coding output in mid-2010** despite progressing ALS.

Each item is possible on its own. Jointly they are very improbable, and items 1, 3 and 4 are the hardest. **What still points to Hal:**
- the daily rhythm (r = 0.86);
- Southern California (now compatible with Santa Barbara via the LA hub);
- deep prior art (RPOW) and insider knowledge;
- stylometric closeness among the cypherpunks (but far below true-author level).

**What would revive the case:**
- evidence of a Covad DSL account at the Finney household in 2008–09;
- any pre-2009 Hal text with British -our spelling or MFC-style C++;
- a Patoshi-key signature from his estate.

**Posterior after this round:** Hal stays at about 2% (data-only about 10%). The Covad-geography finding raises his node-location LR, but the spelling and idiolect findings cancel it.
