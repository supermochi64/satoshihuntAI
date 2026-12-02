# One assumption, not evidence, ranks Satoshi's suspects

No one publicly proposed as Satoshi Nakamoto between 2010 and November 2026 has hard evidence tying him to Bitcoin: no signature from a Satoshi key, no pre-2009 code carrying Satoshi's private toolkit, no dated document or host that only the author could have produced. Scored with the project's likelihood model across **7.6 million online identities** at its main setting (PI 0.2, EPS 10⁻⁵, Q 0.8), the order is **Adam Back (posterior 0.50 %), Wei Dai (0.29 %), Nick Szabo (0.26 %), David Chaum (0.23 %) and Hal Finney (0.13 %)**. Together the five hold about 1.4 %, and **P(Satoshi is none of the 7.6 million identities) is 0.46** against a prior of 0.5. That top five exists because of one judgement, PI, the assumed chance that the inventor had published a precursor design. Set PI to zero and Dai, Chaum and Finney fall to the level of people with no evidence. The leader, Back, is then only about 140 times better supported than a blank, against the roughly 7.6 million needed for even odds. The theories this report was asked to examine come out weaker. King, Oksman and Bry score log10 0.56, from a stock technical phrase and a three-day date coincidence, after the "Finnish" link and Oksman's "denial" both collapse on primary records. Mochizuki scores 0.00, tied with millions of identities that have no evidence at all. Le Roux scores 0.67, earned by his signed authorship of an encryption program and not by any Bitcoin trace. Sassaman scores 0.00. The Finney-plus-Sassaman pair that *Finding Satoshi* proposes escapes Finney's race alibi but brings no new positive evidence, and the model cannot score it. Only Craig Wright carries decisive negative hard evidence (court forgery findings, log10 −2.00). This is a ranking of weak leads, not an identification.

## Five precursor authors lead only while PI stays above zero

### How the model scores a name

The ranking is the coordinator's measured run on the project's compute box, not editorial judgement ([box tests note](../research_notes/Historical%20Satoshi%20candidates%20ranked/box_tests_and_ranking.md); [result](../analysis/results/fusion/named_rank.json); [inputs with reasons and sources](../analysis/results/fusion/named_candidates.json)). Each publicly proposed candidate is treated as a virtual person: his own accounts in the project's universe of **7,637,313 identities**, plus the evidence items in the research notes. All of it is scored with the project's fusion model. Under the rule that Satoshi is always assumed to have disguised himself, every channel he could have controlled (prose, spelling, code layout and naming, hours, self-statements) enters as a mixture with an **80 % chance that he disguised it** (Q = 0.8). A raw ratio of 79.8 shrinks to 16.8, and a stylistic mismatch can take at most a fifth off a score. Knowledge items are damped by W = 0.5, and the prior that Satoshi is among the identities at all is C = 0.5. A candidate with no evidence either way has a likelihood ratio of 1 and ties at **rank about 397,125**, behind the 397,124 identities that carry some evidence.

Only hard items push a score down, and every negative number in the table below traces to one of them:

- Wright's court findings, LR 0.01.
- A claimant who could not sign, 0.1.
- Finney's 18 April 2009 race, 0.1. This holds only if he ran Satoshi alone.
- Lopp's second-hand pairing of Dorsey's public appearances with Satoshi posts, 0.3.
- A factor of 0.5 for anyone dead or in custody before the 7 March 2014 "I am not Dorian Nakamoto" post on Satoshi's P2P Foundation account:
  - Sassaman, died 3 Jul 2011;
  - Kleiman, died 26 Apr 2013;
  - Kaneko, died 6 Jul 2013;
  - Le Roux, in custody from 26 Sep 2012;
  - Ulbricht, in custody from 1 Oct 2013.

  The factor is 0.5 rather than near zero because the post's authenticity is disputed.

Two judgement parameters set the named order. **PI** is the probability that Bitcoin's inventor had himself published a precursor design. It is split evenly across 20 author slots covering b-money, hashcash, bit gold, RPOW, ecash, time-stamping, hash trees, PayWord/MicroMint, pricing via processing, proofs of work and offline e-cash. **EPS** is the probability that the inventor used his real legal name, and it is the whole of Dorian Nakamoto's score.

### The main setting

| # | Candidate | log10 LR | Posterior | What moves the score |
|---|---|---|---|---|
| 1 | Adam Back | 4.92 | 0.50 % | precursor (hashcash); proof-of-work topics in the project's data (62.5); prose 2.19 |
| 2 | Wei Dai | 4.68 | 0.29 % | precursor (b-money); code 1.2 |
| 3 | Nick Szabo | 4.64 | 0.26 % | precursor (bit gold); prose 1.14 |
| 4 | David Chaum | 4.58 | 0.23 % | precursor (ecash), nothing else |
| 5 | Hal Finney | 4.34 | 0.13 % | precursor (RPOW); prose 5.69; race alibi 0.1 (sole operator) |
| 6 | Dorian Nakamoto | 1.41 | 0.00015 % | real-name item at EPS 10⁻⁵ |
| 7 | Ray Dillinger | 1.32 | 0.00013 % | project prose verifier, raw 79.8, 16.8 after damping |
| 8 | Jed McCaleb | 0.93 | | knowledge (eDonkey/Overnet) |
| 9 | Tim May | 0.88 | | knowledge in the data (digital cash, time-stamping) |
| 10 | Phil Zimmermann | 0.79 | | prose 2.2, knowledge 2.8 |
| 11 | Paul Le Roux | 0.67 | | knowledge (E4M) 8.4; code 1.1; 2014 conditional 0.5 |
| 12 | Bram Cohen | 0.65 | | knowledge 4.0 |
| 13 | Isamu Kaneko | 0.62 | | knowledge (Winny) 8.4; 2014 conditional 0.5 |
| 14 | King / Oksman / Bry (one of them) | 0.56 | | phrase 1.2 after damping; filing-date coincidence 3 |
| 15 | James A. Donald | 0.39 | | knowledge 2.2 |
| 16 | Ian Grigg | 0.23 | | |
| 17–18 | Martti Malmi; Len Sassaman | 0.00 | | Sassaman: knowledge 2.0 × 2014 conditional 0.5 |
| 19–27 | Mochizuki, Peter Todd, Trammell, Andresen, Mike Hearn, Clear, Lehdonvirta, Musk, Karpelès | 0.00 | | no evidence either way; rank about 397,125 of 7.6 M |
| 28–29 | Dave Kleiman; Ross Ulbricht | −0.30 | | 2014 conditional |
| 30 | Jack Dorsey | −0.52 | | second-hand activity pairs (0.3) |
| 31 | each self-claimant | −1.00 | | claimed but could not sign (0.1) |
| 32 | Craig Wright | −2.00 | | court finding (0.01) |

