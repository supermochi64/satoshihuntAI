"""Dialect feature inventory for English varieties (shared by 56/57 and the Satoshi scorer).
ALT  : binary alternations  name -> (regex_A, regex_B)   A = Commonwealth/British-type variant, B = North-American-type variant
       (the classifier does not assume any direction; the labels are only for reading the output).
RATE : lexical / grammatical markers counted per word (variety-specific vocabulary, non-native and 'accent-leak' spellings).
All regexes are applied to quote-stripped prose; case-insensitive unless the name ends with '_cs'.
"""
import re

MON = r"(?:January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\.?"
DAY = r"(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)"
ISE_STEMS = (r"real|organ|recogn|optim|minim|maxim|apolog|critic|emphas|summar|priorit|author|custom|initial|serial|final|normal|util|"
             r"standard|special|synchron|categor|character|memor|visual|legal|privat|sympath|central|general|capital|personal|stabil|"
             r"modern|civil|harmon|immun|item|local|magnet|mechan|mobil|monopol|neutral|patron|penal|polar|popular|public|rational|"
             r"scrutin|social|subsid|symbol|terror|trivial|urban|vandal|victim|global|digit|equal|extern|familiar|formal|internal|"
             r"legitim|liberal|minimal|national|regular|synthes|theor|token|parameter|random|virtual|sanit|desensit|sensit|steril|"
             r"fantas|agon|antagon|jeopard|hypothes|computer|containe|marginal|commercial|industrial|individual|internation|"
             r"rand|vapor|monet|decentral|incentiv|crystal|energ|euthan|fertil|fossil|homogen|ideal|journal|motor|optim|ostrac|"
             r"pressur|prophes|revital|satir|scandal|special|stigmat|summar|tantal|trivial|unional|westernis")
ISE_A = rf"\b(?:{ISE_STEMS})is(?:e|es|ed|er|ers|ing|ation|ations|able)\b"
ISE_B = rf"\b(?:{ISE_STEMS})iz(?:e|es|ed|er|ers|ing|ation|ations|able)\b"
OUR = r"(?:col|fav|hon|behavi|neighb|hum|flav|rum|endeav|sav|vap|rig|arm|parl|od|splend|val|clam|tum|ferv|savi)"
LLW = r"(?:travel|cancel|model|label|signal|level|fuel|counsel|marvel|total|channel|tunnel|dial|duel|quarrel|rival|shovel|panel|initial|pedal|grovel|libel|jewel|enamel|funnel|gravel|snorkel)"

