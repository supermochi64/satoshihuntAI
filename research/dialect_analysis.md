# Satoshi Nakamoto: dialect analysis (13 Nov 2026)

Scripts: `analysis/scripts/dialect_features.py`, `56a_satoshi_dialect.py`, `56_dialect_ref.py`, `57_dialect_model.py`, `58_dialect_knn.py`.
Results: `analysis/results/dialect/` (`dialect_model.json`, `knn.json`, `satoshi_features.json`, `satoshi_kwic.txt`).

## What written text can and cannot show
- **Dialect** (spelling, vocabulary, grammar, notation) is measurable.
- **Accent** (pronunciation) is not, except through sound-based misspellings: "should of", "loose" for "lose", "then/than" swaps, elisions like "probly", "libary".
  - Satoshi has essentially none (one "its/it's"). He is a careful, educated writer, and **accent cannot be inferred**.
- Double spacing after full stops (89% of his sentences) is a typewriter-era typing habit.
  - It points to someone who learned to type before about the mid-1990s, i.e. to age, not dialect.

## Data

### Satoshi
- 87,606 words of prose after cleaning:
  - 540 forum posts;
  - 39 public list emails;
  - 208 private emails he sent;
  - the whitepaper.
- Cleaning removed:
  - quotes and code, diffs and headers;
  - 3 forum posts that were migrated SourceForge threads containing other users' text;
  - repeated sentences.
- Notation features (dates, times) count at most once per document.

### Reference writers
- 8,274 labelled Usenet and forum writers (1995–2012), each with at least 3,000 words.
- Sources: about 2,100 regional groups (uk.\*, scot.\*, ie.\*, can.\*/ont/tor/ott/ab/bc/ubc/kw/uw, ca/ba/la/seattle/tx/dc/chi/ny, aus.\*, nz.\*, za.\*, sg.\*, in.\*) and soc.culture.\* country groups.
- Each writer is labelled by both:
  - the region of their groups; and
  - their own timezone in the Date header (Google Groups posts excluded, since Google stamps Pacific time on everyone).
- US/Canada and UK/Ireland are further separated by email domain (.ca, .ie or a national ISP).
- An extra class, **UKEXP_NA**, covers Brits living in North America:
  - uk.\* posters whose own clock is North American;
  - BritishExpats forum users located in the US or Canada.

| Class | Writers ≥3k words | Writers ≥15k words (validation) |
|---|---|---|
| UK | 3,487 | 949 |
| CAN | 1,521 | 307 |
| US | 942 | 325 |
| AUS | 791 | 244 |
| NZ | 493 | 152 |
| EUR (continental, non-native) | 265 | 76 |
| UKEXP_NA | 242 | 52 |
| SG/MY | 232 | 48 |
| SCOT | 117 | 48 |
| ZA | 87 | 36 |
| IE | 55 | 27 |
| East Asia | 35 | 13 |

India and Japan had too few timezone-verified writers to model.

## Features (319 in the core model)

**Spelling pairs**
- -our/-or, -re/-er, -ise/-ize, -yse/-yze;
- doubled L (travelled/traveled), -ence/-ense, licence/license, -ogue, grey/gray, ae/oe (anaesthetic/anesthetic);
- practise/practice, cheque/check, learnt/learned, judgement/judgment, fulfil/fulfill, and others.

**Grammar and usage**
- got/gotten;
- whilst/while, amongst/among, towards/toward;
- different to/than/from;
- "in future" vs "in the future", "in hospital" vs "in the hospital", "at" vs "on the weekend";
- "fill in" vs "fill out a form", "Monday to Friday" vs "Monday through Friday";
- present perfect vs simple past ("have you already" vs "did you already");
- collective-noun agreement ("the team are/is"), "I suppose/reckon" vs "I guess", "in the post" vs "in the mail", "an historic".

**Notation**
- Mr vs Mr.;
- full stop inside vs outside quotes;
- single vs double quotes;
- day-first vs month-first dates (numeric and written), dotted dates;
- 24-hour clock;
- metric vs imperial units, e.g./eg.

**Region-specific vocabulary**
- England, Scotland, Ireland, Canada, US, Australia, New Zealand, South Africa, India, Singapore/Malaysia.

**Other markers**
- Non-native constructions: "informations", "explain me", "since 3 years", "the possibility to", "until now", "depends of".
- Sound-based misspellings.

Topic-laden features (currencies, "province", "state law") and genre features (function words, double spacing, Oxford comma) are left out of the core model and listed separately.

## Validation

