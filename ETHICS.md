# Ethics statement

Trying to unmask a pseudonymous author is not a neutral act. It can expose people to harassment, to targeting by criminals who believe they hold about a million bitcoin, and to lasting reputational harm, even when the attribution is wrong. This project ran under the rules below from the start. They also govern what this repository publishes.

## 1. Public data only

- **Sources.** Every input is publicly archived. The sources are mailing-list and Usenet archives, forum and comment dumps published by their operators or by archivists, public code repositories and datasets, court judgments, the Bitcoin blockchain, and Satoshi Nakamoto's own published writing and code. [DATA.md](DATA.md) lists them.
- **No leaked or hacked material.** For example, the leaked Windows source trees found inside some public code datasets are excluded by name in the code scans.
- **No circumvention.** We did not bypass CAPTCHAs, bot checks, logins, paywalls or rate limits. Automated clients identified themselves with an honest User-Agent and stopped on refusal (HTTP 403/429).
- **No personal-life data.** Individuals were examined only through their public professional and technical output: posts, code and papers. We did not compile addresses, phone numbers, family information, finances or other personal-life data, and we did not profile relatives. Where a corpus contained personal data incidentally (for example court exhibits), only redacted snippets were kept.

## 2. No contact with individuals

No person or organisation was contacted during the research. Nobody was asked to confirm, deny, sign or comment. The project draws no inference from anyone's silence.

## 3. Codenames for private individuals

The public ranking ([`docs/data/candidates.json`](docs/data/candidates.json)) names a person only if one of these applies:

1. **Publicly proposed.** Media, books, papers or prominent commentators publicly proposed the person as Satoshi before this work. We cite who proposed them and when.
2. **Precursor author.** The person is a public figure whose entry would follow mechanically from their own published, attributed precursor work, such as the authors of the systems the white paper cites. Since 26 Nov 2026 the main ranking no longer uses the precursor prior. Precursor authors whom nobody has publicly proposed are therefore not listed as entries; they are named only once, in the documentation of the weighting change.

**Everyone else is codenamed**, even when they have a public profession. This covers every forum account, mailing-list author, Usenet poster, Slashdot, Reddit or Hacker News account and developer that entered through our own screens. A codename has the form `L-###`. It is derived from a sorted hash of the private identifier, so it stays stable across re-runs. A public entry gives the venue, the period, the kind of evidence and the scores. It gives no handle, real name, URL, quote that could be searched back to the person, or employer. The mapping from codename to identity is kept offline and is not part of this repository.

**Why.** In March 2014 a news magazine named Dorian Prentice Satoshi Nakamoto, a retired engineer, as Bitcoin's creator. The basis was largely his name and a misread doorstep exchange. He was besieged by reporters and chased through Los Angeles. He was not Satoshi by any evidence since produced. An algorithmic shortlist carries the same risk at scale. Hundreds of ordinary people will always score "above threshold" on some screen by chance, and publishing their handles beside the word "Satoshi" would invite exactly that kind of harm.

The same reasoning is why the internal lead lists, per-lead audit notes and the result files that contain per-author handles or text snippets are not in this repository (see [DATA.md](DATA.md)).

## 4. A rank is not an accusation

- **Weak by construction.** The ranking is the output of a probabilistic model under stated assumptions. No candidate's posterior exceeds a few per cent, and most of the probability sits with people outside the list.
- **What a position means.** A high position means only that the model found more weak, mostly controllable coincidences for that identity than for others. It is not evidence that the person is Satoshi Nakamoto, and it is not an allegation of any wrongdoing. Being Satoshi would not be wrongdoing anyway.
- **What lowers a score.** The obfuscation assumption means that differences the author could have controlled never lower anyone's score. Only uncontrollable evidence can. So a low position for a publicly proposed candidate is a statement about the available evidence, not about the person.
- **Publicly proposed candidates are people, not puzzles.** Several have stated publicly that they are not Satoshi. Some are deceased. One court has ruled on a claimant. We report these facts with sources and without speculation beyond them.

## 5. Removal requests

If you believe an entry in this repository concerns you, or someone you represent, and want it corrected, further anonymised or removed:

1. Open an issue in this repository's issue tracker titled **"Removal request"**. You do not need to identify yourself publicly or say why. Giving the codename (for example `L-017`) or the entry's rank is enough.
2. If even a public issue is unacceptable, GitHub's private vulnerability reporting ("Report a vulnerability" under the repository's *Security* tab) can be used instead, if it is enabled. It is visible only to the maintainers.

We will act on reasonable requests promptly. For a codenamed entry we will at least coarsen or remove its descriptive fields; for a named entry we will review the wording and its sources. We will also apply the change to the website and to future paper revisions. Removal requests are never treated as evidence about anyone.

## 6. Secrets and credentials

No API token, key or password is stored in this repository. The project used one read-only dataset token, which was kept outside the repository and never printed or committed. A secret scan of every published file was run before release.