ALT = {
    # ---- spelling ----
    "our":       (rf"\b{OUR}our(?:s|ed|ing|ite|ites|able|ably|ful|less|ism|y)?\b", rf"\b{OUR}or(?:s|ed|ing|ite|ites|able|ably|ful|less|ism|y)?\b"),
    "re_er":     (r"\b(?:centre|centres|centred|theatre|theatres|fibre|fibres|litre|litres|kilometre|kilometres|centimetre|centimetres|millimetre|millimetres|calibre|sombre|spectre|lustre|sabre|meagre|manoeuvre|manoeuvres|reconnoitre)\b",
                  r"\b(?:center|centers|centered|theater|theaters|fiber|fibers|liter|liters|kilometer|kilometers|centimeter|centimeters|millimeter|millimeters|caliber|somber|specter|luster|saber|meager|maneuver|maneuvers|reconnoiter)\b"),
    "ise_ize":   (ISE_A, ISE_B),
    "yse_yze":   (r"\b(?:analys|paralys|catalys|electrolys|breathalys)(?:e|ed|ing|er|ers)\b", r"\b(?:analyz|paralyz|catalyz|electrolyz|breathalyz)(?:e|ed|ing|er|ers)\b"),
    "ll_l":      (rf"\b{LLW}l(?:ed|ing|er|ers|or|ors)\b|\b(?:jewellery|marvellous|woollen|travellers?)\b", rf"\b{LLW}(?:ed|ing|er|ers|or|ors)\b|\b(?:jewelry|marvelous|woolen)\b"),
    "ence_ense": (r"\b(?:defence|defences|offence|offences|pretence)\b", r"\b(?:defense|defenses|offense|offenses|pretense)\b"),
    "licence":   (r"\blicences?\b|\blicenced\b", r"\blicenses?\b"),
    "ogue_cs":   (r"\b(?:catalogue|catalogues|catalogued|monologue|epilogue|travelogue|analogue)\b", r"\b(?:catalog|catalogs|cataloged|monolog|epilog|travelog|analog)\b"),
    "grey_cs":   (r"\bgrey(?:s|ed|ish|ing)?\b", r"\bgray(?:s|ed|ish|ing)?\b"),
    "tyre":      (r"\btyres?\b", r"\b(?:flat|spare|car|new|rear|front|snow|winter|bike|bicycle|worn|bald) tires?\b"),
    "alumin":    (r"\baluminium\b", r"\baluminum\b"),
    "sceptic":   (r"\bsceptic(?:s|al|ally|ism)?\b", r"\bskeptic(?:s|al|ally|ism)?\b"),
    "mould":     (r"\bmould(?:s|y|ed|ing)?\b", r"\bmold(?:s|y|ed|ing)?\b"),
    "plough":    (r"\bplough(?:s|ed|ing)?\b", r"\bplow(?:s|ed|ing)?\b"),
    "pyjamas":   (r"\bpyjamas\b", r"\bpajamas\b"),
    "judgement": (r"\b(?:judgement|judgements|acknowledgement|acknowledgements)\b", r"\b(?:judgment|judgments|acknowledgment|acknowledgments)\b"),
    "ageing":    (r"\bageing\b", r"\baging\b"),
    "fulfil":    (r"\b(?:fulfil|fulfils|fulfilment|enrol|enrols|enrolment|instil|instils|skilful|wilful|distil|distils)\b",
                  r"\b(?:fulfill|fulfills|fulfillment|enroll|enrolls|enrollment|instill|instills|skillful|willful|distill|distills)\b"),
    "ae_oe":     (r"\b(?:anaesthe\w*|paediatr\w*|encyclopaedia\w*|haemo\w*|oestrogen|mediaeval|foetus|foetal|diarrhoea|leukaemia|orthopaedic\w*|faeces|oesophag\w*)\b",
                  r"\b(?:anesthe\w*|pediatr\w*|encyclopedia\w*|hemo\w*|estrogen|medieval|fetus|fetal|diarrhea|leukemia|orthopedic\w*|feces|esophag\w*)\b"),
    "practise":  (r"\b(?:to practise|practising|practised|practises)\b", r"\b(?:to practice|practicing|practiced)\b"),
    "cheque":    (r"\bcheque(?:s|book|books)?\b", r"\b(?:checkbook|checkbooks|paycheck|paychecks|bounced (?:a )?check|cash(?:ed)? (?:a|the|my|your) check|write (?:a|you a|me a) check)\b"),
    "past_t":    (r"\b(?:learnt|spelt|burnt|dreamt|spoilt|leapt|smelt|spilt|knelt|dwelt)\b", r"\b(?:learned|spelled|burned|dreamed|spoiled|leaped|smelled|spilled|kneeled|dwelled)\b"),
    "okay":      (r"\bOK\b|\bok\b", r"\bokay\b"),
    "eg_ie":     (r"\b(?:eg|ie)\b(?=[ ,])", r"\b(?:e\.g\.|i\.e\.)"),
    # ---- grammar / usage ----
    "got_gotten":(r"\b(?:have|has|had|'ve|'d|having|haven't|hasn't|hadn't) got\b(?! to)", r"\bgotten\b"),
    "whilst":    (r"\bwhilst\b", r"\bwhile\b"),
    "amongst":   (r"\bamongst\b", r"\bamong\b"),
    "amidst":    (r"\bamidst\b", r"\bamid\b"),
    "towards":   (r"\b(?:towards|afterwards)\b", r"\b(?:toward|afterward)\b"),
    "anyways":   (r"\banyway\b", r"\banyways\b"),
    "diff_to":   (r"\bdifferent to\b", r"\bdifferent than\b"),
    "diff_from": (r"\bdifferent from\b", r"\bdifferent than\b"),
    "in_future": (r"\bin future\b", r"\bin the future\b"),
    "hospital":  (r"\b(?:in|to|from) hospital\b", r"\b(?:in|to|from) the hospital\b"),
    "weekend":   (r"\bat (?:the )?weekends?\b", r"\bon (?:the )?weekends?\b"),
    "fill_form": (r"\bfill(?:ed|ing|s)? in (?:the|a|this|that|your|an|my) (?:\w+ )?form", r"\bfill(?:ed|ing|s)? out (?:the|a|this|that|your|an|my) (?:\w+ )?form"),
    "through":   (rf"\b{DAY} to {DAY}\b", rf"\b{DAY} (?:through|thru) {DAY}\b"),
    "perfect":   (r"\b(?:have you|has he|has she|have they|has it|have we|i've|we've) (?:already|just|ever)\b", r"\b(?:did you|did he|did she|did they|did it|did we|i|we) (?:already|just) (?:did|went|saw|got|made|sent|told|had|bought|ate|finished)\b|\bdid you ever\b"),
    "collective":(r"\b(?:government|team|company|committee|board|council|management|bank|firm|club|band|staff) (?:are|were|have)\b", r"\b(?:government|team|company|committee|board|council|management|bank|firm|club|band|staff) (?:is|was|has)\b"),
    "guess":     (r"\bi (?:suppose|reckon|expect)\b", r"\bi guess\b"),
    "post_mail": (r"\b(?:in|by|through) the post\b|\bby post\b|\bpostman\b", r"\b(?:in|by|through) the mail\b|\bby mail\b|\bmailman\b"),
    "an_h":      (r"\ban (?:historic|historical|hotel|hypothesis|heroic|horrific|habitual|hereditary)\b", r"\ba (?:historic|historical|hotel|hypothesis|heroic|horrific|habitual|hereditary)\b"),
    # ---- punctuation / notation (case-sensitive) ----
    "mr_cs":     (r"\b(?:Mr|Mrs|Dr|Ms) [A-Z]", r"\b(?:Mr|Mrs|Dr|Ms)\. [A-Z]"),
    "qpunct_cs": (r"\"[A-Za-z][^\"\n]{1,80}[A-Za-z0-9)]\"[.,]", r"\"[A-Za-z][^\"\n]{1,80}[.,]\""),
    "qmark_cs":  (r"(?<=\s)'[A-Za-z][^'\n]{3,60} [^'\n]{1,60}[A-Za-z.!?]'(?=[\s.,;:!?)])", r"(?<=\s)\"[A-Za-z][^\"\n]{3,60} [^\"\n]{1,60}[A-Za-z.!?]\"(?=[\s.,;:!?)])"),
    "datew_cs":  (rf"\b\d{{1,2}}(?:st|nd|rd|th)? (?:of )?{MON}(?:,? \d{{4}})?\b", rf"\b{MON} \d{{1,2}}(?:st|nd|rd|th)?\b"),
    "date_num":  (r"\b(?:1[3-9]|2\d|3[01])/(?:0?[1-9]|1[0-2])/(?:\d{2}|\d{4})\b", r"\b(?:0?[1-9]|1[0-2])/(?:1[3-9]|2\d|3[01])/(?:\d{2}|\d{4})\b"),
    "clock24":   (r"\b(?:1[3-9]|2[0-3]):[0-5]\d\b", r"\b(?:[1-9]|1[0-2])(?::[0-5]\d)? ?(?:pm|p\.m\.)\b"),
    "units":     (r"\b\d+(?:\.\d+)? ?(?:km|kms|kilometres?|kilometers?|kg|kgs|kilos?|metres?|cm|mm|litres?|liters?|celsius|degrees c)\b|°C",
                  r"\b\d+(?:\.\d+)? ?(?:miles?|mph|feet|foot|ft|inches|inch|lbs?|fahrenheit|gallons?|yards?|degrees f)\b|°F"),
    "dblspace":  (r"[a-z\)][.?!]  +[A-Z]", r"[a-z\)][.?!] [A-Z]"),
    "oxford":    (r"\b\w+, \w+, (?:and|or) \w+", r"\b\w+, \w+ (?:and|or) \w+"),
    # ---- lexical alternations ----
    "maths":     (r"\bmaths\b", r"\bmath\b(?![.(_])"),
    "mobile":    (r"\bmobile (?:phone|phones|number|numbers)\b|\b(?:my|your|his|her|their|a|the) mobile\b(?! (?:app|apps|device|devices|version|platform|web|site|browser|client|computing|internet|data|broadband|network))",
                  r"\b(?:cell ?phones?|cellular phones?|cell numbers?)\b|\b(?:my|your|his|her|their) cell\b"),
    "flat":      (r"\b(?:my|our|a|the|his|her|their|rented|council) flat\b(?! (?:rate|fee|file|files|panel|screen|tax|out|line|surface|tire|tyre|structure|model|namespace|list|hierarchy|price|fees|rates))",
                  r"\bapartments?\b"),
    "holiday":   (r"\b(?:on|for|summer|a|my|our|christmas|annual) holidays?\b", r"\b(?:on|for|summer|a|my|our|christmas|annual) vacations?\b"),
    "autumn":    (r"\bautumn\b", r"\b(?:in the|this|last|next|early|late) fall\b"),
    "rubbish":   (r"\brubbish\b", r"\bgarbage\b"),
    "petrol":    (r"\bpetrol\b", r"\bgasoline\b|\bgas (?:station|stations|price|prices|tank|mileage|pump|pumps)\b|\btank of gas\b"),
    "motorway":  (r"\bmotorways?\b", r"\b(?:freeways?|interstates?)\b"),
    "pavement":  (r"\bpavements?\b", r"\bsidewalks?\b"),
    "postcode":  (r"\bpost ?codes?\b", r"\bzip ?codes?\b"),
    "cv":        (r"\b(?:my|your|a|his|her|the) CV\b|\bcurriculum vitae\b", r"\b(?:my|your|a|his|her|the) r[eé]sum[eé]s?\b|\br[eé]sum[eé]s\b"),
    "torch":     (r"\btorch(?:es)?\b(?! ?(?:relay|bearer|song))", r"\bflashlights?\b"),
    "carpark":   (r"\bcar ?parks?\b", r"\bparking lots?\b"),
    "mum":       (r"\b(?:my|your|his|her|their|our) mum\b", r"\b(?:my|your|his|her|their|our) mom\b"),
    "film":      (r"\bfilms?\b", r"\bmovies?\b"),
    "football":  (r"\bfootball\b", r"\bsoccer\b"),
    "uni":       (r"\b(?:at|to|in|from|go to) uni\b|\b(?:at|to|from) university\b", r"\b(?:at|to|in|from) college\b"),
    "bin":       (r"\b(?:in|into) (?:the|a) bin\b|\bwheelie bins?\b|\bdustbins?\b", r"\b(?:trash|garbage) (?:can|cans|bin|bins)\b"),
    "brackets":  (r"\b(?:in|inside|within|between) (?:round |square )?brackets\b", r"\b(?:in|inside|within|between) parenthes[ie]s\b"),
    "tick":      (r"\btick (?:the|a|this|that) box\b|\bticked\b|\btick ?box\b", r"\bcheck (?:the|a|this|that) box\b|\bcheck ?marks?\b|\bcheckbox(?:es)?\b"),
    "ring_call": (r"\bgive (?:me|you|him|her|them|us) a ring\b|\bring (?:me|you|him|her|them|us) (?:up|back|on|at|tomorrow|later|now)\b", r"\bgive (?:me|you|him|her|them|us) a call\b|\bcall (?:me|you|him|her|them|us) (?:up|back|tomorrow|later)\b"),
    "trousers":  (r"\btrousers\b", r"\bpants\b"),
    "lorry":     (r"\blorr(?:y|ies)\b", r"\btrucks?\b"),
    "queue_line":(r"\b(?:queue up|queued up|queueing up|queuing up|join(?:ed)? the queue|long queues?)\b", r"\b(?:stand(?:ing)? in line|wait(?:ing|ed)? in line|long lines? (?:at|of|outside|for))\b"),
}