The precursor bonus is not reserved for famous names. The model gives Chaum's exact precursor-only score (log10 4.58) to each of the **15 remaining precursor slots**, whose authors include Stuart Haber, W. Scott Stornetta, Ralph Merkle, Ron Rivest, Adi Shamir, Cynthia Dwork, Moni Naor, Markus Jakobsson, Ari Juels and Stefan Brands. Nobody has publicly proposed any of them, so they count toward P(none) but do not appear in the table ([input file](../analysis/results/fusion/named_candidates.json); [script](../analysis/scripts/217_named_rank.py)). By the model's own arithmetic those 15 slots together hold about 3.5 %, more than the five named leaders combined. A ranking that puts Back above Merkle by a factor of 2 rests on very little.

### What happens when PI moves

| Setting | Leading order (log10 LR) | P(none) | Best posterior |
|---|---|---|---|
| PI 0 (no precursor assumption) | Back 2.14 (rank 79 of 7.6 M), Dorian 1.41, Dillinger 1.32, McCaleb 0.93, May 0.88, Zimmermann 0.79, Szabo 0.68, Le Roux 0.67, Cohen 0.65 … Finney 0.11, Dai 0.10, Chaum 0 | 0.484 | 8.7 × 10⁻⁶ |
| PI 0.05 | Back 4.32, Dai 4.08, Szabo 4.04, Chaum 3.98, Finney 3.73, Dorian 1.41 | 0.478 | 0.13 % |
| **PI 0.2 (main)** | **Back 4.92, Dai 4.68, Szabo 4.64, Chaum 4.58, Finney 4.34** | **0.460** | **0.50 %** |
| PI 0.5 | Back 5.32, Dai 5.08, Szabo 5.04, Chaum 4.98, Finney 4.74 | 0.429 | 1.17 % |
| EPS 10⁻⁶ / 10⁻⁴ | Dorian 0.41 (14th) / 2.41 (6th); others unchanged | | |
| Q 0.5 (less disguise) | Back 5.18, Dai 4.80, Szabo 4.71, Finney 4.69, Chaum 4.58, Dillinger 1.70 | 0.447 | 0.89 % |
| Q 0.95 (more disguise) | Back 4.70, Dai 4.61, Szabo 4.60, Chaum 4.58, Finney 3.92 | 0.467 | 0.30 % |
| PI 0, Q 0.5 | Back 2.40, Dillinger 1.70, Dorian 1.41, Zimmermann 1.05, McCaleb 0.93 | 0.472 | 1.5 × 10⁻⁵ |

Sources: the per-setting result files in [analysis/results/fusion/](../analysis/results/fusion/), e.g. [named_rank_pi0.json](../analysis/results/fusion/named_rank_pi0.json).

The table says three things.

**The PI assumption, not data, builds the top five.** At PI 0, Back still leads, but the next four names are Dorian Nakamoto, Ray Dillinger, Jed McCaleb and Tim May. Finney, Dai and Chaum sink to near zero. Within the five, the order rests on small data items:
- Back: proof-of-work topics in the project's data, and his prose;
- Dai: a code score of 1.2;
- Szabo: a prose score of 1.14;
- Finney: a prose score of 5.69, cut by his race alibi.

That order shifts when the disguise parameter shifts: at Q 0.5, Finney passes Chaum. **Back's lead over Dai is a factor of 1.7.** This is the same intuition that drives most published candidate lists, written down as a number.

**Even the strongest lead is weak.** Without PI, Back's evidence is about 140 times stronger than no evidence, against roughly 7.6 million needed for even odds. No named public candidate reaches the 78 identities that the project's own screens rank highest; the best of those scores 3.18, on an address channel.

**No setting identifies anyone.** The best posterior anywhere is 1.17 %, at PI 0.5. P(none) stays between 0.43 and 0.48 against a prior of 0.5. Roughly half of all probability sits with identities in the data that no one has ever proposed.

### Satoshi's private toolkit appears in none of the six code bases

The box also tested the six candidates whose pre-2009 code is public. First it scanned for items found only in Satoshi's code: CRITICAL_BLOCK, the loop and BEGIN/END macros, PAIRTYPE, IMPLEMENT_SERIALIZE/READWRITE, CDataStream/CAutoFile, strprintf, HexStr/ParseHex, OutputDebugStringF and the `for (bool fOnce…)` lock idiom ([toolkit result](../analysis/results/code_views/candidate_toolkit.json)). Then it ran a structural code-style comparison that ignores layout and names. That comparison placed each code base among 8,667 early GitHub programs by similarity to Bitcoin v0.1 ([log](../analysis/results/code_views/logs/cv_named.log); [no-library log](../analysis/results/code_views/logs/cv_named_nolib.log)). On calibration, a held-out author's other program ranks first 11.8 % of the time and in the top 1 % 33.8 % of the time; the median rank is 469.

| Code base (author, year) | Satoshi toolkit items | Rank of 8,668 (robust) | Rank (no library names) |
|---|---|---|---|
| Bitcoin v0.1.0 (positive control) | 12 of 12 | — | — |
| Crypto++ 5.5.2 (Dai, 2007) | none | 96 | 144 |
| E4M 2.02 (Le Roux, 2000) | none | 362 | 331 |
| Crypto Kong (Donald, 1997–2001) | none | 2,025 | 1,704 |
| hashcash 1.22 (Back, 2006) | none | 3,002 | 2,525 |
| RPOW 1.2.0 (Finney, 2004–05) | none | 3,192 | 4,164 |
| Mixmaster 3.0 (Sassaman maintainer, Möller core, 2008) | none | 3,803 | 5,076 |
| Unrelated controls: wxFormBuilder, MUTE, Gnucleus | — | 5, 10, 44 | 14, 8, 14 |

Three unrelated Windows C++ projects outrank every candidate. Crypto++'s rank of 96 therefore reflects the C++ genre, not authorship. **Absence of the toolkit is neutral**, because Satoshi could have written fresh code for Bitcoin. Presence would have been hard evidence, and no one has it.

## The 2011 patent theory shrinks to a stock phrase and a date

