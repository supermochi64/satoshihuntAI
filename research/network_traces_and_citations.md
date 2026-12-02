# Network-level traces of Satoshi (2009–2011) and the provenance of the white-paper citations

*Prepared 2026-11-11 for the `satoshis` project. Labels follow `literature_review.md`:* **[verified]** *means checked against a primary source in this session (raw file, archived page, or source code).* **[secondary]** *means reported by more than one secondary source but not checked here.* **[unverified]** *means a single source, or a source that could not be fetched.* **[dubious]** *means contradicted by primary evidence.*

---

## TL;DR

**Task A: network traces**

1. The only surviving piece of the 2009 IRC bootstrap channel is the WHO list in **Hal Finney's own `debug.log` of 10 Jan 2009**. It shows three nodes in `#bitcoin` on **freenode** (not lfnet) **[verified]**:
   - Hal: `uCeSAaG6R9Qidrs`, which decodes to 207.71.226.132:8333.
   - The channel operator: `@u4rfwoe8g3w5Tai`, which decodes to **68.164.57.219:8333**. Its PTR in 2009, as resolved live by freenode, was **`h-68-164-57-219.lsanca54.dynamic.covad.net`**.
   - A Tor user: `x93428606` via `gateway/tor/...`.

   The operator node is the only peer Hal connected to and the one that served him the chain. It is very probably Satoshi's, but no source *proves* it.
2. The `lsanca54` token is a CLLI code for the Level 3 carrier hotel at **818 W 7th St, Los Angeles**. It identifies the Covad DSL aggregation point in **Los Angeles**, not the subscriber's street. "Van Nuys" comes from modern geo-IP databases and is not reliable for 2009. 68.164.57.0/24 was clearly a **dynamic residential pool**: dozens of unrelated Wikipedia editors used it between 2003 and 2010.
3. Satoshi's e-mail headers show **systematic Tor use from at least Feb 2009** **[verified]**. Every GMX message in the 2009 p2presearch archive and the 2010 Timekoin e-mail came in from a Tor exit. These exits include tor.viol8r.org, tor.tnode.com, obelix.traeff.ch and spftor1.privacyfoundation.de. The one "Comcast Illinois" IP that has circulated as "Satoshi's real IP" (68.57.205.126) **was itself a Tor exit** ("MYCROFTsOtherChild") on that day, per ExoneraTor **[verified]**. The SMTP EHLO literal (`[96.207.31.1]`, later `[56.175.40.1]`) changes between eras and looks deliberately faked. The `User-Agent: Microsoft Outlook Express Macintosh Edition - 5.0` header is almost certainly spoofed, because the Message-IDs have the Mozilla/Thunderbird format.
4. The GMX `Date:` headers in Malmi's archive switch from +0100 to +0000 between **24 and 26 Oct 2009**, i.e. on the **EU/UK** DST date (25 Oct). The US switched on 1 Nov. Summer messages are all +0100 and winter messages all +0000 **[verified, 144 messages]**. So the mail client's clock was set to Europe/London, or to Dublin or Lisbon. That fits the published "London" activity analyses, but it is a configurable setting.
5. The SourceForge metadata is **[verified]** from archived profile pages:
   - `nakamoto2` joined **2008-10-05** (uid 2238460) and registered the project **2008-11-09 18:58**.
   - `s_nakamoto` joined **2008-12-10** (uid 2321442).

   The P2P Foundation profile was "registered by 2009-02-11", with location "Japan".

**Task B: provenance of the citations**

6. **Yes. A single public page listed all four Haber–Stornetta/Massias items together before the white paper.** Helger Lipmaa's "Digital Time-Stamping" links page was captured by the Wayback Machine on **2008-08-24**, at www.adastral.ucl.ac.uk/~helger/crypto/link/timestamping/, and earlier at tcs.hut.fi (2001–2003) and cs.ut.ee (2006) **[verified]**. It lists:
   - "How to Time-Stamp a Digital Document" (HS 1991)
   - "Improving the Efficiency and Reliability of Digital Time-Stamping" (BHS 1993)
   - "Secure names for bit-strings" (HS 1997)
   - "Design of a secure timestamping service with minimal trust requirement" (Massias, Serret, Quisquater)

   It does **not** list Merkle 1980, Feller, b-money or hashcash.
7. The **wording of the white-paper references does not come from Lipmaa's page**. It shows at least two other sources were open on Satoshi's desk **[verified by text comparison]**:
   - **Refs [3], [4] and [7] (HS91, BHS93, Merkle 1980) are near-verbatim copies of the bibliography of "Secure Names for Bit-Strings" (1997).** Examples are "In Sequences II: Methods in Communication, Security, and Computer Science … pp. 329-334 … (1993)" and "R.C. Merkle … In Proc. 1980 Symposium on Security and Privacy, IEEE Computer Society, pp. 122-133 (April 1980)".
   - **Ref [2] (Massias)** uses the plural "requirement**s**", which is *not* the paper's own title (singular) and *not* Lipmaa's (singular). It gives the venue "20th Symposium on Information Theory in the Benelux, May 1999", which is not on the paper's PDF. It also has the odd author form "X.S. Avila". Those features match secondary bibliographic metadata: the Haber–Massias *Encyclopedia of Cryptography and Security* "Time-stamping" entry (2005; the plural title and "May 1999" are verified for the 2011 edition) and IEEE-style indexing of the Massias WETICE'99 paper.