RATE = {
    # British (England) informal / lexical
    "uk_bloody": r"\bbloody\b", "uk_brilliant": r"\bbrilliant\b", "uk_cheers": r"\bcheers\b", "uk_mate": r"\bmate\b", "uk_reckon": r"\breckon\b",
    "uk_bloke": r"\bblokes?\b", "uk_dodgy": r"\bdodgy\b", "uk_knackered": r"\bknackered\b", "uk_chuffed": r"\bchuffed\b", "uk_gutted": r"\bgutted\b",
    "uk_whinge": r"\bwhing(?:e|es|ed|ing)\b", "uk_faff": r"\bfaff(?:ing)?\b", "uk_loo": r"\bloo\b", "uk_telly": r"\btelly\b", "uk_quid": r"\bquid\b",
    "uk_fortnight": r"\bfortnights?\b", "uk_sorted": r"\b(?:get|got|getting|all) sorted\b|\bsorted out\b", "uk_spot_on": r"\bspot on\b",
    "uk_innit": r"\binnit\b", "uk_bugger": r"\bbugger\b", "uk_sod": r"\bsod\b", "uk_arse": r"\barse\b", "uk_shall": r"\bshall\b",
    "uk_shant": r"\bshan't\b", "uk_neednt": r"\bneedn't\b", "uk_have_got": r"\b(?:i've|you've|we've|they've|i have|you have) got (?:a|an|the|some|no|to)\b",
    "uk_fancy": r"\bfancy (?:a|it|that|going)\b", "uk_lovely": r"\blovely\b", "uk_cheeky": r"\bcheeky\b", "uk_proper": r"\bproper (?:job|good|bad)\b",
    "uk_rubbish": r"\brubbish\b", "uk_pub": r"\bpubs?\b", "uk_pound_sign": r"£", "uk_pence": r"\bpence\b", "uk_programme": r"\bprogrammes?\b",
    "uk_mobile": r"\bmobile phone\b", "uk_maths": r"\bmaths\b", "uk_whilst": r"\bwhilst\b", "uk_amongst": r"\bamongst\b", "uk_learnt": r"\blearnt\b",
    "uk_got": r"\b(?:have|has|had|'ve) got\b", "uk_quite": r"\bquite\b", "uk_rather": r"\brather\b", "uk_bit_of": r"\ba bit (?:of|more|less)\b",
    # Scottish
    "sc_wee": r"\bwee\b", "sc_aye": r"\baye\b", "sc_outwith": r"\boutwith\b", "sc_nae": r"\b(?:dinnae|cannae|willnae|wouldnae|didnae|isnae|disnae)\b",
    "sc_bairn": r"\bbairns?\b", "sc_dreich": r"\bdreich\b", "sc_numpty": r"\bnumpty\b", "sc_glaikit": r"\bglaikit\b", "sc_ken": r"\bye ken\b",
    # Irish
    "ie_craic": r"\bcraic\b", "ie_amnt": r"\bamn't\b", "ie_eejit": r"\beejits?\b", "ie_feck": r"\bfeck(?:ing)?\b", "ie_gobshite": r"\bgobshites?\b",
    "ie_giving_out": r"\bgiving out (?:to|about)\b", "ie_after_ing": r"\b(?:i'm|i am|he's|she's|we're|they're) after \w+ing\b",
    "ie_so_it_is": r"\bso (?:it|i|he|she) (?:is|was|did|does)\b(?=[.!])", "ie_grand": r"\b(?:it's|that's|we're|i'm|be) grand\b", "ie_gardai": r"\bgarda(?:i|í)?\b",
    "ie_ye": r"\bye (?:are|have|were|can|should|know)\b", "ie_your_man": r"\byour (?:man|one)\b", "ie_fair_play": r"\bfair play\b",
    # Canadian
    "ca_eh": r",? eh\?|, eh\b", "ca_toque": r"\b(?:toque|tuque)s?\b", "ca_washroom": r"\bwashrooms?\b", "ca_loonie": r"\b(?:loonies?|toonies?|twonies?)\b",
    "ca_double_double": r"\bdouble-double\b", "ca_keener": r"\bkeeners?\b", "ca_hydro": r"\bhydro (?:bill|bills|rates?|one|quebec|company|line|lines|pole)\b",
    "ca_pop": r"\b(?:can|bottle|glass|cans|bottles) of pop\b", "ca_chesterfield": r"\bchesterfield\b", "ca_parkade": r"\bparkades?\b",
    "ca_eavestrough": r"\beavestroughs?\b", "ca_serviette": r"\bserviettes?\b", "ca_grade": r"\bin grade (?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\b",
    "ca_timmies": r"\b(?:tim hortons|tim horton's|timmies|timmy's)\b", "ca_bachelor": r"\bbachelor (?:apartment|suite)\b", "ca_zed": r"\bzed\b",
    "ca_province": r"\bprovinces?\b|\bprovincial\b", "ca_riding": r"\b(?:his|her|the) riding\b", "ca_cdn": r"\bcdn\b|\bc\$",
    # US
    "us_yall": r"\b(?:y'all|ya'll|yall)\b", "us_awesome": r"\bawesome\b", "us_dude": r"\bdude\b", "us_you_guys": r"\byou guys\b",
    "us_gonna": r"\b(?:gonna|wanna|gotta)\b", "us_gotten": r"\bgotten\b", "us_math": r"\bmath\b(?![.(_])", "us_zip": r"\bzip ?codes?\b",
    "us_faucet": r"\bfaucets?\b", "us_realtor": r"\brealtors?\b", "us_freshman": r"\b(?:freshman|sophomore)\b", "us_elevator": r"\belevators?\b",
    "us_state": r"\b(?:state|federal) (?:law|laws|government|taxes?)\b", "us_county": r"\bcounty\b", "us_kinda": r"\b(?:kinda|sorta)\b",
    "us_real_adv": r"\breal (?:good|bad|quick|fast|easy|nice|hard)\b", "us_cent": r"\b\d+ ?cents?\b", "us_dollar": r"\$\d",
    "us_mad_adv": r"\bmad (?:props|skills)\b", "us_fall": r"\b(?:in the|this|last|next) fall\b", "us_vacation": r"\bvacations?\b",
    # Australian / New Zealand
    "au_arvo": r"\barvos?\b", "au_heaps": r"\bheaps (?:of|more|better|easier|faster|bigger|cheaper)\b", "au_no_worries": r"\bno worries\b",
    "au_ute": r"\butes?\b", "au_servo": r"\bservos?\b", "au_brekkie": r"\bbrekkie\b", "au_esky": r"\besky\b", "au_doona": r"\bdoonas?\b",
    "au_stoked": r"\bstoked\b", "au_bogan": r"\bbogans?\b", "au_footy": r"\bfooty\b", "au_gday": r"\bg'day\b", "au_crikey": r"\bcrikey\b",
    "au_bludger": r"\bbludg(?:er|ers|ing)\b", "au_sunnies": r"\bsunnies\b", "au_mozzie": r"\bmozzies?\b", "au_fair_dinkum": r"\bfair dinkum\b",
    "au_keen": r"\bkeen (?:on|to|as)\b", "au_uni": r"\buni\b", "au_reckon": r"\breckon\b", "au_aud": r"\baud\b|\ba\$",
    "nz_sweet_as": r"\bsweet as\b", "nz_chur": r"\bchur\b", "nz_jandals": r"\bjandals?\b", "nz_togs": r"\btogs\b", "nz_chilly_bin": r"\bchilly bins?\b",
    "nz_bach": r"\bbach\b(?! ?(?:'s|johann|j\.?s\.?|cantata|fugue))", "nz_kiwi": r"\bkiwis?\b", "nz_maori": r"\bm[aā]ori\b", "nz_nzd": r"\bnz\$|\bnzd\b",
    # South African
    "za_now_now": r"\bnow now\b", "za_robot": r"\brobots? (?:turned|at the|was red|were)\b", "za_braai": r"\bbraai\w*\b", "za_lekker": r"\blekker\b",
    "za_howzit": r"\bhowzit\b", "za_eish": r"\beish\b", "za_bakkie": r"\bbakkies?\b", "za_ja": r"\bja\b", "za_rand": r"\b(?:rand|zar)\b",
    # Indian / South Asian
    "in_kindly": r"\bkindly\b", "in_needful": r"\bdo the needful\b", "in_revert": r"\brevert (?:back )?(?:to (?:you|me|us)|with)\b", "in_prepone": r"\bprepone\w*\b",
    "in_updation": r"\bupdation\b", "in_itself": r"\b(?:today|now|here|there|tomorrow) itself\b", "in_lakh": r"\b(?:lakhs?|crores?)\b",
    "in_out_of_station": r"\bout of station\b", "in_cousin_brother": r"\bcousin (?:brother|sister)\b", "in_yaar": r"\byaar\b", "in_doubt": r"\b(?:i have a|my|small) doubt\b",
    "in_pass_out": r"\bpass(?:ed)? out (?:of|from) (?:college|school|university)\b", "in_the_same": r"\b(?:find|send|forward|check) the same\b",
    # Singapore / Malaysia
    "sg_lah": r"\blah\b", "sg_leh": r"\bleh\b", "sg_lor": r"\blor\b", "sg_can_or_not": r"\bcan or not\b", "sg_alamak": r"\balamak\b",
    "sg_kiasu": r"\bkiasu\b", "sg_already_final": r"\b\w+ already[.!?]", "sg_hor": r"\bhor\b",
    # non-native (L2) markers
    "l2_mass_plural": r"\b(?:informations|softwares|advices|feedbacks|researches|equipments|evidences|knowledges|furnitures|homeworks|hardwares|staffs)\b",
    "l2_explain_me": r"\bexplain (?:me|him|her|us|them)\b", "l2_discuss_about": r"\bdiscuss(?:ed|ing)? about\b", "l2_since_years": r"\bsince \d+ (?:years|months|days|weeks)\b",
    "l2_more_easy": r"\bmore (?:easy|simple|fast|cheap|big|small|quick|safe|large|short|long|hard|strong)\b", "l2_make_photo": r"\bmake (?:a )?(?:photos?|pictures?|party|sport)\b",
    "l2_depends_of": r"\bdepends? of\b", "l2_until_now": r"\buntil now\b", "l2_in_internet": r"\bin (?:the )?internet\b", "l2_how_it_works": r"\bhow (?:it|this) works\?",
    "l2_possibility_to": r"\bpossibility to\b", "l2_lowercase_i_cs": r"(?<=[ ,])i(?=[ ',])", "l2_actual": r"\bthe actual (?:version|situation|state)\b",
    "l2_return_back": r"\breturn back\b", "eu_dotdate": r"\b(?:0?[1-9]|[12]\d|3[01])\.(?:0?[1-9]|1[0-2])\.(?:19|20)\d\d\b", "l2_informations": r"\binformations\b",
    # 'accent leak' / phonological-orthographic spellings (education-sensitive, weakly accent-related)
    "ph_should_of": r"\b(?:should|could|would|must|might) of\b", "ph_then_than": r"\b(?:more|less|better|rather|other|faster|larger|smaller|higher|lower|worse|bigger|easier|cheaper) then\b",
    "ph_than_then": r"\band than\b", "ph_loose": r"\b(?:to|will|would|could|might|don't|not|can|gonna|you) loose\b",
    "ph_your_youre": r"\byour (?:going|welcome|right|not|probably|wrong|being)\b", "ph_its_its": r"\bit's own\b|\bits (?:a|not|been|going|just|very)\b",
    "ph_weather": r"\bweather or not\b", "ph_alot": r"\balot\b", "ph_elision": r"\b(?:febuary|libary|probly|prolly|supposably|expresso|excape|nucular|irregardless|heighth|athelete|mischievious|sherbert|reconize|artic)\b",
    "ph_were_where": r"\bwere (?:is|are|was|do|did|can)\b", "ph_of_off": r"\boff of\b", "ph_defiantly": r"\bdefiantly\b",
    # function words (L2 / genre)
    "fw_the": r"\bthe\b", "fw_a": r"\b(?:a|an)\b", "fw_shall": r"\bshall\b", "fw_whom": r"\bwhom\b", "fw_got": r"\bgot\b",
}