Model 1: per-class beta-binomial and gamma-Poisson distributions, which allow for real writer-to-writer variation, combined naive-Bayes style. Leave-one-out testing on 2,277 writers.

| | |
|---|---|
| Accuracy (12 classes; chance ~8%) | **79.5%** |
| Calibration temperature | 5.4 |
| Recall: US / UK / Canada | 0.86 / 0.85 / 0.84 |
| Recall: Australia / continental Europe / Ireland / Singapore | 0.76 / 0.76 / 0.74 / 0.79 |
| Recall: New Zealand | 0.62 |
| Recall: UKEXP_NA | 0.37 (confused with US/Canada) |
| UK–NZ–Australia confusion | heavy, so the model can't reliably separate these three |

Model 2: multinomial logistic regression, 5-fold cross-validation: **81.0%**.

## Satoshi's feature profile

Share of the Commonwealth variant. Rates are per 10k words.

| Feature | Satoshi | UK | AUS | NZ | CAN | US | UK expats in N. America | Continental Europe |
|---|---|---|---|---|---|---|---|---|
| colour/color (-our) | 14:4 = .78 | .94 | .82 | .88 | .69 | .06 | .31 | .50 |
| -ise vs -ize | 24:75 = .24 | .88 | .77 | .76 | .05 | .05 | .30 | .22 |
| travelled/labelled (-ll-) | 9:0 = 1.0 | .84 | .78 | .80 | .50 | .21 | .42 | .61 |
| maths vs math | 2:0 | .92 | .71 | .77 | .01 | .01 | .26 | .04 |
| day-first numeric dates (per doc) | 6:0 | .95 | .88 | .94 | .23 | .01 | .09 | .72 |
| 24-hour clock | 3:0 | .95 | .94 | .96 | .39 | .85 | .80 | .99 |
| cheque | 2:0 | .98 | .95 | .96 | .86 | .12 | .42 | .34 |
| licence (noun) vs license | 0:8 | .70 | .75 | .56 | .32 | .05 | .21 | .66 |
| "I suppose/reckon" vs "I guess" | 11:34 = .24 | .52 | .44 | .43 | .28 | .29 | .41 | .27 |
| "in future" vs "in the future" | 1:16 | .38 | .38 | .39 | .23 | .09 | .24 | .30 |
| got vs gotten | 12:4 | .97 | .85 | .91 | .69 | .58 | .68 | .75 |
| gotten (/10k) | 0.46 | 0.07 | 0.23 | 0.17 | 0.22 | 0.58 | 0.33 | 0.10 |
| kinda (/10k) | 0.46 | 0.11 | 0.33 | 0.28 | 0.25 | 0.84 | 0.15 | 0.05 |
| "off of" (/10k) | 0.34 | 0.08 | 0.09 | 0.08 | 0.20 | 0.27 | 0.29 | 0.04 |
| "you guys" (/10k) | 0.34 | 0.09 | 0.16 | 0.22 | 0.32 | 0.37 | 0.19 | 0.19 |
| whilst (/10k) | 0 | 1.35 | 0.81 | 0.38 | 0.02 | 0.06 | 0.28 | 0.04 |
| shall (/10k) | 0 | 0.77 | 1.26 | 0.84 | 0.55 | 0.88 | 1.17 | 0.56 |
| bloody (/10k) | 0.11 | 0.57 | 1.47 | 1.25 | 0.10 | 0.18 | 0.37 | 0.35 |
| "the possibility to" (/10k) | 0.46 | 0.01 | 0.01 | 0.00 | 0.01 | 0.01 | 0.01 | 0.05 |
| "until now" (/10k) | 0.34 | 0.06 | 0.06 | 0.06 | 0.04 | 0.07 | 0.04 | 0.07 |

**Verified by hand in context** (`satoshi_kwic.txt`):
- **Dates and times:** day-first numeric dates in his own difficulty table (30/12/2009 …); "since 29/09/2010 16:41"; the network alert "AFTER 15.08.2010 17:05 UTC" (dotted day-first); "on 30 Dec 2009", "on 04 Feb", "on 28 January 2010". No month-first dates in his own prose.
- **Vocabulary:** "cranking away at maths", "the maths work out", "bloody hard", "photo it with your mobile", "rubbish themes", "sceptical", "paper cheques", "boring grey in colour", "I favour the plan", "last line of defence", "analogue", "fulfil the order", "spot on", "square brackets".
- **Quote punctuation:** logical in his own prose (`"receiving addresses".`, `"cornering the market".`). The apparent American cases are UI labels ("New...") and citations.
- **North American forms:** "gotten" ×4, "get off of PBL", "kinda hid the labels", "you guys", "MIT license" / "a good license", "movies".

