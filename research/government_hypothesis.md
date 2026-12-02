# Was Satoshi a government agency, a corporation or a group? An assessment

*Compiled 2026-11-11 for the Satoshi research project.*

**Scope.** This document tests one claim: that a state body built Bitcoin, or was involved in building it. The bodies considered are the NSA, CIA, GCHQ, DARPA/In-Q-Tel, DHS and foreign states. A corporation and a non-state group are tested as alternatives. All are compared with the default: a single individual.

**Method.** Each item is sorted into one of four types:
- documented fact, with a primary source wherever one could be reached;
- a claim, with who made it;
- my inference;
- UNVERIFIED.

For the project's own evidence, see `analysis/results/codestyle/REPORT.md`, `analysis/results/markers/markers.json` and `analysis/results/temporal/*.json`.

---

## 0. Bottom line

- **Probabilities.** About 90–96% that one individual wrote Bitcoin. About 3–9% that a small non-state group did. About 1% (range 0.1–3%) that a state agency did. Under 1% that a corporation did.
- **No document links any agency to building Bitcoin.** Every "government Satoshi" argument rests on one of these:
  - surface features: the name, the NSA's design of SHA-256, and a 1996 NSA essay;
  - Glomar responses, which say nothing either way;
  - documented agency interest *after* launch, such as Andresen's talk at the CIA in 2011 or the NSA's tracking of users in 2013;
  - one piece of unverified hearsay from a DHS agent in 2019.
- **The positive evidence points to one hobbyist-style author:**
  - one idiolect;
  - one idiosyncratic code style;
  - a non-office activity rhythm;
  - a single home-style mining rig with ad-hoc restarts;
  - beginner-grade consensus bugs;
  - a crypto choice that moves away from NSA/NIST curves rather than towards them.

---

## 1. Documented facts

