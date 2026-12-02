# Who is Satoshi Nakamoto? A literature review of identification attempts (2011 – Nov 2026)

*Prepared 2026-11-11 for the `satoshis` research project. Companion machine-readable file: `research/studies.json`.*

---

## 0. Scope, sourcing rules and caveats

- **Scope.** This review covers published attempts to identify Satoshi Nakamoto: prose stylometry, code stylometry, activity-time analyses, blockchain forensics, investigative journalism and documentaries, court findings, aggregation/Bayesian models and prediction markets. It also covers releases of private Satoshi correspondence. It covers the period up to 11 November 2026.
- **Sourcing.** Primary sources (papers, court judgments, the authors' own blog posts and repositories) are cited where they could be fetched. Where only secondary coverage was reachable, this is said explicitly, e.g. "(per CoinDesk)". The New York Times, Wired and BBC articles could not be fetched directly (paywall or blocked). Their content is reconstructed from several independent secondary reports, and the review flags this.
- **Labels.** **[verified]** means checked against a primary source during this review. **[secondary]** means reported consistently by more than one secondary outlet. **[unverified]** means a single source or one that could not be confirmed. **[dubious]** means it conflicts with other sources or is likely wrong.
- **No proofs exist.** As of 11 Nov 2026, no person has produced cryptographic proof of being Satoshi. Proof would mean a message signed with, or a spend from, a key provably tied to Satoshi, such as the block-9 key used to pay Hal Finney in block 170, or keys from Patoshi-pattern coinbases. Every identification below is therefore circumstantial.

---

## 1. Overview table of studies and investigations

Abbreviations: SN = Satoshi Nakamoto; WP = the Bitcoin white paper (31 Oct 2008); BTT = BitcoinTalk forum; CML = Cryptography Mailing List (metzdowd); CP = Cypherpunks list.

| # | Author(s) / outlet | Year | Method | Data | Conclusion | Main weaknesses | URL |
|---|---|---|---|---|---|---|---|
| 1 | Stefan Thomas (via Benjamin Wallace, *Wired*) | 2011 | Histogram of post times by hour (GMT) | 500+ SN forum posts | Little activity 05:00–11:00 GMT, weekends too. Suggests SN not in Japan; Western time zone | Informal; posting ≠ waking; time-zone ambiguity (UK night owl vs US early riser) | https://www.wired.com/2011/11/mf-bitcoin/ (not fetchable; content via Wikipedia) |
| 2 | Joshua Davis, *The New Yorker* | 2011 | Journalistic search plus language cues | WP vs. Crypto-2011 attendees' writing | Floated Michael Clear and Vili Lehdonvirta | Both denied; method not systematic; tiny candidate pool | https://www.newyorker.com/magazine/2011/10/10/the-crypto-currency |
| 3 | Adam Penenberg, *Fast Company* | 2011 | Phrase match against patents plus timing | Patent application of 15 Aug 2008 ("computationally impractical to reverse"); bitcoin.org registered 18 Aug 2008 | Neal King, Vladimir Oksman, Charles Bry | Single phrase; all three denied; no technical link | http://www.fastcompany.com/1785445/bitcoin-crypto-currency-mystery-reopened |
| 4 | Sergio Demian Lerner (bitslog) | 2013 (updates 2019, 2020) | Coinbase ExtraNonce vs. block height/time; nonce LSB ranges; timestamp analyses | Blocks 0–~50k | One dominant early miner ("Patoshi"), ~22k blocks ≈ 1.1M BTC, almost entirely unspent. Single clock/software; likely SN | Patoshi → SN link is inferential; assumes single entity (strongly supported) | https://bitslog.com/2013/04/17/the-well-deserved-fortune-of-satoshi-nakamoto/ ; https://bitslog.com/2019/04/16/the-return-of-the-deniers-and-the-revenge-of-patoshi/ |
| 5 | Ted Nelson (video) | 2013 | Argument from capability / "dance-away genius" | None quantitative | Shinichi Mochizuki | No evidence; Mochizuki has no known dev/crypto background | https://www.forbes.com/sites/timworstall/2013/05/19/ted-nelson-says-that-bitcons-satoshi-nakamoto-is-shinichi-mochizuki/ |
| 6 | Dorit Ron & Adi Shamir (Weizmann) | 2013 | Transaction-graph tracing | 1,000 BTC transfer path | "Surprising link" SN ↔ Ross Ulbricht | **Retracted.** The key address belonged to Dustin Trammell (Mt. Gox deposit) | https://money.cnn.com/2013/11/27/technology/bitcoin-silk-road ; https://blog.dustintrammell.com/i-am-not-satoshi/ |
| 7 | "Skye Grey" (likeinamirror blog) | 2013 | "Reverse textual analysis": rare phrases in WP searched online, then Google Scholar frequency | WP vs. Szabo's bit-gold essays/blog | Nick Szabo "probably" wrote WP. Claimed p ≈ 8×10⁻⁴ from 4 rare markers | Arbitrary 1-in-10 assumption; selection of markers post hoc; genre and topic confound; "favour" vs Szabo's "favor" | https://likeinamirror.wordpress.com/2013/12/01/satoshi-nakamoto-is-probably-nick-szabo/ |
| 8 | Leah McGrath Goodman, *Newsweek* | 2014 | Name match plus biography plus doorstep quote | Public records; interview | Dorian Prentice Satoshi Nakamoto | Quote ambiguous; Dorian denied; Juola stylometry contradicted it; widely discredited | http://mag.newsweek.com/2014/03/14/bitcoin-satoshi-nakamoto.html |
| 9 | Juola & Associates for *Forbes* (Herper) | 2014 | Authorship attribution (JGAAP-type) | Dorian: ~1,700 words / 10k chars vs SN | "Fairly confidently… not Dorian." Earlier work: strongest correlation with Neal King | Small sample; proprietary method | https://www.forbes.com/sites/matthewherper/2014/03/10/data-analysis-says-newsweek-named-the-wrong-man-as-bitcoins-creator/ |
| 10 | Juola & Associates for *Forbes* (Andy Greenberg) | 2014 | Same | ~20,000 chars of Finney vs SN; ~15 Finney–SN emails | Finney "best candidate the firm had ever analyzed". But SN's emails to Finney matched SN better than Finney's own writing. Greenberg concluded Finney was truthful | Closed candidate set; small sample; journalist judgement | https://www.forbes.com/sites/andygreenberg/2014/03/25/satoshi-nakamotos-neighbor-the-bitcoin-ghostwriter-who-wasnt/ |
| 11 | Jack Grieve + 40 students, Aston Univ. | 2014 | Forensic-linguistic comparison of distinctive traits | WP vs. writings of 11 candidates | Szabo "by far" the closest match | Not peer-reviewed; press release only; closed set ("someone must rank first"); jargon confound | https://www.sciencedaily.com/releases/2014/04/140417090547.htm ; critique: https://davidgerard.co.uk/blockchain/2018/12/16/no-nick-szabo-wasnt-satoshi-in-2014-either/ |
| 12 | Wired / Gizmodo | 2015 | Leaked documents | Wright/Kleiman docs | Craig Wright (and Dave Kleiman) | Documents later held forged (COPA 2024) | https://www.wired.com/2015/12/bitcoins-creator-satoshi-nakamoto-is-probably-this-unknown-australian-genius/ |
| 13 | "Stylometric Analysis: Satoshi Nakamoto" (Towards Data Science, student project ANLY580) | c. 2017 | SVM, Random Forest, Gaussian NB; spaCy similarity | 29 docs: Finney 6, Grigg 2, Szabo 16, May 2, Dai 1, SN 2 | WP closest to Szabo; SN emails closest to Ian Grigg; spaCy: Dai ~WP, Finney ~emails | Tiny, unbalanced corpus; inconsistent results across methods | https://medium.com/data-science/stylometric-analysis-satoshi-nakamoto-294926cdf995 |
| 14 | Sahil Gupta (Medium) | 2017 | Capability/motive argument | None | Elon Musk | No evidence; Musk denied | https://hackernoon.com/elon-musk-probably-invented-bitcoin-9d6c7b7f9c3b |
| 15 | Evan Ratliff (*Wired*; book *The Mastermind*) | 2019 | Investigative parallels spreadsheet | Le Roux case files | Paul Le Roux plausible ("I would bet on Le Roux") but no "single fact that couldn't be explained away" | Circumstantial; signed "evidence" messages were fake/irrelevant | https://coinmarketcap.com/academy/article/satoshi-files-paul-le-roux ; https://gist.github.com/johnzweng/09aa944d9379607ce2442c8199034b59 |
| 16 | Barely Sociable (YouTube); Charles Hoskinson | 2020–21 | Circumstantial profile | Public record | Adam Back | No new data; Back denied | https://www.coinspeaker.com/barely-sociable-adam-back-satoshi/ |
| 17 | Doncho Karaivanov, *The Chain Bulletin* | 2020 | Activity scatter by hour; Times-edition argument | 539 BTT posts, 34 emails, 169 SourceForge commits (742 events / 206 days) | SN most plausibly in London (GMT) | Authors concede US time zones also fit; edition argument rests on distribution assumptions | https://chainbulletin.com/satoshi-nakamoto-lived-in-london-while-working-on-bitcoin-heres-how-we-know |
| 18 | Popper / CoinDesk (Finney emails) | 2020 | Email header timestamps | SN–Finney emails, Jan 2009 | Send/receive discrepancies hint SN's clock was off; interpreted as pointing to London | Interpretive; webmail headers unreliable | https://en.cryptonomist.ch/2020/11/27/emails-satoshi-nakamoto-discovered/ |
| 19 | "Doxer" (goldmonkey21, GitHub) | c. 2020–21 | Random-forest and n-gram (char 4-gram, word 1–10-gram) stylometry | BTT profiles IDs 1–2000 | Gavin Andresen and "Lachesis" classified as SN 9/13 models; Back no similarity | Open-world forum noise; Andresen joined BTT after reading SN, so he imitates/quotes him (topic contamination) | https://github.com/goldmonkey21/doxer |
| 20 | Evan Hatch (Medium) | 2021 | Biographical, timeline, tweet-time histogram | Sassaman tweets vs SN post times | Len Sassaman plausible | Self-described speculation; replication failed (tgof137); widow denies | https://evanhatch.medium.com/len-sassaman-and-satoshi-e483c85c2b10 |
| 21 | Gerald Votta (Quantum Economics) | 2021 | Timing of first reply; vocabulary ("Chaumian") | CML Nov 2008 | James A. Donald | Archive timestamps disagree; single rare word | https://bitcoin-institute.pages.dev/participants/james-donald/ |
| 22 | Alyssa Blackburn et al. (Baylor), arXiv:2206.02871 | 2022 | Address-linking (>99% sens./spec.), extranonce trajectories, game theory | Blockchain 3 Jan 2009 – 9 Feb 2011 | 64 agents mined most early BTC. SN (Agent #1) = 22,171 blocks / ₿1,108,550. SN stopped mining 3 May 2010; spent 10 early rewards 17 May 2010 | Not an identity study; time-zone claims appear only in later talks/film, not in the arXiv text | https://arxiv.org/abs/2206.02871 |
| 23 | Jens Ducrée, arXiv:2206.10257 | 2022 | Qualitative profiling plus multi-stage exclusion filter | WP, blockchain parameters, 1,468 refs | Benelux cryptography ecosystem with transatlantic links; "1-in-a-billion genius" profile | Speculative; 14 revisions; not peer reviewed | https://arxiv.org/abs/2206.10257 |
| 24 | "An Empirical Study of Two Bitcoin Artifacts Through Deep Learning" | 2022 | Deep-learning text similarity | WP vs technical papers | 55.1% validation accuracy; 4 "similar" papers | Low accuracy; authors/details **[unverified]** | https://www.researchgate.net/publication/364617669 |
| 25 | Jameson Lopp, "Was Satoshi a Greedy Miner?" | 2022 | Patoshi inter-block timing; compiled SN activity timestamps | Patoshi blocks; SN emails/posts/commits | Patoshi paused ~5 min after each block; SN sleep "consistent with… Pacific time zone" | Assumes Patoshi = SN; timestamp noise | https://blog.lopp.net/was-satoshi-a-greedy-miner/ |
| 26 | Jameson Lopp, "Hal Finney Was Not Satoshi Nakamoto" | 2023 (upd. 2026) | Alibi analysis plus code style plus IP logs | 18 Apr 2009 race photos/results; Hearn emails; block 11,408; RPOW vs v0.1 code; Jan 2009 debug.log | SN emailed Hearn at 09:16 PT, 2 min before Finney finished a 10-mile race. Different code style; different IPs/ISPs | Defeated only by multi-person or pre-scheduled hypotheses (which are unfalsifiable) | https://blog.lopp.net/hal-finney-was-not-satoshi-nakamoto/ |
| 27 | Jeremy Clark (Concordia), "Confluence/2024/Satoshi.md" | 2024 (draft) | Methodological survey / evidence taxonomy | Literature | No candidate established; lists biases (streetlight, cherry-picking, salience, unfalsifiable subterfuge, base-rate neglect) | Draft, unfinished | https://github.com/PulpSpy/Confluence/blob/main/2024/Satoshi.md |
| 28 | Bas van Dorst, "where-is-satoshi" | 2024 | Burrows' Delta, Jaccard, n-grams, readability, spelling | 500k+ list posts (75k+ authors) plus 7.5M r/Bitcoin comments; SN ~80k words; 500-token chunks | Author withholds shortlist. Bitcoin Institute reanalysis (May 2026): Szabo top 4.67% of 12,739 authors; Finney, Back within 0.85 SD; **594 unnamed authors closer than Szabo** | Delta barely discriminates (~0.1448–0.1452); quoted-text contamination | https://github.com/basvandorst/where-is-satoshi |
| 29 | Glory Adebayo & Roman Yampolskiy, IEEE BigData 2024 | 2024 | "Multimodal stylometry" | **[unverified]**: full text not obtained | Abstract says multimodal beats unimodal; SN used as case study. Result/candidate not obtained | Paywalled; results unknown | https://ieeexplore.ieee.org/document/10826132/ |
| 30 | Cullen Hoback, HBO *Money Electric* | Oct 2024 | Documentary; forum-post interpretation | 2010 BTT exchange; Canadian/British spelling; "John Dillon" pseudonym | Peter Todd | Todd denies ("ludicrous"); Maxwell: account was "retep", later renamed to his real name; Todd was ~23 and not a C++ dev in 2008 | https://en.wikipedia.org/wiki/Money_Electric:_The_Bitcoin_Mystery |
| 31 | COPA v Wright, Mellor J, [2024] EWHC 1198 (Ch) | 2024 | Civil trial with forensic document examination | 23 trial days; 945-para judgment plus 799-para appendix | Wright is **not** SN, not the author of WP or v0.1; extensive forgery | Only rules out Wright | https://www.bailii.org/ew/cases/EWHC/Ch/2024/1198.html |
| 32 | Benjamin Wallace, *The Mysterious Mr. Nakamoto* (book) | 2025 | 15-yr journalistic investigation incl. text and code stylometry | Interviews, archives | No firm answer; leans toward Finney being involved, likely as part of a group | Non-falsifiable "composite" conclusion | https://en.wikipedia.org/wiki/The_Mysterious_Mr._Nakamoto |
| 33 | James A. Murphy v. DHS (FOIA, D.D.C.) | 2025 | FOIA litigation | 2019 claim by DHS agent Rana Saoud that DHS interviewed SN plus 3 others in California | Pending/unknown (no ruling found) | Hearsay origin; outcome unknown | https://www.schaerr-jaffe.com/wp-content/uploads/1-Compl_.pdf |
| 34 | Sean Murray (deBanked) | 2024–25 | Coincidence/date matching | Birthdays, "jD2m" vanity string, etc. | Jack Dorsey | Numerology; Lopp rebuttal on activity times | https://debanked.com/2025/02/jack-dorsey-is-satoshi-nakamoto/ ; https://blog.lopp.net/jack-dorsey-is-not-satoshi-nakamoto/ |
| 35 | Ján Čarnogurský, ULC Legal | Mar 2026 | Two-stage funnel: 8-point fingerprint screen (double-space, British spelling, "the" freq., contractions, "cannot"), then Burrows' Delta (z-scores, 50+ function words) | ~92k CP emails (2000–16), ~12k CML emails (2006–08); SN ~68k words; 29 finalists | Forum baseline: Dillinger 0.77, Gutmann 0.86, Rosing 0.87, Back 0.91, Honig 0.96, Finney 0.99, Wilson 1.01, Szabo 1.33 (24/29), Wright 1.40. Narrative conclusion favours Phil Wilson | Many "same-author" hits (non-discriminating); WP and forum baselines give disjoint top lists; data closed; author-count inconsistencies | https://www.ulclegal.com/en/satoshi-nakamoto-found-cypherpunk-bitcoin/ |
| 36 | John Carreyrou & Dylan Freedman, *New York Times* | 8 Apr 2026 | Sequential trait filtering; hyphenation-error overlap; commissioned stylometry (Florian Cafiero); timeline; interview | 134,308 posts from 3 lists (1992–2008); 620 digital-money discussants; 12 finalists | **Adam Back** (Carreyrou: "99.5–100%" certain) | Filters chosen with knowledge of Back's style (circular); Cafiero called results "inconclusive" (Finney near-tie; rank flips with other distance); no code analysis; volume bias | https://www.nytimes.com/2026/04/08/business/bitcoin-satoshi-nakamoto-identity-adam-back.html (paywalled; via secondary) |
| 37 | Eric Ringger, "Napkin-Math Bayes" | Apr 2026 | Bayesian network with 10 evidence nodes, 3 priors, Monte Carlo | Inputs from NYT only | P(Back = SN) > 99.99% | Subjective LRs; one-sided evidence; no alternative-candidate likelihoods | https://eringger.substack.com/p/napkin-math-bayes-how-strong-is-the ; code https://github.com/ringger/bayesian-satoshi |
| 38 | Adam Fisk, whowrotebitcoin.com (code stylometry) | Apr 2026 | 12 code-convention traits | v0.1.0 vs Shareaza, Crypto++, E4M, Mixmaster, RPOW, hashcash, cryptlib, etc. | Michael Stokes 11/12; Falco 9/11; Andresen 8.5/12; Dai 8.5/11; Le Roux 5.5/12; Sassaman 4.5/9; Finney 2/10; **Back 1/10** | Conventions identify an ecosystem (Windows MFC), not a person; small code samples; judgement calls | https://whowrotebitcoin.com/code-analysis |
| 39 | Eric Jackson, EventHorizonIQ ("TonalityIQ") | Apr 2026 | Proprietary 6-dimension "reasoning style" distance | SN 83,846 words; 12 candidates (2.5k–197k words) | Todd 1, Finney 2 (inseparable), Andresen 3, Back 4 (70% further than Finney)… Wright 7 | Undisclosed method; not reproducible; calibrated on earnings calls (genre) | https://eventhorizoniq.substack.com/p/we-solved-the-satoshi-mystery-that |
| 40 | Cohan, Maroney (dirs. Tooley & Miele), *Finding Satoshi* | 22 Apr 2026 | Documentary: activity-time profile (Blackburn), witnesses, technical skill | ~64 early participants' activity; interviews | **Hal Finney + Len Sassaman** jointly | Two-person hypothesis absorbs Lopp alibi (unfalsifiable); Sassaman lived in Belgium (conflicts with Pacific-time profile); both dead; Fran Finney doubts Hal wrote WP | https://www.theblock.co/post/398423/finding-satoshi-documentary-makes-case-hal-finney-len-sassaman-bitcoins-co-creators |
| 41 | Nic Carter (Murmurations II) | Apr 2026 | Argument from silence (quantum threat) | P2PK exposure ~1.7M BTC | NYT case weak ("stylometry… p-hacked"); SN probably dead | Inference from non-action | https://murmurationstwo.substack.com/p/if-satoshi-is-still-alive-they-must |
| 42 | "satoshi-stylometry" with Grok (X user; reported by BeInCrypto/COINOTAG) | ~Nov 2026 | Stylometry plus LLM (Grok) | 66 writers, ~2.4M words | Musk ranked 30th/66. SN double-spaced 95.3%, British forms 32.7%; Musk 0% / 0.65%. Finney closer than Musk | Repo not located; genre mismatch (tweets); press reports conflict on framing | https://beincrypto.com/elon-musk-satoshi-nakamoto-stylometry-analysis/ |

---

## 2. Per-method sections

### 2.1 Prose stylometry

**Corpus facts.** SN's public prose is roughly 60–85k words, depending on inclusion. It comprises:
- the 9-page WP (~3k words);
- ~540 BitcoinTalk and P2P Foundation posts;
- ~40 CML posts;
- private emails (Hearn, Andresen, Finney, Trammell, Dai, Back, Malmi; the Malmi set alone is ~260 emails / ~140k words including Malmi's side);
- code comments and bitcoin.org text.

Estimates: Jackson 83,846 words; van Dorst ~80–81.5k; ULC ~68k. Corpus definitions differ between studies, which alone can change rankings.

**Chronology of results (who "won"):**
- **Szabo**: Skye Grey 2013; Aston 2014; TDS-2017 (WP only); van Dorst reanalysis 2026 (best *named* candidate, but 594 unnamed authors closer).
- **Finney**: Juola/Forbes 2014 (but SN's emails matched SN better); NYT/Cafiero 2026 (near-tie with Back; first under one metric per Protos/whowrotebitcoin); Jackson 2026 (2nd, statistically tied with Todd).
- **Back**: NYT 2026 (all three methods); ULC 2026 (4th on forum baseline, "same author" range).
- **Andresen**: Doxer (~2020–21); Jackson 2026 (3rd).
- **Ray Dillinger**: ULC 2026 (best forum-baseline Delta 0.77; drops to rank 16 against the WP).
- **Peter Todd**: Jackson 2026 (1st).
- **Ian Grigg**: TDS-2017 (emails).
- **Neal King**: Juola, earlier unpublished comparisons.
- **Not Dorian** (Juola 2014). **Not Musk** (Grok study 2026).

**Assessment.** Different studies with different corpora, features and candidate sets crown different people: Szabo, Finney, Back, Andresen, Dillinger and Todd have each "won" at least once. This is what we would expect if the true author is either absent from most candidate sets or not strongly separable from a population of similar 1990s–2000s cypherpunk/academic writers. The largest open-set study (van Dorst, 12,739 authors with ≥10 chunks) places hundreds of unnamed authors closer than any famous candidate. That should sharply reduce confidence in all closed-set results.

**The NYT 2026 method in detail** (reconstructed from secondary sources; the NYT text was not directly accessible):
- Corpus: 134,308 posts from three lists (Cypherpunks, Cryptography, Hashcash per Ringger), 1992–2008. The pool was ~34,000 users (per whowrotebitcoin), cut to 620 users who had discussed digital money.
- Seven sequential filters, as reported by whowrotebitcoin.com **[secondary, unverified against NYT]**:
  1. double space after sentences (562 remaining)
  2. British spellings (434)
  3. "its/it's" confusion (114)
  4. sentences ending in "also" (56)
  5. specific one-word spellings ("bugfix", "halfway", "downside") (20)
  6. hyphenation/spelling patterns (8)
  7. alternating spellings "e-mail/email", "cheque/check", "optimize" (1 = Back)
- Hyphenation: SN has 325 distinct non-standard hyphenations (an LLM-assisted search, per Techdirt/NPR), and the pool was writers with ≥10 posts. Back shared 67 and the next-closest suspect 38 **[secondary, consistent across Brave New Coin, Cointelegraph, Ringger]**. "Partial pre-image" was reportedly hyphenated only by Back and SN.
- Cafiero (École nationale des chartes) compared 12 suspects' papers with the WP. Back ranked closest and Finney nearly tied; Cafiero called this "inconclusive". With a different distance, the result again was "inconclusive", and one source says the ranking flipped (Protos). Cafiero also noted a stylometry-aware author could game the analysis.
- **Critique.** A sequential filter whose steps were chosen after the investigator suspected Back is a textbook *garden of forking paths*. The probability that *some* sequence of 7 traits isolates *some* single author from 620 is high, so the "1 of 620" outcome has little evidential value unless the filters were pre-specified. Back's very large posting volume also raises his chance of matching any rare trait (Back made this argument himself). Code stylometry, not examined by the NYT, points away from Back (whowrotebitcoin: 1/10 traits). The hyphenation overlap, normalised for corpus size, has not been published.

### 2.2 Code stylometry and technical profile of Bitcoin v0.1

**Facts (primary):**
- v0.1 was announced on CML on 8–9 Jan 2009 as "Windows only for now. Open source C++ code is included" (https://satoshi.nakamotoinstitute.org/emails/cryptography/16/).
- `util.h` contains `_MSC_VER`/`__BORLANDC__` typedefs, MSVC for-scope workarounds (`_MSC_VER < 1300`) and `#ifdef _WINDOWS` debug-print redirection. The GUI uses wxWidgets.
- Naming uses C-prefixed classes (`CBlock`, `CTransaction`), Hungarian notation (`nValue`, `hashPrevBlock`, `fDebug`, `pindex`), Allman braces, spaces not tabs, and `//` comments. The code is about 19k lines at release (HN user mrb) and ~31.9k by mid-2010 (Bitcoin Institute) **[secondary]**.
- SN said coding began in 2007, i.e. "since 2007" in a 2009–2010 post **[secondary, via Wikipedia]**.
- SN: "I'm better with code than with words" (BTT, 2010) **[well known; not re-verified here]**.

**Interpretations:**
- The Windows/MFC/Hungarian fingerprint is typical of 1990s Windows application developers, not of the Unix-centric cypherpunk C programmers. Amir Taaki and HN commentators read it as an older developer who learned in the 1990s, possibly not working in large teams.
- Bjarne Stroustrup (in *Finding Satoshi*) called SN a "reasonably good C++ programmer" **[secondary]**.
- Lopp compared Finney's RPOW code with v0.1. Finney used tabs, snake_case, block comments and unindented debug statements; SN used spaces, camelCase/Hungarian, `//` comments and indented debug statements.
- whowrotebitcoin.com (Fisk, Apr 2026) scored 12 traits. Best match: Michael Stokes (Shareaza, Windows MFC P2P; but reportedly in Australia, an awkward time-zone fit). Back scores 1/10, Finney 2/10, Sassaman 4.5/9, Le Roux 5.5/12 (Windows plus Hungarian, but C and tabs), and Wei Dai 8.5/11 (C++ but no C-prefix/Hungarian).

**Assessment.** Code style is the most under-used evidence line, and it currently argues *against* most famous cypherpunk candidates (Back, Finney, Sassaman, Szabo, who has no known C++ corpus). The caveats: style can be adopted for a project (MFC conventions could be deliberate cover or copied from a template), and candidates' available code may be from a different era or language. Code stylometry rules people out more reliably than it rules them in.

### 2.3 Activity-time (time-zone) analyses

| Analysis | Data | Quiet period | Interpretation offered |
|---|---|---|---|
| Stefan Thomas (Wired 2011) | 500+ forum posts | ~05:00–11:00 GMT (incl. weekends) | Not Japan; Western time zone. In US terms that is 00:00–06:00 EST / 21:00–03:00 PST |
| Chain Bulletin (Karaivanov 2020) | 539 posts, 34 emails, 169 commits | — | "Most plausible" GMT/London (night owl) but US zones not excluded. Rebuttal (CryptoVantage): median last-activity 22:00 US vs 03:00 London, so US fits more naturally |
| Lopp (2022; spreadsheet of all public SN timestamps, Pacific time) | emails, posts, commits | — | "sleep schedule consistent with someone staying in the Pacific time zone" |
| Blackburn (as presented in *Finding Satoshi*, 2026) | mining and messages | Activity 06:00–22:00 PST; mining pauses reported as 06–14 UTC **[secondary; not in arXiv paper]** | Americas; "inconceivable" for Back (UK/Malta), Szabo, Dai |
| Bitcoin Institute (undated) | commit times | — | EST/CST **[unverified]** |
| Popper/CoinDesk 2020 Finney emails | header timestamps | — | Clock discrepancies point to London **[interpretive]** |

**Key point: the UK-vs-US debate is not settled by timestamps alone.** A fixed daily gap of ~6 h is equally consistent with:
- a London night-owl (sleep ~05–11 GMT);
- a US-East person with normal sleep (00–06 EST);
- a US-Pacific early riser (21–03 PST).

The Chain Bulletin authors concede this. Further caveats:
- Satoshi's hours may reflect a day job (evening hobby work).
- Webmail (anonymousspeech.com / vistomail / GMX) Date headers are server-generated or spoofable.
- Daylight-saving transitions (the US and UK switch on different dates in March/October) could in principle discriminate between zones. Our project could test this; no published study we found has done so rigorously **[gap]**.
- Patoshi mining continued through the night, which is evidence about the *machine*, not the person, but its restarts (~every 100 h per Lerner 2013; uniform-length extranonce runs per Blackburn) could be time-of-day analysed.

**Lopp's alibi (Finney).** On Sat 18 Apr 2009 Finney ran a 10-mile race in Santa Barbara, starting 08:00 PT and lasting ~1 h 18 min; bib 591 is confirmed by photos. Meanwhile:
- Block 11,408 (Patoshi, timestamp 08:55 PT) included SN's 32.51 BTC payment to Hearn.
- SN replied to Hearn at 18:16 Zurich = 09:16 PT.

Lopp also notes SN had 4 commits and 17 posts on 14–15 Aug 2010, while Finney was attending the Singularity Summit with an ALS-degraded typing ability. This is strong evidence that Finney was not the *sole* operator. It can only be escaped by multi-person or pre-scheduling hypotheses.

### 2.4 Blockchain forensics

- **Genesis block** (3 Jan 2009) coinbase: "The Times 03/Jan/2009 Chancellor on brink of second bailout for banks", a UK print headline. The online wording differed ("…second bank bailout to boost lending", per Ducrée and Karaivanov), which some take to mean SN saw the print edition, i.e. was in the UK. Counter: the headline was widely reproduced, and choosing it shows date-proof intent plus political message, not residence **[contested]**.
- **Block 170** (12 Jan 2009 UTC): first non-coinbase transaction, 10 BTC from SN (coins mined in block 9) to Hal Finney **[verified, Blackburn et al. Suppl.]**.
- **Patoshi pattern** (Lerner 2013–2020):
  - ExtraNonce slopes and restarts.
  - Nonce least-significant byte restricted to [0..9] ∪ [19..58].
  - Zero Patoshi→Patoshi timestamp inversions among 694 inversions in the first 50k blocks, which implies a single clock.
  - Patoshi produced blocks ~5 min (312 s) after the previous one and rarely mined after 1,500 s.
  - Evidence of ~5 threads, i.e. a multi-threaded high-end CPU rather than a farm.
  - ~22k blocks ≈ 1.1M BTC, 99.9% unspent.
  - Blackburn et al. 2022 independently: 22,171 blocks / ₿1,108,550. Arkham (2026): ~21,945–22,000 addresses, 1.096M BTC.
- **Known SN spends**:
  - block 170 (to Finney);
  - block 11,408 (to Hearn, 18 Apr 2009, coins from block 5326);
  - block 56,173 (17 May 2010; ten early rewards from ten different extranonce runs; Blackburn notes another agent could hardly do this without knowing SN's extranonce values).
  - Lerner (2019) also suggests ~550 BTC in donations/giveaways **[unverified]**.
  - Patoshi mining stopped ~3–5 May 2010.
- **Coins since 2010**: no movement of Patoshi-attributed coins as of Nov 2026. A Jan 2026 "10,000 BTC moved" screenshot was manipulated (Arkham). The 2025–2026 movements were *other* Satoshi-era whales: 8 × 10,000 BTC wallets in July 2025, 909 BTC in Jan 2026, and 553.59 BTC in Aug 2026 per Galaxy Research **[secondary]**.
- **Relevance of BIP-361** (Lopp et al., Apr 2026, draft): it proposes sunsetting legacy signatures, which would eventually freeze unmigrated P2PK coins, including Patoshi coins. If ever activated, a living SN would face a deadline to move them. Nic Carter argues SN's silence on the quantum issue suggests SN is dead.
- **Identity implications.**
  - The coins are the only route to cryptographic proof.
  - The never-moved status is consistent with death, lost keys, deliberate abstention, or fear of de-anonymisation.
  - Mining with a multi-threaded high-end CPU from day 1 implies resources and a dedicated machine.
  - The 2009 debug.log published by Lopp shows SN's node IP (68.164.57.219) in California, on a different ISP from Finney's. **This IP attribution is contested**: some say SN never leaked an IP (Pellegrini, re Dorsey), and Tor/VPN use cannot be excluded **[contested]**.

### 2.5 Orthography and language cues

- **British spellings** in SN's posts and code comments: "colour", "favour", "grey", "optimise(d)", "analyse", "neighbour", "modernised", "labelled", "fulfil", "decentralised". Also "bloody", "maths", "flat" (apartment) and double spacing after sentences (Wired 2011; Lewis Walsh blog; Wikipedia).
- **But spelling is mixed.** SN also used American "-ize" forms; Easy Crypto suggests a Canadian pattern. The Grok study measured British forms at 32.7% of variable spellings. Jackson calls SN "predominantly American"; the NYT calls it "mixed British/American". This **mixing** is itself a feature: Back's spelling is described as entirely British (EventHorizonIQ), Finney's as American (Greenberg), and Todd's as Canadian (Hoback).
- **Double spacing** (95.3% per the Grok study; "heavy" per van Dorst) is common among people trained on typewriters or in academia pre-2000, and among LaTeX users (where it is invisible in output). It is a weak discriminator: 562 of 620 NYT candidates passed this filter.
- **"cannot" vs "can not"**: ULC finds SN uses "cannot" exclusively and Back mostly "can not" (17 vs 4), which counts against Back.
- **Use of "we"** in the WP: former FBI profiler Kathleen Puckett (in *Finding Satoshi*) reads SN's "we" as the habit of a lone author (as with the Unabomber). Protos rejects this.
- **Rare words**: "Chaumian" (Donald), "partial pre-image" (Back), "computationally impractical to reverse" (King/Oksman/Bry patent), "trusted third party", "timestamp server" (Szabo, per Grey). These are all field jargon; frequency baselines against the whole cypherpunk population are rarely computed.

### 2.6 Investigative journalism and documentaries

- **New Yorker (2011)**, **Fast Company (2011)**, **Newsweek (2014)**, **Forbes (2014)**, **Wired/Gizmodo (2015)**, **Wired (Ratliff 2019)**, **HBO *Money Electric* (2024)**, **NYT (2026)**, ***Finding Satoshi* (2026)**, and **Wallace's book (2025)**.
- Patterns: each investigation begins with a suspect, often for reasons unrelated to data (Carreyrou says he started after watching Back look "shifty" in the HBO film), then accumulates congruent clues. None has published a pre-registered method, an error rate, or a negative-control test, except that the HBO and NYT pieces include denials.
- The track record is poor:
  - Dorian: wrong (stylometry and denial).
  - Wright: judicially rejected.
  - Clear and Lehdonvirta: denied, weak.
  - King et al.: denied.
  - Ulbricht: retracted.
  - Todd: widely rejected.
  - Back: denied, contested.
  - Finney+Sassaman: both dead, unfalsifiable.

### 2.7 Court proceedings

- **Kleiman v. Wright** (S.D. Fla., verdict 6 Dec 2021): the jury found Wright liable to W&K Info Defense Research for $100M (conversion). It rejected the partnership claim and awarded nothing to Dave Kleiman's estate. It did *not* decide who SN is (https://www.theblock.co/post/126475/).
- **COPA v Wright** ([2024] EWHC 1198 (Ch), Mellor J, judgment 20 May 2024; oral ruling 14 Mar 2024; trial 5 Feb–14 Mar 2024): Wright is not SN, did not write the WP, and did not create Bitcoin or write v0.1. All pleaded forgeries were found for COPA; the judge said Wright "lied to the court extensively and repeatedly". Satoshi correspondence from Back, Malmi and others entered evidence (https://www.bailii.org/ew/cases/EWHC/Ch/2024/1198.html; PDF: https://gwern.net/doc/bitcoin/2024-mellor.pdf).
- **Consequentials** (16 Jul 2024): the judge referred Wright, and nChain CEO Stefan Matthews, to the CPS to consider perjury/forgery prosecution. He granted anti-suit injunctions and ordered costs (£4.977M interim) (https://www.theblock.co/news/regulation/2024-07-16-craig-wright-referred-to-crown-prosecution-service-to-consider-perjury-forgery-charges-305639). No public CPS decision was found.
- **Appeal**: permission refused as "totally without merit" by Arnold LJ (28/29 Nov 2024). A later court criticised AI-hallucinated citations in Wright's filings (https://www.dlnews.com/articles/people-culture/judge-denies-craig-wright-appeal-citing-ai-hallucinations/).
- **Contempt** ([2024] EWHC 3315 (Ch), 19–20 Dec 2024): 5 counts, from filing a ~£911bn claim against Bitcoin Core developers and Block/Square in breach of the injunction. Sentence: 12 months' imprisonment, suspended until 20 Dec 2026 (https://www.judiciary.uk/wp-content/uploads/2024/12/COPA-v-Wright-Approved-Judgment-on-Liability-for-Contempt-2024-EWHC-3315-Ch.pdf).
- **General Civil Restraint Order** ([2025] EWHC 1139 (Ch), May 2025): 3 years, plus referral to the Attorney General regarding a s.42 order (https://ipkitten.blogspot.com/2025/05/copa-v-wright-civil-restraint-orders.html).
- **Murphy v. DHS** (FOIA, filed 7 Apr 2025, D.D.C.): it seeks records of the alleged DHS interview of "Satoshi" plus 3 others in California (from a 2019 talk by DHS agent Rana Saoud). **No ruling or record release was found as of Nov 2026.**

### 2.8 Aggregation / Bayesian models

- **Ringger (Apr 2026)**: 10 evidence nodes with subjective likelihood ratios:
  - background 90; blueprint 7; ideology 20; linguistic 13; rhetoric 4; timeline 30; b-money contradiction 6; behaviour 4;
  - counter-evidence: "too obvious" 0.5, denials 0.7.
  - Combined LR ~1.65×10⁸. Priors 1/620, 1/12, 1/10,000. Posterior >99.99%.
  - This illustrates how multiplying many individually modest, *non-independent*, *selected* likelihood ratios yields absurd confidence. It omits code style, the "Satoshi introduced to b-money by Back" emails (treated as evidence *for* Back via a cover-story auxiliary hypothesis), and any alternative-candidate likelihoods.
- **whowrotebitcoin.com Bayesian page**: ~75% Back combining prose plus code; ~5% on code alone **[secondary]**.
- **Prediction markets**: Polymarket "Who will HBO doc identify as Satoshi?" (Oct 2024). Sassaman peaked ~49–55% and fell to ~13–14% after his widow's denial. "Other/Multiple" won (Todd), with $44.3M traded. On Manifold, Todd briefly reached 71% (14 Oct 2024). These markets show herding on media narratives and are evidence about what *documentaries* say, not about identity.

### 2.9 LLM-era work

- **NYT (2026)** used AI tools to mine the 134k-post corpus and the hyphenation list, then reverted to manual feature work (Techdirt).
- **Grok-assisted study (~Nov 2026)** tested Musk: 66 writers, Musk 30th, 27/30 attribution accuracy on SN held-out texts.
- **General LLM deanonymisation research** (arXiv 2602.16800 "Large-scale online deanonymization with LLMs"; arXiv 2602.23079 "SALA") shows LLMs can match accounts at scale, mostly via *content* rather than style. Nic Carter predicts LLMs will identify SN "in the next couple of years".
- No peer-reviewed LLM-based SN attribution was found as of Nov 2026 **[gap]**.

---

## 3. Candidate dossiers

Format: **For** / **Against** / **Status**. "Denied" means a public denial on record.

### 3.1 Adam Back (b. 1970, UK; Hashcash 1997; Blockstream CEO)

**For:**
- Hashcash is cited in the WP; Back is the only person named in the body of the WP (Barely Sociable).
- 1997–1999 CP posts describe e-cash with properties close to Bitcoin's, including combining Hashcash with b-money (Dec 1998), difficulty adjustment, and hash-tree timestamping (NYT via whowrotebitcoin).
- British spelling, double spacing, C/C++ skills, cypherpunk, PhD (Exeter).
- NYT: best match on hyphenation overlap (67 vs 38 of 325), sole survivor of a 7-filter funnel, closest (inconclusive) in Cafiero's 12-suspect WP test; ranked 4th on the ULC forum Delta (0.91).
- Near-silence on CML while SN was active, then the first public Bitcoin comment ~6 weeks after SN's April 2011 exit. Joined BTT 17 Apr 2013, the day of Lerner's Patoshi post.
- Declined to provide email metadata for his 2008 SN emails. An alleged "slip" in the El Salvador interview.
- Hoskinson (2020–21) and Barely Sociable (2020) suspicion; HBO (2024) called the evidence "a lot harder to poke holes in".

**Against:**
- Repeated denials ("i'm not satoshi", Apr 2026; also 2020, 2024).
- The 20–22 Aug 2008 emails show SN asking Back for the Hashcash citation. Back pointed SN to b-money; SN replied "I wasn't aware of the b-money page, but my ideas start from exactly that point", then wrote to Wei Dai crediting "Adam Back (hashcash.org)" for the pointer. Saylor and others read this as two distinct people. The "Back emailed himself" alternative is unfalsifiable as stated.
- Code stylometry: Back's C (tabs, snake_case, block comments) shares ~1/10 traits with v0.1 (whowrotebitcoin).
- Spelling: Back is consistently British; SN mixes. "can not" vs SN's "cannot" (ULC).
- Activity-time profile: Blackburn/*Finding Satoshi* call a UK/European-based SN "inconceivable"; Lopp's Pacific-sleep reading also cuts against him.
- 2013 IRC logs of Back asking how Bitcoin works (Back's rebuttal) **[secondary]**.
- Cafiero's results were inconclusive and metric-dependent.
- Large posting volume inflates trait-match chances.

**Status:** the most prominent 2026 candidate; strongly contested. The evidence is mostly prose-stylistic and biographical, with code and timing evidence against.

### 3.2 Hal Finney (1956–2014; PGP; RPOW 2004)

**For:**
- First recipient of SN's coins (block 170); ran the software from day 1.
- RPOW is a precursor.
- Juola 2014: best candidate the firm had analysed. NYT/Cafiero: near-tie with Back. Jackson 2026: 2nd. ULC: 0.99.
- Lived in Temple City, a few blocks from Dorian Nakamoto (Greenberg).
- *Finding Satoshi*: Will Price says Finney made no PGP commits for two months after the WP. Fran Finney says Hal may have helped with code/edits. Jon Callas reads Hal's denial as a non-denial.
- Wallace (2025) leans toward Finney's involvement.

**Against:**
- Denied (2013–14); Greenberg concluded he was truthful after seeing emails and wallet history.
- Lopp's race alibi (18 Apr 2009) and the Aug 2010 Singularity Summit activity.
- Different code style (tabs, snake_case, C); American spelling.
- SN's emails to Finney matched SN better than Finney's own writing (Juola).
- Distinct IP/ISP in the Jan 2009 debug.log.
- Finney's 2009 BTT posts read like a newcomer's (e.g. CO2 concerns, Jan 2009).
- Hal's 2001 dislike of widespread hashcash.
- ALS diagnosis Aug 2009 and progressive paralysis while SN remained highly productive in 2010.
- Fran Finney does not think Hal wrote the WP.

**Status:** strong *contributor/early-participant* profile. As *sole* SN, largely excluded by alibi evidence unless multi-person.

### 3.3 Len Sassaman (1980–2011; remailers, Mixmaster, KU Leuven COSIC)

**For:**
- Hatch (2021): skills (remailers, PGP, P2P), Chaum ties, death 68 days after SN's last email, academic-calendar gaps, British-influenced spelling.
- Dan Kaminsky's 2011 Black Hat tribute embedded Sassaman's memorial in the blockchain **[a tribute, not authorship evidence]**.
- Bram Cohen: Sassaman posted pseudonymously constantly and urged Cohen to publish BitTorrent pseudonymously.
- Patterson: Sassaman was an expert in stylometric anonymisation.
- Polymarket favourite before the HBO doc.
- *Finding Satoshi*: co-creator with Finney.

**Against:**
- Widow Meredith Patterson denies he was SN.
- He publicly called Bitcoin "bunk"/"overhyped".
- He wrote C, not C++; was not a Windows developer; code score 4.5/9.
- Bram Cohen and Jon Callas told Wallace he lacked the technical chops.
- SN (probably) posted after his death (tgof137); the replication of Hatch's time histogram failed.
- **He lived in Belgium in 2008–2011**, which is inconsistent with the *Finding Satoshi* Pacific-time activity profile used to exclude Back and Szabo. The film's claim that he lived in Temple City appears erroneous **[dubious]**.

**Status:** popular but weakly evidenced. The two-person version is unfalsifiable as presented.

### 3.4 Nick Szabo (bit gold 1998/2005; smart contracts)

**For:**
- Bit gold is the closest conceptual precursor.
- Skye Grey (2013) and Aston (2014) both named him; best named candidate in the van Dorst reanalysis.
- His blog's bit gold post (orig. Dec 2005) was re-dated to Dec 27, 2008, and an April 2008 post sought coding help for bit gold.
- Frisby (2014) and Popper (NYT 2015) favoured him.
- The WP does not cite bit gold, which suspicious readers take as concealment.

**Against:**
- Repeated denials ("I'm afraid you got it wrong doxing me as Satoshi", 2014). In 2011 he speculated that Finney or Dai might be SN.
- The re-dating was a general "reruns" practice announced 20 Aug 2008 and applied to other posts too (Bitcoin.com).
- SN learnt of bit gold via Finney's Nov 2008 reply (Lopp).
- No known C++ code. "favor" vs SN's "favour".
- ULC places him 24th of 29 (Delta 1.33).
- US East Coast/West Coast timing is plausible but excluded by Blackburn's profile per the film.

**Status:** classic stylometric favourite from 2013–14; weaker in large open-set and code analyses.

### 3.5 Wei Dai (b-money 1998; Crypto++)

**For:**
- b-money is cited in the WP; Dai is a skilled C++ developer (Crypto++), with a code score of 8.5/11, the best among cypherpunks.
- Szabo suggested him (2011).

**Against:**
- Denied. He says his entire communication with SN was 3 emails, on gwern.net.
- SN contacted him only to get the b-money citation, after Back's pointer.
- Crypto++ lacks Hungarian notation and C-prefix conventions.
- Excluded by the *Finding Satoshi* timing profile **[as claimed]**.
- Jackson ranks him 11th of 12.

**Status:** low-moderate. Code style is closer than other cypherpunks but not matching.

### 3.6 Peter Todd (Canadian, b. ~1985)

**For:**
- HBO 2024: a Dec 2010 BTT reply "finishing" SN's post.
- Canadian spelling mix; "John Dillon" pseudonym; talk of "sacrificing" coins.
- Jackson 2026 ranks him 1st (proprietary method).

**Against:**
- Denied ("ludicrous", "incredibly flimsy").
- The account was "retep", later renamed to his real name (Maxwell).
- He was ~23 in 2008, with no known C++/Windows background or pre-2010 Bitcoin involvement; joined BTT in 2010.

**Status:** weak.

### 3.7 Craig Steven Wright

**For:** his own claims (2015/2016 onward); briefly supported by Gavin Andresen and Jon Matonis in 2016.

**Against:**
- The May 2016 "proof" reused a public 2009 signature (Kaminsky et al.).
- COPA v Wright held him not SN, with extensive forgeries, perjury referral, contempt and a GCRO (see §2.7).
- ULC Delta 1.40; Jackson 7th; code: no independent code.

**Status: excluded (judicial finding).** Useful as a **negative control** in our own analyses.

### 3.8 Dave Kleiman (1967–2013)

**For:** Gizmodo/Wright narrative of a joint pseudonym; W&K partnership litigation.

**Against:**
- The narrative rests on Wright's discredited documents.
- The Kleiman v. Wright jury rejected the partnership claim.
- Tiny writing corpus (4.5k words; Jackson flags it as unreliable).

**Status:** very weak.

### 3.9 Dorian Prentice Satoshi Nakamoto

**For:** name, engineering background, libertarian leanings, Temple City; the ambiguous "I am no longer involved in that" quote (Newsweek 2014).

**Against:**
- Denied (AP).
- Juola stylometry: "not Dorian".
- The P2P Foundation SN account posted "I am not Dorian Nakamoto" (Mar 2014) **[account later said to be compromised; authenticity debated]**.

**Status:** excluded by most.

### 3.10 Paul Le Roux

**For:**
- Ratliff (2019): C++, E4M/TrueCrypt (Windows, Hungarian notation), a passport alias "Solotshi", poker-software parallels, digital-currency talk in his organisation 2007–08.
- Code score 5.5/12.

**Against:**
- No SN email providers in his records.
- The signed "proof" messages were bogus (Hal's receiving key, misspelt name).
- A hierarchical criminal organisation is at odds with Bitcoin's trustless ethos.
- No stylometric support; does not double-space.
- Excluded by *Finding Satoshi*; CryptoTimes (Sept 2026) finds nothing new.

**Status:** low.

### 3.11 Gavin Andresen

**For:** Doxer (~2020–21) forum stylometry; Jackson 3rd; code 8.5/12.

**Against:** his style likely reflects imitation of and topic overlap with SN after taking over the project. He joined in 2010 after SN's release, received the alert key from SN, and denies being SN. SN emailed him in 2011.

**Status:** very low; the classic contamination example.

### 3.12 Ray Dillinger ("bear", "cryddit")

**For:** best ULC forum-baseline Delta (0.77; "same author" on all four forum baselines; "cannot"; 86% double spacing); reviewed SN's code pre-launch with Finney; prolific on CP (849 posts).

**Against:** rank 16 against the WP (Delta 1.37); a known *correspondent* of SN; no code match reported. In April 2026 he publicly urged people to leave SN's identity alone.

**Status:** low; illustrates how forum stylometry surfaces many "matches".

### 3.13 Phil Wilson ("Scronty", New Zealand)

**For:** claims to be one-third of SN with Wright and Kleiman (2016 "Bitcoin Origins"); ULC's narrative conclusion favours him (vu.hn prose Delta 1.01).

**Against:** admits "absolutely no evidential proof". Wright denies his involvement. Pre-Bitcoin writing scores 1.85 ("different"). His story is tied to Wright's discredited narrative.

**Status:** low.

### 3.14 James A. Donald

**For:** first public reply to the WP (2 Nov 2008); Crypto Kong e-cash project; the word "Chaumian" (Votta 2021). Reportedly the strongest lead Wallace pursued **[unverified]**.

**Against:** archive timestamps disagree, undermining the "minutes later" claim; a single rare-word link.

**Status:** low.

### 3.15 Jack Dorsey

**For:** Sean Murray's date coincidences; the "jD2m" vanity substring; St. Louis; a non-denial on Lex Fridman.

**Against:** Lopp's activity-time comparison (Feb 2025); numerology; code score 1/12 (tiny sample); the "IP leak" premise is disputed.

**Status:** very low.

### 3.16 Elon Musk

**For:** Gupta (2017) capability argument; a Sam Teller "Well, what can I say?" anecdote.

**Against:**
- Denied (28 Nov 2017).
- Grok stylometry: 30th of 66, no double spacing, American spelling.
- No cryptography track record.

**Status:** negligible.

### 3.17 Shinichi Mochizuki

**For:** Ted Nelson's capability/"dance-away" argument (2013; reaffirmed 2020).

**Against:** denied; no programming or crypto record; Japan time zone excluded by Thomas.

**Status:** negligible.

### 3.18 Michael Clear and Vili Lehdonvirta

**For:** New Yorker 2011 (Davis).

**Against:** both denied; Clear was an undergraduate in 2008.

**Status:** negligible.

### 3.19 Neal King, Vladimir Oksman, Charles Bry

**For:** a patent phrase and timing (Penenberg 2011); Juola found the "strongest correlation" with King in earlier comparisons.

**Against:** all denied; no technical link.

**Status:** low.

### 3.20 Jed McCaleb

**For:** Vice (2013) list.

**Against:** joined the scene later (Mt. Gox 2010); code score 4.5/11.

**Status:** negligible.

### 3.21 Ross Ulbricht

**For:** Ron & Shamir (2013).

**Against:** **retracted** (address belonged to Trammell).

**Status:** excluded.

### 3.22 Bram Cohen

No substantive theory found that Cohen is SN; he appears as a *witness* (Sassaman). A Coinmonks "Satoshi score" of 25 is not evidence.

**Status:** negligible.

### 3.23 David Chaum

**For:** CoinMarketCap (2023): ecash and his 1982 thesis.

**Against:** Bitcoin abandons Chaumian blinding; no evidence.

**Status:** negligible.

### 3.24 Michael Stokes (Shareaza)

**For:** best code-stylometry match (11/12, Fisk 2026): a Windows MFC C++ P2P developer.

**Against:** reportedly in Australia in 2008, an implausible time-zone fit. No prose analysis; not otherwise linked.

**Status:** an interesting "ecosystem" lead, untested.

### 3.25 Stephen Mollah

**For:** self-claim at a paid press event in London (31 Oct 2024).

**Against:** no proof; screenshots; journalists walked out; private prosecution alleging false claims.

**Status:** excluded as a claimant without proof.

### 3.26 Jim Blasko

He did **not** claim to be SN. He claimed in 2022 to have found the earliest SourceForge upload of SN's code (Aug 2009), unverified.

**Status:** not a candidate.

### 3.27 "Group" hypotheses

Finney+Sassaman (*Finding Satoshi*); Wright+Kleiman+Wilson (Wilson); DHS's "four people in California" (Saoud 2019, hearsay); an NSA team (Wallace mentions it in passing); "corporate Satoshi"/Blockstream (HBO).

Evidence against a large team:
- a single consistent voice across ~2.5 years of mail and posts;
- the single-clock Patoshi miner;
- Puckett's "lone author" reading of "we".

The single-clock miner is consistent with a team operating one machine. Small-group hypotheses cannot be excluded but are typically invoked *ad hoc* to absorb counter-evidence.

---

## 4. Established facts vs. contested claims

### 4.1 Well-documented (high confidence)

1. bitcoin.org was registered 18 Aug 2008 via anonymousspeech.com. SN emailed Adam Back on 20 Aug 2008 (citation of Hashcash) and Wei Dai on 22 Aug 2008 (citation of b-money, crediting Back's pointer). The WP was posted to CML on 31 Oct 2008 [COPA trial exhibits; gwern].
2. Genesis block 3 Jan 2009 with *The Times* headline; v0.1 released ~8–9 Jan 2009, **Windows-only, C++ (MSVC/MinGW, wxWidgets)**.
3. Block 170 (12 Jan 2009 UTC): SN → Finney, 10 BTC. Block 11,408 (18 Apr 2009): SN → Hearn [Blackburn et al. Suppl.; Hearn emails].
4. A single dominant early miner ("Patoshi") mined ~22k blocks ≈ 1.1M BTC with a single clock and custom multi-threaded behaviour, stopped ~May 2010, and >99.9% of those coins have never moved (through Nov 2026) [Lerner; Blackburn; Arkham].
5. SN's last BTT post was 12 Dec 2010; last known private emails ~23–26 Apr 2011 (to Hearn: "moved on to other things"; to Andresen).
6. SN's prose: native-level English, **mixed** British/American spelling, frequent double spacing after periods, British colloquialisms ("bloody", "maths", "flat").
7. SN's posting shows a consistent ~6-hour quiet window around 05–11 GMT, including weekends.
8. Craig Wright is not SN (COPA v Wright, 2024; permission to appeal refused).
9. The Ulbricht link was retracted (2013). Dorian Nakamoto denied, and stylometry did not match.
10. Finney was running a race while SN emailed Hearn and transacted (18 Apr 2009). The photos and results are public.
11. No cryptographic proof of SN's identity has ever been publicly produced.

### 4.2 Contested / unresolved

- **UK vs. US residence** (Times headline, spelling, timestamps cut both ways).
- **Single person vs. small group.**
- **Patoshi = SN.** Very likely (block 9/170 link, May 2010 multi-run spend) but not cryptographically proven for all blocks.
- Whether the Jan 2009 debug.log peer IP was SN's, and whether SN used Tor.
- Whether Back's Aug 2008 emails show two persons (most observers) or a cover story (NYT speculation).
- Whether Szabo's blog re-dating was concealment or routine "reruns" (evidence favours routine).
- NYT funnel and hyphenation statistics: not independently replicated. Cafiero's results are "inconclusive".
- Blackburn's time-zone result: reported in the film and talks, not in the peer-reviewed/arXiv text available to us.
- Whether SN is alive: Carter's inference from silence on the quantum threat; unprovable.
- DHS knowledge claim (Saoud 2019): hearsay; FOIA outcome unknown.
- The P2P Foundation "I am not Dorian Nakamoto" post (2014): authenticity debated.

---

## 5. Methodological lessons for our own analysis

1. **Candidate-set closure (open-set problem).** Most studies rank a closed list (5–12 names), so somebody must come first (the VentureBeat critique of Aston). The only large open-set analysis (van Dorst, ~12.7k authors) found **594 unnamed authors closer than the best famous candidate**. *Implication*: use authorship *verification* with impostor sets (e.g. General Impostors method), report the rank of each candidate in a large population, and reserve explicit probability mass for "someone not in our list".
2. **Genre/register mismatch.**
   - The WP (formal LaTeX paper), forum posts, private emails and code comments are different registers.
   - ULC found **disjoint top-candidate lists** for WP vs forum baselines and estimated genre inflation of Delta by 0.3–0.5. Jackson calibrated on earnings calls; the Grok study compared tweets to emails.
   - *Implication*: compare like with like (SN forum posts vs candidates' list posts of the same era; WP vs candidates' papers), and test whether SN's own sub-corpora cluster together (ULC: 0.31–0.83) before interpreting cross-author distances.
3. **Small and unequal samples.** Dorian ~1.7k words, Kleiman ~4.5k, Dorsey ~165 lines of code. Prolific authors (Back, Szabo, Dai) get more chances to match rare features.
   - *Implication*: chunk to equal sizes, bootstrap, normalise rare-feature overlaps by corpus size, and set minimum-size thresholds (~10k words, per Jackson; ≥10 × 500-token chunks, per van Dorst).
4. **Forking paths / circular feature selection.** The NYT's 7-step filter, Grey's "rare phrases" and Hatch's histograms were selected *after* a suspect was in mind. Carter: stylometry "can be trivially p-hacked".
   - *Implication*: pre-register features and thresholds; derive features from SN's text alone, blind to candidates; use held-out validation and multiple-comparison corrections.
5. **Topic and jargon confounds.** "trusted third party", "timestamp", "proof-of-work" and "double-spending" are field vocabulary. Post-2009 Bitcoin vocabulary contaminates authors who wrote *about* Bitcoin (the Andresen/Doxer effect).
   - *Implication*: prefer function words, character n-grams with topic masking, and pre-2008 candidate texts; exclude quoted SN text.
6. **Deliberate obfuscation.** SN was a careful pseudonymous operator. Back wrote about defeating stylometry in 1998 (per Protos), and Sassaman specialised in stylometric anonymisation (per Patterson). Mixed spelling might itself be a disguise.
   - *Implication*: give more weight to low-salience habits (hyphenation, punctuation spacing, "cannot", code-formatting micro-habits) than to salient choices, while recognising that this also invites cherry-picking.
7. **Code is an independent evidence channel.** It is largely ignored by prose-based studies and currently disagrees with the leading prose candidate (Back 1/10). *Implication*: include code-style features from v0.1 (and pre-2009 code of candidates) as a separate likelihood term.
8. **Time-zone inference is under-identified.** A sleep gap alone cannot distinguish London night-owl / US-East normal / US-West early-riser.
   - Use additional structure: weekday vs weekend shifts, **DST transition dates** (US vs EU switch on different dates), holiday gaps (Christmas activity on 25 Dec 2009 per Malmi emails; Thanksgiving; UK bank holidays), and consistency across emails, posts, commits and Patoshi restarts.
   - Treat webmail Date headers with caution.
9. **Auxiliary hypotheses that make claims unfalsifiable.** Examples: "He emailed himself" (Back), "his partner was at the keyboard" (Finney during the race), "the public criticism was a decoy" (Sassaman), "he re-dated his blog to hide" (Szabo).
   - *Implication*: penalise hypotheses whose prior must be inflated by ad-hoc auxiliaries; keep a model-complexity prior on multi-person explanations.
10. **Non-independence in Bayesian aggregation.** Ringger's >99.99% shows that multiplying many correlated, cherry-picked LRs yields extreme posteriors.
    - Build the model across *all* candidates (including "unknown").
    - Estimate LRs from data where possible (e.g. base rates of double spacing among 620 discussants: 562/620 ≈ 0.91, so a near-uninformative LR ~1.1).
    - Model dependencies explicitly (British spelling, double spacing and age cohort are correlated).
    - Run sensitivity analyses.
11. **Base-rate neglect and the streetlight effect** (Clark draft; Ted Nelson's quip). The true author may be an obscure Windows/C++ developer outside the cypherpunk "streetlight" (the code-style lead to the Windows MFC P2P ecosystem).
12. **Denials carry little information.** A real SN and an innocent candidate both deny, so the LR is ~1. But *public claims without keys* carry negative information (Wright, Mollah, Wilson).
13. **Survivorship and verifiability.** Dead candidates (Finney, Sassaman, Kleiman) cannot be falsified by key-signing or interview. Treat "explains the silence" as weak, since it is shared by any dead candidate and by any alive-but-cautious one.
14. **Media and market herding.** Polymarket/Manifold swings tracked documentary leaks, not evidence. Investigations often begin from impressions (Carreyrou's "shifty" demeanour).
15. **Reproducibility.**
    - Several 2026 studies are closed: ULC data on request only; EventHorizonIQ undisclosed; the NYT pipeline unpublished.
    - Open ones: van Dorst data; Ringger code; Fisk's code-stylometry method partly; Lopp's spreadsheet.
    - *Implication*: our own pipeline should be fully scripted with frozen corpora and hashes. A useful starting point is the lugaxker/nakamoto-archive hashes (https://github.com/lugaxker/nakamoto-archive).
16. **Ethics.** Naming living individuals exposes them to kidnapping/extortion risk, given ~$70–90B of BTC (Lopp, Dillinger, Gregory, Schneier commenters). Our outputs should present probabilities with uncertainty and avoid definitive accusations.
17. **The only decisive evidence is cryptographic.** All other lines can at best shift odds within an unknown-population model. Our final report should state clearly which evidence lines are *exclusionary* (alibis, court findings, code mismatch) and which are merely *consistent* (ideology, skills, nationality cues).

---

## 6. Released private Satoshi correspondence (and what it added)

| Correspondent | Released (by / when) | Size | What it added re identity |
|---|---|---|---|
| Wei Dai | gwern.net / Dai, 2014 | 3 emails (Aug 2008, Jan 2009) | SN credits Back for the b-money pointer; asks for b-money year. Little personal info |
| Adam Back | COPA trial exhibits / Back, Feb 2024 | 5 emails (20 Aug 2008 – 10 Jan 2009) | SN unaware of b-money until Back's pointer, which supports SN ≠ Back unless a cover story. Shows SN's pre-WP draft circulated in Aug 2008 |
| Martti Malmi ("Sirius") | Malmi on GitHub (mmalmi.github.io/satoshi), 23 Feb 2024 (COPA) | ~260 emails, ~140k words (May 2009 – Feb 2011) | Legal-status worries; pseudonymity vs anonymity; energy argument; exchange advice; Christmas Day 2009 activity; praise of Andresen. Malmi: SN's English "perfect". No smoking gun |
| Mike Hearn | Hearn (plan99.net), Dec 2012 / fully Aug 2017 | several threads (2009–2011) | Basis of the Finney race alibi; SN's Apr 2011 "moved on" message; SN's public key / 32.51 BTC exchange |
| Hal Finney | Fran Finney → Nathaniel Popper → CoinDesk, Nov 2020 | small set incl. 19 Nov 2008 email | Header timestamp discrepancies (possible clock/time-zone tell); scalability discussion |
| Dustin Trammell | Trammell, 2013 | zip of emails (2008–2009) | Used to debunk Ron & Shamir; minor content |
| Gavin Andresen | Andresen / archives | several (2010–Apr 2011) | Handover; SN's last known private email (Apr 2011, "mysterious shadowy figure" concern) |
| Laszlo Hanyecz | partial excerpts | few | SN's GPU-mining concerns **[partial; unverified extent]** |
| Ray Dillinger | Dillinger says he kept an SN email unreleased for a decade because of de-anonymisation risk (Schneier comment, Apr 2026) | 1 (+?) | None published. Withheld deliberately |
| P2P Research list | Satoshi Nakamoto Institute, Aug 2024 | several | Completes SNI archive; no identity info |
| "Disputed 2015 emails" | spoofed messages (nakamotostudies.org notes one was not from vistomail servers) | — | Caution: not all "SN emails" are authentic |

No significant *new* SN correspondence was found to have been released in 2025–2026. Back declined to release header metadata for his 2008 emails (NYT 2026).

---

## 7. Key source list (selected, primary first)

- COPA v Wright judgment: https://www.bailii.org/ew/cases/EWHC/Ch/2024/1198.html ; contempt: https://www.judiciary.uk/wp-content/uploads/2024/12/COPA-v-Wright-Approved-Judgment-on-Liability-for-Contempt-2024-EWHC-3315-Ch.pdf ; GCRO [2025] EWHC 1139 (Ch): https://www.hogarthchambers.com/wp-content/uploads/2025/05/COPA-v-Craig-Wright.pdf
- Blackburn et al. 2022: https://arxiv.org/abs/2206.02871
- Lerner (bitslog): https://bitslog.com/2013/04/17/the-well-deserved-fortune-of-satoshi-nakamoto/ ; https://bitslog.com/2019/04/16/the-return-of-the-deniers-and-the-revenge-of-patoshi/ ; https://bitslog.com/2020/06/22/a-new-mystery-in-patoshi-timestamps/ ; https://bitslog.com/2020/08/22/the-patoshi-mining-machine/ ; https://bitslog.com/2020/09/03/re-mining-patoshi-blocks-for-dummies/
- Lopp: https://blog.lopp.net/hal-finney-was-not-satoshi-nakamoto/ ; https://blog.lopp.net/was-satoshi-a-greedy-miner/ ; https://blog.lopp.net/jack-dorsey-is-not-satoshi-nakamoto/
- Skye Grey: https://likeinamirror.wordpress.com/2013/12/01/satoshi-nakamoto-is-probably-nick-szabo/
- Aston 2014: https://www.sciencedaily.com/releases/2014/04/140417090547.htm
- Forbes/Juola: https://www.forbes.com/sites/matthewherper/2014/03/10/data-analysis-says-newsweek-named-the-wrong-man-as-bitcoins-creator/ ; https://www.forbes.com/sites/andygreenberg/2014/03/25/satoshi-nakamotos-neighbor-the-bitcoin-ghostwriter-who-wasnt/
- NYT 2026 (paywalled): https://www.nytimes.com/2026/04/08/business/bitcoin-satoshi-nakamoto-identity-adam-back.html ; secondary: https://bravenewcoin.com/insights/new-york-times-names-adam-back-as-bitcoins-creator-but-the-evidence-falls-short ; https://techcrunch.com/2026/04/08/british-cryptographer-adam-back-denies-nyt-report-that-he-is-bitcoin-creator-satoshi-nakamoto/ ; https://www.npr.org/2026/04/13/nx-s1-5778501/after-years-of-speculation-a-reporter-claims-to-have-uncovered-the-founder-of-bitcoin ; https://protos.com/are-we-done-finding-satoshi/ ; https://www.proactiveinvestors.com/companies/news/1090381/adam-back-s-satoshi-rebuttal-leaves-key-questions-unanswered-1090381.html ; https://www.schneier.com/blog/archives/2026/04/is-satoshi-nakamoto-really-adam-back.html
- Critiques/models 2026: https://whowrotebitcoin.com/ ; https://whowrotebitcoin.com/code-analysis ; https://whowrotebitcoin.com/nyt-response ; https://eringger.substack.com/p/napkin-math-bayes-how-strong-is-the ; https://eventhorizoniq.substack.com/p/we-solved-the-satoshi-mystery-that ; https://murmurationstwo.substack.com/p/if-satoshi-is-still-alive-they-must ; https://www.ulclegal.com/en/satoshi-nakamoto-found-cypherpunk-bitcoin/
- *Finding Satoshi*: https://www.theblock.co/post/398423/finding-satoshi-documentary-makes-case-hal-finney-len-sassaman-bitcoins-co-creators ; https://www.dlnews.com/articles/markets/compelling-documentary-satoshi-nakamoto-reveal/ ; critique https://ftapon.substack.com/p/the-finding-satoshi-documentary-is ; https://kurtwuckertjr.com/post/finding-satoshi-not-even-a-fresh-guess
- HBO *Money Electric*: https://en.wikipedia.org/wiki/Money_Electric:_The_Bitcoin_Mystery ; https://www.theblock.co/post/320241/hbo-satoshi-nakamoto-bitcoin-peter-todd ; Polymarket: https://www.coindesk.com/markets/2024/10/08/polymarket-bettors-shuffle-odds-of-bitcoins-creator-reveal-ahead-of-hbo-documentary
- Wallace 2025: https://en.wikipedia.org/wiki/The_Mysterious_Mr._Nakamoto ; https://www.coindesk.com/coindesk-news/2025/03/17/who-is-satoshi-benjamin-wallace-goes-down-the-rabbit-hole-in-new-book
- Sassaman: https://evanhatch.medium.com/len-sassaman-and-satoshi-e483c85c2b10 ; https://medium.com/@tgof137/len-sassaman-was-not-satoshi-nakamoto-935f95695bd9 ; https://davidzmorris.substack.com/p/why-len-sassaman-was-not-satoshi
- Time zone: https://chainbulletin.com/satoshi-nakamoto-lived-in-london-while-working-on-bitcoin-heres-how-we-know ; https://www.cryptovantage.com/news/did-satoshi-nakamoto-live-in-london-does-it-even-matter-to-bitcoin/ ; https://arxiv.org/abs/2206.10257
- Correspondence: https://www.opencrypto.org/2024-02-22-witnesses-satoshi-correspondence/ ; https://cointelegraph.com/news/newly-released-satoshi-nakamoto-emails-treasure-trove-early-bitcoin-lore ; https://github.com/lugaxker/nakamoto-archive ; https://en.cryptonomist.ch/2020/11/27/emails-satoshi-nakamoto-discovered/
- Open stylometry datasets: https://github.com/basvandorst/where-is-satoshi ; https://github.com/goldmonkey21/doxer
- Methodology survey: https://github.com/PulpSpy/Confluence/blob/main/2024/Satoshi.md
- DHS FOIA: https://www.schaerr-jaffe.com/wp-content/uploads/1-Compl_.pdf ; https://decrypt.co/313772/lawsuit-alleges-us-knows-bitcoin-creator-identity
- Coins / BIP-361: https://arkm.com/explorer/entity/satoshi-nakamoto ; https://www.techtimes.com/articles/319740/20260704/bitcoin-experts-split-satoshi-freeze-quantum-threat-crosses-34-supply.htm
- Overview: https://en.wikipedia.org/wiki/Satoshi_Nakamoto