## Results

Calibrated probabilities from model 1 (core features):

| | Top classes |
|---|---|
| All of Satoshi's prose | **NZ .43, UK .19, AUS .15**, continental Europe .07, UK expats .06; US ≈ 0 |
| Bootstrap over his documents (300 resamples; top class) | NZ 50%, UK 25%, continental Europe 10%, Canada 10%, UK expats 3%, Singapore 3%; **US 0%** |

Feature-set sensitivity, model 1:

| Feature set | Top classes |
|---|---|
| Without features that tech register could confound (licence, -our, -ogue, okay, mobile, -ise, tick, whilst, guess) | UK .35, NZ .32, AUS .17 |
| Spelling only (weak; validation accuracy 47%) | NZ, Scotland, South Africa, AUS: diffuse Commonwealth |
| Vocabulary and grammar only | NZ .25, UK .19, UK expats .16, CAN .12, AUS .10 |

Model 2 (logistic, all prose): **UK .48, CAN .28**, AUS .06, NZ .06, UK expats .05, Ireland .03, continental Europe .01, **US .004**.

Nearest-neighbour check (`knn.json`): among the 25–200 reference writers closest to Satoshi's full profile, compared with each class's share of the data:
- **UK:** 0.82–0.88× (about its share);
- **Canada:** enriched **1.6–2.1×**;
- **New Zealand:** enriched **1.3–3×**;
- **US:** ≈1×;
- **Australia:** depleted (0.2–0.4×);
- **Continental Europe:** none at all.

Satoshi is further from every class average than 78–100% of that class's own members. He is not a textbook writer of any single variety.

## Conclusions

### 1. Not a native writer of American English (high confidence)
- The model gives US under 1% in every configuration and 0% of bootstrap wins.
- He uses colour, travelled/labelled, maths, cheque, grey, defence, analyse, sceptical, day-first dates and the 24-hour clock.
- American-born writers almost never combine these (US class shares 0.01–0.21).

### 2. Spelling and notation are British-type Commonwealth (UK, Ireland, NZ, Australia, South Africa)
- Canada is disfavoured on "maths" (Canadian rate 0.01), "rubbish", "mobile" for phone, "fulfil", "analyse" and day-first dates.
- Canadian writers who lean British do appear among his nearest neighbours, so Canada is not excluded.

### 3. A strong North American informal layer on top
- gotten, kinda, "off of", "you guys", "I guess" (76%), "in the future", license, and mostly -ize.
- Almost no British colloquialisms: no shall, whilst, reckon, mate or cheers; bloody once.
  - Fewer than 5% of UK writers are this sparse, though his technical register explains part of it.
- This mix is the signature of a Commonwealth-educated writer with long exposure to American English: an expat in North America, someone working in American tech culture, or both.
- It fits the activity-hours evidence (quietest 07–13 UTC, i.e. North American night).

### 4. Non-native (continental European) is possible but not supported
- Learner-type phrases are unusually frequent: "the possibility to" ×4, "until now" ×3, "since 10 days ago", one dotted date.
- But his overall profile is furthest from continental Europe of all classes, and no continental European is among his nearest neighbours.
- These phrases look like a personal habit, not interference from a first language.

### 5. Which Commonwealth variety can't be determined from text
- The model can't reliably separate UK, NZ and Australia even for known writers.
- The NZ lead rests on single tokens ("no worries" ×1, never "whilst").
- Best summary: **British-type (England / Ireland / New Zealand) spelling and notation, with heavy North American colloquial overlay.**
- Australian looks less likely; American-born unlikely.

### 6. Deliberate disguise
- Someone faking British English would normally switch to -ise and add British colloquialisms.
- Satoshi does the opposite: mostly -ize, almost no Britishisms, consistent British notation (dates, 24-hour clock, maths).
- That pattern looks like an ingrained habit, not a costume. It is not proof.

## Limitations
- Usenet and forum registers differ from technical writing, so register partly confounds vocabulary rates. Sign-off words such as "cheers" are inflated in Usenet.
- Reference labels come from group region plus timezone. Canadians posting with US-looking domains are lost; Americans in uk.\* groups with North American clocks can contaminate UKEXP_NA.
- India, Japan and East Asia classes are too small. Scotland and Ireland are small.
- Satoshi's decisive tokens are often counted once or twice. The bootstrap shows the posterior shifts between NZ and UK, but never toward the US.