| # | Fact | Status | Primary / best source |
|---|---|---|---|
| F1 | NSA cryptographers Laurie Law, Susan Sabett and Jerry Solinas published "How to Make a Mint: The Cryptography of Anonymous Electronic Cash". It appeared in the *American University Law Review* 46(4):1131–1162 (Apr 1997), after circulating in 1996. The title-page footnote reads: "prepared by NSA employees in furtherance of the study of cryptography… The authors are mathematical cryptographers at the National Security Agency's Office of Information Security Research and Technology." | Documented. I read the full text. | [AU Digital Commons](https://digitalcommons.wcl.american.edu/aulr/vol46/iss4/6/); [archive.org PDF](https://archive.org/details/CryptographyOfAnonymousElectronicCash) |
| F2 | The paper describes **Chaumian, bank-issued e-cash**: a central "Bank" signs coins, uses blind signatures (RSA and Schnorr; Chaum-Fiat-Naor, Brands, Ferguson, Okamoto-Ohta), and keeps a "spent-coin database". It has **no proof-of-work, no peer-to-peer consensus, no mining and no public ledger**. It calls anonymous e-cash "worrisome from a law enforcement perspective" and warns of "information warfare". It concludes: "these problems are best avoided by using a secure electronic payment system that provides privacy, but not anonymity". It also proposes an **escrow mechanism** for restoring traceability. | Documented. Quoted from the text. | same |
| F3 | SHA-256 (the SHA-2 family) was designed by the NSA and published by NIST as FIPS 180-2 in 2002. By 2008 it was the default public-standard hash. | Documented (standard knowledge) | [Wikipedia: SHA-2](https://en.wikipedia.org/wiki/SHA-2) |
| F4 | Bitcoin v0.1 uses **secp256k1** through OpenSSL (`EC_KEY_new_by_curve_name(NID_secp256k1)`), along with SHA-256 and RIPEMD-160. RIPEMD-160 is a European academic hash from KU Leuven/COSIC, not an NSA design. `key.h` in v0.1 has commented-out size notes for **secp160k1, secp192k1, secp224k1 and secp256k1**, all in the SECG "k1" family and none from the NIST "r1" family. The comment says "see www.keylength.com". | Documented (project corpus: `corpus/satoshi/supplementary/downloads/original-bitcoin/src/key.h`, `script.h`) | [v0.1 mirror](https://github.com/0xMagnuz/Bitcoin-v0.1) |
| F5 | secp256k1 is an SECG (Certicom-led) curve from 2000, not a NIST curve. Its parameters (a=0, b=7) have no unexplained seed. The NIST P-curves come from SHA-1 hashes of unexplained seeds. The NSA's own Suite B (2005) used NIST P-256/P-384. | Documented | [SEC 2](https://www.secg.org/sec2-v2.pdf); [Wikipedia: NSA Suite B](https://en.wikipedia.org/wiki/NSA_Suite_B_Cryptography); [Cobo explainer](https://www.cobo.com/post/secp256k1-elliptic-curve-bitcoin-ethereum) |
| F6 | **Satoshi never explained the curve choice in any public writing.** Hal Finney's Feb 2011 thread "Speeding up signature verification" exploits secp256k1's efficiently computable endomorphism, but gives no reason for the choice. | Documented: no statement found | [bitcointalk topic 3238](https://bitcointalk.org/index.php?topic=3238.0) |
| F7 | Dual_EC_DRBG timeline. Shumow and Ferguson (Microsoft) showed a possible backdoor at the CRYPTO 2007 rump session. Schneier wrote about it in Nov 2007. The Snowden/NYT reporting in Sep 2013 effectively confirmed NSA influence. NIST withdrew it in 2014. **The public doubt about NSA-influenced constants therefore predates Bitcoin by about 14 months.** | Documented | [Schneier 2007](https://www.schneier.com/essays/archives/2007/11/did_nsa_put_a_secret.html); [Green 2013](https://blog.cryptographyengineering.com/2013/09/18/the-many-flaws-of-dualecdrbg/); [Wikipedia](https://en.wikipedia.org/wiki/Dual_EC_DRBG) |
| F8 | In 2018 Daniel Oberhaus (Motherboard/Vice) asked the CIA under FOIA for records mentioning Satoshi Nakamoto. The CIA gave a **Glomar response**, neither confirming nor denying that such records exist. | Documented in secondary reports. The original Motherboard article was not retrieved. | [Bitcoinist](https://bitcoinist.com/cia-doesnt-deny-files-bitcoin-creator-satoshi-nakamoto/); [Wikipedia: Glomar response](https://en.wikipedia.org/wiki/Glomar_response) |
| F9 | Glomar responses are routine. The Reporters Committee for Freedom of the Press (RCFP) found that nearly 300 federal agencies or components issued **more than 5,000 Glomar responses in FY2017–2021, about 1,000 a year**. The NSA alone issued about 2,700. The CIA and FBI did not give RCFP their data. | Documented | [RCFP, 15 Mar 2024](https://www.rcfp.org/glomar-denials-data-analysis/) |
| F10 | Satoshi's last known messages: to Mike Hearn on 23 Apr 2011 ("I've moved on to other things"), and to Gavin Andresen on 26 Apr 2011 (subject "alert key"; "I wish you wouldn't keep talking about me as a mysterious shadowy figure"). Andresen's reply that day mentioned an invitation from In-Q-Tel to speak at the CIA. Satoshi never answered. | Documented. The Hearn emails are published by Hearn. The Andresen reply comes via Andresen's 2022 blog as reported by secondary sources; I could not fetch the original. | [Hearn thread](https://plan99.net/~mike/satoshi-emails/thread5.html); [Bitcoin Institute summary](https://bitcoin-institute.pages.dev/entries/aftermath/2011-04-26-satoshi-final-known-email/) |
| F11 | On 27 Apr 2011 Andresen posted "Gavin will visit the CIA" on bitcointalk. He wrote: "the fact that I was invited means Bitcoin is already on their radar". He disclosed a $3,000 fee. He spoke at the In-Q-Tel emerging-technology conference at CIA HQ on 14 Jun 2011. | Documented | [bitcointalk topic 6652](https://bitcointalk.org/index.php?topic=6652.0); [Wikipedia: Gavin Andresen](https://en.wikipedia.org/wiki/Gavin_Andresen) |
| F12 | Satoshi's last public forum post was 12 Dec 2010. The day before, he had written: "WikiLeaks has kicked the hornet's nest, and the swarm is headed towards us." **His withdrawal therefore began four months before the CIA invitation.** | Documented | [Nakamoto Institute, post 542](https://satoshi.nakamotoinstitute.org/posts/bitcointalk/542/) |
| F13 | Epstein-file emails released by the DOJ, reported by Protos on 2 Feb 2026, show that Jeffrey Epstein emailed Andresen on 12 Jun 2011, two days before the CIA talk. No reply or meeting is documented, and Andresen declined later invitations. | Documented in secondary reporting; primary DOJ file not checked | [Protos](https://protos.com/new-epstein-files-reveal-contact-with-bitcoin-dev-andresen-before-cia-briefing/) |
| F14 | On 29 Apr 2019, at the OffshoreAlert conference in Miami, **Rana Saoud** spoke. She was then Assistant Special Agent in Charge at HSI Miami (ICE/DHS). She said an agent wanted to "interview Satoshi Nakamoto", that the agents "flew out to California, and they realized that he wasn't alone in creating this. There were 3 other people." | Documented as a statement, quoted verbatim in a federal complaint with the YouTube timestamp 44:21–45:10. **The content of the claim is UNVERIFIED hearsay.** | [Complaint, *Murphy v. DHS*, 1:25-cv-01025 (D.D.C.)](https://www.schaerr-jaffe.com/wp-content/uploads/1-Compl_.pdf) |
| F15 | **The DHS FOIA lawsuit was brought by James A. Murphy ("MetaLawMan"), not Jameson Lopp.** He filed a FOIA request on 12 Feb 2025 (an earlier ICE request was 2025-ICFO-17214) and sued on 7 Apr 2025 in D.D.C., case 1:25-cv-01025, with Schaerr Jaffe as counsel and Brian Field joining. Murphy himself wrote that the agent may have been "mistaken" and that DHS may have met developers or impostors. | Documented | Complaint (above); [The Block](https://www.theblock.co/news/regulation/2025-04-07-crypto-attorney-sues-department-of-homeland-security-to-uncover-the-identity-of-bitcoin-creator-satoshi-nakamoto-349851); [Decrypt](https://decrypt.co/313772/lawsuit-alleges-us-knows-bitcoin-creator-identity) |
| F16 | **Outcome of *Murphy v. DHS*: UNKNOWN.** As of Nov 2026 I found no reported ruling, release or Glomar. The latest coverage, from Aug 2025, says no records had been released. CourtListener requires authentication and could not be checked. Beware: a different 2026 case, *D.V.D. v. DHS* (Judge Brian E. Murphy), shows up in searches and is unrelated. | UNVERIFIED (gap) | [Daily Galaxy, Aug 2025](https://dailygalaxy.com/2025/08/u-s-government-satoshi-nakamotos-identity-foia-lawsuit/) |
| F17 | The Snowden documents published by The Intercept on 20 Mar 2018 show the NSA's MONKEYROCKET program (under OAKSTAR) in 2013 was "the sole source of SIGDEV for the BITCOIN Targets". It used a foreign fibre tap and a bogus "anonymization" product. A 2013 memo says "Bitcoin is #1 priority". **These documents concern tracking users after launch. They say nothing about creation or about Satoshi.** The NSA declined to comment. | Documented | [The Intercept](https://theintercept.com/2018/03/20/the-nsa-worked-to-track-down-bitcoin-users-snowden-documents-reveal/) |
| F18 | Later state interest in blockchain is open and comes after launch. DARPA awarded Galois/Guardtime Federal $1.8M in 2016 for KSI blockchain verification. DHS S&T gave Factom a $199k grant in 2016. Aggregators list In-Q-Tel stakes in a few crypto-adjacent firms (TaxBit, Cloudburst), but **these are UNVERIFIED** against IQT's own portfolio. | Documented (DARPA); secondary (DHS, IQT) | [PRWeb/Galois](https://www.prweb.com/releases/galois_and_guardtime_federal_awarded_1_8m_darpa_contract_to_formally_verify_blockchain_based_integrity_monitoring_system/prweb13661801.htm); [Dealroom IQT](https://dealroom.co/investors/in-q-tel/) |
| F19 | Satoshi's own statements on states and design. "Governments are good at cutting off the heads of a centrally controlled networks like Napster" (6 Nov 2008). "I had to write all the code before I could convince myself that I could solve every problem, then I wrote the paper" (9 Nov 2008). "SHA-256 is very strong… It can last several decades" (14 Jun 2010). | Documented | [NI crypto 4](https://satoshi.nakamotoinstitute.org/emails/cryptography/4/); [NI crypto 6](https://satoshi.nakamotoinstitute.org/emails/cryptography/6/); [NI post 119](https://satoshi.nakamotoinstitute.org/posts/bitcointalk/119/) |
| F20 | Consensus bugs in Satoshi-era code: the value-overflow incident of 15 Aug 2010 (CVE-2010-5139, 184 billion BTC created and then forked away in the 0.3.10 fix), and the "1 RETURN" script bug (CVE-2010-5141). | Documented | [NVD 5139](https://nvd.nist.gov/vuln/detail/CVE-2010-5139); [NVD 5141](https://nvd.nist.gov/vuln/detail/CVE-2010-5141); [bitcointalk "overflow bug SERIOUS"](https://bitcointalk.org/index.php?topic=823.0) |
| F21 | **The Patoshi pattern** (Lerner 2013): one dominant early miner with a distinctive extranonce and nonce-byte pattern. It mined about 22k blocks (~1.1M BTC) and stopped in 2010. Nearly all of those coins have never moved. | Documented (statistical attribution, not cryptographic) | [bitslog 2019](https://bitslog.com/2019/04/16/the-return-of-the-deniers-and-the-revenge-of-patoshi/); project `temporal/patoshi.json` |
| F22 | Precedents exist for covert state-run "privacy" products: Crypto AG, owned by the CIA and BND (revealed 2020); the FBI's ANOM phone network (2018–21); the NSA's fake anonymiser in MONKEYROCKET (F17); and Dual_EC (F7). | Documented | [Wikipedia: Crypto AG](https://en.wikipedia.org/wiki/Crypto_AG); [Wikipedia: ANOM](https://en.wikipedia.org/wiki/ANOM) |

---

## 2. Claims and how each holds up

### 2.1 "The NSA described Bitcoin in 1996"
**False as stated.**
- The essay (F1–F2) is a *survey of existing Chaumian schemes*. It has a central Bank, blind signatures and a spent-coin database run by the Bank.
- Bitcoin's contribution is to get rid of the central party through proof-of-work consensus. That idea came from Back's hashcash (1997, *after* the essay), Dai's b-money, Szabo's bit gold and Finney's RPOW, all of which Satoshi drew on.
- The essay reaches the *opposite* policy conclusion from Satoshi: privacy without anonymity, plus key escrow.
- The Bitcoin white paper does not cite it.
- What the essay does show is that the NSA studied e-cash, as did academia, DigiCash and the banks. **LR ≈ 1.**
- Side note: Solinas is the namesake of the "Solinas primes" behind the NIST P-curves. Satoshi *avoided* those curves (F4–F5). If anything, that is mildly ironic for the theory.

### 2.2 "SHA-256 is NSA-designed, so Bitcoin is an NSA product"
**A non sequitur.**
- In 2008 SHA-256 was the obvious standard hash, used by essentially every public-key system in the world.
- An individual cryptographer would choose it with near certainty, and so would an agency. **LR ≈ 1.**
- Satoshi publicly said he trusted it (F19) and described how to migrate away from it if it broke.
- Bitcoin also uses RIPEMD-160, a European academic design, to form addresses. That is an unusual choice for an NSA team, which would more naturally use SHA-1, SHA-224 or truncated SHA-256 (weak evidence).

### 2.3 secp256k1 rather than NIST P-256
**Documented:**
- v0.1 considered only SECG "k1" curves of increasing size (F4).
- Satoshi left no stated reason (F6).
- Doubts about NSA-chosen constants were already public in 2007 (F7).

**Inference.** There are two non-exclusive explanations:
- *efficiency*: the k1 curves allow the GLV endomorphism, although v0.1 did not use it, and Finney only proposed using it in 2011;
- *distrust of unexplained seeds*: the r1/NIST curves.

**What it implies:**
- A US-agency project would most likely have used its own Suite B curve (P-256) or at least an r1 curve. Using an unstandardised, non-FIPS curve would be odd for US-government-built software.
- If an agency *wanted* a backdoor, the NIST curves were the place to hide one. Avoiding them moves the other way.
- A *foreign* agency wary of the NSA might also avoid NIST curves, so for that variant the item is neutral.
- **Overall LR for a state-built Bitcoin ≈ 0.6–0.8:** mild evidence *against* a US agency, neutral for a foreign one.
- Do not overstate this. Many hobbyists simply picked k1 for speed, and the only explicit design note in the code is about key and signature **size** (keylength.com).

### 2.4 The CIA's Glomar response (2018)
**Evidentially empty.**
- A Glomar response is what an intelligence agency gives *whenever* confirming or denying would itself reveal something classified, including whether a person is of interest.
- Agencies issue about 1,000 a year, and the NSA alone issued about 2,700 in five years (F9).
- The CIA would almost certainly give it whether or not it had files, and whether or not it had anything to do with Bitcoin. Saying "we have no records" about a famous pseudonym would itself disclose something. **LR ≈ 1.**
- It is not even evidence that the CIA *knows* who Satoshi is. At most it is weak evidence that the CIA treats the topic as classifiable.
- The later FBI Glomar, which reportedly called Satoshi a "third party individual", is reported only by secondary crypto media and is UNVERIFIED. It is equally uninformative.

### 2.5 Andresen's CIA talk and Satoshi's disappearance
**Documented sequence** (F10–F12):
- Dec 2010: last forum post, written amid WikiLeaks attention.
- 23 Apr 2011: farewell to Hearn.
- 26 Apr 2011: handover of the alert key to Andresen.
- *Then* Andresen mentions the In-Q-Tel invitation, and Satoshi never replies.

**Reading:** the exit was already under way before the CIA was mentioned.
- The sequence fits an individual who wanted no attention from states. The Napster/WikiLeaks remarks show he expected state pressure, and the CIA invitation may have reinforced that.
- An agency "withdrawing its puppet" fits too, but it predicts nothing specific here. **LR ≈ 1.**
- If anything, In-Q-Tel *inviting* Andresen to explain Bitcoin suggests the intelligence community was learning about it from outside in 2011. Andresen read it the same way ("already on their radar").
- The Epstein email (F13) is a 2026 curiosity with no demonstrated link to Satoshi or to agencies.

### 2.6 The DHS/Saoud claim and *Murphy v. DHS*
- **What was said** (F14): agents flew to California and met "Satoshi" plus three others.
- **Who sued** (F15): James A. Murphy, not Jameson Lopp. Lopp is known for an *alibi analysis* of Finney, a different matter.
- **Outcome** (F16): unknown as of Nov 2026.

**Assessment.** This is unsupported, second-hand anecdote. Saoud was not present. In her account headquarters pushed back, and the speaker framed it as "maybe it's true, maybe it's not".
- In 2019, people claiming to be Satoshi were plentiful: Craig Wright, plus various Californian startup founders and developers.
- A "Satoshi" who agrees to sit down with four people and explain to HSI agents why they built it does not fit how the real Satoshi behaved (F12).
- The most likely readings:
  1. a garbled anecdote;
  2. an interview of early developers or a claimant;
  3. an impostor.
- Even if it were true, it would point to a **private group of four**, not to an agency. An agency-built Bitcoin would not need HSI agents to fly out to learn "how this actually works".
- **LRs:** about 1.5 for a small group (heavily discounted for unreliability), about 0.9 for an agency.

### 2.7 NSA tracking of Bitcoin users (OAKSTAR/MONKEYROCKET)
**Real, and it cuts against the theory.**
- In 2013 the NSA's *sole* source on Bitcoin targets was a cable tap plus a bait anonymiser (F17).
- An agency that had designed the protocol would hardly need that.
- More important: seventeen years of hostile public review have found **no backdoor**. The public ledger is not a hidden surveillance feature. It is the price of the trustless double-spend solution, and Satoshi warned about linkability in §10 of the white paper.
- **LR ≈ 0.7** for an agency. The argument that Bitcoin's "transparency equals surveillance by design" (Jiang Xueqin, 2025–26; [DigitalToday, Mar 2026](https://www.digitaltoday.co.kr/en/view/35086/jiang-xueqin-bitcoin-biggest-scam-conspiracy-claim)) offers no specific evidence.

### 2.8 Name etymology: "Satoshi Nakamoto = Central Intelligence"
**Folk etymology.**
- Satoshi only ever wrote the name in Latin letters, so no kanji exists to translate.
- "Satoshi" can be written with dozens to 100+ different kanji; "wise" (智/聡) is only one option.
- Nakamoto (中本) is an ordinary surname: "middle" plus "origin/book".
- Turning that into "central intelligence" requires picking the kanji and then mistranslating them.
- Main sources: the 2014 "CIA Project" video ([SiliconANGLE](https://siliconangle.com/2014/08/12/did-the-nsa-create-satoshi-nakamoto/)) and later repetitions such as Richard Werner's 2025 blog. Rebuttals include the [HN thread](https://news.ycombinator.com/item?id=44952577) and [CryptoCoin.News](https://cryptocoin.news/news/bitcoin/the-search-for-satoshi-cia-doesnt-deny-nakamoto-files-15621/).
- An agency stamping its own name on a covert project would be bad tradecraft. **LR = 1.**

### 2.9 Corporate acronyms: SAmsung–TOSHIba–NAKAmichi–MOTOrola
- This is an old meme, amplified by Elon Musk on 9 Mar 2022 ([Inshorts](https://inshorts.com/en/news/musk-posts-old-meme-linking-samsung-toshiba-nakamichi-motorola-to-bitcoin-creator-1646825682336)).
- Nobody proposes a mechanism.
- Nakamichi was by then a minor audio brand, owned by Grande Holdings since the late 1990s (from my own knowledge; not re-checked).
- Four competing manufacturers would not co-develop a Windows-only hobby client.
- Any four-syllable name can be split across company names. **LR = 1. Dismissed.**

### 2.10 Other states
- **Russia:** in about 2014, LDPR MP Andrei Svintsov said cryptocurrencies were "created by US intelligence agencies" to finance terrorism ([IBTimes UK](https://www.ibtimes.co.uk/russian-politician-claims-bitcoin-cia-conspiracy-finance-terrorism-revolutions-1490028)). It is a political remark with no evidence. The Kremlin adviser Kobyakov's 2025 remarks concerned US debt and stablecoins, not Bitcoin's origin. No Russian origin theory has any evidence behind it.
- **China:** a fringe Reddit-era claim based on later mining concentration, which is anachronistic: Chinese mining dominance came in 2013–2015. China's 2021 mining ban cuts against it too. No evidence.
- **GCHQ/UK:** the British spellings and the *Times* headline are sometimes cited. They fit a British-educated individual equally well. An agency running opsec would remove such tells rather than include them. Our marker data show a *mix* of British and American spellings (British share 0.46 overall), not a house style. LR ≈ 1.
- **Japan:** no evidence. Satoshi's English was native-level, and the activity window does not fit Japan (project `temporal_results.json`: posterior concentrated at UTC−6/−5).

### 2.11 Group authorship (non-state)
These range from small to large teams:
- Finney + Sassaman (*Finding Satoshi*, Apr 2026);
- Wright + Kleiman;
- the "four people in California" (Saoud);
- a "team" hinted at by some stylometry blogs (e.g. the [TDS/Medium study](https://medium.com/data-science/stylometric-analysis-satoshi-nakamoto-294926cdf995));
- Wallace (2025), who leans towards Finney being involved as part of a group.

**Assessment.**
- A **single principal writer and coder** is strongly supported (§3).
- "Two people, one of whom did all the writing and coding" is *hard to exclude*, because it predicts the same observations. This is also why the two-person version is close to unfalsifiable (see `literature_review.md`).
- Sassaman's residence in Belgium also conflicts with the activity profile.

---

## 3. Analysis: what each hypothesis predicts

### Hypotheses
- **H1, individual.** One person did essentially all the design, code and writing, possibly with informal testers such as Finney.
- **H2, small non-state group.** Two to four people genuinely co-authored it.
- **H3, state agency.** Bitcoin was conceived or built as an agency project, by any state.
- **H4, corporation.**

One case falls outside this test: an individual who happened to work for a government but acted privately. Text and code cannot separate that case from H1, and it is not "a government created Bitcoin".

### Evidence, and P(E|H)/P(E|H1)
Values below 1 favour the individual. The numbers are rough, stated judgements, not measurements.

| Evidence | Observation (with source) | H2 group | H3 agency | H4 corp | Reasoning |
|---|---|---|---|---|---|
| E1 One idiolect | 792 documents, 2008–2011. Two spaces after a full stop in 91.4% of cases (forum 96%, email 86%). British share of variable spellings 0.46. Heavy first-person "I" (154 vs "we" 49 per 10k words). The forum-vs-email gap in British spelling (p≈0.004) **disappears once code-identifier words are excluded** ("serialize", "minimize"; Fisher p≈0.16, my calculation from `markers.json`). | 0.4 | 0.6 | 0.6 | A team's prose drifts between authors. An agency *could* assign one writer, so the penalty for H3 is smaller. |
| E2 One idiosyncratic code style | Consistent apps-Hungarian naming across files: `fX` for 65% of bools, a habit seen in no other code base we compared. `C` class prefix, braces on their own line, `//` comments only, 2–3 blank lines between functions, `#define X  Y` with two spaces in 88% of cases. The only foreign style in the tree is Wei Dai's vendored `sha.cpp` (`codestyle/REPORT.md`). Windows/MSVC/wxWidgets-first. An unfinished marketplace module (`market.cpp`) in v0.1. | 0.5 | 0.4 | 0.6 | Team code shows several styles. Institutional crypto shops use house standards, not MFC-hobbyist Hungarian. Shipping hobby features in a monetary system looks personal. |
| E3 Activity rhythm | 909 timestamps. A quiet window around 07–12 UTC, stable from 2009 to 2010 (phase 19.3 → 20.4). Weekends 240/909 = 26.4%, against 28.6% if spread evenly. No office-hours shape (`temporal_results.json`, `dst_test.json`). | 0.8 | 0.4 | 0.4 | An office-based project predicts a weekday, 9-to-5 pattern. A covert side project could avoid that, so the LR is not near 0. |
| E4 Patoshi miner | One extranonce clock and a throttled hash rate. 86 restarts after gaps of ≥3 h, spread across all hours. Flat by weekday. Stopped Apr–May 2010 (`patoshi.json`). | 0.7 | 0.6 | 0.7 | Looks like one machine or rig switched on and off by a person. An agency could do the same but would not have to. |
| E5 Bugs and process | "Code before paper", no spec; overflow and 1-RETURN consensus bugs (F20); fast lone hot-fixes. | 0.9 | 0.6 | 0.8 | An institutional review process (with crypto/QA review) would likely catch a signed-integer overflow in value sums. |
| E6 Crypto choices | SHA-256 (neutral); RIPEMD-160; only k1 curves considered, no NIST curves (F4–F5). | 1.0 | 0.7 | 1.0 | A US agency would favour Suite B or FIPS. Neutral for a foreign agency. |
| E7 About 1.1M BTC unmoved for about 16 years | F21 | 0.8 | 1.5 | 1.0 | Fits death, lost keys or ideology for an individual. A state does not need the money, so H3 is helped slightly. A group has more keyholders who might defect. |
| E8 Tone and ideology | Anti-central-control framing, alarm at WikiLeaks attention, irritation at "mysterious shadowy figure" (F10, F12, F19). | 1.0 | 0.7 | 0.8 | Can be faked, but fits a sincere individual better. |
| E9 Learning path | Asked Back and Dai about citations in Aug 2008 and learned of b-money from Back (`literature_review.md` §4.1). | 0.9 | 0.8 | 0.9 | Agency researchers would likely already know the literature, or would not reach out at all. |
| E10 Exit timing (CIA invitation) | F10–F12 | 1.0 | 1.0 | 1.0 | Withdrawal came before the invitation. |
| E11 Saoud hearsay ("four people") | F14 | 1.5 | 0.9 | 1.2 | Weak; unverified. |
| E12 CIA Glomar | F8–F9 | 1 | 1 | 1 | Routine. |
| E13 NSA 1996 essay | F1–F2 | 1 | 1 | 1 | Different design and opposite conclusion. |
| E14 NSA had to tap cables to track users in 2013; no backdoor ever found | F17 | 1 | 0.7 | 1 | — |
| E15 Name and acronym games | §2.8–2.9 | 1 | 1 | 1 | — |
| E16 No funding or infrastructure trace | One Windows binary, IRC bootstrap, free tools, anonymousspeech/GMX accounts. | 1 | 0.9 | 0.8 | Cheap to build. Absence of evidence is weak. |

### Combining the evidence
Product of the LRs, treating the items as independent:
- H2 ≈ 0.11
- H3 ≈ 0.012
- H4 ≈ 0.056

E1–E4 are correlated. An agency that deliberately used one operator on one machine would produce all four together. To allow for this, I also report a heavily discounted version that takes the square root of each product:
- H2 ≈ 0.33
- H3 ≈ 0.11
- H4 ≈ 0.24

**Priors.** These are set before the Satoshi-specific evidence, from the reference class of pseudonymous crypto and privacy tools:
- 0.70 individual: hashcash, b-money, bit gold, RPOW and PGP were all individual work;
- 0.20 small group;
- 0.07 state, a generous figure given real covert precedents (F22);
- 0.03 corporation.

| | Independent LRs | Dependence-discounted |
|---|---|---|
| H1 individual | 0.97 | 0.90 |
| H2 small group | 0.030 | 0.085 |
| H3 state agency | 0.001 | 0.010 |
| H4 corporation | 0.002 | 0.009 |

Allowing for model uncertainty, including LRs I may have set wrongly, I report these ranges:
- **Individual: about 88–96%.**
- **Small non-state group: about 3–10%.** Most of this mass is "one principal author plus a confidant", which the evidence cannot exclude.
- **State agency built or initiated Bitcoin: about 1%, plausible range 0.1–3%.** The range rises towards 3% only if the agency is assumed to have deliberately imitated a lone hobbyist across every channel, which is an unfalsifiable add-on.
- **Corporation: under 1%.**

**A separate question: did some agency later learn Satoshi's identity?** There is **no evidence either way**. The Glomar response is uninformative, and the Saoud claim is unverified hearsay. It is plausible that intelligence agencies tried to find out, given the NSA's 2013 focus on Bitcoin. I would not put a number on whether they succeeded.

---

## 4. What would change these estimates

**Towards the state hypothesis (H3):**
- Declassified or leaked documents describing Bitcoin's *development* before Oct 2008, for example in a Snowden-type archive. This would be decisive.
- Records released in *Murphy v. DHS* naming the people interviewed and showing they were the genuine creators, for example someone able to sign with an early Patoshi key.
- Movement of Patoshi coins to wallets attributable to a state.
- A hidden weakness found in the secp256k1 parameters or in v0.1, which would be very surprising.

**Towards a group (H2):**
- Forensic proof of two distinct authors in the 2008–2010 corpus, such as a second consistent code style in Satoshi-attributed commits or two separate timezone or keyboard signatures.
- Credible DHS records of a four-person interview with verifiable possession of keys.
- Signed messages from two different early keys by two different people.

**Towards the individual (H1):**
- A signed message from a block-1–9 or Patoshi key by a single identifiable person, together with an archive of drafts written in one style.
- *Murphy v. DHS* ending in "no records" or a showing that the interviewees were not the creators.

**Things that should *not* move the estimates:**
- more Glomar responses;
- new readings of the name;
- further proof that agencies were *interested* in Bitcoin after 2010;
- the NSA's authorship of SHA-256.

---

## 5. Gaps and caveats

- I did not fetch the original Motherboard article (2018) or Andresen's 2022 blog post. I could not check the docket for *Murphy v. DHS*.
- The In-Q-Tel crypto holdings come from aggregators and are unverified.
- The LR values are subjective. The table exists so that a reader can replace my numbers with their own.
- The project's spelling and temporal data use the timestamps and corpus definitions in `analysis/`. The British-spelling channel test is my own quick Fisher calculation from `markers.json`, not part of the pipeline.