Adam Penenberg's Fast Company column of 11 October 2011 linked three Infineon engineers to Bitcoin. It was written as a rebuttal to the New Yorker's candidates, and Penenberg himself wrote that "the point of this column isn't to claim we found Satoshi Nakamoto" ([Fast Company, Wayback 2012](http://web.archive.org/web/20120829001406/http://www.fastcompany.com:80/1785445/bitcoin-crypto-currency-mystery-reopened)). His hard links reduce to two: a phrase and a date. His soft links were:
- a "Finnish provider" for bitcoin.org;
- King's "very clean" writing;
- odd Google anchor text.

The application is **US 2010/0042841 A1, "Updating and Distributing Encryption Keys"**:
- filed **15 August 2008** and unpublished until **18 February 2010**;
- abandoned in 2013;
- inventors printed as Neal King (Munich), Vladimir Oksman (Morganville, NJ) and Charles Bry (Unterhaching) ([patent PDF](https://patentimages.storage.googleapis.com/25/5e/71/0afa42f536496a/US20100042841A1.pdf));
- assigned by all three to **Infineon Technologies AG with signing dates between 25 August and 5 September 2008**, then passed down the Infineon, Lantiq and Intel chain ([Google Patents legal events](https://patents.google.com/patent/US20100042841A1/en)).

Its subject is key refresh for a home network run by a security controller, using a password-authenticated key exchange. That matches the G.hn standards work the same team filed on in 2008. The text never uses "peer", "timestamp", "proof-of-work", "double", "coin", "payment" or "electronic cash".

### The phrase is not the same phrase, and Satoshi had it first

Paragraph [0038] of the patent says two hash functions produce "fixed-size strings that are **computationally impractical to reverse-map**". That is a statement about preimage resistance ([Google Patents full text](https://patents.google.com/patent/US20100042841A1/en)). The whitepaper says "Transactions that are **computationally impractical to reverse** would protect sellers from fraud". That is a statement about payment finality ([bitcoin.pdf](https://bitcoin.org/bitcoin.pdf)).

The whitepaper sentence already stands in Satoshi's **draft dated 3 October 2008** ([gwern draft PDF](https://gwern.net/doc/bitcoin/20081003-nakamoto-bitcoindraft.pdf)), sixteen months before the patent was published. Satoshi therefore could not have copied it from a public patent. Common authorship, private access to the filing, or independent use of stock wording are the only routes, and the base rate favours the last. The two texts share no six-word sequence. They share only two five-word ones, one of which is "it should be noted that".

In the project's 1.51-billion-word store of pre-November-2008 forum and list prose (267,740 author-eras), "computationally impractical" appears for just **3 authors**, against **128** for "computationally infeasible" ([phrase_rate.json](../analysis/results/hypothesis/phrase_rate.json)). Satoshi's own 80,000 words of posts and emails never use it outside the whitepaper. Forum prose is the wrong reference class, though. Google Books shows the phrase in technical books since 1970, at about **one seventh the frequency of "infeasible"** ([Ngram](https://books.google.com/ngrams/graph?content=computationally+impractical%2Ccomputationally+infeasible%2Ccomputationally+impractical+to&year_start=1970&year_end=2019&corpus=en&smoothing=0)). A 1998 coderpunks post uses it as well. Penenberg's own Google search returned 26 hits. The model credits the phrase with a raw ratio of 2.0, damped to 1.2.

### The date survives; the Finnish link does not

bitcoin.org was created on **18 August 2008 at 13:19:55**, three days after the filing. The registrant of record was **AnonymousSpeech LLC, Tokyo**, according to a July 2009 WHOIS capture ([Wayback who.is 2009](http://web.archive.org/web/20090712063441/http://www.who.is:80/whois/bitcoin.org)). Satoshi's first known email, to Adam Back, followed on 20 August. The model counts the timing coincidence at a ratio of 3.

Penenberg's "Finnish provider, based in Helsinki" is Louhi Net Oy. It first appears in a record last updated **18 May 2011** ([Wayback who.is 2012](http://web.archive.org/web/20120213055649/http://who.is:80/whois/bitcoin.org)), after Satoshi had handed the domain to Martti Malmi and others ([bitcoin.org about](https://bitcoin.org/en/about-us)). Penenberg read the post-handover record. The alleged 2007 Finland trip by Bry, which is unverified, has nothing to attach to.

### The "all three denied" story is wrong too

Bry and King denied the claim in writing. Bry: "I am not Satoshi Nakamoto, nor am I associated with him or with Bitcoin in any way". King called Nakamoto's algorithm "a solution in search of a problem". Under the project rule these are description only. The terse "Wrong person" attributed to Oksman came from a **different man of the same name**, as Fast Company's correction of **22 May 2013** states ([Fast Company, Wayback 2014](http://web.archive.org/web/20140104140941/http://www.fastcompany.com/1785445/bitcoin-crypto-currency-mystery-reopened)). Wikipedia still says all three "explicitly denied" ([Wikipedia rev. 18 Nov 2026](https://en.wikipedia.org/w/index.php?title=Satoshi_Nakamoto&oldid=1386392478)). The inventor Oksman has no first-person statement on record.

### Later commentary and whereabouts add nothing

Juola & Associates' stylometry rated King the closest match in a 2013–14 lineup, using his Amazon reviews. The analyst stressed that it was impossible to be sure, and the result is description only ([Forbes 2014](http://web.archive.org/web/20140315103835/http://www.forbes.com:80/sites/matthewherper/2014/03/10/data-analysis-says-newsweek-named-the-wrong-man-as-bitcoins-creator/)). The Sunday Times' crypto contacts concluded the patents "would have no place in bitcoin" ([gwern PDF](https://gwern.net/doc/bitcoin/2014-smithset.pdf)).

None of the three has a public record of digital cash, cypherpunk activity, Windows C++ application work or pre-2009 public code, though corporate engineers often leave no public code. The only dated whereabouts in the Satoshi window both belong to Oksman:
- a regulatory filing executed in Morganville on 14 April 2010 ([CPUC filing](https://docs.cpuc.ca.gov/efile/MOTION/116348.pdf));
- a scheduled 12:45 CEST talk at an ETSI workshop in France on 5 April 2011 ([ETSI agenda](https://docbox.etsi.org/Workshop/2011/201104_SMARTGRIDS/SmartGrids_AGENDA.pdf)).

Neither falls near any Satoshi activity, so both tests are null.

The theory has been static since 2011 and was not revived in 2024–2026. At **log10 0.56 for "one of them"**, the trio sits 14th, barely above the seven million identities with no evidence. The one cheap test left is a count of the phrase in bulk pre-2008 USPTO text, which the box does not yet hold.

## Mochizuki and Le Roux offer capability with no Bitcoin trace

### Nelson's case never went past genius and good English

Ted Nelson posted "I Think I Know Who Satoshi Is" on **17 May 2013**. The Register summarised his case in three legs ([The Register](https://www.theregister.com/2013/05/19/ted_nelson_thinks_hes_outed_bitcoins_nakamoto/)):
- Shinichi Mochizuki was smart enough to have conceived Bitcoin;
- he publishes without conventional peer review and walks away;
- a Princeton salutatorian writes "damn fine English".

Nelson conceded "I cannot say QED". He told Quartz he worked "as fast as possible, hoping to be first" and never contacted Mochizuki ([Quartz via Wayback](http://web.archive.org/web/20260928025215/https://qz.com/86255/the-mysterious-creator-of-bitcoin-could-be-japanese-mathematician-shinichi-mochizuki-says-the-inventor-of-hypertext)). In a 2020 Forbes interview he added nothing new: "I have no further information, but the logic in that piece is still perfectly good" ([Forbes 2020 via Wayback](http://web.archive.org/web/20240727233447/https://www.forbes.com/sites/benjaminpirus/2020/05/30/internet-pioneer-argues-bitcoin-creator-satoshi-nakamoto-is-this-obscure-mathematician/)). Every leg is about character or style, so under the project rule it carries no weight in either direction. The often-repeated denial reported by "The Age, July 2013" has no traceable source ([Cointelegraph](https://cointelegraph.com/news/from-dorian-nakamoto-to-elon-musk-the-incomplete-list-of-people-speculated-to-be-satoshi-nakamoto)).

The hard record is empty rather than exculpatory:
- **Code.** Mochizuki's CV lists only mathematics posts ([CV](http://www.kurims.kyoto-u.ac.jp/~motizuki/Curriculum%20Vitae.pdf)). His first documented contact with code is a **2026 Lean formalisation of his IUT theory**, written by his RIMS group and described as "skeletal" ([slides](http://www.kurims.kyoto-u.ac.jp/~motizuki/Formalization%20of%20IUT%20(2026-04).pdf)).
- **Whereabouts.** His only exact-time public appearance in the Satoshi window is a lecture on **Friday 29 October 2010, 10:00–11:00 JST in RIMS Room 420**, which is 01:00–02:00 UTC ([MSJ programme](https://www.mathsoc.jp/meeting/msjsi10/JointMSJ-RIMSprogram20101027.pdf)). Satoshi's nearest activity was on 25 October at 17:27 UTC, followed by silence until after 8 November. The test is null.

Nothing has linked him to Bitcoin since. He scores **0.00, tied at about rank 397,125 of 7.6 million**: not cleared, just untouched by any evidence.

### Le Roux's strongest artefact turned out to be Hal Finney's key

The Le Roux theory began with a footnote. On 9 May 2019 a redacted copy of Craig Wright's sealed protective-order motion in *Kleiman v Wright* left visible a footnote linking Le Roux's Wikipedia page and a "super-snitch" article. In context, the footnote supports Wright's claim that software he built helped US officials "apprehend" criminals who "are in prison" ([Doc 187, CourtListener](https://storage.courtlistener.com/recap/gov.uscourts.flsd.521536/gov.uscourts.flsd.521536.187.0.pdf)). It cites Le Roux as a **target**, not as Satoshi. The source is a man whose documents the UK High Court found forged.

Evan Ratliff's Wired piece of 16 July 2019 then built the fullest case. It listed:
- E4M, an open-source encryption program Le Roux announced on a cryptography list in 1999;
- his C++ and networking skills;
- hearsay that his Manila programmers discussed "online currency" in 2007–08;
- a Congolese diplomatic passport issued in August 2008 as "Paul **Solotshi** Calder Le Roux".

Ratliff took the case apart in the same piece. His eyewitness source said a Congolese official picked "Solotshi". His book manuscript said: "As far as I could tell, there wasn't" any connection. And he listed the missing hard links ([Wired 2019](https://www.wired.com/story/was-bitcoin-created-by-this-international-drug-dealer-maybe/)): "no document tying Le Roux's email to the bitcoin forum", no GMX or Vistomail use, "no Satoshi IP address that pointed to Le Roux's Manila headquarters", and no storefront accepting bitcoin. In 2024 he said the piece is "about the siren song of confirmation bias" ([X @ev_rat](https://x.com/ev_rat/status/1858603317808468413)).

Greg Maxwell's informal code comparison, quoted in the same article, found nothing that ruled out one author and no similarity that would not hold for "many other authors". He added that a shared author's style would have "changed a lot (either due to time or intentionally hiding them)". The project's check of the signed E4M source settles the layout question. **E4M 2.02 is C plus x86 assembly with no C++ files, built with Visual C++ 5.0, and its layout was produced by GNU Indent v1.2.** Formatting comparisons therefore measure a tool, not a hand. The zip carries a PGP signature made **5 October 2000 at 04:16:17 UTC** by key 0xD9CACE0AE7959B99. Its fingerprint matches the one published on e4m.net in 2000 ([e4m202s.zip](https://raw.githubusercontent.com/DrWhax/truecrypt-archive/master/e4m202s.zip); [e4m.net, Wayback 2000](http://web.archive.org/web/20000619021040/http://www.e4m.net:80/download.html)). That is hard proof that **Le Roux wrote E4M**, and it is the source of his knowledge score of 8.4. It is not evidence about Bitcoin. The box found none of Satoshi's toolkit in E4M and a style rank (362) inside the C++ genre band.

The most dramatic later item cuts the other way. On 13 December 2022 Martin Shkreli circulated a valid signed message: "This Transaction was made by Paul Leroux to Hal Finney on January 12, 2009". The signing address is **Finney's**, the recipient of the first Satoshi transaction, not a Satoshi address. The signed-message format first appeared in a Bitcoin commit of **27 September 2011** ([johnzweng gist](https://gist.github.com/johnzweng/09aa944d9379607ce2442c8199034b59)). Pieter Wuille and Greg Maxwell noted that it proves only that someone held Finney's key long after 2009 ([news.bitcoin.com](https://news.bitcoin.com/another-mysterious-person-signs-a-2009-btc-address-message-shared-by-martin-shkreli-mentions-convicted-felon-paul-le-roux/)). Le Roux had been in US custody since 26 September 2012.

His court record contains no Bitcoin claim:
- At a March 2016 hearing he said "I worked as a programmer for many years", admitted writing E4M and denied TrueCrypt ([Atavist ch. 7](http://web.archive.org/web/20160603091240/https://mastermind.atavist.com/the-next-big-deal)).
- The only bitcoin mention across his cases is his 2020 sentencing letter, which plans "a business selling and hosting bitcoin miners". Neither the government nor the defence mentioned Bitcoin ([Wired 2020](https://www.wired.com/story/coder-turned-kingpin-paul-le-roux-gets-his-comeuppance/)).
- The Second Circuit's 2022 opinion contains no bitcoin or software terms ([govinfo](https://www.govinfo.gov/content/pkg/USCOURTS-ca2-20-03410/pdf/USCOURTS-ca2-20-03410-0.pdf)).

His operations through 2009–2010 are documented around Manila, Somalia and Israel, but almost none of the records place him personally at a known place and time. A US official's account, reported by Ratliff, puts him at sea for a killing in 2010. No exact date is public, so no clock-time collision test with a Satoshi post is possible ([Atavist ch. 7](http://web.archive.org/web/20160603091240/https://mastermind.atavist.com/the-next-big-deal)). A September 2026 viral post re-circulated the passport and added nothing new ([CryptoTimes](https://www.cryptotimes.io/2026/09/28/is-paul-le-roux-really-satoshi-nakamoto-what-the-record-actually-shows/)). His custody from September 2012 earns the 2014 conditional factor, and he ends at **log10 0.67, eleventh**.

## Finding Satoshi's pair escapes Finney's race alibi and gains nothing else

*Finding Satoshi* was directed by Tucker Tooley and Matthew Miele, with investigators William Cohan and Tyler Maroney, and released on **22 April 2026**. It argues that Hal Finney wrote Bitcoin's code and Len Sassaman wrote its prose ([The Block](https://www.theblock.co/post/398423/finding-satoshi-documentary-makes-case-hal-finney-len-sassaman-bitcoins-co-creators)). Its evidence, all description under the project rule:

- **Alyssa Blackburn's activity profile.** Satoshi was mostly active between 06:00 and 22:00 Pacific time. Of six candidates, only Finney and Sassaman "fit". Her method, thresholds and code are unpublished ([Decrypt](https://decrypt.co/365075/finding-satoshi-makes-the-case-for-hal-finney-len-sassaman-as-bitcoin-co-creators)).
- **Will Price's testimony.** Finney made no PGP commits from 31 October 2008 to early January 2009, and his weekly reports described C++ work on Windows. This cannot be verified without PGP Corp.'s internal records.
- **Jon Callas** reads Finney's "Why would I deny Satoshi if I were Satoshi?" as a yes.
- **Fran Finney** believes Hal "did help build it" but did not write the whitepaper.
- **Meredith Patterson** says Sassaman would "absolutely" have helped secretly.
- **Bram Cohen** recalls Sassaman's long-lived pseudonymous handles on the cypherpunks list ([Tapon](https://ftapon.substack.com/p/the-finding-satoshi-documentary-is)).

Critics attacked the logic, not just the conclusion:
- **Adam Back** called it "self-contradictory": the film places Sassaman in Belgium from 2004 to 2011 yet credits him with the whitepaper ([CoinMarketCap](https://coinmarketcap.com/academy/article/adam-back-calls-finding-satoshi-documentary-theory-contradictory)).
- **EventHorizonIQ** pointed out that the film rules Back out on Central European hours although Sassaman lived in the same time zone ([EventHorizonIQ](https://eventhorizoniq.substack.com/p/finding-satoshi-says-the-answer-is)).
- **Protos** found "effectively zero new insight" ([Protos](https://protos.com/are-we-done-finding-satoshi/)).
- **Kurt Wuckert Jr.** called the claim unfalsifiable by design ([Wuckert](https://kurtwuckertjr.com/post/finding-satoshi-not-even-a-fresh-guess)).
- **Cohan** conceded "pure speculation because we never met either individual" ([Bankless](https://www.bankless.com/podcast/finding-satoshi-how-a-private-investigator-solved-the-mystery-of-bitcoins-creator)).

The film won endorsements, and Robin Hanson changed his view on 17 May 2026 ([Overcoming Bias](https://www.overcomingbias.com/2014/03/conspiracy-theory-up-close-personal.html)). It produced no sequel and no new evidence, and Polymarket's market on whom it would name resolved "Other" ([Polymarket](https://polymarket.com/event/who-will-the-finding-satoshi-documentary-identify-as-satoshi)).

### Finney: the hardest alibi in the field, and a Windows toolchain that matches

Finney ran the **Santa Barbara Chardonnay 10-Miler on Saturday 18 April 2009**. The race started at 08:00 PDT, and he wore bib 591 and finished in 1:17:40. Satoshi sent an email at 09:16 PDT, two minutes before Finney crossed the line ([Lopp](https://blog.lopp.net/hal-finney-was-not-satoshi-nakamoto/); [USATF SoCal archive](https://archive.scausatf.org/roadrunning/results.htm)). A Satoshi coin send fell between block 11,407 (08:28:18 PDT) and block 11,408 (08:55:19 PDT), per the project's block data ([Finney deep dive](../research/hal_finney_deep_dive.md)). Version 0.1 had no RPC interface for scripting. The model counts this as **LR 0.1, valid only if Finney operated Satoshi alone**.

The private emails point the same way without proving anything. Satoshi's January 2009 messages to Finney describe:
- a Satoshi node that "can't receive incoming connections from where I am";
- Satoshi watching Finney's reachable node;
- Satoshi offering both MSVC and MinGW builds;
- Finney unable to run the MSVC debug build ([WSJ PDF](https://online.wsj.com/public/resources/documents/finneynakamotoemails.pdf)).

The "+0800" header in the CoinDesk-published set, once read as a clue, is the time zone of AnonymousSpeech's mail relay. A constant 37-minute clock skew between that relay and finney.org explains why Finney appeared to receive mail before it was sent ([CoinDesk 2020](https://www.coindesk.com/markets/2020/11/26/previously-unpublished-emails-of-satoshi-nakamoto-present-a-new-puzzle)).

One hard datum favours Finney's capability. His 2005 Windows RPOW client was built with **MinGW GCC and OpenSSL**, the same toolchain family as Satoshi's v0.1.0 binary (GCC 3.4.5) ([RPOW release](https://github.com/NakamotoInstitute/RPOW/releases/tag/v1.2.0)). His known code remains C, and the box found none of Satoshi's toolkit in it.

Andy Greenberg's 2014 "neighbour" theory, that Finney lived in Temple City a few blocks from Dorian Nakamoto, is geographic coincidence. Greenberg dropped it after seeing Finney's emails and wallet ([Forbes 2014](https://www.forbes.com/sites/andygreenberg/2014/03/25/satoshi-nakamotos-neighbor-the-bitcoin-ghostwriter-who-wasnt/)). Finney scores **4.34 (0.13 %)**. Almost all of it is the RPOW precursor term, and it falls to 0.11 at PI 0.

### Sassaman: a real Windows release pipeline, no C++, and a pause that proves little

Sassaman maintained Mixmaster from 2001 to its 3.0 release on 3 March 2008. Ulf Möller wrote the 2.9 core, and Sassaman's personal key 0x4A0A81495DE480FC certified the release keys ([keyserver](https://keyserver.ubuntu.com/pks/lookup?search=0x4A0A81495DE480FC&op=vindex)). The 3.0 tree ships a Visual Studio .NET 2003 solution and a Win32 build note carrying his own September 2007 addendum ([mixmaster-3.0.tar.gz](https://sourceforge.net/projects/mixmaster/files/Mixmaster/3.0/mixmaster-3.0.tar.gz/download)). That is real Windows-toolchain exposure, contrary to the "never used Windows" line. Still, no C++ by him is public, and no Satoshi-era artefact bears his key.

His best-timed appearance is **Black Hat USA, 28 July 2010, 16:45–18:00 PDT** (23:45–01:00 UTC) ([archived schedule](https://web.archive.org/web/20101230075224/http://www.blackhat.com/html/bh-us-10/bh-us-10-schedule.html)). Satoshi went quiet from 21:23 to 01:16 UTC, bracketing the talk ([msg6273](https://bitcointalk.org/index.php?topic=604.msg6273#msg6273); [msg6301](https://bitcointalk.org/index.php?topic=587.msg6301#msg6301)). Gaps like that occur on about 37 % of Satoshi's active days in mid-2010, so the ratio is at most about 2.7. Two days later a photo of him at Berkeley carries a camera time of 18:01, and Satoshi posted 32 minutes before and 31 minutes after it ([Commons photo](https://commons.wikimedia.org/wiki/File:Len_Sassaman_-_Open_Science_Summit_2010.jpg); [msg6751](https://bitcointalk.org/index.php?topic=648.msg6751#msg6751); [msg6760](https://bitcointalk.org/index.php?topic=651.msg6760#msg6760)). That is compatible with a laptop and is neither an alibi nor support.

His December 2010 tweet that Bitcoin was "bunk" ([X](https://x.com/lensassaman/status/12213554224562176)) is description only. He died on 3 July 2011, which earns the 2014 conditional factor, and he scores **0.00**.

### The pair

A two-person Satoshi absorbs the race alibi because Sassaman could have been at the keyboard on 18 April 2009. That carries a concrete prediction: someone other than Finney operated Satoshi's machine and mailbox between 08:28 and 09:16 PDT. The film offers nothing that places Sassaman there. The model does not score pairs. A pair starts from a vastly smaller prior, because there are M² possible pairs, and it carries no positive evidence beyond what each member brings ([box tests note](../research_notes/Historical%20Satoshi%20candidates%20ranked/box_tests_and_ranking.md)).

## Back, Dai, Szabo and Chaum lead on their papers, not their traces

### Adam Back

**Adam Back** became 2026's headline suspect when the New York Times published John Carreyrou and Dylan Freedman's investigation on **8 April 2026**. They reported an 18-month study that filtered 620 cryptography-list writers down to one ([NYT](https://www.nytimes.com/2026/04/08/business/bitcoin-satoshi-nakamoto-identity-adam-back.html)). Nearly every item is controllable:
- 1997–99 "blueprint" posts;
- a funnel of spellings, two-space sentences and hyphenation, with 67 of 325 hyphenation errors shared;
- rare terms such as "burning the money";
- his silence on the Cryptography list from late 2008 to 2011;
- joining bitcointalk on the day of Lerner's Patoshi analysis;
- a body-language "slip" ([itemisation](https://whowrotebitcoin.com/nyt-response)).

Back denied it, and critics called the funnel circular because its filters were chosen from Back–Satoshi overlaps.

The decisive material is withheld. Back's COPA exhibit AB1 holds his August 2008 exchange with Satoshi. Satoshi's first email is timed 17:30:39 UTC on 20 August, while Back's witness statement quotes "19:38", consistent with a UTC+2 display plus relay delay ([Back WS1](https://bitcoindefense.org/assets/documents/First-Witness-Statement-of-Dr-Adam-Back.pdf); [AB1](https://s3.documentcloud.org/documents/24439625/adam-back-exhibit-ab1-1.pdf)). Releasing the full Received headers would test the NYT's "self-staged" reading. Back has declined.

His 2011 hashcash 1.23 tarball shows him writing C on Ubuntu Linux and accepting a MinGW Windows patch during Satoshi's window ([hashcash.org](http://www.hashcash.org/source/)). That is capability, not identity.

He leads at **4.92 (0.50 %)**. He is also the only name whose lead survives PI 0 (2.14, rank 79), on the strength of proof-of-work topics in his own writing. A Polymarket contract on his confirmation by year-end traded at 6 % ([Bitcoin.com](https://news.bitcoin.com/todd-back-sassaman-and-finney-named-satoshi-in-3-investigations-that-found-no-proof/)).

### Wei Dai

**Wei Dai** has no single originating investigation; he is a perennial list entry as b-money's author. His hard record is the most entangled with Satoshi's:
- private emails in August 2008 and January 2009;
- Crypto++ code inside Bitcoin from v0.3.6;
- a Crypto++ 5.6.1 release uploaded on **9 August 2010 at 21:33 UTC**, about 1.6 hours after Satoshi shipped a Crypto++ SHA-256 workaround ([SourceForge 5.6.1](https://sourceforge.net/projects/cryptopp/files/cryptopp/5.6.1/); [bitcointalk 765](https://bitcointalk.org/index.php?topic=765.msg8402#msg8402)).

The fix had been public since 29 June and the release was weeks in preparation, so the coincidence cuts both ways. His 106 Crypto++ commits from November 2008 to April 2011 never collide impossibly with a Satoshi action; the closest gap is 4.3 minutes ([GitHub history](https://github.com/weidai11/cryptopp/commits/master)). He scores 4.68 at the main setting and 0.10 without PI.

### Nick Szabo and David Chaum

**Nick Szabo**'s candidacy rests on bit gold and stylometry:
- Skye Grey's 2013 blog ([LikeInAMirror](https://likeinamirror.wordpress.com/2013/12/01/satoshi-nakamoto-is-probably-nick-szabo/)).
- Aston University's 2014 student exercise. Its supervisor admitted "If Szabo hadn't been in our list… we wouldn't have claimed that any matched" ([CoinDesk](https://www.coindesk.com/markets/2014/04/16/linguistic-researchers-name-nick-szabo-as-author-of-bitcoin-whitepaper)).
- A 2026 Bitcoin Institute reanalysis, in which Szabo ranks best of five named candidates yet **594 unnamed authors score closer** ([Bitcoin Institute](https://bitcoin-institute.pages.dev/participants/nick-szabo/)).

He has no public code and no documented contact with Satoshi. He scores 4.64, or 0.68 without PI.

**David Chaum** was proposed in CoinMarketCap's 2023 "Satoshi Files", which itself calls the evidence circumstantial ([CMC](https://coinmarketcap.com/academy/article/satoshi-files-david-chaum)). His 4.58 is the precursor term alone and drops to exactly 0 at PI 0.

### Wright alone is ruled out by hard evidence

Craig Wright, named by Wired and Gizmodo in December 2015, made his "Big Reveal" on 2 May 2016. He is the only candidate whose case was tried. In *COPA v Wright* the High Court found:
- his private signing sessions unreliable, a point Wright's own expert conceded;
- his claimed 69-computer mining operation, with AU$11,000 a month in electricity, "a further invention". His own 2008–09 electricity bills show a few hundred Australian dollars per billing period ([COPA v Wright [2024] EWHC 1198 (Ch)](https://caselaw.nationalarchives.gov.uk/ewhc/ch/2024/1198)).

In Florida, Magistrate Reinhart found "substantial credible evidence that documents produced by Dr. Wright … are fraudulent" ([WizSec](https://blog.wizsec.jp/2019/08/kleiman-v-wright-part-5.html)). In May 2020, **145 addresses Wright had claimed signed a message calling him "a liar and a fraud"** ([CoinDesk](https://www.coindesk.com/policy/2020/05/25/craig-wright-called-fraud-in-message-signed-with-bitcoin-addresses-he-claims-to-own)). Contempt findings, a suspended sentence and a civil restraint order followed in 2024–25 ([Stevens & Bolton](https://www.stevens-bolton.com/site/insights/articles/dr-craig-wright-in-the-courts)). He sits last at **−2.00**.

### Dave Kleiman

Dave Kleiman entered the story only through Wright's leaked documents ([COPA judgment](https://caselaw.nationalarchives.gov.uk/ewhc/ch/2024/1198)). Trial testimony puts him in hospital almost continuously from about late September 2010 to March 2013. Testimony also says he controlled his computers remotely from hospital, so the stay is not an alibi ([European Business Review](https://www.europeanbusinessreview.com/kleiman-v-wright-trial-day-12-was-david-kleiman-physically-capable-of-mining-bitcoin/)). His 2013 death earns the 2014 conditional factor (−0.30).

### James A. Donald, Peter Todd and Dorian Nakamoto

**James A. Donald** was Benjamin Wallace's lead suspect in *The Mysterious Mr. Nakamoto* (2025). Wallace's case had three parts:
- rare words ("hosed", "fencible");
- the richest e-cash vocabulary on the 2006–09 Cryptography list;
- Crypto Kong, a 1997–2001 Windows C++ elliptic-curve program ([NYMag excerpt](https://nymag.com/intelligencer/article/bitcoin-satoshi-nakamoto-benjamin-wallace-book-excerpt.html); [Crypto Kong source, Wayback](https://web.archive.org/web/20160322204943/http://echeque.com/Kong/KongToolsSrc.zip)).

Crypto Kong is the closest *platform* match in the field. It contains none of Satoshi's toolkit, and its style rank is 2,025. Donald also exchanged ten public posts with Satoshi in the whitepaper thread in November 2008 ([metzdowd](https://www.metzdowd.com/pipermail/cryptography/2008-November/date.html)). Wallace ended unconvinced. Donald scores 0.39.

**Peter Todd** was HBO's *Money Electric* suspect in October 2024 ([Wikipedia](https://en.wikipedia.org/wiki/Money_Electric:_The_Bitcoin_Mystery)). HBO read his 10 December 2010 reply to a Satoshi post as Satoshi slipping into a personal account ([bitcointalk 2181](https://bitcointalk.org/index.php?topic=2181.0); [Forklog](https://forklog.com/en/peter-todd-denies-being-bitcoins-creator-amidst-hbo-documentary-claims/)). The new hard finding is that Todd did write C in 2008: embedded firmware and Python, in public GitHub repositories, with pushes that never coincide with Satoshi activity ([GitHub API](https://api.github.com/users/petertodd/repos?sort=created&direction=asc&type=owner)). He scores 0.00.

**Dorian Nakamoto**, named by Newsweek in 2014 on the strength of his name ([Wikipedia](https://en.wikipedia.org/w/index.php?title=Satoshi_Nakamoto&oldid=1386392478)), lived in Temple City ([Forbes 2014](https://www.forbes.com/sites/andygreenberg/2014/03/25/satoshi-nakamotos-neighbor-the-bitcoin-ghostwriter-who-wasnt/)). That is the same metro area as Satoshi's only known non-Tor IP trace, a Los Angeles-aggregated DSL address logged on 10 January 2009 ([Lopp](https://blog.lopp.net/hal-finney-was-not-satoshi-nakamoto/)). The trace is a weak identifier, and the model does not use it. His score is entirely the real-name item: **1.41 at EPS 10⁻⁵**, ranging from 0.41 to 2.41 as EPS moves a factor of ten either way.

### Zimmermann and Cohen

**Phil Zimmermann** has never been seriously proposed in his own right. His three timed talks, in Cambridge on 30 April 2009 and Hoboken on 24 March 2010 among them, never collide with Satoshi activity ([talks.cam](http://talks.cam.ac.uk/talk/index/18275); [WiSec 2010](https://www.sigsac.org/wisec/WiSec2010/program.html)). He scores 0.79.

**Bram Cohen** was proposed by Mark Essien in 2018 on profile grounds ([Genbeta](https://www.genbeta.com/a-fondo/la-ultima-teoria-de-quien-es-satoshi-nakamoto-bram-cohen-el-creador-de-bittorrent)). He chaired CodeCon in San Francisco on the weekend of Finney's race, with no conflict, and scores 0.65.

## Two dozen other names add correspondents, celebrities and unsigned claims

The rest of the 2010–2026 field falls into five groups.

**Press picks of 2011.** Joshua Davis's New Yorker piece named **Michael Clear** and **Vili Lehdonvirta** on profile alone ([gwern copy](https://gwern.net/doc/bitcoin/2011-davis)).

**Satoshi's correspondents.** These people documented contact with Satoshi:
- **Gavin Andresen** received the alert key and Satoshi's last known email, dated 26 April 2011 ([Bitcoin Institute](https://bitcoin-institute.pages.dev/entries/aftermath/2011-04-26-satoshi-final-known-email/)).
- **Mike Hearn** exchanged emails from April 2009 to April 2011 ([plan99](https://plan99.net/~mike/satoshi-emails/thread1.html)).
- **Dustin Trammell** published his correspondence ([blog](https://blog.dustintrammell.com/i-am-not-satoshi/)).
- **Martti Malmi** released 120 pages of emails in 2024 ([Cointelegraph](https://cointelegraph.com/news/newly-released-satoshi-nakamoto-emails-treasure-trove-early-bitcoin-lore)).
- **Jed McCaleb** received replies from Satoshi in a July 2010 thread ([Nakamoto Institute](https://satoshi.nakamotoinstitute.org/posts/bitcointalk/threads/128/)).
- **Ray Dillinger** reviewed the pre-release code in November 2008 ([LinkedIn](https://www.linkedin.com/pulse/id-known-what-we-were-starting-ray-dillinger)).

The model treats correspondence as neutral, since an exchange can be a ruse. These archives are where header-level sock-puppet tests can still be run, as was done for James A. Donald.

**Celebrities and institutions:**
- **Jack Dorsey** was proposed in 2024–25. Jameson Lopp's dated pairs of Dorsey appearances against Satoshi posts are the only physical-conflict data in this group, though deBanked contests them ([Lopp](https://blog.lopp.net/jack-dorsey-is-not-satoshi-nakamoto/); [deBanked](https://debanked.com/2025/12/debunking-jameson-lopp-on-his-rebuttal-that-jack-dorsey-cant-be-satoshi-nakamoto/)).
- **Elon Musk** was proposed by a former SpaceX intern in 2017 ([Coinspeaker](https://www.coinspeaker.com/2017/11/27/elon-musk-creator-bitcoin-according-former-spacex-intern/)).
- **John Nash** was the subject of a Steemit campaign whose author later disowned it ([Steemit](https://steemit.com/bitcoin/@jokerpravis/why-there-is-so-much-talk-about-john-nash-s-possible-relationship-to-bitcoin)).
- **The NSA** theory rests on a 1996 bank-centred survey with no proof-of-work ([DSHR](https://blog.dshr.org/2023/09/the-bitcoin-lab-leak-theory.html)).
- **"Samsung-Toshiba-Nakamichi-Motorola"** is a meme that Musk tweeted in 2022 ([Cryptonomist](https://en.cryptonomist.ch/2022/03/09/elon-musk-reveals-identity-satoshi-nakamoto/)).

**Analyst picks:**
- **Isamu Kaneko**, Winny's author, was a defendant on appeal for most of the window and was acquitted in October 2009 ([Bitcoin Institute](https://bitcoin-institute.pages.dev/entries/analysis/2013-07-06-kaneko-isamu-satoshi-identity-hypothesis/)).
- **Ian Grigg** and **Tim May** surfaced in Michael Chon's 2017 stylometry ([TDS](https://medium.com/towards-data-science/stylometric-analysis-satoshi-nakamoto-294926cdf995)).
- **Mark Karpelès** is a rumour that he has denied ([Daily Beast](https://www.thedailybeast.com/exclusive-bitcoin-tycoon-mark-karpeles-denies-being-dread-pirate-roberts/)).
- **Gavin Wood** appeared only as a betting option.

**Ross Ulbricht**'s only link was a 2013 transaction-graph paper retracted once the "Satoshi" address proved to be Trammell's ([MIT TR](https://www.technologyreview.com/2013/11/26/175301/satoshi-eludes-detection-once-more/)). Jameson Lopp has never been proposed; he debunks others.

| Candidate | Proposed by, when | Hard material found | Model log10 LR |
|---|---|---|---|
| Ray Dillinger | ULC Legal stylometry, 24 Mar 2026 | Nov 2008 pre-release code review | 1.32 |
| Jed McCaleb | Vice, 22 May 2013 | in-thread replies, Jul 2010; eDonkey | 0.93 |
| Tim May | Chon, Dec 2017 | knowledge in the data | 0.88 |
| Isamu Kaneko | Japanese forums, c. 2013 | Winny; court status; died 2013 | 0.62 |
| Ian Grigg | Chon, Dec 2017 | 2005 triple-entry paper | 0.23 |
| Malmi, Andresen, Hearn, Trammell | 2013 forum thread; Vice 2013; 2017 posts; Ron & Shamir 2013 | two-party emails | 0.00 |
| Clear, Lehdonvirta | New Yorker, Oct 2011 | none | 0.00 |
| Musk, Karpelès | Medium 2017; forum rumour | none | 0.00 |
| Ross Ulbricht | Ron & Shamir, Nov 2013 (retracted) | custody from Oct 2013 | −0.30 |
| Jack Dorsey | Murray 2024–25; Sigel, Feb 2025 | Lopp's dated activity pairs (contested) | −0.52 |
| Wilson, Kua Maria, Guido, Khalid, Molt, Mollah | self-claims, 2016–2024 | no signature from any of them | −1.00 each |
| Nash; NSA; brand meme; Gavin Wood; "European collective" | Steemit; 2013–23 posts; meme; market | none | not scored |

**The self-claimants** all failed the one test that cannot be faked: none produced a signature from a Satoshi key ([Bitcoin.com, 2021](https://news.bitcoin.com/a-decade-of-self-professed-satoshi-nakamotos-where-are-these-claimants-now/); [DL News on Mollah](https://www.dlnews.com/articles/opinion/i-went-to-see-the-real-satoshi-nakamoto-in-london/)):
- **Phil Wilson** says all his evidence was purged and that he backdated a PGP key.
- **Bilal Khalid** says his proof was lost.
- **Stephen Mollah** said his key was split eight ways and moved no coins at his 2024 London event.

Wilson's story also depends on Wright being part of Satoshi, a premise the High Court rejected.

**The stylometry studies, 2013–2026, contradict one another.** They variously named Szabo, Finney, King, Grigg, May, Dillinger, Wright and Back ([Aston via CoinDesk](https://www.coindesk.com/markets/2014/04/16/linguistic-researchers-name-nick-szabo-as-author-of-bitcoin-whitepaper); [Chon](https://medium.com/towards-data-science/stylometric-analysis-satoshi-nakamoto-294926cdf995); [ULC Legal](https://www.ulclegal.com/en/satoshi-nakamoto-found-cypherpunk-bitcoin/); [DL News on the NYT](https://www.dlnews.com/articles/people-culture/ny-times-expose-adam-back-is-satoshi-long-list-suspects/)). That matches the Aston supervisor's warning that a closed lineup always produces a winner, and it is why the project counts style only through damped, disguise-aware channels. **The markets agree with the model that nobody is established:**
- Polymarket's $44.3 million HBO market resolved "Other/Multiple" ([Polymarket](https://polymarket.com/event/who-will-hbo-doc-identify-as-satoshi)).
- The *Finding Satoshi* market resolved "Other" ([Polymarket](https://polymarket.com/event/who-will-the-finding-satoshi-documentary-identify-as-satoshi)).
- "Identity proven by 31 Dec 2026" traded at **1.8 % Yes** in October 2026 ([CryptoSlate](https://cryptoslate.com/predictions/market/satoshis-identity-be-proven-by/)).

## Conclusion

Over fifteen years, hard evidence has worked only as a solvent. It dissolved claims: Wright's documents, the Finnish registrant, Oksman's borrowed denial, the Ulbricht address, Shkreli's Le Roux message signed with Finney's key. It has never attached a person to Bitcoin. What stands in for evidence in the public candidate list is the precursor intuition. Written down as PI, that intuition is enough to put Back, Dai, Szabo, Chaum and Finney at the top. It would put fifteen unproposed authors, Merkle and Rivest among them, level with Chaum. Without PI, the best named lead sits 79th among the project's identities. The two theories with the most momentum in 2026, the New York Times' Back and *Finding Satoshi*'s Finney-Sassaman pair, add nothing the model can weigh. Both rest on style, hours, testimony and inference about character.

The tests that could move the ranking are cheap, and most are withheld or simply undone:
- the full Received headers of Back's 2008 emails, which also bear on Dai;
- header-level sock-puppet comparisons on the Hearn, Trammell, Malmi and Dillinger archives;
- a count of "computationally impractical to reverse" in bulk pre-2008 patent text;
- Kaneko's appeal hearing dates;
- the exact date of Le Roux's 2010 killing at sea;
- above all, the one test no candidate or claimant has ever passed: a message signed with a key Satoshi demonstrably controlled.

Until one of those lands, the honest answer to "who is Satoshi?" is the model's P(none) of 0.46: a coin toss on whether he is in the data at all, and odds of about 1 in 200 on the best-supported named candidate.