8. The most parsimonious discovery path is in §B5. In short, Satoshi read *Secure Names* and took its bibliography, plus Merkle, from it. Massias came via **Lipmaa's page → the UCL Crypto Group publication list**, verified 2001 and 2005. That list gives "Proceedings of the 20th symposium on Information Theory in the Benelux, pp. 79-86, May 1999" and a free PostScript download (`publications/1999/ITBenelux.ps`). The Haber–Massias 2005 encyclopedia entry is a possible alternative or extra source. Massias's own paper cites exactly HS91, BHS92 and HS97. No pre-2009 *academic paper* other than the authors' own and the Haber–Massias encyclopedia entry could be confirmed as citing the Benelux paper.

---

# TASK A: Network-level traces

## A1. How IRC bootstrap worked (from the source code) [verified]

From Satoshi's original source (`irc.cpp` in the historical repo https://github.com/trottier/original-bitcoin):

- v0.1 connects to **`chat.freenode.net`** port 6667, not lfnet: `gethostbyname("chat.freenode.net")`. It joins `#bitcoin` and issues `WHO #bitcoin`.
- The nickname is `"u" + EncodeBase58Check(struct{int ip; short port})`. If `addrLocalHost` is not routable (10/8, 192.168/16, 127/8, 0/8), the nick becomes `"x" + random(10^9)`. **An "x" nick therefore means "no public address known" (NAT, failed external-IP lookup, or proxy). It does not mean "Tor" as such.** The TFTC and Alex Waltz framing that "x = Tor" in v0.1 is loose.
- v0.1 already had SOCKS4 proxy support (`addrProxy`, "Proxy connecting to …"), so a v0.1 node *could* run over Tor.
- Timeline of the IRC servers, from Satoshi's forum posts in https://satoshi.nakamotoinstitute.org/posts/bitcointalk/threads/43/ and /75/ **[secondary/verified quotes]**:
  - Freenode `#bitcoin` was used from Jan 2009 to Jun 2010.
  - Freenode staff flagged the channel as looking like a botnet command-and-control channel (16 Mar 2010), then k-lined nodes (25 Jun 2010).
  - Satoshi switched 0.3.0 RC2 to **irc.lfnet.org** (Laszlo's server) on 26 Jun 2010. The `#bitcoin00`–`#bitcoin99` channels followed later.
  - Satoshi: "We only needed IRC because nobody had a static IP."
  - IRC was off by default from 0.6 and removed in 0.8.2.
- **Correction to a widely copied claim:** nakamoto-research.obxium.com/network.html says v0.1.0 used irc.lfnet.org and had "one hard-coded IP" for Satoshi's machine. Both are **[dubious]**. The source and Hal's log show freenode. No hard-coded seed IP exists in the 0.1 source; the only literals are the what-is-my-IP services 70.86.96.218 and 208.78.68.70.

## A2. Surviving logs of the bootstrap channel

| Item | Period | Content | Status |
|---|---|---|---|
| Hal Finney `debug.log`, attached to the SourceForge bitcoin-list message of 10 Jan 2009 (https://web.archive.org/web/20140821141611/http://sourceforge.net/p/bitcoin/mailman/attachment/da7b3ce30901101113v2ec6bf61xf018265479eb7faf%40mail.gmail.com/1/) | 10 Jan 2009 | Full IRC handshake, one WHO list (3 nodes), P2P connections | **[verified]**, downloaded and parsed this session |
| Bryan Bishop's freenode `#bitcoin*` text logs (`diyhpl.us/~bryan/irc/bitcoin/bitcoin-logs.2010-2018.tar.bz2`) | from 2010-09-22 | Human chat channels only (bitcoin-dev, bitcoin-otc …). No JOIN/PART events and no node-bootstrap channel | [secondary] (bitcoin-data PR #39) |
| Other users' `debug.log` excerpts with `GOT WHO` lines (bitcointalk, gitee "bitcoin-Analysis", testnet gist todu/1121775) | 2010–2011 | Later era, with ordinary users; none shows Satoshi | [secondary] |
| Any systematic archive of `#bitcoin` (freenode 2009–10) or lfnet `#bitcoin00-99` joins | — | **None found.** Freenode's MOTD in Hal's log itself warns that "unauthorized public logging of channels on the network is prohibited". No researcher dataset of decoded nick→IP lists from 2009–10 was located. | negative result |

People who could hold such logs privately include Laszlo Hanyecz (lfnet operator), freenode staff (2009–10), and Martti Malmi and Gavin Andresen, who ran nodes. None of them has published nick lists, as far as was found.

## A3. Hal Finney's 10 Jan 2009 log: what it actually shows [verified]

Parsed lines (HTML-stripped):

```
GetMyExternalIP() received [207.71.226.132] 207.71.226.132:8333
trying 68.164.57.219:8333          <- first run: address already in Hal's addr db
connected 68.164.57.219:8333
received: version (46 bytes) 64 00 00 00 01 00 .. 80 f0 68 49 ..   (ver 100, nTime 0x4968f080 = 2009-01-10 19:01:20 UTC)
Added time data, samples 2, ip db39a444, offset -4 (+0 minutes)
version addrMe = 192.168.0.1:1531
received: inv (1765 bytes) ...                                      (operator node serves the block inventory)
SENDING: NICK uCeSAaG6R9Qidrs   (lem.freenode.net)
IRC :lem.freenode.net 352 ... #bitcoin n=uCeSAaG6 226-132.adsl2.netlojix.net ... uCeSAaG6R9Qidrs H
IRC :lem.freenode.net 352 ... #bitcoin i=x9342860 gateway/tor/x-bacc5813d7825a9a ... x93428606 H
IRC :lem.freenode.net 352 ... #bitcoin n=u4rfwoe8 h-68-164-57-219.lsanca54.dynamic.covad.net ... u4rfwoe8g3w5Tai H@
GOT WHO: [u4rfwoe8g3w5Tai]  new  CAddress(68.164.57.219:8333)
IRC :u4rfwoe8g3w5Tai!n=u4rfwoe8@h-68-164-57-219.lsanca54.dynamic.covad.net QUIT :Read error: 131 (Connection reset by peer)
... later rejoin on verne.freenode.net; Hal reconnects to 68.164.57.219:8333 twice more
```

Decoding the nicks with Base58, as done in this session, gives:
- `u4rfwoe8g3w5Tai` → bytes `44 a4 39 db | 20 8d | <4-byte checksum>` = **68.164.57.219 : 8333**
- `uCeSAaG6R9Qidrs` → **207.71.226.132 : 8333** (Hal)

Observations, with fact and inference kept apart:
- **Fact:** the operator node (`H@`) held channel-op status in `#bitcoin`. On an unregistered freenode channel that normally means it was the **first client to join**, i.e. it created the channel. It was the only peer Hal's node reached, and it supplied the block inventory.
- **Fact:** that node **accepted inbound TCP 8333** and advertised a public address. It was therefore port-forwarded, not behind a closed NAT. It reported Hal's address back as `192.168.0.1:1531`. The connection therefore reached it via a NAT device at `192.168.0.1` that rewrites the source address, which is typical of consumer routers. *Inference:* it was a home or small-office DSL setup with a router on 192.168.0.x.
- **Fact:** its clock differed from Hal's by −4 s, so it was NTP-synchronised.
- **Fact:** the operator dropped ("Connection reset by peer") and rejoined within the log window, which fits a node or connection that was restarting. The TFTC/CryptoBriefing reconstruction by Alex Waltz uses ExtraNonce resets to map these restarts.
- **Inference (strong, not proven):** the operator node is Satoshi's. Supporting points: it is the channel creator, the chain source two days after the 0.1 release, it uses the default port, and the early network was tiny (Satoshi, Hal and Trammell). Counter-points, raised by Peter Todd on HN (https://news.ycombinator.com/item?id=29728339): 0.1 was public by then, so the node could have belonged to someone else, though this is unlikely for the channel *op*.
- **The `x93428606` Tor user:** identity unknown. TFTC (https://www.tftc.io/first-bitcoin-miner-debug-log-hal-finney-alex-waltz) says it was "almost certainly" a second Satoshi setup. Other candidates include Dustin Trammell, who says he was on the network from ~9 Jan, and any other early tester. **[unverified]**. The whoissatoshi blog (https://whoissatoshi.wordpress.com/) calls the x-node "admin". That is **[dubious]**: the `@` flag is on `u4rfwoe8g3w5Tai`, not on the x-node.

## A4. Ownership and location of 68.164.57.219 (high-priority question)

| Evidence | What it shows | Label |
|---|---|---|
| PTR resolved by freenode on 10 Jan 2009: `h-68-164-57-219.lsanca54.dynamic.covad.net` | In Jan 2009 the IP belonged to **Covad Communications**, in a **dynamic** DSL pool, with the PTR tagged **`lsanca54`** | **[verified]** (primary log) |
| CLLI `LSANCA54` = Level 3 (now Lumen) carrier hotel, **818 W 7th St, Los Angeles, CA 90017** (TelcoData, https://www.telcodata.us/view-switch-detail-by-clli?clli=LSANCA54DS1; localcallingguide) | The token names the **aggregation PoP / BRAS location in downtown LA**, not the subscriber's address. Covad's LA-area DSL subscribers across the LATA (730) could be back-hauled there | [secondary] for CLLI; interpretation = inference |
| Current RDAP/whois: 68.164.0.0/14 now MegaPath / "Internet Utilities NA" | MegaPath merged with Covad in 2010. Modern geo-IP gives "Van Nuys". **Modern geolocation of a 2009 dynamic pool is not evidence.** | [secondary] |
| Wikipedia anonymous edits from 68.164.57.0/24, via the API: ~60+ distinct edits from 2003 to 2010 by obviously different people (e.g. Howard Stern 2004, Jake Kaufman 2006, Fulton Burley 2008, "Chino, California" 2010). 68.164.57.219 itself edited "East West (band)" on 2006-12-17 (https://en.wikipedia.org/wiki/Special:Contributions/68.164.57.219) | Confirms a **rotating residential pool** with Southern-California-flavoured users. The 2006 edit (publicised by Seán Murray, https://x.com/financeguy74/status/1899294669437325823) is **almost certainly a different subscriber** two years earlier | **[verified]** (API) |
| whoissatoshi blog notes the IP on an unrelated forum post dated 19 Oct 2008 | Same caveat: dynamic reassignment | [unverified] |
| ExoneraTor check for 68.164.57.219 on 2009-01-10 | Not obtained: the service returned "database appears to be empty" on every try this session. HN commenters say ExoneraTor shows no relay; whoissatoshi says "not a Tor exit". Tor exits normally have static IPs and descriptive PTRs, not Covad dynamic DSL names, so a Tor exit is a priori implausible | [secondary]; re-check later |
| Lopp, https://blog.lopp.net/hal-finney-was-not-satoshi-nakamoto/ | States only "also in California … a different ISP than Hal's", with no method. The basis is evidently the Covad `lsanca` PTR and geo-IP | [verified that Lopp gives no method] |
| Craig Wright comparison (CryptoSlate) | Wright's 2009 location (Australia) vs an LA DSL line | [secondary]. Not probative either way, since a remote box or VPS-like use is possible |

**Bottom line on the IP.**
- **Solid:** on 10 Jan 2009 the IRC channel-op Bitcoin node was on a Covad dynamic DSL address with an LA (`lsanca54`) PTR tag. It sat behind a 192.168.0.1 home router with port 8333 forwarded and an NTP-synced clock.
- **Not solid:** that it was Satoshi's personal home connection rather than a machine he controlled remotely; "Van Nuys"; anything about the subscriber's identity.
- **Lead for well-resourced investigators only:** Covad/MegaPath RADIUS logs from 2009, or Covad wholesale-partner records (Covad resold DSL via EarthLink, AOL and Speakeasy), would be needed. They almost certainly no longer exist.

**Contrast with later behaviour.**
- In **July 2009**, Satoshi told Nicholas Bohm that his node **could not accept incoming connections**. In those COPA-disclosed e-mails he named the peer he was connected to as **70.113.114.209** (Road Runner, Austin) [secondary; Decashed, https://decashed.eth.loan/2025/03/node-ip-disclosed-in-copa-wright-case-likely-belonged-to-dustin-trammel/].
- By then, his setup was therefore no longer the January port-forwarded one, which is consistent with moving to Tor-only or a different location.
- The **30 Oct 2026** "Seán Murray / Hokanews" story (https://www.hokanews.com/2026/10/has-satoshi-nakamoto-been-identified.html) only argues that **70.113.114.209 was Dustin Trammell's node**. Trammell had earlier given Satoshi 24.28.79.95, also Road Runner Austin. That is plausible, since Trammell is a known early node operator in Austin. It says **nothing about Satoshi's own location**, and the headline "Has Satoshi been identified?" overstates it.

## A5. Satoshi and Tor: e-mail and forum evidence

**E-mail headers [verified]**, from raw messages at https://diyhpl.us/~bryan/irc/bitcoin-satoshi/ and the Timekoin/KnightMB page (http://timekoin.net/index.php/about/2-uncategorised):

| Date (UTC) | Account | Submitting host (to GMX) | EHLO literal | Notes |
|---|---|---|---|---|
| 2009-02-11 22:30 | satoshin@gmx.com, X-Authenticated #49196414 | tor.viol8r.org [66.35.0.170] | [96.207.31.1] | ExoneraTor: Tor relay that day |
| 2009-02-12 19:01 | same | c-68-57-205-126.hsd1.il.comcast.net [68.57.205.126] | [96.207.31.1] | **ExoneraTor: exit relay "MYCROFTsOtherChild" (fp 0232 2050 5A55 …) on 2009-02-11/12**. So the "real Comcast IP" claim (bitcointalk topic 5223714) is **[dubious]** |
| 2009-02-13 02:31 | same | tor.tnode.com [91.185.203.253] | [96.207.31.1] | |
| 2009-02-13 18:29 | same | obelix.traeff.ch [78.46.64.75] | [96.207.31.1] | |
| 2009-02-13 18:45 | same | tor.viol8r.org [66.35.0.170] | [96.207.31.1] | |
| 2010-08-03 22:09 | same | spftor1.privacyfoundation.de [87.118.104.203] | [56.175.40.1] | |

- **User-Agent** on all of these, and on the 0.2 release mail of 17 Dec 2009 (MARC tor-talk copy, https://marc.info/?l=tor-talk&m=126104620329611&w=2): `Microsoft Outlook Express Macintosh Edition - 5.0 (1513)`. **Message-IDs** look like `<4993519E.8080300@gmx.com>`, the Mozilla/Netscape/Thunderbird format, which OE never generated. *Inference:* the UA string was deliberately overridden in a Mozilla-family client, i.e. anti-fingerprinting. The EHLO literals are probably also set by hand: 96.207.31.1 is today in a Comcast "SEATTLE-CCS-CM-8" block, and 56.175.40.1 is in the USPS-owned 56/8 block. Neither should be treated as a leaked real IP **[inference]**.
- **vistomail (anonymousspeech) mails to Trammell, Jan 2009:** these were sent through AnonymousSpeech webmail (`X-Mailer: Chilkat Software`). The first hop is the provider's server 124.217.253.42 (Malaysia), with the server clock at +0800. That reveals nothing about Satoshi's IP. The "Japanese connection" and "UTC+8" inferences drawn from it are **[dubious]**; see also the Chain Bulletin rebuttal, https://chainbulletin.com/no-coindesk-satoshis-local-time-zone-wasnt-utc8.
- **Time zone of the GMX client [verified]:** across 144 Satoshi→Malmi messages (https://mmalmi.github.io/satoshi/), every summer message (May–Sep) is +0100 and every winter message is +0000. The switch falls between **24 Oct 2009 (+0100) and 26 Oct 2009 (+0000)**, which matches the **EU** DST end on 25 Oct 2009 and not the US date of 1 Nov. So the machine's time zone was **Europe/London**, or Dublin or Lisbon. This is a *setting*: Satoshi spoofed the UA, so a deliberate TZ choice is possible. It is, however, consistent with the Chain Bulletin activity analysis ("Satoshi lived in London", https://chainbulletin.com/satoshi-nakamoto-lived-in-london-while-working-on-bitcoin-heres-how-we-know).
- **Forum:** theymos (BitcoinTalk admin), 17 Apr 2013: "I'll probably release Satoshi's PMs and logged IP addresses in ~8 years. (Though he always used Tor, as far as I can tell.)" This is quoted verbatim in bitcointalk topics 1080853 and 5414362, and in the Tor forum https://forum.torproject.org/t/satoshi-nakamoto-was-a-tor-user/3982 **[secondary]**. The logs have not been released.
- **Satoshi's own statements:** Satoshi talks about Tor users needing `-addnode` and supports proxy use (thread 43, 2010), but no direct "I use Tor" quote was located **[negative]**.

**Assessment.** Satoshi used Tor for e-mail consistently from Feb 2009 to Aug 2010 and, per theymos, for the forum. The 10 Jan 2009 Covad/LA node is the **only** known non-Tor network trace, and it predates the documented Tor e-mail use by a month. It is real, but it is weak as an identifier.

## A6. Account and registration metadata

| Item | Value | Source | Label |
|---|---|---|---|
| SourceForge `nakamoto2` | Joined **2008-10-05**, User ID 2238460 | https://web.archive.org/web/20091130163943/http://sourceforge.net:80/users/nakamoto2 | **[verified]** |
| SourceForge `s_nakamoto` | Joined **2008-12-10**, User ID 2321442 | https://web.archive.org/web/20091129020634/http://sourceforge.net:80/users/s_nakamoto | **[verified]** |
| SourceForge project "bitcoin" | **Registered 2008-11-09 18:58** (server time zone unknown). Log entries: "nakamoto2 registered the Bitcoin project", "nakamoto2 added the bitcoin.pdf file", "nakamoto2 added s_nakamoto", "s_nakamoto added hal". MIT licence | https://web.archive.org/web/20090106201347/http://sourceforge.net:80/projects/bitcoin/ | **[verified]** |
| bitcoin-list welcome mail | 2008-12-10, the same day `s_nakamoto` was created | ramonquesada.com timeline | [secondary] |
| bitcoin.org | Registered **2008-08-18** through anonymousspeech.com. The registrar may have been the Japanese DigiRock, with WHOIS showing a dummy Tokyo address and contact@anonymousspeech.com. One source gives 21:19:55 Beijing time (13:19:55 UTC). netcoin.org was reportedly registered the day before via the same service | Wikipedia; DomainGang; panews; bitcoin.holiday | [secondary]; exact time [unverified] |
| P2P Foundation (Ning) | "Satoshi Nakamoto, Japan", **registered by 2009-02-11** (first post that day). Age 35 in 2010, 37 in 2012, 38/40 in 2014/15, implying DOB 5 Apr 1975. Account hijacked in 2014 | https://diyhpl.us/~bryan/irc/bitcoin-satoshi/ning-users-p2pfoundation-from-web-interface.txt; Wikipedia | [verified] registration window; DOB [secondary] |

Note: `nakamoto2` (5 Oct 2008) was created *after* bitcoin.org (18 Aug) and *before* the white paper (31 Oct). The name `nakamoto2` suggests that `nakamoto` was already taken, or had been tried earlier.

## A7. Solid versus rumour (Task A)

| Claim | Verdict |
|---|---|
| The IRC channel op on 10 Jan 2009 was 68.164.57.219 (Covad DSL, LA PTR) | **Solid** (primary log) |
| That node was Satoshi's | **Probable** (inference) |
| Satoshi lived in Van Nuys | **Unsupported**. Only an LA-area aggregation point is evidenced |
| The x93428606 Tor node was Satoshi's second node | **Speculative** |
| 68.57.205.126 (Comcast IL) was Satoshi's real IP | **False**: a Tor exit that day |
| 124.217.253.42 (Malaysia) was Satoshi's IP / "Japanese connection" | **False**: AnonymousSpeech mail server |
| 70.113.114.209 (Jul 2009) belonged to Trammell | **Plausible**, but irrelevant to Satoshi's location |
| Satoshi used Tor routinely | **Solid** for e-mail (headers) from Feb 2009 to Aug 2010; **secondary** for the forum (theymos) |
| Mail client set to UK/EU time zone | **Solid** as a header fact; meaning ambiguous |
| Surviving 2009–10 bootstrap-channel nick lists | **None found** apart from Hal's single WHO snapshot |

---

# TASK B: Who knew the Massias et al. paper?

## B1. The paper itself [verified]

- PDF: https://cdn.nakamotoinstitute.org/docs/secure-timestamping-service.pdf. The PDF metadata reads Title "ps113" and Creator "pdfcreator 0.9.8 / GPL Ghostscript 8.64", so this PDF was made in **2009 or later** from a PostScript original, `ps113`. It is *not* the file Satoshi saw.
- Running title: **"DESIGN OF A SECURE TIMESTAMPING SERVICE WITH MINIMAL TRUST REQUIREMENT"** (singular), by **"H. Massias, X. Serret Avila, J.-J. Quisquater"**, UCL Crypto Group. **No venue line** appears on the paper.
- Its reference list has 5 entries:
  - [BHS92] Bayer–Haber–Stornetta, "Sequences'91 … pages 329–334, 1992"
  - [HS91] "How to timestamp a digital document", J. Cryptology 3(2):99–112
  - **[HS97] "Secure names for bit-strings", Proc. 4th ACM Conf. on Computer and Communication Security, pages 28–35, ACM Press, April 1997**
  - [MQ97] TIMESEC "Time and cryptography"
  - [PRQ+98] TIMESEC "Design of a timestamping system"

  **It cites no Merkle paper.**

So the Massias paper contains exactly the three Haber–Stornetta items Satoshi cites as [3], [4] and [5].

## B2. Pre-November-2008 citers of the Massias Benelux paper

| Work | Year | Cites Massias Benelux? | Source / label |
|---|---|---|---|
| Massias, Serret Avila, Quisquater, "Timestamps: main issues on their use and implementation", IEEE WETICE'99, pp. 178–183, doi:10.1109/ENABL.1999.805196 | 1999 | **Yes** (self-citation). The Crossref reference list has "Design of a secure timestamping service with minimal trust requirement**s**", Benelux Symp. on Information Theory, 1999 | **[verified]** via Crossref |
| TIMESEC technical reports (UCL/KU Leuven; e.g. "Specification and implementation of a timestamping system", Dec 1999, https://www.esat.kuleuven.be/cosic/publications/article-743.pdf) | 1999 | Same project; likely | [unverified] |
| **Haber & Massias, "Time-stamping", *Encyclopedia of Cryptography and Security*, 1st ed., ed. H. van Tilborg, Springer 2005** (dblp reference/crypt/HaberM05) | 2005 | **Yes**, as ref. [12]. It also cites HS91 [8], BHS93 [3] and Merkle 1980 [13], but *not* Secure Names | 2005 list [secondary: Satoshi Times, https://satoshitimes.com/encyclopedia/]. The **2011** 2nd-edition list is **[verified]** via Crossref (10.1007/978-1-4419-5906-5_136) and includes "Massias H, Serret Avila X, Quisquater J-J (1999) Design of a secure timestamping service with minimal trust requirements. In: … Twentieth symposium on information theory in the benelux, 79–86 May 1999", "Bayer … (1993) … Sequences II … pp 329–334" and "Merkle R (1980) … 122–133" |
| Semantic Scholar citation graph (72 citers of the record 71c2a1f6…) | — | Only the 1999 WETICE paper and the 2008 white paper are pre-2009. The "2005 Desmedt, *Trojan Horses…*" hit is an encyclopedia-chapter mis-link | **[verified]** API, but S2 coverage of 1999–2008 grey literature is poor |
| Ansper–Buldas–Saarepera–Willemson, "Improving the availability of time-stamping services", ACISP 2001 | 2001 | Cites the **WETICE** Massias paper. Benelux not confirmed | [secondary] |
| Bonnecaze/Liardet/Gabillon/Blibech, skip-list and distributed timestamping papers | 2005–06 | Cite the WETICE paper per S2. Benelux not confirmed | [unverified] |

OpenAlex has no record of the Benelux paper. Google Scholar and CiteSeerX could not be queried (bot walls and redirects). This is consistent with Stornetta's remark, as reported by The Satoshi Times, that the paper was "obscure, hard to find and hardly known".

## B3. Pre-2009 web pages and bibliographies listing it

**Helger Lipmaa, "Digital Time-Stamping" links page [verified, Wayback]**

| URL | Captures |
|---|---|
| `http://www.tcs.hut.fi/~helger/crypto/link/timestamping/` | 2001-12-19 to 2003 (checked 2003-01-10) |
| `http://www.cs.ut.ee/~lipmaa/crypto/link/timestamping/` | 2006; it said "moved" on 06.08.06 |
| **`http://www.adastral.ucl.ac.uk/~helger/crypto/link/timestamping/`** | ~25 captures from 2007-01-10 to **2008-08-24** |
| `research.cyber.ee/~lipmaa/...` | from 2009-02-15 |

The "Papers" section of the 2008-08-24 capture contains, verbatim:
- "How to Time-Stamp a Digital Document (Stuart Haber and W. Scott Stornetta, Journal of Cryptology, Vol. 3, No. 2, pp. 99-111 (1991))", linked to `star-lab.com/stuart/dig-time-stamping.html`
- "Improving the Efficiency and Reliability of Digital Time-Stamping (Dave Bayer, Stuart Haber, and W. Scott Stornetta, 1993)", same link
- "Secure names for bit-strings (Stuart Haber and W. Scott Stornetta, 1997)", same link
- under **1999**: "Timestamps: Main issues on their use and implementation" and "**Design of a secure timestamping service with minimal trust requirement** (Henri Massias, Xavier Serret and Jean-Jacques Quisquater)", both linked to `http://www.dice.ucl.ac.be/crypto/publications.html`. It also lists "Design of a timestamping system" (TIMESEC TR3.ps.gz).
- People list: Dave Bayer, Stuart Haber, "Henry Massias (Louvain)".
- Also present: Benaloh–de Mare broadcast time-stamping, Buldas–Laud–Lipmaa–Villemson, Just's "Some timestamping protocol failures", RFC 3161/3029 drafts, Haber–Kaliski–Stornetta CryptoBytes.
- **Absent:** Merkle 1980, hashcash, b-money, Feller.

**Other listings**
- **UCL Crypto Group publications page** (`dice.ucl.ac.be/crypto/publications.html`), captured 1997–2005 and 2008. This is the page Lipmaa links to. **[verified]** captures:
  - **2001-04-20:** "Henri Massias, Xavier Serret and Jean-Jacques Quisquater: *Design of a secure timestamping service with minimal trust requirement*. In A. Barbé, E.C. van der Meulen and P. Vanroose, eds, *Proceedings of the 20th symposium on Information Theory in the Benelux*, pp. 79-86, May 1999." No file link.
  - **2005-12-31:** the same entry plus a download link **`[PS]` → `publications/1999/ITBenelux.ps`**. The WETICE paper is listed directly above it with a PDF link (`publications/1999/WetICE.PDF`).

  So from at least 2005 the paper was **freely downloadable as PostScript from UCL**. It was one click from Lipmaa's page, and the listing supplies exactly Satoshi's venue phrase "20th symposium on Information Theory in the Benelux … May 1999".
- **CiteSeer (citeseer.ist.psu.edu, ~2000–2008):** ResearchGate's CiteSeer-derived record 2570020 ("Design Of A Secure Timestamping Service With Minimal Trust Requirement") suggests the PostScript was crawled and indexed by CiteSeer before 2009 [unverified].
- **anonbib** (freehaven.net/anonbib): it is an anonymity bibliography, and nothing indicates it ever listed timestamping papers [not checked; low prior].

## B4. Text comparison: where Satoshi's reference strings came from [verified]

| WP ref (Satoshi's text) | Secure Names (1997) bibliography | Massias (1999) bibliography | Lipmaa page (2008) | Haber–Massias encyclopedia (2011 list) |
|---|---|---|---|---|
| [3] "S. Haber, W.S. Stornetta, 'How to time-stamp a digital document,' In Journal of Cryptology, vol 3, no 2, pages 99-111, 1991." | "S. Haber and W.S. Stornetta. How to time-stamp a digital document. Journal of Cryptology, Vol. 3, No. 2, pp. 99-111 (1991)." **exact content** | "How to timestamp…", pp. 99–112 (differs) | title, "Vol. 3, No. 2, pp. 99-111 (1991)", "W. Scott Stornetta" | "Haber S, Stornetta WS (1991) … J Cryptol 3(2):99–111" |
| [4] "D. Bayer, S. Haber, W.S. Stornetta, 'Improving the efficiency and reliability of digital time-stamping,' In Sequences II: Methods in Communication, Security and Computer Science, pages 329-334, 1993." | "D. Bayer, S. Haber, and W.S. Stornetta. Improving the efficiency and reliability of digital time-stamping. In Sequences II: Methods in Communication, Security, and Computer Science, … pp. 329-334, Springer-Verlag, New York (1993)." **exact content** | "Sequences'91 … 1992" (differs) | title, 1993 only | "Sequences II … pp 329–334 … 1993" |
| [5] "S. Haber, W.S. Stornetta, 'Secure names for bit-strings,' In Proceedings of the 4th ACM Conference on Computer and Communications Security, pages 28-35, April 1997." | (the paper itself; header gives the venue) | "Proceedings of the 4th ACM Conference on Computer and Communication Security, pages 28–35. ACM Press, April 1997." **near-exact** | title, 1997 only | — (not cited) |
| [7] "R.C. Merkle, 'Protocols for public key cryptosystems,' In Proc. 1980 Symposium on Security and Privacy, IEEE Computer Society, pages 122-133, April 1980." | "R.C. Merkle. Protocols for public key cryptosystems. In Proc. 1980 Symposium on Security and Privacy, IEEE Computer Society, pp. 122-133 (April 1980)." **exact content, incl. "R.C." and "April"** | — (not cited) | — (absent) | "Merkle R (1980) … 122–133" (no "C.", no month) |
| [2] "H. Massias, X.S. Avila, and J.-J. Quisquater, 'Design of a secure timestamping service with minimal trust requirements,' In 20th Symposium on Information Theory in the Benelux, May 1999." | — | (the paper itself: singular title, "X. Serret Avila", no venue) | singular title, "Xavier Serret", no venue; links to the UCL list | **plural title**, "Twentieth symposium on information theory in the benelux", **"May 1999"**, "Serret Avila X" |
| (same) | — | — | **UCL Crypto Group list (2001/2005):** singular title, "Xavier Serret", "*Proceedings of the 20th symposium on Information Theory in the Benelux*, pp. 79-86, **May 1999**", with a PS link | — |

**Conclusions from the comparison**
1. **Satoshi certainly had *Secure Names for Bit-Strings* (1997) in hand.** Three of his eight references ([3], [4], [7]) are transcriptions of its bibliography, in the same order of fields and with the same idiosyncrasies ("W.S." initials, "Sequences II: Methods in …", "R.C. Merkle", "IEEE Computer Society", "April 1980"). Even the Merkle citation, often taken as evidence that Satoshi knew Merkle's 1980 paper directly, is most economically explained as **copied from *Secure Names***, which itself credits "following Merkle" for the hash tree.
2. **The Massias reference was not copied verbatim from any single source found.**
   - The venue phrase "20th Symposium on Information Theory in the Benelux, May 1999" matches the **UCL Crypto Group publication list** best. That list also hosted the PostScript.
   - The plural "requirement**s**" is found in the Haber–Massias encyclopedia chapter and in the IEEE/Crossref reference record of the WETICE paper. It is not found in the paper, Lipmaa's page or the UCL list. It could also be a natural slip ("minimal trust requirements" reads more idiomatically).
3. **"X.S. Avila"** treats "Serret" as a middle name. This is how IEEE/INSPEC-style indexing and Semantic Scholar render the WETICE author ("X. S. Avila"). The encyclopedia gives "Serret Avila X", which a hurried reader could also turn into "X.S. Avila". [inference]
4. **Feller [8] (1957):** this is the 2nd edition of vol. 1. The gambler's-ruin chapter, ch. XIV, is in it. Citing 1957 rather than the far more common 3rd edition (1968) suggests a physical or library copy of the 2nd edition, or copying from a source that cites 1957. No specific pre-2008 bibliographic path was identified [open].

## B5. Most likely discovery paths (ranked)

1. **Timestamping bibliography → *Secure Names* → its bibliography (HS91, BHS93, Merkle).** A reader looking for "timestamp server" literature in 2007–08 would reach either Lipmaa's links page (top Google hit for digital time-stamping links then; it lists the three HS papers and Massias together) or Stuart Haber's Surety/STAR-Lab page (`star-lab.com/stuart/dig-time-stamping.html`, which Lipmaa links for all three HS papers). They would then read *Secure Names* and lift its references.
2. **Massias via the Haber–Massias "Time-stamping" chapter (Encyclopedia of Cryptography and Security, 2005).** This is the one widely distributed pre-2008 publication that cites the Benelux paper, and its reference *formatting* fits WP [2] best. This hypothesis comes from Christopher Wallace, The Satoshi Times, 29 Jul 2026, building on a Haber/Stornetta remark that Satoshi learned of the block chain from an encyclopedia. It is **compatible with, not contradicted by**, path 1. Weakness: the encyclopedia omits Secure Names and formats Merkle differently, so it cannot be the sole source.
3. **Massias via Lipmaa's page → UCL Crypto Group publication list → `ITBenelux.ps`.** This chain is now **[verified]** at each link:
   - Lipmaa's 2008 page links the Massias title to `dice.ucl.ac.be/crypto/publications.html`.
   - The 2005 capture of that page has "Proceedings of the 20th symposium on Information Theory in the Benelux, pp. 79-86, May 1999" and a PS download.

   It explains the venue string and how an outsider could obtain an "obscure" paper with no library access. Only the plural title and "X.S." remain unexplained by this path. Paths 1+3 together (Lipmaa page → HS papers → *Secure Names* bibliography; Lipmaa page → UCL → Massias PS) account for every WP reference except [1] b-money, [6] hashcash and [8] Feller. This is the **most parsimonious single route**. Satoshi's own 22 Aug 2008 e-mail says Adam Back pointed him to b-money, which accounts for [1].
4. Personal attendance at or receipt of the 20th Benelux Symposium proceedings (Kerkrade, May 1999). This is possible but needs no support, given 1–3.

**Answer to the specific question.** Yes, a single public page (Lipmaa's "Digital Time-Stamping" page) listed **all three Haber–Stornetta papers and the Massias Benelux paper together** continuously from ≤2001 to 2008-08-24. It did **not** list Merkle; Merkle in the WP evidently comes from *Secure Names*. No single page listing HS×3 + Massias + Merkle was found. The closest single *document* is *Secure Names* (HS91, BHS93, Merkle) combined with Massias's paper (HS91, BHS92, HS97).

**Implication for candidate screening.** Satoshi's references point to someone who, in mid-2008, searched the **academic linked-timestamping literature** (Haber–Stornetta / Surety / Lipmaa–Buldas ecosystem) and **read primary papers**. His reference strings were copied from secondary bibliographic sources, not from his own long-standing BibTeX. That fits a newcomer to timestamping literature rather than a member of that subfield. It mildly argues *against* candidates who were themselves timestamping researchers (they would cite Buldas–Lipmaa and Benaloh–de Mare, which Satoshi omits). Candidates with demonstrable prior knowledge of Massias/TIMESEC (the Louvain/Leuven circle) remain unexplained outliers.

---

## Open items / next steps
- Re-query ExoneraTor for 68.164.57.219 on 2009-01-09/10 (the service was down in this session).
- Retrieve the 2008-03-10 capture of `dice.ucl.ac.be/crypto/publications/` to confirm the PS link was still live in 2008. The 2001 and 2005 captures are verified. Also retrieve the Wayback copy of `publications/1999/ITBenelux.ps` and compare it with the "ps113" PDF.
- Retrieve the 2005 Encyclopedia "Time-stamping" reference list directly (Springer, 10.1007/0-387-23483-7_431) to confirm the plural title and the "May 1999" wording.
- Check Stuart Haber's `star-lab.com/stuart/dig-time-stamping.html` (2005–2008) for whether it listed Massias.
- Check old CiteSeer (`citeseer.ist.psu.edu/massias99design.html`) captures for the author string ("X. Serret Avila" vs "X.S. Avila").
- Ask Trammell, Malmi and Laszlo Hanyecz whether they retain `debug.log` files from Jan–Jun 2009, which might contain additional WHO snapshots with the operator node's IPs over time.
