/*
 * Development mock for the ranking site.
 * Loaded ONLY when data/candidates.js is missing (window.SATOSHI_RANKING undefined).
 * Every name and number here is fictional placeholder data that exercises the schema
 * in research_notes/Publication package/spec.md. It describes no real person.
 */
(function () {
  "use strict";
  var M = 7637313, C = 0.5, PNONE = 0.46;
  var K = (C / M) / ((1 - C) / PNONE); // posterior per unit LR

  var seed = 20081031;
  function rnd() { seed = (seed * 1103515245 + 12345) % 2147483648; return seed / 2147483648; }
  function r2(x) { return Math.round(x * 1000) / 1000; }

  var kinds = ["public_candidate", "precursor_author", "screen_lead", "claimant", "group"];
  var channels = [
    { id: "precursor", label: "Precursor design", controllable: false, description: "Published, attributed precursor work (prior over 20 slots, PI = 0.2)." },
    { id: "knowledge", label: "Domain knowledge", controllable: false, description: "Topic-share likelihood ratios from the candidate's own corpus; enters as max(1, (1 - W) + W LR)." },
    { id: "code_robust", label: "Robust code comparison", controllable: false, description: "Layout-free code views calibrated on true author pairs." },
    { id: "prose", label: "Prose verifier", controllable: true, description: "Authorship verifier; controllable, so it enters only through the disguise mixture and can only raise a score." },
    { id: "timing", label: "Posting hours", controllable: true, description: "Clock and hours of activity; controllable, description only." },
    { id: "hard_trace", label: "Hard trace", controllable: false, description: "Network, host, on-chain or artefact evidence." },
    { id: "alibi", label: "Physical alibi", controllable: false, description: "Two-sided hard negatives such as a documented alibi during an operator action." }
  ];

  var named = [
    ["alpha", "Candidate Alpha", "public_candidate", 4.92, "OPEN", "Placeholder: inventor of a proof-of-work precursor"],
    ["beta", "Candidate Beta", "precursor_author", 4.68, "OPEN", "Placeholder: author of a distributed money proposal"],
    ["gamma", "Candidate Gamma", "public_candidate", 4.64, "OPEN", "Placeholder: author of a property-title design"],
    ["delta", "Candidate Delta", "precursor_author", 4.58, "OPEN", "Placeholder: inventor of blind signatures"],
    ["epsilon", "Candidate Epsilon", "public_candidate", 4.34, "REJECTED_CONDITIONAL", "Placeholder: early recipient; sole-operator alibi"],
    ["zeta", "Candidate Zeta", "precursor_author", 3.9, "OPEN", "Placeholder: timestamping precursor; never publicly proposed"],
    ["eta", "Candidate Eta", "precursor_author", 3.6, "WEAK", "Placeholder: hash-tree precursor; never publicly proposed"],
    ["theta", "Candidate Theta", "public_candidate", 1.41, "OPEN", "Placeholder: named by a 2014 magazine story"],
    ["iota", "Candidate Iota", "public_candidate", 1.32, "OPEN", "Placeholder: early forum participant"],
    ["kappa", "Candidate Kappa", "public_candidate", 0.93, "OPEN", "Placeholder: exchange founder"],
    ["lambda", "Candidate Lambda", "group", 0.56, "WEAK", "Placeholder: three patent co-applicants (one of them)"],
    ["mu", "Candidate Mu", "claimant", -2.0, "REJECTED", "Placeholder: public claimant; court finding against"],
    ["nu", "Candidate Nu", "claimant", -1.0, "REJECTED", "Placeholder: unsigned claim"],
    ["xi", "Candidate Xi", "public_candidate", 0.0, "OPEN", "Placeholder: proposed by a commentator, no evidence either way"],
    ["omicron", "Candidate Omicron", "public_candidate", -0.52, "REJECTED_CONDITIONAL", "Placeholder: second-hand activity pairs"],
    ["pi", "Candidate Pi", "public_candidate", -0.30, "OPEN", "Placeholder: conditional on a 2014 post"]
  ];
  var venues = ["Slashdot account", "Mailing-list author", "Usenet poster", "Forum account", "Reddit account", "Code-screen developer"];
  var roles = ["Windows systems programmer", "cryptography hobbyist", "network engineer", "C++ developer", "economics commentator", "security researcher"];

  function sens(lr, fusion) {
    var p = K * Math.pow(10, lr);
    if (fusion) return { "PI0": p, "PI0.05": p, "PI0.5": p, "Q0.5": p * (0.7 + rnd() * 0.6), "Q0.95": p * (0.5 + rnd() * 0.4) };
    return { "PI0": p * 1e-4, "PI0.05": p * 0.26, "PI0.5": p * 2.3, "Q0.5": p * (0.9 + rnd()), "Q0.95": p * (0.4 + rnd() * 0.4) };
  }
  function fitFor(lr, kind) {
    return {
      precursor: kind === "precursor_author" ? 1 : r2(rnd() * 0.3),
      knowledge: r2(Math.min(1, Math.max(0, lr / 5 + rnd() * 0.2))),
      code: r2(rnd() * 0.5),
      prose: r2(rnd() * 0.6),
      hard_trace: r2(rnd() < 0.15 ? rnd() * 0.6 : 0),
      opportunity: r2(0.5 + rnd() * 0.5)
    };
  }
  function evidenceFor(lr) {
    var ev = [
      { channel: "knowledge", controllable: false, direction: "for", log10_lr: r2(lr * 0.6), title: "Topic share: proof-of-work (placeholder)", detail: "Share of messages on the topic exceeds the population threshold in two corpora.", source: "analysis/results/fusion/named_rank.json" },
      { channel: "prose", controllable: true, direction: "for", log10_lr: r2(Math.max(0.05, lr * 0.08)), title: "Verifier score after disguise damping", detail: "Score 1.05 against the reference; enters through the mixture max(1, (1-Q) LR + Q).", source: "analysis/scripts/215_fusion.py" },
      { channel: "timing", controllable: true, direction: "neutral", log10_lr: 0, title: "Posting hours", detail: "Hours differ from the reference profile. Description only; cannot count against under the obfuscation rule.", source: "research/fusion_2026-11-22.md" },
      { channel: "code_robust", controllable: false, direction: "neutral", log10_lr: 0, title: "Robust code view rank 3,002 of 8,668", detail: "Inside the null band of the calibration.", source: "analysis/results/code_views" }
    ];
    if (lr > 3) ev.unshift({ channel: "precursor", controllable: false, direction: "for", log10_lr: r2(lr * 0.55), title: "Cited precursor design", detail: "Attributed published design in the precursor slots.", source: "white paper references" });
    if (lr < 0) ev.push({ channel: "alibi", controllable: false, direction: "against", log10_lr: r2(lr), title: "Hard negative (placeholder)", detail: "Two-sided hard negative from a documented finding.", source: "court record (placeholder)" });
    return ev;
  }

  var cands = [];
  named.forEach(function (n) {
    var lr = n[3];
    cands.push({
      id: n[0], display_name: n[1], named: true, kind: n[2],
      proposed_by: n[2] === "precursor_author" && lr < 4 ? [] : [{ who: "Placeholder magazine", year: 2011 + Math.floor(rnd() * 10), source: "https://example.org/placeholder" }],
      tagline: n[5], status: n[4],
      status_reason: n[4] === "OPEN" ? "No hard evidence against." : "Placeholder hard negative.",
      log10_lr: lr, sensitivity: sens(lr, false), fit: fitFor(lr, n[2]), evidence: evidenceFor(lr),
      tests: [
        { name: "Verifier v6 (crypto lists)", result: "rank " + (1 + Math.floor(rnd() * 700)) + " of 750", calibration: "true author top-1 in 95 % of natural cases; not calibrated for disguise", verdict: "neutral" },
        { name: "Code views 150 (robust)", result: "rank " + (1 + Math.floor(rnd() * 8000)) + " of 8,668", calibration: "true pairs median rank 4", verdict: lr > 4 ? "weak for" : "neutral" }
      ],
      summary: "Placeholder summary. The likelihood ratio rests mostly on the knowledge and precursor families. Controllable channels are described but cannot lower the score. The posterior stays far below one per cent.",
      "for": ["Placeholder: attributed precursor design", "Placeholder: deep domain knowledge in the data"],
      against: lr < 0 ? ["Placeholder: documented hard negative"] : [],
      description: ["Description only, not evidence: writing habits differ from the reference.", "Description only, not evidence: posting hours differ."],
      key_dates: [{ date: "1997-03-28", event: "Placeholder design announced" }, { date: "2004-08", event: "Placeholder paper" }, { date: "2010-12-12", event: "Placeholder later activity" }]
    });
  });
  for (var i = 0; i < 92; i++) {
    var lr = r2(4.25 - i * 0.034 - rnd() * 0.05);
    var code = "L-" + String(100 + ((i * 37) % 900)).padStart(3, "0");
    cands.push({
      id: code.toLowerCase(), display_name: "Lead " + code + ": " + venues[i % venues.length] + ", " + roles[(i * 5) % roles.length],
      named: false, kind: "screen_lead", proposed_by: [], tagline: venues[i % venues.length] + ", 2003-2009; knowledge and prose screens",
      status: rnd() < 0.7 ? "OPEN" : "WEAK", status_reason: "Fusion identity; no hard evidence either way.",
      log10_lr: lr, sensitivity: sens(lr, true), fit: fitFor(lr, "screen_lead"), evidence: evidenceFor(lr),
      tests: [{ name: "Fusion model (215)", result: "rank " + (i + 1) + " of 7,637,313", calibration: "simulation: true author in top 100 in 3 % of runs", verdict: "weak for" }],
      summary: "Placeholder codenamed lead from our own screens.",
      "for": ["Placeholder: topic share above threshold"], against: [], description: ["Description only, not evidence: spelling habits."],
      key_dates: [{ date: "2005", event: "First post in venue" }, { date: "2009", event: "Last post in venue" }]
    });
  }
  cands.forEach(function (c) { c.posterior = K * Math.pow(10, c.log10_lr); });
  cands.sort(function (a, b) { return b.posterior - a.posterior || b.log10_lr - a.log10_lr || (a.display_name < b.display_name ? -1 : 1); });
  var top = cands.slice(0, 100), rest = cands.slice(100).filter(function (c) { return c.named; });
  var listed = top.reduce(function (s, c) { return s + c.posterior; }, 0);
  var all = top.concat(rest);
  all.forEach(function (c, j) { c.rank = j + 1; c.share_listed = c.posterior / listed; c.beyond_top100 = j >= 100; });

  var hist = [];
  for (var b = -3; b < 6; b++) hist.push({ lo: b, hi: b + 1, count: Math.round(M * Math.exp(-Math.abs(b - 0.2) * 2.6)) + (b === 4 ? 6 : 0) });

  window.SATOSHI_RANKING = {
    meta: {
      mock: true,
      generated: "2026-11-26",
      model: "MOCK DATA (placeholder) - fusion v2 (215/217) + publication merge 240",
      universe_size: M, prior_in_data: C, p_none: PNONE,
      settings: { PI: 0.2, Q: 0.8, W: 0.5, EPS: 1e-5 },
      n_listed: 100,
      headline: "Mock data: nobody is identified; the best posterior is " + (all[0].posterior * 100).toFixed(2) + "\u00a0%.",
      key_numbers: [
        { label: "Identities scored", value: "7,637,313", note: "units in the fusion universe" },
        { label: "Best log10 LR", value: all[0].log10_lr.toFixed(2), note: "strongest evidence for any one identity" },
        { label: "Share of the listed 100", value: (listed / (listed + PNONE) * 100).toFixed(1) + "\u00a0%", note: "probability mass inside the list" },
        { label: "Nulls recorded", value: "41", note: "methods that found nothing" }
      ],
      channels: channels,
      nulls: [
        { title: "Whole-corpus prose verifier", detail: "No account clears the calibrated threshold after disguise damping.", source: "research/patterns_log.md" },
        { title: "On-chain clustering", detail: "No link from early coinbase outputs to a known identity.", source: "analysis/results" },
        "Placeholder null as a plain string"
      ],
      sensitivity_table: [
        { setting: "main (PI 0.2, Q 0.8)", best_posterior: all[0].posterior, p_none: 0.46 },
        { setting: "PI 0", best_posterior: all[0].sensitivity.PI0, p_none: 0.49 },
        { setting: "PI 0.5", best_posterior: all[0].sensitivity["PI0.5"], p_none: 0.41 },
        { setting: "Q 0.5", best_posterior: all[0].sensitivity["Q0.5"], p_none: 0.45 },
        { setting: "Q 0.95", best_posterior: all[0].sensitivity["Q0.95"], p_none: 0.47 }
      ],
      lr_histogram: hist,
      disclaimer: "This ranking reports the output of a probabilistic model applied to public data under stated assumptions. A position in this list is not an accusation and is not evidence that anyone is Satoshi Nakamoto. No candidate's posterior exceeds a few per cent, and the model assigns the largest share of probability to people outside the list."
    },
    candidates: all
  };
})();