_ALT = {k: (re.compile(a, 0 if k.endswith("_cs") else re.I), re.compile(b, 0 if k.endswith("_cs") else re.I)) for k, (a, b) in ALT.items()}
_RATE = {k: re.compile(v, 0 if k.endswith("_cs") else re.I) for k, v in RATE.items()}
NAMES = [f"{k}:A" for k in ALT] + [f"{k}:B" for k in ALT] + list(RATE)


CAP1 = {"date_num", "datew_cs", "clock24"}           # notation habits: presence per document (a pasted table must not dominate)
_CODE = re.compile(r"[{};]|==|->|::|#include|^\s*(?:---|\+\+\+|@@|diff |Index: |\$ |> )|^\s*(?:From|Sent|To|Cc|Subject|Date|Newsgroups|Message-ID|Quote from):|Posted:|"
                   r"Subscribe/unsubscribe|mailman/listinfo|^\s*\w+\(.*\)\s*$", re.M)
_HEX = re.compile(r"\b[0-9a-fA-F]{16,}\b")
_URL = re.compile(r"https?://\S+|www\.\S+|\S+@\S+\.\w+")


def prose(text, seen=None):
    """Same cleaning for Satoshi and references: drop code/diff/header/footer lines, mask hex+URLs, normalise nbsp,
    drop sentences already seen (dedup across one author's corpus when `seen` set is passed)."""
    text = (text or "").replace("\xa0", " ").replace("\r", "")
    keep = []
    for line in text.split("\n"):
        if line.lstrip().startswith(">"): continue
        if _CODE.search(line): continue
        line = _URL.sub(" URL ", _HEX.sub("HEX", line))
        keep.append(line)
    t = "\n".join(keep)
    if seen is None: return t
    out = []
    for s in re.split(r"(?<=[.!?])(?=\s)", t):
        k = re.sub(r"\s+", " ", s).strip().lower()
        if len(k) > 25:
            if k in seen: continue
            seen.add(k)
        out.append(s)
    return "".join(out)


def extract(text):
    """counts dict for one prose text (already quote-stripped and passed through prose())."""
    c = {}
    for k, (a, b) in _ALT.items():
        na, nb = len(a.findall(text)), len(b.findall(text))
        if k in CAP1: na, nb = min(na, 1), min(nb, 1)
        if k == "diff_from": na = len(re.findall(r"\bdifferent from\b", text, re.I))
        if na: c[f"{k}:A"] = na
        if nb: c[f"{k}:B"] = nb
    for k, r in _RATE.items():
        n = len(r.findall(text))
        if n: c[k] = n
    c["words"] = len(text.split())
    return c


def contexts(text, key, width=70, maxn=10):
    """KWIC lines for a feature key ('name:A', 'name:B' or rate name) -- used for manual verification."""
    if ":" in key:
        k, s = key.split(":"); r = _ALT[k][0 if s == "A" else 1]
    else: r = _RATE[key]
    return [text[max(0, m.start() - width):m.end() + width].replace("\n", " ") for m in list(r.finditer(text))[:maxn]]
