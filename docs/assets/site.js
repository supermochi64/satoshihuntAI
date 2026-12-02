/* The Satoshi File: renders window.SATOSHI_RANKING. No innerHTML of data; every string goes through textContent. */
(function () {
  "use strict";

  var SVGNS = "http://www.w3.org/2000/svg";
  var D = null;            // the ranking object
  var ALL = [];            // all candidates, sorted by rank
  var BY_ID = {};
  var SOURCE = "public";
  var state = { q: "", kind: "", status: "", sort: "rank", dir: 1, scale: "log" };
  var lastFocus = null, openedInApp = false, currentId = null;

  var KIND = {
    public_candidate: "Public candidate",
    precursor_author: "Precursor author",
    screen_lead: "Screen lead",
    claimant: "Claimant",
    group: "Group"
  };
  var FIT_AXES = [
    ["prose", "Prose"],
    ["knowledge", "Knowledge"],
    ["timing", "Timing"],
    ["code", "Code"],
    ["hard_trace", "Hard trace"],
    ["activity", "Activity"]
  ];
  var SENS = [
    ["PI0", "PI 0"],
    ["PI0.05", "PI 0.05"],
    ["main", "main"],
    ["PI0.5", "PI 0.5"],
    ["Q0.5", "Q 0.5"],
    ["Q0.95", "Q 0.95"]
  ];
  var AXIS_LABEL = { activity: "Activity", prose: "Prose", idiolect: "Idiolect", knowledge: "Knowledge", timing: "Timing", code: "Code", hard_trace: "Hard trace", precursor: "Precursor", opportunity: "Opportunity" };
  var SENS_SHORT_NEW = { "main": "main", "PI0": "PI 0", "PI0.05": "PI 0.05", "PI0.2": "PI 0.2", "PI0.5": "PI 0.5", "Q0.5": "Q 0.5", "Q0.95": "Q 0.95", "EPS1e-4": "EPS 10⁻⁴", "EPS1e-6": "EPS 10⁻⁶", "no_idio": "no idiolect", "opp_full": "full opp.", "23nov_main": "23 Nov main", "activity_undamped": "act. undamped", "no_activity": "no activity", "PI0_Q0.5": "PI 0·Q 0.5", "idio": "idiolect" };
  function configureFromMeta(m) {
    var fa = m.fit_axes;
    if (fa && typeof fa === "object") {
      var keys = Array.isArray(fa) ? fa.map(function (x) { return x && (x.id || x.key); }) : Object.keys(fa);
      keys = keys.filter(function (k) { return k && k !== "null"; });
      if (keys.length >= 3) FIT_AXES = keys.map(function (k) {
        var d = Array.isArray(fa) ? fa.filter(function (x) { return x && (x.id || x.key) === k; })[0] : fa[k];
        var label = d && typeof d === "object" && d.label ? d.label : AXIS_LABEL[k] || k.replace(/_/g, " ");
        return [k, label, typeof d === "string" ? d : d && d.description ? d.description : ""];
      });
    }
    var ss = m.sensitivity_settings;
    if (ss && typeof ss === "object" && Object.keys(ss).length) {
      var ks = Object.keys(ss);
      if (ks.indexOf("main") < 0) ks.unshift("main"); else ks = ["main"].concat(ks.filter(function (k) { return k !== "main"; }));
      SENS = ks.map(function (k) { return [k, SENS_SHORT_NEW[k] || k.replace(/_/g, " "), ss[k] && ss[k].label ? ss[k].label : ""]; });
      ks.forEach(function (k) { if (ss[k] && ss[k].label) SENS_LABEL[k] = ss[k].label; });
    }
  }
  var SENS_LABEL = { "main": "main (PI 0.2, Q 0.8)", "idio": "with idiolect family", "PI0_Q0.5": "PI 0 · Q 0.5", "EPS1e-4": "EPS 10⁻⁴", "EPS1e-6": "EPS 10⁻⁶", "no_idio": "no idiolect" };
  var SENS_SHORT = { "PI0_Q0.5": "PI 0·Q 0.5", "EPS1e-4": "EPS 10⁻⁴", "EPS1e-6": "EPS 10⁻⁶", "no_idio": "no idiolect", "idio": "idiolect" };
  var SATOSHI_DATES = [
    { date: "2008-08-18", event: "bitcoin.org registered", ref: true },
    { date: "2008-10-31", event: "White paper posted to the cryptography list", ref: true },
    { date: "2009-01-03", event: "Genesis block", ref: true },
    { date: "2010-12-12", event: "Last public forum post by Satoshi", ref: true },
    { date: "2011-04-23", event: "Last known e-mail from Satoshi", ref: true }
  ];

  /* ---------- DOM helpers ---------- */
  function setAttrs(n, a) {
    if (!a) return;
    Object.keys(a).forEach(function (k) {
      var v = a[k];
      if (v == null || v === false) return;
      if (k === "text") n.textContent = String(v);
      else if (k.slice(0, 2) === "on" && typeof v === "function") n.addEventListener(k.slice(2), v);
      else if (k === "style" && typeof v === "object") Object.keys(v).forEach(function (p) { n.style.setProperty(p, v[p]); });
      else n.setAttribute(k, v === true ? "" : String(v));
    });
  }
  function add(n, kids) {
    if (kids == null || kids === false) return;
    if (!Array.isArray(kids)) kids = [kids];
    kids.forEach(function (k) {
      if (k == null || k === false) return;
      if (Array.isArray(k)) add(n, k);
      else if (typeof k === "string" || typeof k === "number") n.appendChild(document.createTextNode(String(k)));
      else n.appendChild(k);
    });
  }
  function el(tag, attrs, kids) { var n = document.createElement(tag); setAttrs(n, attrs); add(n, kids); return n; }
  function sv(tag, attrs, kids) { var n = document.createElementNS(SVGNS, tag); setAttrs(n, attrs); add(n, kids); return n; }
  function $(id) { return document.getElementById(id); }
  function clear(n) { while (n.firstChild) n.removeChild(n.firstChild); return n; }
  function arr(x) { return Array.isArray(x) ? x : []; }
  function str(x) { return x == null ? "" : String(x); }
  function nb(x) { return str(x).replace(/(\d) %/g, "$1\u00a0%").replace(/(\d) M\b/g, "$1\u00a0M"); }
  function num(x) { var v = typeof x === "number" ? x : parseFloat(x); return isFinite(v) ? v : null; }

  /* ---------- number formatting ---------- */
  var SUP = { "-": "⁻", "0": "⁰", "1": "¹", "2": "²", "3": "³", "4": "⁴", "5": "⁵", "6": "⁶", "7": "⁷", "8": "⁸", "9": "⁹" };
  function sup(n) { return String(n).split("").map(function (c) { return SUP[c] || c; }).join(""); }
  function sci(v, d) {
    d = d == null ? 1 : d;
    var e = Math.floor(Math.log10(Math.abs(v)));
    var m = v / Math.pow(10, e);
    if (Math.abs(+m.toFixed(d)) >= 10) { m /= 10; e += 1; }
    return m.toFixed(d) + "×10" + sup(e);
  }
  function pct(p) {
    p = num(p);
    if (p == null) return "—";
    var v = p * 100, a = Math.abs(v);
    if (v === 0) return "0 %";
    if (a >= 99.95) return v.toFixed(0) + " %";
    if (a >= 10) return v.toFixed(1).replace(/\.0$/, "") + " %";
    if (a >= 1) return v.toFixed(1) + " %";
    if (a >= 0.01) return v.toPrecision(2) + " %";
    return sci(v) + " %";
  }
  function signed(x, d) {
    x = num(x);
    if (x == null) return "—";
    d = d == null ? 2 : d;
    var s = Math.abs(x).toFixed(d);
    if (+s === 0) return (0).toFixed(d);
    return (x < 0 ? "−" : "+") + s;
  }
  function intf(n) { n = num(n); return n == null ? "—" : Math.round(n).toLocaleString("en-US"); }
  function gnum(x, key) {
    var v = num(x);
    if (v == null) return str(x);
    if (/p_|post|share|prob/i.test(key || "") && v >= 0 && v <= 1) return pct(v);
    if (Number.isInteger(v) && Math.abs(v) >= 1000) return intf(v);
    if (v !== 0 && Math.abs(v) < 0.001) return sci(v, 2);
    return String(+v.toPrecision(4));
  }

  /* ---------- model helpers ---------- */
  function statusOf(c) {
    var s = str(c.status).toUpperCase();
    if (s.indexOf("REJECTED") === 0) return { key: "REJECTED", label: s.indexOf("COND") >= 0 ? "Rejected · cond." : "Rejected", cls: "s-rejected", order: 2 };
    if (s.indexOf("WEAK") === 0 || /\bLOW\b/.test(s)) return { key: "WEAK", label: "Weak", cls: "s-weak", order: 1 };
    return { key: "OPEN", label: "Open", cls: "s-open", order: 0 };
  }
  function identity(c) {
    var dn = str(c.display_name || c.id);
    if (c.named !== false) return { redacted: false, name: dn };
    var m = /^\s*(?:lead\s+)?(L-\d{2,5})\b\s*[:·—–-]?\s*(.*)$/i.exec(dn);
    if (m) return { redacted: true, code: (c.codename || m[1]).toUpperCase(), desc: m[2], name: dn };
    if (SOURCE === "private") return { redacted: false, name: dn, priv: true, code: c.codename || c._alias || null };
    return { redacted: true, code: str(c.codename || c.id).toUpperCase(), desc: dn, name: dn };
  }
  function tagline(c) { return str(c.tagline).replace(/^\s*(?:lead\s+)?L-\d{2,5}\s*[:·—–-]\s*/i, ""); }
  function plainName(c) { var i = identity(c); return i.redacted ? i.code + (i.desc ? ": " + i.desc : "") : i.name; }
  function nameNode(c, withDesc, noChip) {
    var i = identity(c);
    if (i.redacted) {
      return el("span", { class: "nm" }, [
        el("span", { class: "redact", title: "Codenamed under the privacy rule" }, [el("span", { class: "sr-only", text: "Codename " }), i.code]),
        withDesc && i.desc ? el("span", { class: "redact-desc", text: i.desc }) : null
      ]);
    }
    return el("span", { class: "nm" }, [i.name, i.priv && !noChip ? el("span", { class: "priv-chip", title: "Real name shown from the local private file", text: "PRIVATE" }) : null]);
  }
  function stamp(c, big) {
    var s = statusOf(c);
    return el("span", { class: "stamp " + s.cls + (big ? " big" : ""), title: str(c.status_reason || c.status), text: s.label });
  }
  function kindBadge(k) { return el("span", { class: "badge k-" + (KIND[k] ? k : "public_candidate"), text: KIND[k] || str(k) || "Candidate" }); }
  function fileNo(c) { return "FILE " + String(c.rank || 0).padStart(3, "0"); }
  function channelInfo(id) {
    var ch = arr(D.meta.channels).filter(function (x) { return x && x.id === id; })[0];
    return ch || null;
  }
  function sensValue(c, key) {
    if (key === "main") return num(c.posterior);
    var s = c.sensitivity || {};
    return num(s[key]);
  }

  /* ---------- data prep ---------- */
  function prepare(info) {
    SOURCE = info.source;
    D = window.SATOSHI_RANKING;
    var priv = window.SATOSHI_RANKING_PRIVATE;
    if (priv && D && arr(priv.candidates).length) {
      var pmap = {};
      arr(priv.candidates).forEach(function (p) { if (p && p.id != null) pmap[p.id] = p; });
      D = { meta: D.meta, candidates: arr(D.candidates).map(function (c) { var p = pmap[c.id]; return p ? Object.assign({}, c, p, { _alias: c.display_name }) : c; }) };
    } else if (SOURCE === "private" && info.publicData) {
      var pub = {};
      arr(info.publicData.candidates).forEach(function (c) { if (c) pub[c.id] = c; });
      arr(D.candidates).forEach(function (c) { var p = pub[c.id]; if (p && p.display_name !== c.display_name) { var m = /L-\d{2,5}/.exec(str(p.display_name)); c._alias = m ? m[0] : null; } });
    }
    D.meta = D.meta || {};
    configureFromMeta(D.meta);
    ALL = arr(D.candidates).filter(Boolean).slice();
    ALL.forEach(function (c, i) {
      if (num(c.rank) == null) c.rank = i + 1;
      if (c.id == null) c.id = "c" + c.rank;
      c.id = String(c.id);
    });
    ALL.sort(function (a, b) { return a.rank - b.rank; });
    BY_ID = {};
    ALL.forEach(function (c) { BY_ID[c.id] = c; });
  }

  /* ---------- header badge + hero ---------- */
  function renderBadge() {
    var b = $("dataBadge"), m = D.meta;
    var map = {
      "public": ["is-public", "Public data · " + str(m.generated)],
      "private": ["is-private", "Private build · do not publish"],
      "mock": ["is-mock", "Mock data · placeholder"]
    };
    var v = map[SOURCE] || map["public"];
    b.className = "data-badge " + v[0];
    b.textContent = v[1];
    b.title = str(m.model);
  }

  function renderHero() {
    if (!$("verdictTiles")) return;   // hero removed from the page: the ranking comes first
    var m = D.meta, top = ALL.filter(function (c) { return !c.beyond_top100; });
    var best = top.slice().sort(function (a, b) { return (num(b.posterior) || 0) - (num(a.posterior) || 0); })[0] || ALL[0];
    var universe = num(m.universe_size);
    $("heroHeadline").textContent = nb(m.headline) || "No identity in the data reaches a posterior above a few per cent.";
    var tiles = $("verdictTiles");
    clear(tiles);
    tiles.appendChild(el("div", { class: "tile" }, [
      el("p", { class: "tile-label", text: "Best posterior" }),
      el("p", { class: "tile-value", text: best ? pct(best.posterior) : "—" }),
      el("p", { class: "tile-note" }, best ? [plainName(best), ", rank 1"] : "")
    ]));
    tiles.appendChild(el("div", { class: "tile is-amber" }, [
      el("p", { class: "tile-label", text: "P(none of them)" }),
      el("p", { class: "tile-value", text: pct(m.p_none) }),
      el("p", { class: "tile-note", text: "Satoshi is none of the " + (universe ? compact(universe) : "") + " identities" })
    ]));
    tiles.appendChild(el("div", { class: "tile" }, [
      el("p", { class: "tile-label", text: "Universe" }),
      el("p", { class: "tile-value", title: universe ? intf(universe) : "", text: universe ? compact(universe, 2) : "—" }),
      el("p", { class: "tile-note", text: (universe ? intf(universe) + " " : "") + "identities scored; prior P(in data) = " + (num(m.prior_in_data) != null ? m.prior_in_data : "?") })
    ]));
    var s = m.settings || {};
    $("heroNote").textContent = "Model: " + str(m.model) + " · settings PI " + str(s.PI) + ", Q " + str(s.Q) + ", W " + str(s.W) + " · generated " + str(m.generated);

    var kn = $("keyNumbers");
    clear(kn);
    arr(m.key_numbers).forEach(function (k) {
      if (!k) return;
      kn.appendChild(el("li", null, [
        el("p", { class: "kn-label", text: k.label }),
        el("p", { class: "kn-value", text: nb(k.value) }),
        k.note ? el("p", { class: "kn-note", text: k.note }) : null
      ]));
    });
    kn.hidden = !kn.children.length;
    var dt = $("disclaimerTop");
    clear(dt);
    add(dt, [el("strong", { text: "NOT AN ACCUSATION" }), str(m.disclaimer)]);

    renderBoard(top.slice(0, 5));
  }
  function compact(n, d) {
    if (n >= 1e6) return (n / 1e6).toFixed(d || 1).replace(/\.0+$/, "") + "\u00a0M";
    if (n >= 1e3) return (n / 1e3).toFixed(0) + " k";
    return String(n);
  }

  function renderBoard(five) {
    var board = $("evidenceBoard");
    clear(board);
    var tilts = ["-1.6deg", "1.2deg", "0.8deg", "-1.1deg", "1.5deg"];
    var cards = five.map(function (c, i) {
      var a = el("a", {
        class: "board-card reveal", href: "#/c/" + encodeURIComponent(c.id), role: "listitem",
        style: { "grid-area": "c" + (i + 1), "--tilt": tilts[i], "animation-delay": (0.08 * i + 0.1) + "s" },
        "aria-label": "Rank " + c.rank + ": " + plainName(c) + ", posterior " + pct(c.posterior) + ". Open case file."
      }, [
        el("span", { class: "pin " + ["p-br", "p-bl", "p-r", "p-l", "p-t"][i], "aria-hidden": "true" }),
        el("div", { class: "bc-file", "aria-hidden": "true" }, [el("span", { text: fileNo(c) }), identity(c).priv ? el("span", { class: "priv-chip", text: "PRIVATE" }) : null, el("span", { class: "bc-rank", text: "#" + c.rank })]),
        el("p", { class: "bc-name" + (identity(c).priv ? " is-priv" : ""), title: identity(c).priv ? identity(c).name : null }, nameNode(c, false, true)),
        el("p", { class: "bc-tag", text: tagline(c) || (identity(c).redacted ? identity(c).desc : "") }),
        el("div", { class: "bc-foot" }, [
          el("span", { class: "bc-post" }, [el("small", { text: "POSTERIOR" }), pct(c.posterior)]),
          stamp(c)
        ])
      ]);
      board.appendChild(a);
      return a;
    });
    var sus = el("div", { class: "board-suspect reveal", role: "listitem", "aria-label": "The unknown: Satoshi Nakamoto" }, [
      sv("svg", { class: "suspect-silhouette", viewBox: "0 0 48 48", "aria-hidden": "true" }, [
        sv("circle", { cx: 24, cy: 17, r: 9, fill: "currentColor" }),
        sv("path", { d: "M6 46c1-11 8-17 18-17s17 6 18 17z", fill: "currentColor" }),
        sv("path", { d: "M8 12h32l-4-7H12z", fill: "currentColor", opacity: ".8" })
      ]),
      el("p", { class: "suspect-name", text: "SATOSHI ?" }),
      el("p", { class: "suspect-sub", text: "P(none of them) " + pct(D.meta.p_none) })
    ]);
    board.appendChild(sus);
    var svg = sv("svg", { class: "strings", "aria-hidden": "true", focusable: "false" });
    board.insertBefore(svg, board.firstChild);
    function draw(animate) {
      clear(svg);
      var br = board.getBoundingClientRect();
      if (!br.width) return;
      svg.setAttribute("viewBox", "0 0 " + br.width.toFixed(1) + " " + br.height.toFixed(1));
      var sr = sus.getBoundingClientRect();
      var sL = sr.left - br.left, sT = sr.top - br.top, sR = sL + sr.width, sB = sT + sr.height;
      cards.forEach(function (card, i) {
        var pin = card.querySelector(".pin").getBoundingClientRect();
        var px = pin.left + pin.width / 2 - br.left, py = pin.top + pin.height / 2 - br.top;
        // the nearest point on the suspect card, inset a little, so the thread runs through the gap
        var ex = Math.max(sL + 14, Math.min(sR - 14, px)), ey = Math.max(sT + 14, Math.min(sB - 14, py));
        var d = Math.hypot(ex - px, ey - py);
        var mx = (px + ex) / 2, my = (py + ey) / 2 + Math.min(26, d * 0.18);
        var p = sv("path", { d: "M" + px.toFixed(1) + " " + py.toFixed(1) + " Q" + mx.toFixed(1) + " " + my.toFixed(1) + " " + ex.toFixed(1) + " " + ey.toFixed(1) });
        svg.appendChild(p);
        svg.appendChild(sv("circle", { class: "knot", cx: ex.toFixed(1), cy: ey.toFixed(1), r: 4.5 }));
        if (animate) {
          var len = p.getTotalLength ? p.getTotalLength() : 400;
          p.style.setProperty("--len", len.toFixed(0));
          p.style.animationDelay = (i * 0.12) + "s";
          p.setAttribute("class", "draw");
        }
      });
    }
    var raf = 0, drawn = false;
    window.addEventListener("resize", function () { cancelAnimationFrame(raf); raf = requestAnimationFrame(function () { draw(false); }); });
    // measure once the cards have settled (entrance animation) and the web fonts are in
    var settle = new Promise(function (res) { setTimeout(res, 760); });
    var fonts = document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve();
    draw(false);
    Promise.all([settle, fonts]).then(function () { if (!drawn) { drawn = true; draw(true); } });
  }

  /* ---------- ranking board ---------- */
  function sortVal(c, key) {
    switch (key) {
      case "rank": return c.rank;
      case "name": return plainName(c).toLowerCase();
      case "kind": return KIND[c.kind] || str(c.kind);
      case "status": return statusOf(c).order;
      case "lr": return num(c.log10_lr);
      case "posterior": return num(c.posterior);
      case "share": return num(c.share_listed);
      case "zone": return zoneSortVal(c);
    }
    return 0;
  }
  function matches(c) {
    if (state.kind && c.kind !== state.kind) return false;
    if (state.status && statusOf(c).key !== state.status) return false;
    if (state.q) {
      var hay = [plainName(c), c.display_name, c.tagline, c.id, KIND[c.kind], c.status, c._alias].join(" ").toLowerCase();
      var words = state.q.toLowerCase().split(/\s+/).filter(Boolean);
      for (var i = 0; i < words.length; i++) if (hay.indexOf(words[i]) < 0) return false;
    }
    return true;
  }
  function sorted(list) {
    var k = state.sort, d = state.dir;
    return list.slice().sort(function (a, b) {
      var x = sortVal(a, k), y = sortVal(b, k);
      if (x == null && y == null) return a.rank - b.rank;
      if (x == null) return 1;
      if (y == null) return -1;
      if (x < y) return -d;
      if (x > y) return d;
      return a.rank - b.rank;
    });
  }
  function shareDomain() {
    var v = ALL.map(function (c) { return num(c.share_listed); }).filter(function (x) { return x != null && x > 0; });
    var mx = v.length ? Math.max.apply(null, v) : 1, mn = v.length ? Math.min.apply(null, v) : 1e-6;
    return { max: mx, lo: Math.floor(Math.log10(mn)), hi: Math.ceil(Math.log10(mx) + 1e-9) };
  }
  var SD = null;
  function shareWidth(v) {
    v = num(v);
    if (v == null || v <= 0) return 0;
    if (state.scale === "lin") return Math.max(0.4, v / SD.max * 100);
    var span = SD.hi - SD.lo || 1;
    return Math.max(1.5, (Math.log10(v) - SD.lo) / span * 100);
  }
  function rowFor(c) {
    var href = "#/c/" + encodeURIComponent(c.id);
    var lr = num(c.log10_lr);
    var tr = el("tr", { class: "row", "data-id": c.id }, [
      el("td", { class: "c-rank", text: c.rank }),
      el("td", { class: "c-name" }, [
        el("a", { href: href }, nameNode(c, true)),
        tagline(c) ? el("span", { class: "row-tag", text: tagline(c) }) : null
      ]),
      el("td", { class: "c-kind" }, kindBadge(c.kind)),
      TZ ? zoneCell(c) : null,
      el("td", { class: "c-status" }, stamp(c)),
      el("td", { class: "c-lr num " + (lr != null && lr < 0 ? "lr-neg" : "lr-pos"), "data-label": "log10 LR", text: signed(lr) }),
      el("td", { class: "c-post num", "data-label": "Posterior", text: pct(c.posterior) }),
      el("td", { class: "c-share", "data-label": "Share of listed (" + (state.scale === "log" ? "log" : "linear") + ")" }, el("div", { class: "sharebar" }, [
        el("div", { class: "sharebar-track", role: "img", "aria-label": "Share of listed " + pct(c.share_listed) }, el("div", { class: "sharebar-fill", style: { width: shareWidth(c.share_listed).toFixed(2) + "%" } })),
        el("span", { class: "sharebar-val", text: pct(c.share_listed) })
      ]))
    ]);
    tr.addEventListener("click", function (e) {
      if (e.target.closest("a")) return;
      if (window.getSelection && String(window.getSelection())) return;
      openedInApp = true;
      location.hash = href;
    });
    tr.querySelector("a").addEventListener("click", function () { openedInApp = true; });
    return tr;
  }
  function renderTable() {
    var topB = clear($("rowsTop")), beyB = clear($("rowsBeyond"));
    var zth = document.querySelector("#rankTable th.c-zone");
    if (zth) zth.hidden = !TZ;
    var list = sorted(ALL.filter(matches));
    var top = list.filter(function (c) { return !c.beyond_top100; });
    var bey = list.filter(function (c) { return c.beyond_top100; });
    top.forEach(function (c) { topB.appendChild(rowFor(c)); });
    if (bey.length) {
      beyB.appendChild(el("tr", { class: "sep" }, el("td", { colspan: TZ ? 8 : 7 }, [
        el("p", { class: "sep-title", text: "Beyond the top 100" }),
        el("p", { class: "sep-sub", text: "Publicly speculated candidates whose posterior falls below rank 100. They are listed by rule so that no proposed name is silently dropped." })
      ])));
      bey.forEach(function (c) { beyB.appendChild(rowFor(c)); });
    }
    $("emptyMsg").hidden = list.length > 0;
    var total = ALL.length;
    $("count").textContent = list.length === total ? total + " entries" : "Showing " + list.length + " of " + total;
    document.querySelectorAll("#rankTable th[data-sort]").forEach(function (th) {
      if (th.getAttribute("data-sort") === state.sort) th.setAttribute("aria-sort", state.dir > 0 ? "ascending" : "descending");
      else th.removeAttribute("aria-sort");
    });
  }
  function initControls() {
    var kinds = {};
    ALL.forEach(function (c) { kinds[c.kind] = (kinds[c.kind] || 0) + 1; });
    var sel = $("fKind");
    Object.keys(KIND).concat(Object.keys(kinds).filter(function (k) { return !KIND[k]; })).forEach(function (k) {
      if (!kinds[k]) return;
      sel.appendChild(el("option", { value: k, text: (KIND[k] || k) + " (" + kinds[k] + ")" }));
    });
    var t = 0;
    $("q").addEventListener("input", function (e) { clearTimeout(t); var v = e.target.value; t = setTimeout(function () { state.q = v.trim(); renderTable(); }, 90); });
    sel.addEventListener("change", function (e) { state.kind = e.target.value; renderTable(); });
    $("fStatus").addEventListener("change", function (e) { state.status = e.target.value; renderTable(); });
    $("controls").addEventListener("submit", function (e) { e.preventDefault(); });
    function setScale(s) {
      state.scale = s;
      $("scaleLog").setAttribute("aria-pressed", String(s === "log"));
      $("scaleLin").setAttribute("aria-pressed", String(s === "lin"));
      renderTable();
    }
    $("scaleLog").addEventListener("click", function () { setScale("log"); });
    $("scaleLin").addEventListener("click", function () { setScale("lin"); });
    document.querySelectorAll("#rankTable th[data-sort] button").forEach(function (b) {
      b.addEventListener("click", function () {
        var k = b.parentNode.getAttribute("data-sort");
        if (state.sort === k) state.dir = -state.dir;
        else { state.sort = k; state.dir = (k === "lr" || k === "posterior" || k === "share") ? -1 : 1; }
        renderTable();
      });
    });
    var m = D.meta, nTop = ALL.filter(function (c) { return !c.beyond_top100; }).length, nB = ALL.length - nTop;
    $("boardSub").textContent = "The " + nTop + " highest posteriors" + (nB ? ", plus " + nB + " publicly speculated candidates beyond the top 100," : "") +
      " out of " + intf(m.universe_size) + " identities. Codenamed leads (black bars) entered through our own screens and are not named, under the privacy rule. Select any row for the case file.";
    $("tableFoot").textContent = "Posterior: absolute probability from the model that this identity is Satoshi. Share of listed: the posterior renormalised over the listed " + (num(m.n_listed) || nTop) +
      ", i.e. “if Satoshi is one of these”. The bar uses a " + "log scale by default because values span " + (SD.hi - SD.lo) + " orders of magnitude.";
  }

  /* ---------- charts ---------- */
  function radar(c) {
    if (!c.fit || typeof c.fit !== "object") return el("p", { class: "lst-empty", text: "Not rated: this entry is a group or composite, not a single identity, so no dimension can be measured for it." });
    var fit = c.fit;
    if (A && FIT_AXES.some(function (a) { return a[0] === "activity"; })) fit = Object.assign({}, c.fit, { activity: activityFit(c) });
    var ALL_AXES = FIT_AXES.slice(), untested = ALL_AXES.filter(function (a) { return num(fit[a[0]]) == null; });
    var AXS = ALL_AXES.filter(function (a) { return num(fit[a[0]]) != null; });   // only channels that were measured and count for this entry
    var fst = c.fit_status || {};
    var notTested = untested.length ? (Object.keys(fst).length ? el("ul", { class: "fit-status" }, untested.map(function (a) { var r = String(fst[a[0]] || "not measured"); return el("li", null, [el("b", { text: a[1] + ": " }), r]); }))
      : el("p", { class: "chart-cap", style: { "text-align": "center" }, text: "Not measured for this entry (no data in that channel): " + untested.map(function (a) { return a[1]; }).join(", ") + "." })) : null;
    var defs = ALL_AXES.some(function (a) { return a[2]; }) ? el("details", { class: "axis-defs" }, [el("summary", { text: "Axis definitions" }), el("dl", null, ALL_AXES.map(function (a) { return [el("dt", { text: a[1] }), el("dd", { text: a[2] || "" })]; }))]) : null;
    if (AXS.length < 3) return el("div", { class: "radar" }, [
      AXS.length ? el("dl", { class: "radar-list" }, AXS.map(function (a) { return [el("dt", { text: a[1] }), el("dd", { text: Math.max(0, Math.min(1, num(fit[a[0]]))).toFixed(2) + " of 1" })]; })) : null,
      el("p", { class: "chart-cap", style: { "text-align": "center" }, text: "Too few measured channels for a shape (Satoshi's fingerprint = 1 on every axis)." }), notTested, defs]);
    var W = 380, H = 330, cx = W / 2, cy = H / 2 + 4, R = 112, n = AXS.length;
    var svg = sv("svg", { viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": "Fit radar: " + AXS.map(function (a) { return a[1] + " " + num(fit[a[0]]).toFixed(2); }).join(", ") });
    function pt(i, r) { var ang = -Math.PI / 2 + i * 2 * Math.PI / n; return [cx + Math.cos(ang) * R * r, cy + Math.sin(ang) * R * r]; }
    function poly(rs) { return rs.map(function (r, i) { var p = pt(i, r); return p[0].toFixed(1) + "," + p[1].toFixed(1); }).join(" "); }
    [0.25, 0.5, 0.75].forEach(function (r) { svg.appendChild(sv("polygon", { class: "ring", points: poly(AXS.map(function () { return r; })) })); });
    svg.appendChild(sv("polygon", { class: "ideal", points: poly(AXS.map(function () { return 1; })) }));
    AXS.forEach(function (a, i) { var p = pt(i, 1); svg.appendChild(sv("line", { class: "spoke", x1: cx, y1: cy, x2: p[0], y2: p[1] })); });
    var vals = AXS.map(function (a) { var v = num(fit[a[0]]); return v == null ? 0 : Math.max(0, Math.min(1, v)); });
    svg.appendChild(sv("polygon", { class: "shape", points: poly(vals.map(function (v) { return Math.max(v, 0.015); })) }));
    AXS.forEach(function (a, i) {
      var p = pt(i, Math.max(vals[i], 0.015));
      svg.appendChild(sv("circle", { class: "pt", cx: p[0], cy: p[1], r: 4 }, sv("title", { text: a[1] + ": " + vals[i].toFixed(2) })));
      var q = pt(i, 1.2);
      var anchor = Math.abs(q[0] - cx) < 4 ? "middle" : q[0] < cx ? "end" : "start";
      var dy = q[1] < cy - 20 ? -2 : q[1] > cy + 20 ? 12 : 4;
      svg.appendChild(sv("text", { class: "ax", x: q[0], y: q[1] + dy, "text-anchor": anchor, text: a[1] }, a[2] ? sv("title", { text: a[1] + ": " + a[2] }) : null));
      svg.appendChild(sv("text", { class: "axv", x: q[0], y: q[1] + dy + 13, "text-anchor": anchor, text: num(fit[a[0]]) == null ? "n/a" : vals[i].toFixed(2) }));
    });
    return el("div", { class: "radar" }, [svg, el("p", { class: "radar-legend" }, [
      el("span", { text: "this candidate" }), el("span", { class: "l-ideal", text: "Satoshi's fingerprint (1 on every axis)" })
    ]), notTested, defs]);
  }

  function sensChart(c) {
    var known = SENS.map(function (s) { return s[0]; });
    var extra = Object.keys(c.sensitivity || {}).filter(function (k) { return known.indexOf(k) < 0 && k !== "no_idio" && num(c.sensitivity[k]) != null; });   // no_idio = main since v84 (idiolect inside prose)
    var rows = SENS.concat(extra.map(function (k) { return [k, k.replace(/_/g, " ")]; }))
      .map(function (s) { return { key: s[0], label: known.indexOf(s[0]) >= 0 ? s[1] : SENS_SHORT_NEW[s[0]] || SENS_SHORT[s[0]] || s[1], full: s[2] || SENS_LABEL[s[0]] || "", v: sensValue(c, s[0]) }; }).filter(function (r) { return r.key !== "no_idio" && r.v != null && r.v > 0; });
    if (!rows.length) return el("p", { class: "lst-empty", text: "No sensitivity settings recorded for this entry." });
    var lo = Math.floor(Math.log10(Math.min.apply(null, rows.map(function (r) { return r.v; })))), hi = Math.ceil(Math.log10(Math.max.apply(null, rows.map(function (r) { return r.v; }))) + 1e-9);
    if (hi - lo < 2) { lo -= 1; hi += 1; }
    var narrow = window.innerWidth < 720;
    var W = narrow ? 360 : 540, L = narrow ? 84 : 96, Rr = narrow ? 78 : 96, top = 8, rh = narrow ? 24 : 26, H = top + rows.length * rh + 26;
    function x(v) { return L + (Math.log10(v) - lo) / (hi - lo) * (W - L - Rr); }
    var svg = sv("svg", { viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": "Posterior under each model setting: " + rows.map(function (r) { return r.label + " " + pct(r.v); }).join(", ") });
    for (var e = lo; e <= hi; e++) {
      var gx = x(Math.pow(10, e));
      svg.appendChild(sv("line", { class: "chart-grid", x1: gx, x2: gx, y1: top - 4, y2: H - 20 }));
      if ((e - lo) % Math.ceil((hi - lo) / 5) === 0) svg.appendChild(sv("text", { class: "chart-axis", x: gx, y: H - 6, "text-anchor": "middle", text: "10" + sup(e + 2) + " %" }));
    }
    rows.forEach(function (r, i) {
      var y = top + i * rh + rh / 2;
      var main = r.key === "main";
      svg.appendChild(sv("text", { class: "lab", x: L - 10, y: y + 4, "text-anchor": "end", text: r.label, "font-weight": main ? 600 : 400 }, r.full ? sv("title", { text: r.full }) : null));
      svg.appendChild(sv("line", { class: "stem", x1: L, x2: x(r.v), y1: y, y2: y }));
      svg.appendChild(sv("circle", { class: main ? "dot-main" : "dot", cx: x(r.v), cy: y, r: main ? 6 : 4.5 }, sv("title", { text: (r.full || r.label) + ": " + pct(r.v) })));
      svg.appendChild(sv("text", { class: "val", x: W - 4, y: y + 4, "text-anchor": "end", text: pct(r.v) }));
    });
    return el("div", { class: "sens" }, svg);
  }

  /* ---------- dossier ---------- */
  var CTRL_NOTE = "Description only — cannot count against under the obfuscation rule.";
  var CHANNEL_FALLBACK = { soft_opportunity: "Soft opportunity", precursor: "Published precursor design", idiolect_variants: "Idiolect-variant habits" };
  function ledger(c) {
    var ev = arr(c.evidence).filter(Boolean);
    if (!ev.length) return el("p", { class: "lst-empty", text: "No evidence items recorded." });
    var maxAbs = Math.max(1, Math.max.apply(null, ev.map(function (e) { return Math.abs(num(e.log10_lr) || 0); })));
    var tb = el("tbody"), total = 0, nOff = 0;
    ev.forEach(function (e) {
      var ch = channelInfo(e.channel);
      var ctrl = e.controllable === true || (e.controllable == null && ch && ch.controllable);
      var off = e.counts === false;
      var v = num(e.log10_lr) || 0;
      if (off) nOff++; else total += v;
      var dir = str(e.direction || (v > 0 ? "for" : v < 0 ? "against" : "neutral")).toLowerCase();
      if (["for", "against", "neutral"].indexOf(dir) < 0) dir = "neutral";
      var w = Math.abs(v) / maxAbs * 50;
      var fillCls = v > 0 ? "f-for" : v < 0 ? "f-against" : "f-neutral";
      tb.appendChild(el("tr", { class: off ? "ev-off" : "" }, [
        el("td", { class: "ch" }, [ch ? ch.label : CHANNEL_FALLBACK[e.channel] || str(e.channel).replace(/_/g, " ")]),
        el("td", null, [
          el("span", { class: "ctrl-flag " + (ctrl ? "ctrl-yes" : "ctrl-no"), text: ctrl ? "controllable" : "hard" }),
          off ? el("span", { class: "ctrl-flag off-flag", text: "sensitivity only" }) : null
        ]),
        el("td", null, el("span", { class: "dir dir-" + (off ? "neutral" : dir), text: dir })),
        el("td", { class: "ev-main" }, [
          el("p", { class: "ev-title", text: e.title || "" }),
          e.detail ? el("p", { class: "ev-detail", text: e.detail }) : null,
          off ? el("p", { class: "ev-off-note", text: "Not in the main score: shown for the sensitivity columns only; adds nothing to the total." }) : null,
          ctrl && !off ? el("p", { class: "ev-note", text: CTRL_NOTE }) : null,
          e.source ? el("p", { class: "ev-src", text: "SOURCE · " + e.source }) : null
        ]),
        el("td", { class: "div-cell" }, [
          el("div", { class: "divbar", role: "img", "aria-label": (off ? "not counted; would be " : "log10 LR contribution ") + signed(v) }, el("div", { class: "divbar-fill " + (off ? "f-off" : fillCls + (ctrl && v !== 0 ? " is-ctrl" : "")), style: { width: w.toFixed(2) + "%" } })),
          el("p", { class: "div-val", text: off ? "(" + signed(v) + ") · not counted" : signed(v) })
        ])
      ]));
    });
    var lr = num(c.log10_lr);
    var match = lr != null && Math.abs(total - lr) < 0.02;
    return el("div", null, [
      el("table", { class: "ledger" }, [
        el("thead", null, el("tr", null, [
          el("th", { scope: "col", text: "Channel" }), el("th", { scope: "col", text: "Type" }), el("th", { scope: "col", text: "Direction" }),
          el("th", { scope: "col", text: "Item" }), el("th", { scope: "col", text: "log10 LR contribution" })
        ])),
        tb,
        el("tfoot", null, el("tr", { class: "ledger-total" }, [
          el("td", { colspan: 4 }, [el("b", { text: "Counted total" }), " · families multiply, so their log10 values add" + (nOff ? "; " + nOff + " sensitivity-only item" + (nOff > 1 ? "s" : "") + " excluded" : "") + (lr != null ? (match ? " · equals the entry's log10 LR" : " · entry's log10 LR is " + signed(lr)) : "")]),
          el("td", { class: "div-cell" }, el("p", { class: "div-val total-val", text: signed(total) }))
        ]))
      ]),
      el("div", { class: "div-scale", "aria-hidden": "true" }, [el("span", { text: "← against · " + signed(-maxAbs, 1) }), el("span", { text: "hatched = controllable (can only raise) · outline = not counted" }), el("span", { text: signed(maxAbs, 1) + " · for →" })])
    ]);
  }
  function contextPanel(c) {
    var x = c.context;
    if (!x || typeof x !== "object") return null;
    var rows = [];
    if (x.precursor != null) rows.push(["Precursor design", x.precursor ? (x.precursor_work || "yes") : "none known"]);
    var pk = Object.keys(x).filter(function (k) { return /^precursor_log10/.test(k); })[0];
    if (pk && num(x[pk]) != null) rows.push(["Precursor term at " + pk.replace(/^precursor_log10_at_?/, "").replace(/^PI/, "PI "), signed(x[pk]) + " log10 (not counted at the main PI " + str((D.meta.settings || {}).PI) + ")"]);
    if (x.opportunity_note) rows.push(["Opportunity", x.opportunity_note]);
    if (num(x.opportunity_factor_full) != null) rows.push(["Full opportunity factor", String(+num(x.opportunity_factor_full).toPrecision(3)) + (num(x.opportunity_factor_full) === 1 ? " (no soft opportunity item)" : " (used only in the opp_full column)")]);
    Object.keys(x).forEach(function (k) { if (["precursor", "precursor_work", "opportunity_note", "opportunity_factor_full"].indexOf(k) < 0 && k !== pk && x[k] != null && typeof x[k] !== "object") rows.push([k.replace(/_/g, " "), str(x[k])]); });
    if (!rows.length) return null;
    return el("section", { class: "panel d-section ctx-panel", "aria-label": "Context, not in the main score" }, [
      el("h3", { class: "panel-h" }, ["Context (not in the main score)", el("span", { text: "precursor and opportunity enter only the sensitivity columns" })]),
      el("dl", { class: "ctx" }, rows.map(function (r) { return [el("dt", { text: r[0] }), el("dd", { text: r[1] })]; }))
    ]);
  }
  function testsTable(c) {
    var t = arr(c.tests).filter(Boolean);
    if (!t.length) return el("p", { class: "lst-empty", text: "No tests recorded." });
    return el("div", { class: "table-wrap" }, el("table", { class: "data-table tests" }, [
      el("thead", null, el("tr", null, [el("th", { scope: "col", text: "Test" }), el("th", { scope: "col", text: "Result" }), el("th", { scope: "col", text: "Calibration" }), el("th", { scope: "col", text: "Verdict" })])),
      el("tbody", null, t.map(function (x) {
        var v = str(x.verdict).toLowerCase();
        var col = /against|neg/.test(v) ? "dir-against" : /for|pos|match/.test(v) ? "dir-for" : "dir-neutral";
        return el("tr", null, [el("td", { text: x.name }), el("td", { text: x.result }), el("td", { text: x.calibration }), el("td", null, el("span", { class: "verdict " + col, text: x.verdict || "—" }))]);
      }))
    ]));
  }
  function list(items, cls, empty) {
    items = arr(items).filter(function (x) { return x != null && x !== ""; });
    if (!items.length) return el("p", { class: "lst-empty", text: empty });
    return el("ul", { class: "lst " + cls }, items.map(function (x) { return el("li", { text: typeof x === "object" ? (x.text || x.title || JSON.stringify(x)) : x }); }));
  }
  function proposed(c) {
    var p = arr(c.proposed_by).filter(Boolean);
    if (!p.length) {
      var msg = c.kind === "precursor_author" ? "Never publicly proposed; listed only because of the precursor prior." :
        c.kind === "screen_lead" || c.named === false ? "Not publicly proposed. Entered through our own screens; codenamed under the privacy rule." : "No public proposal recorded in the data.";
      return el("p", { class: "lst-empty", text: msg });
    }
    return el("ul", { class: "prop" }, p.map(function (x) {
      var src = str(x.source);
      var isUrl = /^https?:\/\//i.test(src);
      return el("li", null, [
        x.year ? el("span", { class: "yr", text: x.year }) : null, el("b", { text: x.who || "Unknown" }),
        src ? el("span", { class: "src" }, isUrl ? el("a", { href: src, rel: "noopener noreferrer nofollow", target: "_blank", text: src }) : src) : null
      ]);
    }));
  }
  function parseDate(s) {
    var m = /^(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?/.exec(str(s));
    return m ? +m[1] * 10000 + (+(m[2] || 0)) * 100 + (+(m[3] || 0)) : null;
  }
  function timeline(c) {
    var own = arr(c.key_dates).filter(function (d) { return d && parseDate(d.date) != null; });
    if (!own.length) return el("p", { class: "lst-empty", text: "No key dates recorded." });
    var all = own.concat(SATOSHI_DATES).sort(function (a, b) { return parseDate(a.date) - parseDate(b.date) || (a.ref ? 1 : -1); });
    return el("ol", { class: "timeline" }, all.map(function (d) {
      return el("li", { class: d.ref ? "ref" : "" }, [el("time", { datetime: str(d.date).slice(0, 10), text: d.date + (d.ref ? " · SATOSHI" : "") }), d.event]);
    }));
  }
  function navBtn(c, dirLabel) {
    if (!c) return el("span");
    return el("a", { class: "btn", href: "#/c/" + encodeURIComponent(c.id), "data-nav": "1", "aria-label": dirLabel + " case: rank " + c.rank + ", " + plainName(c) }, [
      el("small", { text: dirLabel === "Previous" ? "← PREV" : "NEXT →" }), el("span", { text: "#" + c.rank + " " + plainName(c) })
    ]);
  }
  function icon(path) { return sv("svg", { viewBox: "0 0 24 24", "aria-hidden": "true", fill: "none", stroke: "currentColor", "stroke-width": 2, "stroke-linecap": "round", "stroke-linejoin": "round" }, sv("path", { d: path })); }

  function renderDossier(c) {
    var idx = ALL.indexOf(c), prev = ALL[idx - 1], next = ALL[idx + 1];
    var dz = clear($("dossier"));
    var ident = identity(c);
    var bar = el("div", { class: "d-bar" }, [
      el("p", { class: "d-case" }, [el("span", { class: "hide-sm", text: "CASE 2008-10-31 · " }), el("b", { text: fileNo(c) }), " · " + (ident.redacted ? "CODENAMED LEAD" : "NAMED")]),
      el("button", { type: "button", class: "icon-btn", "aria-label": "Previous case", disabled: !prev, onclick: function () { if (prev) go(prev.id); } }, icon("M15 18l-6-6 6-6")),
      el("button", { type: "button", class: "icon-btn", "aria-label": "Next case", disabled: !next, onclick: function () { if (next) go(next.id); } }, icon("M9 18l6-6-6-6")),
      el("button", { type: "button", class: "icon-btn", "aria-label": "Close case file", onclick: closeDossier }, [icon("M6 6l12 12M18 6L6 18"), el("span", { text: "Esc" })])
    ]);
    var sens = c.sensitivity || {};
    var body = el("div", { class: "d-body" }, [
      el("div", { class: "d-head" }, [
        el("div", null, [
          el("p", { class: "eyebrow mono", text: "Rank " + c.rank + " of " + ALL.length + (c.beyond_top100 ? " · beyond the top 100" : "") }),
          el("h2", { class: "display", id: "dossierTitle", tabindex: "-1" }, nameNode(c, false)),
          ident.redacted && ident.desc ? el("p", { class: "d-tagline", text: ident.desc }) : null,
          tagline(c) ? el("p", { class: "d-tagline", text: tagline(c) }) : null,
          el("div", { class: "d-meta" }, [kindBadge(c.kind), ident.priv && ident.code ? el("span", { class: "badge", text: "public codename " + ident.code }) : null]),
          c.status_reason ? el("p", { class: "d-reason" }, [el("b", { text: "Status: " }), c.status_reason]) : null
        ]),
        el("div", { class: "d-stampbox" }, stamp(c, true))
      ]),
      el("div", { class: "d-grid" }, [
        el("section", { class: "panel", "aria-label": "Posterior and sensitivity" }, [
          el("h3", { class: "panel-h" }, ["Posterior", el("span", { text: "absolute, from the model" })]),
          el("div", { class: "post-row" }, [
            el("div", null, [el("p", { class: "post-lab", text: "P(Satoshi)" }), el("p", { class: "post-big", text: pct(c.posterior) })]),
            el("div", null, [el("p", { class: "post-lab", text: "log10 LR" }), el("p", { class: "post-mid", text: signed(c.log10_lr) })]),
            el("div", null, [el("p", { class: "post-lab", text: "Share of listed" }), el("p", { class: "post-mid", text: c.share_listed == null ? "not listed" : pct(c.share_listed) })])
          ]),
          c.universe_rank && num(c.universe_rank.rank) != null ? el("p", { class: "chart-cap uni-rank" }, ["Rank if inserted alone among the " + intf(D.meta.universe_size) + " screened identities: ", el("b", { text: intf(c.universe_rank.rank) }), c.universe_rank.note ? " (" + c.universe_rank.note + ")" : ""]) : null,
          el("h3", { class: "panel-h" }, ["Sensitivity", el("span", { text: "posterior across model settings, log axis" })]),
          sensChart(c),
          el("p", { class: "chart-cap", text: "Amber dot: the main setting" + (SENS_LABEL.main && SENS_LABEL.main.indexOf("main (PI") !== 0 ? " (" + SENS_LABEL.main.replace(/^[^:]*:\s*/, "") + ")" : " (PI " + str((D.meta.settings || {}).PI) + ", Q " + str((D.meta.settings || {}).Q) + ")") + ". PI is the share of the prior given to precursor authors, Q the weight of the disguise mixture for controllable channels. Hover a label for the full setting." + (Object.keys(sens).length ? "" : " No sensitivity values are recorded for this entry.") })
        ]),
        el("section", { class: "panel", "aria-label": "Fit radar" }, [
          el("h3", { class: "panel-h" }, ["Fit with the fingerprint", el("span", { text: "visual summary, not the score" })]),
          radar(c)
        ])
      ]),
      c.summary ? el("section", { class: "panel d-section", "aria-label": "Summary" }, [el("h3", { class: "panel-h", text: "Summary" }), el("p", { class: "d-summary", text: c.summary })]) : null,
      el("section", { class: "panel d-section", "aria-label": "Evidence ledger" }, [
        el("h3", { class: "panel-h" }, ["Evidence ledger", el("span", { text: "families multiply; within a family only the strongest item counts" })]),
        ledger(c)
      ]),
      (function () { try { return activityPanel(c); } catch (e) { if (window.console) console.error(e); return null; } })(),
      (function () { try { return tzPanel(c); } catch (e) { if (window.console) console.error(e); return null; } })(),
      contextPanel(c),
      el("section", { class: "panel d-section", "aria-label": "Tests run" }, [el("h3", { class: "panel-h", text: "Tests run" }), testsTable(c)]),
      el("section", { class: "panel d-section", "aria-label": "For, against and description" }, el("div", { class: "lists3" }, [
        el("div", null, [el("h3", { class: "panel-h", text: "For" }), list(c["for"], "lst-for", "Nothing recorded.")]),
        el("div", null, [el("h3", { class: "panel-h", text: "Against (hard evidence only)" }), list(c.against, "lst-against", "No hard evidence against.")]),
        el("div", null, [el("h3", { class: "panel-h", text: "Description" }), el("p", { class: "desc-note", text: "Controllable observations. Description only, not evidence." }), list(c.description, "lst-desc", "Nothing recorded.")])
      ])),
      el("div", { class: "split2 d-section" }, [
        el("section", { class: "panel", "aria-label": "Proposed by" }, [el("h3", { class: "panel-h", text: "Proposed by" }), proposed(c)]),
        el("section", { class: "panel", "aria-label": "Key dates" }, [el("h3", { class: "panel-h" }, ["Key dates", el("span", { text: "amber = Satoshi reference dates" })]), timeline(c)])
      ]),
      SOURCE === "private" && (c.private_notes || c.private_unit || arr(c.private_evidence_raw).length) ? el("section", { class: "panel d-section priv-panel", "aria-label": "Private notes" }, [
        el("h3", { class: "panel-h" }, ["Private notes", el("span", { text: "local private file only, never published" })]),
        c.private_unit ? el("p", { class: "ev-src", text: "UNIT · " + str(c.private_unit) }) : null,
        c.private_notes ? el("p", { class: "ev-detail", text: typeof c.private_notes === "string" ? c.private_notes : JSON.stringify(c.private_notes) }) : null,
        arr(c.private_evidence_raw).length ? el("ul", { class: "lst lst-desc" }, arr(c.private_evidence_raw).map(function (x) { return el("li", { text: typeof x === "string" ? x : JSON.stringify(x) }); })) : null
      ]) : null,
      el("nav", { class: "d-nav", "aria-label": "Case navigation" }, [navBtn(prev, "Previous"), navBtn(next, "Next")])
    ]);
    dz.appendChild(bar);
    dz.appendChild(body);
    dz.querySelectorAll("a[data-nav]").forEach(function (a) {
      a.addEventListener("click", function (e) { e.preventDefault(); go(decodeURIComponent(a.getAttribute("href").slice(4))); });
    });
    dz.scrollTop = 0;
  }
  function go(id) {
    // prev/next replace the history entry so Back still closes the dossier
    try { history.replaceState(null, "", "#/c/" + encodeURIComponent(id)); } catch (e) { location.replace("#/c/" + encodeURIComponent(id)); return; }
    route();
  }
  function openDossier(c) {
    var layer = $("dossierLayer");
    if (layer.hidden) {
      lastFocus = document.activeElement;
      layer.hidden = false;
      document.documentElement.style.overflow = "hidden";
      $("main").setAttribute("inert", "");
      $("main").setAttribute("aria-hidden", "true");
    }
    currentId = c.id;
    renderDossier(c);
    document.title = plainName(c) + " · Satoshi Case File";
    var h = $("dossierTitle");
    if (h) h.focus({ preventScroll: true });
  }
  function hideDossier() {
    var layer = $("dossierLayer");
    if (layer.hidden) return;
    layer.hidden = true;
    currentId = null;
    document.documentElement.style.overflow = "";
    $("main").removeAttribute("inert");
    $("main").removeAttribute("aria-hidden");
    document.title = "Satoshi Case File: Candidate Ranking";
    if (lastFocus && document.contains(lastFocus)) lastFocus.focus({ preventScroll: true });
  }
  function closeDossier() {
    if (openedInApp && history.length > 1) { openedInApp = false; history.back(); return; }
    openedInApp = false;
    try { history.replaceState(null, "", location.pathname + location.search + "#board"); } catch (e) { location.hash = "#board"; }
    hideDossier();
  }
  function route() {
    var m = /^#\/c\/(.+)$/.exec(location.hash);
    if (m) {
      var id; try { id = decodeURIComponent(m[1]); } catch (e) { id = m[1]; }
      var c = BY_ID[id];
      if (c) return openDossier(c);
    }
    hideDossier();
  }
  function trapKeys(e) {
    var layer = $("dossierLayer");
    if (layer.hidden) return;
    if (e.key === "Escape") { e.preventDefault(); closeDossier(); return; }
    if (e.key === "Tab") {
      var f = Array.prototype.filter.call($("dossier").querySelectorAll("a[href], button:not([disabled]), [tabindex]:not([tabindex='-1'])"), function (n) { return n.offsetParent !== null; });
      if (!f.length) return;
      var first = f[0], last = f[f.length - 1];
      if (e.shiftKey && (document.activeElement === first || document.activeElement === $("dossierTitle"))) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    }
  }

  /* ---------- method ---------- */
  function renderMethod() {
    var m = D.meta, s = m.settings || {};
    var C = num(m.prior_in_data), M = num(m.universe_size);
    var cards = [
      ["Hypotheses", "Hᵢ: identity i is Satoshi, for each of the " + intf(M) + " identities in the data. H_out: he is none of them (not in the data, or present under a name we cannot link)."],
      ["Prior", "P(in data) = C = " + (C != null ? C : "0.5") + ", spread uniformly over the M identities, so each starts at C/M ≈ " + (C && M ? sci(C / M, 1) : "?") + ". The other " + (C != null ? (1 - C) : 0.5) + " goes to H_out."],
      ["Evidence families", "Each family (knowledge, prose, code, timing, hard traces, alibis, precursor) yields one likelihood ratio. Families multiply; within a family only the strongest item counts, so correlated items are not double-counted."],
      ["Disguise mixture", "Channels Satoshi could control (prose, spelling, layout, hours, time zone, his own statements) enter as max(1, (1−Q)·LR + Q) with Q = " + str(s.Q != null ? s.Q : 0.8) + ". They can only raise a score, never lower it."],
      ["Knowledge", "Demonstrated domain knowledge enters damped as max(1, (1−W) + W·LR) with W = " + str(s.W != null ? s.W : 0.5) + "."],
      ["Precursor prior", (num(s.PI) === 0 ? "PI = 0 in the main score: the precursor scenario is an external assumption, not a measurement, so it enters only the sensitivity columns (PI 0.05, 0.2, 0.5). There, PI of the prior goes to the authors of published precursor designs over " + str(s.NPRE || 20) + " slots." :
        "PI = " + str(s.PI != null ? s.PI : 0.2) + " of the prior goes to the authors of published precursor designs, over " + str(s.NPRE || 20) + " slots.") + " EPS = " + (num(s.EPS) != null ? sci(num(s.EPS), 0) : "10⁻⁵") + " is the chance he would publish under his real name."],
      ["Hard negatives", s.hard_items ? "Two-sided, uncontrollable facts that stay in the main score: " + s.hard_items + "." + (s.soft_opportunity_items ? " Soft opportunity items (the 2014 death or custody conditional, second-hand activity pairs) are set to " + s.soft_opportunity_items + " in the main score." : "") :
        "Two-sided, uncontrollable facts: court findings (LR 0.01), an unsigned claim (0.1), a physical alibi against sole operation (0.1), conditional evidence (0.3 to 0.5)."]
    ];
    var g = clear($("methodModel"));
    cards.forEach(function (c) { g.appendChild(el("div", { class: "m-card" }, [el("h3", { text: c[0] }), el("p", { text: c[1] })])); });

    renderWeighting(m);
    var f = clear($("formula"));
    f.appendChild(el("p", { class: "panel-h", text: "Posterior" }));
    f.appendChild(el("div", { class: "formula", role: "math", "aria-label": "P of H i given E equals C over M times L R i, divided by C over M times the sum over j of L R j, plus 1 minus C" }, [
      el("span", null, ["P(", el("i", { text: "H" }), el("sub", { text: "i" }), " | ", el("i", { text: "E" }), ")"]), el("span", { text: "=" }),
      el("span", { class: "frac" }, [
        el("span", null, ["(", el("i", { text: "C" }), "/", el("i", { text: "M" }), ") · LR", el("sub", { text: "i" })]),
        el("span", null, ["(", el("i", { text: "C" }), "/", el("i", { text: "M" }), ") · Σ", el("sub", { text: "j" }), " LR", el("sub", { text: "j" }), " + 1 − ", el("i", { text: "C" })])
      ])
    ]));
    f.appendChild(el("div", { class: "formula", role: "math", "aria-label": "P none equals 1 minus C divided by the same denominator" }, [
      el("span", { text: "P(none)" }), el("span", { text: "=" }),
      el("span", { class: "frac" }, [el("span", { text: "1 − C" }), el("span", null, ["(", el("i", { text: "C" }), "/", el("i", { text: "M" }), ") · Σ", el("sub", { text: "j" }), " LR", el("sub", { text: "j" }), " + 1 − ", el("i", { text: "C" })])]),
      el("span", { text: "= " + pct(m.p_none) })
    ]));
    f.appendChild(el("p", { class: "formula-note", text: "The denominator sums the evidence over all " + intf(M) + " identities, so a modest LR for one person is diluted by the millions of others. LR = 1 means no information; the listed posteriors stay small because no single identity carries evidence strong enough to overcome that crowd." }));

    // channels
    var ct = clear($("channelsTable"));
    var chs = arr(m.channels).filter(Boolean);
    if (chs.length) {
      ct.appendChild(el("thead", null, el("tr", null, [el("th", { scope: "col", text: "Channel" }), el("th", { scope: "col", text: "Type" }), el("th", { scope: "col", text: "How it enters" })])));
      ct.appendChild(el("tbody", null, chs.map(function (c) {
        return el("tr", null, [
          el("td", null, [el("span", { text: c.label || c.id }), el("span", { class: "row-tag mono", text: c.id })]),
          el("td", null, el("span", { class: "ctrl-flag " + (c.controllable ? "ctrl-yes" : "ctrl-no"), text: c.controllable ? "controllable · can only raise" : "hard · two-sided" })),
          el("td", { text: c.description || "" })
        ]);
      })));
    } else ct.appendChild(el("tbody", null, el("tr", null, el("td", { text: "No channel list in this data file." }))));

    renderSensTable(m.sensitivity_table);
    renderHistogram(m.lr_histogram);

    var nl = clear($("nulls"));
    var nulls = m.nulls;
    if (nulls && !Array.isArray(nulls) && typeof nulls === "object") nulls = Object.keys(nulls).map(function (k) { var v = nulls[k]; return typeof v === "object" ? Object.assign({ title: k }, v) : { title: k, detail: v }; });
    arr(nulls).forEach(function (n) {
      if (n == null) return;
      var o = typeof n === "object" ? n : { title: String(n) };
      nl.appendChild(el("li", null, [
        el("span", { class: "null-tag", "aria-hidden": "true", text: "NULL" }),
        el("h4", { text: o.title || o.name || o.label || o.test || o.method || "" }),
        o.scope ? el("p", { class: "null-scope", text: o.scope }) : null,
        (function () { var r = str(o.detail || o.result || o.description || o.note).replace(/^\s*NULL\s*[:.]?\s*/i, ""); return r ? el("p", { class: "null-result", text: r }) : null; })(),
        (o.source || o.ref) ? el("p", { class: "src", text: o.source || o.ref }) : null
      ]));
    });
    if (!nl.children.length) nl.appendChild(el("li", null, el("p", { text: "The data file lists no nulls." })));

    $("disclaimerText").textContent = str(m.disclaimer);
    var repo = m.repo_url || m.github;
    if (repo && /^https:\/\//.test(repo)) $("repoLink").setAttribute("href", repo);
    try { renderActivityMethod(); } catch (e) { if (window.console) console.error(e); }
    try { renderTzMethod(); } catch (e) { if (window.console) console.error(e); }
    $("footMeta").textContent = "Generated " + str(m.generated) + " · " + str(m.model) + " · " + ALL.length + " entries";
  }

  function renderWeighting(m) {
    var box = clear($("weighting"));
    box.hidden = !m.weighting_change && !m.precursor_authors_removed;
    if (box.hidden) return;
    box.appendChild(el("p", { class: "disc-stamp w-stamp", "aria-hidden": "true", text: "REVISED" }));
    box.appendChild(el("h3", { class: "mono w-h", text: "Weighting (26 Nov)" + (m.weighting ? " · " + str(m.weighting) : "") }));
    if (m.weighting_change) box.appendChild(el("p", { class: "w-text", text: nb(m.weighting_change) }));
    var oldT = arr(m.old_top5_23nov), newT = ALL.filter(function (c) { return !c.beyond_top100; }).slice(0, 5);
    if (oldT.length) {
      function tbl(title, rows) {
        return el("div", { class: "w-col" }, [el("p", { class: "sens-title mono", text: title }), el("ol", { class: "w-list" }, rows.map(function (r) {
          return el("li", null, [el("span", { class: "w-name" }, r.node || r.name), el("span", { class: "w-num mono", text: signed(r.lr) + " · " + pct(r.post) })]);
        }))]);
      }
      box.appendChild(el("div", { class: "w-cols" }, [
        tbl("Old top 5 · 23 Nov main (PI 0.2)", oldT.map(function (r) { return { name: str(r.name), lr: r.log10_lr, post: r.posterior }; })),
        tbl("New top 5 · current main", newT.map(function (c) { return { node: el("a", { href: "#/c/" + encodeURIComponent(c.id) }, nameNode(c, false)), lr: c.log10_lr, post: c.posterior }; }))
      ]));
    }
    if (num(m.p_none_23nov_main) != null) box.appendChild(el("p", { class: "chart-cap", text: "P(none): " + pct(m.p_none_23nov_main) + " under the 23 Nov main, " + pct(m.p_none) + " now." }));
    var pr = m.precursor_authors_removed;
    if (pr) {
      var authors = Array.isArray(pr) ? pr : arr(pr.authors);
      box.appendChild(el("p", { class: "sens-title mono", text: "Precursor authors removed from the list (" + authors.length + ")" }));
      if (pr.note) box.appendChild(el("p", { class: "w-note", text: nb(pr.note) }));
      box.appendChild(el("ul", { class: "w-removed" }, authors.map(function (a) {
        if (typeof a === "string") return el("li", { text: a });
        return el("li", null, [el("b", { text: a.name || a.id }), a.work ? el("span", { text: " · " + a.work }) : null, a.cited_in_white_paper ? el("span", { class: "w-cited mono", text: "cited in the white paper" }) : null]);
      })));
    }
  }
  var SENS_TITLES = { reported_23nov: "As reported on 23 Nov (named-candidate run 217)", recomputed: "Recomputed for this publication (current main and its variants)" };
  function renderSensTable(t) {
    var box = clear($("sensTables"));
    var groups = [];
    if (Array.isArray(t)) groups.push({ title: "", rows: t });
    else if (t && typeof t === "object") {
      var vals = Object.keys(t).map(function (k) { return t[k]; });
      if (vals.length && vals.every(Array.isArray)) Object.keys(t).forEach(function (k) { groups.push({ title: SENS_TITLES[k] || k.replace(/_/g, " "), rows: t[k] }); });
      else groups.push({ title: "", rows: Object.keys(t).map(function (k) { var v = t[k]; return v && typeof v === "object" ? Object.assign({ setting: k }, v) : { setting: k, value: v }; }) });
    }
    groups.forEach(function (g) { g.rows = arr(g.rows).filter(function (r) { return r && typeof r === "object" && r.setting !== "no_idio"; }); });   // no_idio = main since v84
    groups = groups.filter(function (g) { return g.rows.length; });
    if (!groups.length) {
      var best = ALL[0];
      if (best) groups.push({ title: "Rank-1 posterior per setting", rows: SENS.map(function (s) { return { setting: s[1], posterior: sensValue(best, s[0]) }; }).filter(function (r) { return r.posterior != null; }) });
    }
    if (!groups.length || !groups[0].rows.length) { box.appendChild(el("p", { class: "lst-empty", text: "No sensitivity table in this data file." })); return; }
    groups.forEach(function (g) {
      var rows = g.rows, cols = [];
      rows.forEach(function (r) { Object.keys(r).forEach(function (k) { if (cols.indexOf(k) < 0) cols.push(k); }); });
      var numeric = cols.map(function (k, i) { return i > 0 && rows.every(function (r) { return r[k] == null || num(r[k]) != null; }); });
      if (g.title) box.appendChild(el("p", { class: "sens-title mono", text: g.title }));
      box.appendChild(el("div", { class: "table-wrap sens-wrap" }, el("table", { class: "data-table" }, [
        el("thead", null, el("tr", null, cols.map(function (k, i) { return el("th", { scope: "col", class: numeric[i] ? "num" : "", text: k.replace(/_/g, " ") }); }))),
        el("tbody", null, rows.map(function (r) {
          return el("tr", null, cols.map(function (k, i) {
            var v = r[k];
            if (v != null && typeof v === "object") v = JSON.stringify(v);
            if (i === 0 && typeof v === "string") v = SENS_SHORT_NEW[v] || (SENS.filter(function (x) { return x[0] === v; })[0] || [0, v])[1];
            return el("td", { class: numeric[i] ? "num" : (k === "leading_order" ? "wide" : ""), text: v == null ? "—" : (numeric[i] ? gnum(v, k) : str(v)) });
          }));
        }))
      ])));
    });
  }

  function histBins(h) {
    var bins = [];
    if (Array.isArray(h)) {
      h.forEach(function (b) {
        if (Array.isArray(b)) bins.push({ lo: num(b[0]), hi: num(b[1]), n: num(b[2]) });
        else if (b && typeof b === "object") bins.push({ lo: num(b.lo != null ? b.lo : b.x0 != null ? b.x0 : b.from != null ? b.from : b.bin), hi: num(b.hi != null ? b.hi : b.x1 != null ? b.x1 : b.to), n: num(b.count != null ? b.count : b.n != null ? b.n : b.y) });
      });
    } else if (h && typeof h === "object") {
      var edges = h.edges_log10 || h.edges || h.bin_edges || h.bins;
      var counts = h.counts || h.count || h.n;
      if (!counts) {
        var ck = Object.keys(h).filter(function (k) { return /^counts?/.test(k) && Array.isArray(h[k]); });
        var pref = (D.meta.settings || {}).idio_family === false ? "no_idio" : "idio";
        counts = h[ck.filter(function (k) { return k === "counts_main"; })[0] || ck.filter(function (k) { return k === "counts_" + pref; })[0] || ck[0]];
      }
      if (!edges && !counts) {
        var sub = h.main || h.idio || h[Object.keys(h).filter(function (k) { return h[k] && typeof h[k] === "object" && !Array.isArray(h[k]); })[0]];
        if (sub && sub !== h) return histBins(sub);
      }
      if (Array.isArray(edges) && Array.isArray(counts)) counts.forEach(function (n, i) { bins.push({ lo: num(edges[i]), hi: num(edges[i + 1]), n: num(n) }); });
    }
    bins = bins.filter(function (b) { return b.lo != null && b.n != null; });
    bins.forEach(function (b, i) { if (b.hi == null) b.hi = bins[i + 1] ? bins[i + 1].lo : b.lo + 1; });
    // trim empty tails, keep one empty bin on each side for context
    var first = 0, last = bins.length - 1;
    while (first < bins.length && !bins[first].n) first++;
    while (last > 0 && !bins[last].n) last--;
    if (first <= last) bins = bins.slice(Math.max(0, first - 1), Math.min(bins.length, last + 2));
    return bins;
  }
  function binLabel(b) {
    if (Math.abs(b.lo) < 1e-6 && Math.abs(b.hi) < 1e-6) return "LR = 1";
    var f = function (x) { return (Math.abs(x) < 1e-6 ? 0 : +x.toFixed(2)).toString().replace("-", "−"); };
    return b.hi > 50 ? "≥ " + f(b.lo) : f(b.lo) + " to " + f(b.hi);
  }
  function renderHistogram(h) {
    var box = clear($("histogram"));
    var bins = histBins(h), note = str(h && h.note);
    var label = h && (h.scope || h.label) ? str(h.scope || h.label) : "identities in the universe";
    if (!bins.length) {
      label = "listed candidates";
      var lrs = ALL.map(function (c) { return num(c.log10_lr); }).filter(function (x) { return x != null; });
      if (!lrs.length) { box.appendChild(el("p", { class: "lst-empty", text: "No LR data." })); return; }
      var lo = Math.floor(Math.min.apply(null, lrs) * 2) / 2, hi = Math.ceil(Math.max.apply(null, lrs) * 2) / 2 + 0.5;
      for (var x = lo; x < hi; x += 0.5) bins.push({ lo: x, hi: x + 0.5, n: 0 });
      lrs.forEach(function (v) { var i = Math.min(bins.length - 1, Math.floor((v - lo) / 0.5)); bins[i].n++; });
    }
    var maxN = Math.max.apply(null, bins.map(function (b) { return b.n; }));
    var pos = bins.filter(function (b) { return b.n > 0; }).map(function (b) { return b.n; });
    var logY = pos.length && maxN / Math.min.apply(null, pos) > 200;
    var narrow = window.innerWidth < 720;
    var W = narrow ? 420 : 1100, H = narrow ? 260 : 300, L = 46, R = 8, T = 22, B = narrow ? 54 : 46;
    var n = bins.length, slot = (W - L - R) / n;
    var yMax = logY ? Math.ceil(Math.log10(maxN)) : maxN;
    function Y(v) { if (v <= 0) return H - B; var f = logY ? Math.log10(v) / (yMax || 1) : v / (yMax || 1); return H - B - f * (H - T - B); }
    var svg = sv("svg", { viewBox: "0 0 " + W + " " + H, role: "img", "aria-label": "Histogram of log10 likelihood ratios over " + label + (logY ? ", log count axis" : "") + ". " + bins.map(function (b) { return binLabel(b) + ": " + intf(b.n); }).join("; ") });
    var ticks = logY ? Array.from({ length: yMax + 1 }, function (_, i) { return Math.pow(10, i); }) : [0, 0.25, 0.5, 0.75, 1].map(function (f) { return Math.round(f * maxN); });
    ticks.forEach(function (t, i) {
      if (logY && narrow && i % 2) return;
      var y = logY ? H - B - (Math.log10(t) / (yMax || 1)) * (H - T - B) : Y(t);
      if (logY && t === 1) y = H - B;
      svg.appendChild(sv("line", { class: "chart-grid", x1: L, x2: W - R, y1: y, y2: y }));
      svg.appendChild(sv("text", { class: "chart-axis", x: L - 8, y: y + 3.5, "text-anchor": "end", text: logY ? "10" + sup(Math.round(Math.log10(t))) : compact(t).replace(/\s/g, "") }));
    });
    var lblStep = Math.max(1, Math.ceil(n / (narrow ? 6 : 14)));
    bins.forEach(function (b, i) {
      var x = L + i * slot + 2, w = Math.max(1, slot - 4), y = Y(b.n), hgt = (H - B) - y;
      if (b.n > 0 && hgt < 3) { hgt = 3; y = H - B - 3; }
      var isOne = binLabel(b) === "LR = 1";
      svg.appendChild(sv("rect", { class: "hbar" + (isOne ? " hbar-one" : ""), x: x.toFixed(1), y: y.toFixed(1), width: w.toFixed(1), height: Math.max(0, hgt).toFixed(1), rx: Math.min(3, w / 2) },
        sv("title", { text: "log10 LR " + binLabel(b) + ": " + intf(b.n) + " identities" })));
      if (b.n > 0 && (!narrow || n < 12)) svg.appendChild(sv("text", { class: "chart-axis bar-val", x: (x + w / 2).toFixed(1), y: (y - 5).toFixed(1), "text-anchor": "middle", text: compact(b.n).replace(/\s/g, "") }));
      if (i % lblStep === 0 || isOne) svg.appendChild(sv("text", { class: "chart-axis", x: (x + w / 2).toFixed(1), y: H - B + 16, "text-anchor": "middle", text: isOne ? "LR=1" : (b.hi > 50 ? "≥" : "") + (+b.lo.toFixed(2)).toString().replace("-", "−") }));
    });
    svg.appendChild(sv("text", { class: "chart-axis", x: (L + W - R) / 2, y: H - 6, "text-anchor": "middle", text: "log10 LR (lower bin edge)" }));
    box.appendChild(svg);
    box.appendChild(el("p", { class: "chart-cap", text: "Count per log10 LR bin over " + label + (logY ? ", on a log count axis" : "") + ". Bins have unequal widths; hover a bar for its range." + (note ? " " + note : "") }));
  }

  /* ---------- activity family: calendars (window.SATOSHI_ACTIVITY) ----------
     Privacy: without the local private overlay, codenamed leads keep only their quarterly 3-level
     cells and scalar statistics. Nothing finer is read, derived or drawn for them. */
  var A = null;
  var ACT = { show: "top", sort: "rank", dir: 1, overlay: true, n: 25 };
  var MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  var WDAY = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
  var DAY = 864e5;
  var SAT_MARKS = { "2008-10-31": "White paper posted", "2009-01-03": "Genesis block", "2009-01-08": "Bitcoin v0.1 released", "2010-12-12": "Last public forum post", "2011-04-23": "Last known e-mail" };
  var PUB_KEEP = ["testable", "source", "n_window", "r", "p", "pop_n", "lr_raw", "lr_damped", "r_weekly_hp", "r_extended", "reason", "not_testable_reason", "note", "population", "population_label", "population_source", "dominant_source", "topical_coupling", "window"];
  var CW = 18;              // month cell width on the comparison grid
  var TIP = null;

  function p2(n) { return (n < 10 ? "0" : "") + n; }
  function obj(x) { return x && typeof x === "object" && !Array.isArray(x) ? x : null; }
  function dayT(s) { var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(str(s)); return m ? Date.UTC(+m[1], +m[2] - 1, +m[3]) : NaN; }
  function ymd(t) { var d = new Date(t); return d.getUTCFullYear() + "-" + p2(d.getUTCMonth() + 1) + "-" + p2(d.getUTCDate()); }
  function monthLabel(k) { var m = /^(\d{4})-(\d{2})/.exec(str(k)); return m ? MON[+m[2] - 1] + " " + m[1] : str(k); }
  function dateLabel(s) { var d = new Date(dayT(s)); return WDAY[d.getUTCDay()] + " " + d.getUTCDate() + " " + MON[d.getUTCMonth()] + " " + d.getUTCFullYear(); }
  function monthsBetween(a, b) {
    var out = [], y = +a.slice(0, 4), m = +a.slice(5, 7), y1 = +b.slice(0, 4), m1 = +b.slice(5, 7);
    while (y < y1 || (y === y1 && m <= m1)) { out.push(y + "-" + p2(m)); if (++m > 12) { m = 1; y++; } }
    return out;
  }
  function plural(n, w) { return intf(n) + " " + w + (Math.round(n) === 1 ? "" : "s"); }

  function prepareActivity(info) {
    A = null;
    var pub = obj(window.SATOSHI_ACTIVITY), priv = obj(window.SATOSHI_ACTIVITY_PRIVATE);
    if (!pub && !priv) return;
    var meta = Object.assign({}, pub && obj(pub.meta) || {}, priv && obj(priv.meta) || {});
    var ext = span(meta.extended) || ["2008-08-01", "2011-04-30"];
    var win = span(meta.window) || ["2008-11-01", "2010-12-31"];
    var months = arr(meta.months).filter(function (m) { return /^\d{4}-\d{2}$/.test(m); });
    if (months.length < 3) months = monthsBetween(ext[0], ext[1]);
    var quarters = arr(meta.quarters).filter(function (q) { return /^\d{4}Q[1-4]$/.test(q); });
    if (quarters.length < 2) {
      quarters = [];
      monthsBetween(win[0], win[1]).forEach(function (m) { var q = m.slice(0, 4) + "Q" + (Math.floor((+m.slice(5, 7) - 1) / 3) + 1); if (quarters.indexOf(q) < 0) quarters.push(q); });
    }
    function index(src) {
      var c = src && src.candidates, o = {};
      if (Array.isArray(c)) { c.forEach(function (x) { if (x && x.id != null) o[String(x.id)] = x; }); return o; }
      return obj(c) || {};
    }
    var pc = index(pub), qc = index(priv), cands = {};
    ALL.forEach(function (c) {
      var p = obj(pc[c.id]), q = obj(qc[c.id]);
      if (!p && !q) return;
      var e = Object.assign({}, p || {}, q || {});
      if (obj(e.lr_damped)) { var qk = "Q" + str((D.meta.settings || {}).Q != null ? D.meta.settings.Q : 0.8); e.lr_damped = num(e.lr_damped[qk]) != null ? num(e.lr_damped[qk]) : num(e.lr_damped["Q0.8"]); }
      if (e.source == null) e.source = e.population_label || e.population_source || e.dominant_source || null;
      if (!q && c.named === false) {
        var s = {};
        PUB_KEEP.forEach(function (k) { if (e[k] != null && typeof e[k] !== "object") s[k] = e[k]; });
        if (Array.isArray(e.quarterly3)) s.quarterly3 = e.quarterly3.map(function (v) { v = num(v); return v == null ? null : Math.max(0, Math.min(2, Math.round(v))); });
        s.resolution = "quarterly3";
        e = s;
      }
      cands[c.id] = e;
    });
    var sat = Object.assign({}, pub && obj(pub.satoshi) || {}, priv && obj(priv.satoshi) || {});
    A = {
      meta: meta, ext: ext, win: win, months: months, quarters: quarters, cands: cands, sat: sat,
      mode: priv ? "private" : (info && info.activity === "mock") || meta.mock ? "mock" : "public",
      wm0: win[0].slice(0, 7), wm1: win[1].slice(0, 7)
    };
    A.satMonthly = monthlyOf(sat) || {};
    A.satDaily = dailyOf(sat) || {};
    A.satHeld = heldFn(sat);
    A.satQ = arr(sat.quarterly3).length === quarters.length ? sat.quarterly3 : quarterly3From(A.satMonthly);
    A.satStrip = stripFor(sat) || stripFor({ monthly: { "0000-00": 0 } });
    A.satDayLevel = quantLevel(Object.keys(A.satDaily).map(function (k) { return num(A.satDaily[k]); }));
    A.testable = ALL.filter(function (c) { var e = cands[c.id]; return e && e.testable === true; }).length;
  }
  function inWin(m) { return m >= A.wm0 && m <= A.wm1; }
  function span(a) {
    a = arr(a);
    if (a.length !== 2) return null;
    var x = str(a[0]), y = str(a[1]);
    if (/^\d{4}-\d{2}$/.test(x)) x += "-01";
    if (/^\d{4}-\d{2}$/.test(y)) y = ymd(Date.UTC(+y.slice(0, 4), +y.slice(5, 7), 1) - DAY);
    return isNaN(dayT(x)) || isNaN(dayT(y)) ? null : [x.slice(0, 10), y.slice(0, 10)];
  }
  function dailyOf(e) {
    var d = obj(e && e.daily_extended);
    if (d && Object.keys(d).length) return d;
    d = obj(e && e.daily);
    return d && Object.keys(d).length ? d : null;
  }
  /* where an entry's daily series is held: W, or the extended range when its keys reach outside W;
     clipped to the months its source covers. Outside that, a day is "not held", never an invented zero. */
  function heldFn(e) {
    var d = dailyOf(e), cov = arr(e && e.monthly_coverage);
    if (!d) return function () { return false; };
    var wide = obj(e.daily_extended) === d || Object.keys(d).some(function (k) { return k < A.win[0] || k > A.win[1]; });
    var r0 = wide ? A.ext[0] : A.win[0], r1 = wide ? A.ext[1] : A.win[1];
    var c0 = cov.length === 2 ? str(cov[0]).slice(0, 7) : "0000", c1 = cov.length === 2 ? str(cov[1]).slice(0, 7) : "9999";
    return function (ds) { var m = ds.slice(0, 7); return ds >= r0 && ds <= r1 && m >= c0 && m <= c1; };
  }
  function monthlyOf(e) {
    var m = obj(e && e.monthly);
    if (m && Object.keys(m).length) return m;
    var d = dailyOf(e);
    if (!d) return null;
    var o = {};
    Object.keys(d).forEach(function (k) { var mk = k.slice(0, 7); o[mk] = (o[mk] || 0) + (num(d[k]) || 0); });
    return o;
  }
  function quarterMonths(q) { var y = q.slice(0, 4), k = +q.slice(5); return [1, 2, 3].map(function (i) { return y + "-" + p2(3 * (k - 1) + i); }); }
  function quarterly3From(mo) {
    var sums = A.quarters.map(function (q) { return quarterMonths(q).reduce(function (s, m) { return s + (inWin(m) ? num(mo[m]) || 0 : 0); }, 0); });
    var nz = sums.filter(function (v) { return v > 0; }).sort(function (a, b) { return a - b; });
    if (!nz.length) return sums.map(function () { return 0; });
    var h = nz.length >> 1, med = nz.length % 2 ? nz[h] : (nz[h - 1] + nz[h]) / 2;
    return sums.map(function (v) { return v === 0 ? 0 : v < med ? 1 : 2; });
  }
  function maxLevel(v, mx) { return v == null ? -1 : v <= 0 ? 0 : Math.min(4, Math.max(1, Math.ceil(v / (mx || 1) * 4))); }
  function quantLevel(vals) {
    var nz = vals.filter(function (v) { return v != null && v > 0; }).sort(function (a, b) { return a - b; });
    var qs = [0.25, 0.5, 0.75].map(function (f) { return nz.length ? nz[Math.min(nz.length - 1, Math.floor(f * nz.length))] : 1; });
    return function (v) { return v == null ? -1 : v <= 0 ? 0 : v <= qs[0] ? 1 : v <= qs[1] ? 2 : v <= qs[2] ? 3 : 4; };
  }
  /* strip cells on the shared month axis: monthly (one cell per month) or quarterly (three months wide) */
  function stripFor(e) {
    if (!e) return null;
    var mo = monthlyOf(e);
    if (mo) {
      var cov = arr(e.monthly_coverage), fromDaily = !(obj(e.monthly) && Object.keys(e.monthly).length);
      var held = cov.length === 2 ? function (k) { return k >= str(cov[0]).slice(0, 7) && k <= str(cov[1]).slice(0, 7); } :
        fromDaily ? (function (h) { return function (k) { return h(k + "-15"); }; })(heldFn(e)) : inWin;
      var vals = A.months.map(function (k) { return mo[k] != null ? num(mo[k]) : held(k) ? 0 : null; });
      var mx = Math.max.apply(null, vals.map(function (v) { return v || 0; }));
      var tot = vals.reduce(function (s, v, i) { return s + (v && inWin(A.months[i]) ? v : 0); }, 0);
      return { res: "monthly", max: mx, total: tot, cells: vals.map(function (v, i) { return { i: i, span: 1, v: v, lv: maxLevel(v, mx), key: A.months[i] }; }) };
    }
    var q = arr(e.quarterly3);
    if (q.length) {
      var cells = [];
      A.quarters.forEach(function (qq, j) {
        var ms = quarterMonths(qq), i0 = A.months.indexOf(ms[0]), i2 = A.months.indexOf(ms[2]);
        if (i0 < 0 && i2 < 0) return;
        if (i0 < 0) i0 = 0;
        if (i2 < 0) i2 = A.months.length - 1;
        var v = num(q[j]);
        cells.push({ i: i0, span: i2 - i0 + 1, v: v, lv: v == null ? -1 : v >= 2 ? 3 : v >= 1 ? 2 : 0, key: qq, q: true });
      });
      return { res: "quarterly3", cells: cells };
    }
    return null;
  }
  function qLabel(v) { return v == null ? "no data" : v >= 2 ? "high (at or above the entry's own median active quarter)" : v >= 1 ? "low (below its median active quarter)" : "none"; }
  function qLabelS(v) { return v == null ? "no data" : v >= 2 ? "high" : v >= 1 ? "low" : "none"; }

  /* ---------- tooltip: one element, delegated from the document ---------- */
  function initTip() {
    if (TIP) return;
    TIP = el("div", { class: "act-tip", role: "tooltip", "aria-hidden": "true", hidden: true });
    document.body.appendChild(TIP);
    var cur = null;
    function hide() { TIP.hidden = true; cur = null; }
    function show(e) {
      var t = e.target && e.target.closest ? e.target.closest("[data-i]") : null;
      var host = t && t.closest("svg.act-svg");
      if (!t || !host || typeof host._tip !== "function") return hide();
      if (t !== cur) {
        cur = t;
        var lines = host._tip(t.getAttribute("data-i"));
        if (!lines || !lines.length) return hide();
        clear(TIP);
        lines.forEach(function (l, i) { TIP.appendChild(el("span", { class: i === 0 ? "tt-h" : (l.cls || ""), text: typeof l === "string" ? l : l.text })); });
        TIP.hidden = false;
      }
      var r = TIP.getBoundingClientRect(), x = e.clientX + 14, y = e.clientY + 16;
      if (x + r.width > window.innerWidth - 8) x = Math.max(8, e.clientX - r.width - 12);
      if (y + r.height > window.innerHeight - 8) y = Math.max(8, e.clientY - r.height - 12);
      TIP.style.transform = "translate(" + Math.round(x) + "px," + Math.round(y) + "px)";
    }
    document.addEventListener("pointermove", show, { passive: true });
    document.addEventListener("pointerdown", show, { passive: true });
    document.addEventListener("scroll", hide, { passive: true, capture: true });
    document.addEventListener("pointerleave", hide);
  }
  function tipLine(text, cls) { return { text: text, cls: cls }; }

  /* ---------- the month axis (shared by the grid header and the drawer strips) ---------- */
  function monthAxis(svg, x0, y0, cw, withMarks, keyPrefix) {
    var n = A.months.length;
    A.months.forEach(function (m, i) {
      var x = x0 + i * cw;
      if (m.slice(5) === "01" || i === 0) svg.appendChild(sv("text", { class: "ax-year", x: x + 1, y: y0 + 10, text: m.slice(0, 4) }));
      if (m.slice(5) === "01" && i) svg.appendChild(sv("line", { class: "ax-ytick", x1: x, x2: x, y1: y0, y2: y0 + 28 }));
      svg.appendChild(sv("text", { class: "ax-mon" + (inWin(m) ? "" : " ow"), x: x + cw / 2, y: y0 + 23, "text-anchor": "middle", text: MON[+m.slice(5) - 1].charAt(0) }));
    });
    var i0 = A.months.indexOf(A.wm0), i1 = A.months.indexOf(A.wm1);
    if (i0 < 0) i0 = 0;
    if (i1 < 0) i1 = n - 1;
    var wy = y0 + 31, xa = x0 + i0 * cw + 1, xb = x0 + (i1 + 1) * cw - 1;
    svg.appendChild(sv("path", { class: "ax-win", d: "M" + xa + " " + (wy - 3) + "V" + wy + "H" + xb + "V" + (wy - 3) }));
    svg.appendChild(sv("rect", { class: "ax-hit", x: xa, y: wy - 4, width: xb - xa, height: 7, "data-i": keyPrefix + "win" }));
    if (withMarks) Object.keys(SAT_MARKS).forEach(function (d, k) {
      var i = A.months.indexOf(d.slice(0, 7));
      if (i < 0) return;
      var f = (+d.slice(8, 10) - 0.5) / 31, x = x0 + (i + f) * cw;
      svg.appendChild(sv("path", { class: "ax-mark", d: "M" + (x - 3.5).toFixed(1) + " " + (y0 + 33.5) + "L" + (x + 3.5).toFixed(1) + " " + (y0 + 33.5) + "L" + x.toFixed(1) + " " + (y0 + 28) + "Z" }));
      svg.appendChild(sv("rect", { class: "ax-hit", x: (x - 5).toFixed(1), y: y0 + 26, width: 10, height: 10, "data-i": keyPrefix + "mark" + k }));
    });
  }
  function axisTip(key) {
    if (key === "win") return [A.win[0] + " to " + A.win[1], "Window W: the months on which r and p are computed", "Outside W (faded): description only"];
    var m = /^mark(\d+)$/.exec(key);
    if (m) { var d = Object.keys(SAT_MARKS)[+m[1]]; return [dateLabel(d), SAT_MARKS[d]]; }
    return null;
  }

  /* ---------- strip renderer: one SVG per row ---------- */
  function stripSVG(st, who, h, label) {
    var n = A.months.length, W = n * CW;
    var svg = sv("svg", { class: "act-svg act-strip", viewBox: "0 0 " + W + " " + h, width: W, height: h, role: "img", "aria-label": label || "" });
    if (!st) {
      svg.appendChild(sv("line", { class: "nd-line", x1: 2, x2: W - 2, y1: h / 2, y2: h / 2 }));
      return svg;
    }
    var pre = who === "sat" ? "a" : "c";
    st.cells.forEach(function (c, j) {
      if (c.lv < 0) { svg.appendChild(sv("rect", { class: "nh", x: c.i * CW + CW / 2 - 1.5, y: h / 2 - 1.5, width: 3, height: 3, rx: 1.5, "data-i": j })); return; }
      svg.appendChild(sv("rect", {
        class: pre + c.lv + (c.q ? " qc" : "") + (c.q || inWin(c.key) ? "" : " ow"),
        x: c.i * CW + 1.5, y: 1.5, width: c.span * CW - 3, height: h - 3, rx: c.q ? 3 : 2.5, "data-i": j
      }));
    });
    return svg;
  }
  function stripTip(st, name, j) {
    var c = st && st.cells[+j];
    if (!c) return null;
    if (c.q) {
      var sq = A.satQ[A.quarters.indexOf(c.key)];
      var satN = quarterMonths(c.key).reduce(function (s, m) { return s + (inWin(m) ? num(A.satMonthly[m]) || 0 : 0); }, 0);
      var head = c.key + " · " + (function (ms) { return MON[+ms[0].slice(5) - 1] + "–" + MON[+ms[2].slice(5) - 1]; })(quarterMonths(c.key)) + " " + c.key.slice(0, 4);
      var satL = tipLine("Satoshi: " + qLabelS(sq) + " (" + plural(satN, "event") + " in W)", "tt-a");
      return name === "Satoshi" ? [head, satL] : [head, tipLine(name + ": " + qLabel(c.v), "tt-c"), satL];
    }
    var sv0 = num(A.satMonthly[c.key]);
    var out = [monthLabel(c.key) + (inWin(c.key) ? "" : " · outside W"), tipLine(name + ": " + (c.v == null ? "not held" : plural(c.v, "event")), name === "Satoshi" ? "tt-a" : "tt-c")];
    if (name !== "Satoshi") out.push(tipLine("Satoshi: " + plural(sv0 || 0, "event"), "tt-a"));
    return out;
  }

  /* ---------- GitHub-style year calendars (one SVG; one row of 7 x 53 cells per year and series) ---------- */
  function yearCalendar(series, o) {
    o = o || {};
    var cs = o.cell || 11, g = o.gap || 2.5, st = cs + g;
    var gutter = o.gutter || 44, right = o.right || 70, monthH = 17, serGap = 6, yearGap = o.yearGap || 16;
    var t0 = dayT(A.ext[0]), t1 = dayT(A.ext[1]), w0 = dayT(A.win[0]), w1 = dayT(A.win[1]);
    var y0 = new Date(t0).getUTCFullYear(), y1 = new Date(t1).getUTCFullYear();
    var blockH = monthH + series.length * 7 * st + (series.length - 1) * serGap;
    var W = gutter + 53 * st + right, H = (y1 - y0 + 1) * (blockH + yearGap) - yearGap + 4;
    var svg = sv("svg", { class: "act-svg act-cal", viewBox: "0 0 " + W + " " + H, width: W, height: H, role: "img", "aria-label": o.label || "", style: { "min-width": W + "px", "max-width": Math.round(W * (o.grow || 1.25)) + "px" } });
    var marks = [];
    for (var y = y0; y <= y1; y++) {
      var by = (y - y0) * (blockH + yearGap);
      var jan1 = Date.UTC(y, 0, 1), wd = new Date(jan1).getUTCDay();
      var ys = Math.max(jan1, t0), ye = Math.min(Date.UTC(y, 11, 31), t1);
      svg.appendChild(sv("text", { class: "cal-year", x: 0, y: by + 11, text: String(y) }));
      for (var m = 0; m < 12; m++) {
        var mt = Date.UTC(y, m, 1), me = Date.UTC(y, m + 1, 1) - DAY;
        if (me < t0 || mt > t1) continue;
        var col = Math.floor(((Math.max(mt, t0) - jan1) / DAY + wd) / 7);
        svg.appendChild(sv("text", { class: "cal-mon" + (me < w0 || mt > w1 ? " ow" : ""), x: gutter + col * st, y: by + 11, text: MON[m] }));
      }
      series.forEach(function (s, si) {
        var sy = by + monthH + si * (7 * st + serGap), tot = 0, held = false;
        if (series.length > 1) svg.appendChild(sv("text", { class: "cal-ser " + s.cls, x: 0, y: sy + 3.5 * st + 4, text: s.short }));
        else [1, 3, 5].forEach(function (r) { svg.appendChild(sv("text", { class: "cal-wd", x: gutter - 6, y: sy + r * st + cs - 2, "text-anchor": "end", text: WDAY[r] })); });
        // days of the year outside the record: faint dots keep the year's shape readable (and the row never looks blank)
        for (var tp = jan1, tz = Date.UTC(y, 11, 31); tp <= tz; tp += DAY) {
          if (tp >= ys && tp <= ye) { tp = ye; continue; }
          var cp = Math.round((tp - jan1) / DAY) + wd;
          svg.appendChild(sv("circle", { class: "cal-pre", cx: gutter + Math.floor(cp / 7) * st + cs / 2, cy: sy + (cp % 7) * st + cs / 2, r: 1.1 }));
        }
        for (var t = ys; t <= ye; t += DAY) {
          var doy = Math.round((t - jan1) / DAY), cidx = doy + wd, ds = ymd(t);
          var v = s.value(ds), lv = s.level(v);
          if (v != null) { tot += v; held = true; }
          var x = gutter + Math.floor(cidx / 7) * st, yy = sy + (cidx % 7) * st;
          svg.appendChild(sv("rect", { class: (lv < 0 ? "nh" : s.cls + lv) + (t < w0 || t > w1 ? " ow" : ""), x: x, y: yy, width: cs, height: cs, rx: 2, "data-i": ds }));
          if (s.marks && SAT_MARKS[ds]) marks.push([x + cs / 2, yy + cs / 2]);
        }
        svg.appendChild(sv("text", { class: "cal-tot " + s.cls, x: W - right + 10, y: sy + 3 * st + 2, text: held ? intf(tot) : "—" }));
        svg.appendChild(sv("text", { class: "cal-totl", x: W - right + 10, y: sy + 3 * st + 15, text: held ? "events" : "not held" }));
      });
    }
    marks.forEach(function (p) { svg.appendChild(sv("circle", { class: "cal-mark", cx: p[0], cy: p[1], r: cs * 0.78 })); });
    svg._tip = function (ds) {
      var out = [dateLabel(ds) + (dayT(ds) < w0 || dayT(ds) > w1 ? " · outside W" : "")];
      series.forEach(function (s) { var v = s.value(ds); out.push(tipLine(s.name + ": " + (v == null ? s.missing(ds) : plural(v, "event")), "tt-" + s.cls)); });
      if (SAT_MARKS[ds]) out.push(tipLine("◆ " + SAT_MARKS[ds], "tt-a"));
      return out;
    };
    return svg;
  }
  function satSeries() {
    return {
      name: "Satoshi", short: "SATOSHI", cls: "a", marks: true,
      value: function (ds) { var v = num(A.satDaily[ds]); if (v != null) return v; return A.satHeld(ds) ? 0 : null; },
      level: A.satDayLevel,
      missing: function (ds) { var mv = num(A.satMonthly[ds.slice(0, 7)]); return "daily not held" + (mv != null ? " (month: " + plural(mv, "event") + ")" : ""); }
    };
  }
  /* ---------- main section ---------- */
  function renderActivity() {
    var sec = $("activity");
    if (!sec) return;
    var nav = document.querySelector('.nav a[href="#activity"]');
    sec.hidden = !A;
    if (nav) nav.hidden = !A;
    if (!A) return;
    initTip();
    var flag = $("actFlag");
    flag.hidden = A.mode === "public";
    flag.className = "act-flag " + (A.mode === "mock" ? "is-mock" : "is-private");
    flag.textContent = A.mode === "mock" ? "Mock activity data · candidate rows are placeholders" : "Private build · full resolution for every entry";
    var nEv = num(A.sat.n_events);
    $("actSub").textContent = "Satoshi's dated events (e-mails, forum posts, private e-mails and commits; one event per minute" + (nEv != null ? ", " + intf(nEv) + " in all" : "") +
      ") against each entry's own posting record, on one time axis. If one person ran both identities, the hours spent as Satoshi were not spent posting elsewhere, so the entry's activity would tend to run against his: r below zero.";
    var cal = clear($("actCalendar"));
    var sat = satSeries();
    cal.appendChild(yearCalendar([sat], { label: "Satoshi's daily events, " + A.ext[0] + " to " + A.ext[1] + ", GitHub-style calendar, one row per year" }));
    renderCalFoot();
    renderActGrid();
  }
  function renderCalFoot() {
    var f = clear($("actCalFoot"));
    var days = Object.keys(A.satDaily).filter(function (k) { return num(A.satDaily[k]) > 0; });
    var best = days.slice().sort(function (a, b) { return A.satDaily[b] - A.satDaily[a]; })[0];
    var mks = Object.keys(A.satMonthly).filter(function (k) { return num(A.satMonthly[k]) > 0; });
    var bestM = mks.slice().sort(function (a, b) { return A.satMonthly[b] - A.satMonthly[a]; })[0];
    var inW = A.months.filter(inWin).reduce(function (s, m) { return s + (num(A.satMonthly[m]) || 0); }, 0);
    var scale = el("span", { class: "cal-scale", "aria-hidden": "true" }, ["less", [0, 1, 2, 3, 4].map(function (l) { return el("i", { class: "sw a" + l }); }), "more"]);
    var stats = [
      ["events in W", intf(num(A.sat.n_window) != null ? A.sat.n_window : inW)],
      ["active days", intf(days.length)],
      best ? ["busiest day", dateLabel(best).replace(/^\w+ /, "") + " · " + A.satDaily[best]] : null,
      bestM ? ["busiest month", monthLabel(bestM) + " · " + A.satMonthly[bestM]] : null
    ].filter(Boolean);
    add(f, [scale, el("span", { class: "cal-key" }, [el("i", { class: "sw-ring" }), "key dates"]), el("span", { class: "cal-key" }, [el("i", { class: "sw a3 ow" }), "faded: outside window W"]),
      el("dl", { class: "cal-stats" }, stats.map(function (s) { return el("div", null, [el("dt", { text: s[0] }), el("dd", { text: s[1] })]); }))]);
  }
  function actRows() {
    var list;
    if (ACT.show === "testable") list = ALL.filter(function (c) { var e = A.cands[c.id]; return e && e.testable === true; });
    else if (ACT.show === "named") list = ALL.filter(function (c) { return c.named !== false && A.cands[c.id]; });
    else list = ALL.filter(function (c) { return !c.beyond_top100; }).slice(0, ACT.n);
    if (ACT.sort === "r") {
      list = list.slice().sort(function (a, b) {
        var x = rOf(a), y = rOf(b);
        if (x == null && y == null) return a.rank - b.rank;
        if (x == null) return 1;
        if (y == null) return -1;
        return (x - y) * ACT.dir || a.rank - b.rank;
      });
    }
    return list;
  }
  function rOf(c) { var e = A.cands[c.id]; return e && e.testable === true ? num(e.r) : null; }
  function rBar(e) {
    if (!e) return el("span", { class: "rb-nt", text: "no record" });
    var r = num(e.r);
    if (e.testable !== true || r == null) return el("span", { class: "rb-nt", text: "not testable" });
    var w = Math.min(1, Math.abs(r)) * 50;
    var pc = num(e.p);
    return el("span", { class: "rb" }, [
      el("span", { class: "rb-track", "aria-hidden": "true" }, el("span", { class: "rb-fill " + (r < 0 ? "neg" : "pos"), style: { width: w.toFixed(1) + "%" } })),
      el("span", { class: "rb-val " + (r < 0 ? "neg" : "pos"), text: signed(r) }),
      el("span", { class: "rb-p", title: "Share of the " + (num(e.pop_n) != null ? intf(e.pop_n) + "-account " : "") + "population with r at or below this value", text: pc == null ? "" : pctile(pc) })
    ]);
  }
  function pctile(p) { var v = p * 100; return (v < 0.1 ? "<0.1" : v < 10 ? v.toFixed(1) : v.toFixed(0)) + " pct"; }
  function resChip(st) { return st ? el("span", { class: "res-chip", title: st.res === "quarterly3" ? "quarterly, 3 levels" : "monthly", text: st.res === "quarterly3" ? "Q3" : "M" }) : null; }
  function gridCW() {
    var w = $("actGrid").clientWidth || 0, nw = window.innerWidth <= 720 ? 150 : 236, bw = window.innerWidth <= 720 ? 150 : 176;
    return Math.max(18, Math.min(26, Math.floor((w - nw - bw - 2) / A.months.length)));
  }
  function renderActGrid() {
    var box = $("actGrid");
    CW = gridCW();
    clear(box);
    var rows = actRows();
    var n = A.months.length, sw = n * CW;
    var grid = el("div", { class: "act-grid" + (ACT.overlay ? "" : " no-curtain"), style: { "--stripw": sw + "px" } });
    var head = sv("svg", { class: "act-svg act-axis", viewBox: "0 0 " + sw + " 38", width: sw, height: 38, "aria-hidden": "true" });
    monthAxis(head, 0, 0, CW, true, "");
    head._tip = axisTip;
    grid.appendChild(el("div", { class: "act-hrow", "aria-hidden": "true" }, [el("span", { class: "act-name", text: "Entry" }), head, el("span", { class: "act-rh", text: "r vs Satoshi · pctl" })]));
    var body = el("div", { class: "act-body", "aria-label": "Activity strips, Satoshi first, then " + rows.length + " entries" });
    // the amber curtain: Satoshi's monthly intensity behind every row
    var cur = sv("svg", { class: "act-curtain", viewBox: "0 0 " + sw + " 10", preserveAspectRatio: "none", "aria-hidden": "true" });
    A.satStrip.cells.forEach(function (c) {
      if (c.lv > 0) cur.appendChild(sv("rect", { class: "cu" + c.lv, x: c.i * CW, y: 0, width: CW, height: 10 }));
      if (!inWin(c.key)) cur.appendChild(sv("rect", { class: "cu-ow", x: c.i * CW, y: 0, width: CW, height: 10 }));
    });
    body.appendChild(cur);
    function satRow(st, label, note, tipName) {
      var s = stripSVG(st, "sat", 16, label);
      s._tip = function (j) { return stripTip(st, tipName, j); };
      return el("div", { class: "act-row is-sat" }, [
        el("span", { class: "act-name", title: label }, [el("span", { class: "act-rank", text: "◆" }), el("span", { class: "act-nm" }, ["Satoshi", el("span", { class: "hide-sm", text: label.replace(/^Satoshi/, "") })]), resChip(st)]),
        s, el("span", { class: "act-rh sat-note", text: note })
      ]);
    }
    body.appendChild(satRow(A.satStrip, "Satoshi · monthly", plural(A.satStrip.total, "event") + " in W", "Satoshi"));
    var built = rows.map(function (c) { var e = A.cands[c.id]; return { c: c, e: e, st: e ? stripFor(e) : null }; });
    if (built.some(function (b) { return b.st && b.st.res === "quarterly3"; })) {
      var sq = stripFor({ quarterly3: A.satQ });
      body.appendChild(satRow(sq, "Satoshi · quarterly", "3 levels, same rule", "Satoshi"));
    }
    built.forEach(function (b) {
      var c = b.c, nm = plainName(c);
      var s = stripSVG(b.st, "ent", 16, nm + ": " + (b.st ? (b.st.res === "quarterly3" ? "quarterly 3-level" : "monthly") + " activity" : "no activity data") + (rOf(c) != null ? ", r " + signed(rOf(c)) : ""));
      var nmShort = identity(c).redacted ? identity(c).code : nm;
      s._tip = function (j) { return stripTip(b.st, nmShort, j); };
      var rr = rOf(c);
      body.appendChild(el("a", { class: "act-row" + (b.e && b.e.testable === true ? "" : " is-nt"), href: "#/c/" + encodeURIComponent(c.id), "data-id": c.id,
        "aria-label": "Rank " + c.rank + ", " + nm + ": " + (rr != null ? "r " + signed(rr) + (num(b.e.p) != null ? ", percentile " + pctile(num(b.e.p)) : "") : "not testable") + ". Open case file." }, [
        el("span", { class: "act-name" }, [el("span", { class: "act-rank", text: "#" + c.rank }), el("span", { class: "act-nm" }, nameNode(c, false, true)), resChip(b.st)]),
        s, el("span", { class: "act-rh" }, rBar(b.e))
      ]));
    });
    grid.appendChild(body);
    box.appendChild(grid);
    var nq = built.filter(function (b) { return b.st && b.st.res === "quarterly3"; }).length;
    $("actCount").textContent = rows.length + " row" + (rows.length === 1 ? "" : "s") + " · " + A.testable + " of " + ALL.length + " entries testable";
    $("actFoot").textContent = "Each cyan strip is scaled to the entry's own maximum, so shapes compare, not volumes. r: Pearson correlation of monthly counts with Satoshi's over W; pct: the share of a same-source, volume-matched population with r at or below it." +
      (nq && A.mode !== "private" ? " " + nq + " row" + (nq === 1 ? "" : "s") + " at quarterly 3-level resolution (cells three months wide): " + str(A.meta.levels_note || "codenamed leads, privacy") + "." : "") +
      " Select a row for the case file.";
    document.querySelectorAll("#actControls [data-show]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-show") === ACT.show)); });
    document.querySelectorAll("#actControls [data-sort]").forEach(function (b) {
      var on = b.getAttribute("data-sort") === ACT.sort;
      b.setAttribute("aria-pressed", String(on));
      if (b.getAttribute("data-sort") === "r") b.textContent = "r " + (on && ACT.dir < 0 ? "↓" : "↑");
    });
    $("actOverlay").setAttribute("aria-pressed", String(ACT.overlay));
  }
  function initActControls() {
    var ctl = $("actControls");
    if (!ctl || ctl._init) return;
    ctl._init = true;
    ctl.addEventListener("click", function (e) {
      var b = e.target.closest("button");
      if (!b || !A) return;
      if (b.hasAttribute("data-show")) ACT.show = b.getAttribute("data-show");
      else if (b.hasAttribute("data-sort")) {
        var k = b.getAttribute("data-sort");
        if (k === "r" && ACT.sort === "r") ACT.dir = -ACT.dir; else { ACT.sort = k; ACT.dir = 1; }
      } else if (b.id === "actOverlay") ACT.overlay = !ACT.overlay;
      renderActGrid();
    });
    $("actGrid").addEventListener("click", function () { openedInApp = true; });
    var raf = 0;
    window.addEventListener("resize", function () {
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(function () { if (A && !$("activity").hidden && gridCW() !== CW) renderActGrid(); });
    });
  }

  /* ---------- drawer panel: Activity vs Satoshi ---------- */
  function ntReason(c, e) {
    var r = e && (e.reason || e.not_testable_reason);
    if (r) return str(r);
    if (c.kind === "group") return "A group or composite, not one identity with its own dated posts.";
    if (!e) return "No dated posts are held for this entry.";
    if (!e.source) return "No dated posts are held for this entry.";
    if (num(e.n_window) != null && num(e.n_window) < 5) return "Fewer than 5 dated events inside the window (" + intf(e.n_window) + " held).";
    return "Not testable on the held data.";
  }
  function srcLabel(s) {
    s = str(s);
    var m = { btalk: "BitcoinTalk", mail: "Mailing lists", slashdot: "Slashdot", reddit: "Reddit", hn: "Hacker News", so: "Stack Overflow", stackoverflow: "Stack Overflow", usenet: "Usenet", nntp: "Usenet (NNTP)", wiki: "Wikipedia", bitcointalk: "BitcoinTalk" };
    if (m[s.toLowerCase()]) return m[s.toLowerCase()];
    if (/^mail\|/.test(s)) return "Mailing list (" + s.slice(5) + ")";
    return s.replace(/_/g, " ");
  }
  function activityPanel(c) {
    if (!A) return null;
    var e = A.cands[c.id];
    var st = e ? stripFor(e) : null;
    var hasDaily = !!dailyOf(e);
    var res = hasDaily ? "daily" : st ? st.res : "none";
    var resText = { daily: "daily calendars", monthly: "monthly strips", quarterly3: "quarterly 3-level blocks (codenamed lead, public build)", none: "no series" }[res];
    var sec = el("section", { class: "panel d-section act-dpanel", "aria-label": "Activity vs Satoshi" }, [
      el("h3", { class: "panel-h" }, ["Activity vs Satoshi", el("span", { text: resText + (A.mode === "mock" ? " · MOCK DATA" : "") })])
    ]);
    var testable = e && e.testable === true && num(e.r) != null;
    if (!testable) {
      sec.appendChild(el("div", { class: "act-nt" }, [
        el("span", { class: "stamp s-weak", text: "Not testable" }),
        el("div", null, [el("p", { class: "act-nt-r", text: ntReason(c, e) }), el("p", { class: "chart-cap", text: "LR 1: no information either way. Silence or missing data is description, not evidence." })])
      ]));
    } else {
      var r = num(e.r), lrR = num(e.lr_raw), lrD = num(e.lr_damped);
      sec.appendChild(el("div", { class: "post-row act-nums" }, [
        el("div", null, [el("p", { class: "post-lab", text: "r, monthly, window W" }), el("p", { class: "post-big " + (r < 0 ? "is-neg" : "is-pos"), text: signed(r) }), el("p", { class: "act-dir", text: Math.abs(r) < 0.1 ? "near zero: no clear pattern" : r < 0 ? "complementary: runs against Satoshi's" : "co-active: moves with Satoshi's" })]),
        el("div", null, [el("p", { class: "post-lab", text: "Percentile p" }), el("p", { class: "post-mid", text: num(e.p) == null ? "—" : pct(e.p) }), el("p", { class: "act-dir", text: "share of population at or below" })]),
        el("div", null, [el("p", { class: "post-lab", text: "Population" }), el("p", { class: "post-mid", text: intf(e.pop_n) }), el("p", { class: "act-dir", text: "same source, 0.5–2× volume" })]),
        el("div", null, [el("p", { class: "post-lab", text: "LR raw → damped" }), el("p", { class: "post-mid", text: (lrR == null ? "—" : gnum(lrR)) + " → " + (lrD == null ? "—" : gnum(lrD)) }), el("p", { class: "act-dir", text: "max(1, (1−Q)·LR + Q), can only raise" })])
      ]));
    }
    if (e) {
      var dl = [
        ["Source", e.source ? srcLabel(e.source) : "none held"],
        ["Window", Array.isArray(e.window) ? e.window.join(" to ") : str(e.window || A.win[0] + " to " + A.win[1])],
        ["Events in W", num(e.n_window) == null ? "—" : intf(e.n_window)],
        ["Weekly r (high-passed)", num(e.r_weekly_hp) == null ? "—" : signed(e.r_weekly_hp) + " · description only"],
        ["Resolution", res === "quarterly3" ? "quarterly, 3 levels: " + str(A.meta.levels_note || "privacy") : res]
      ];
      if (num(e.r_extended) != null) dl.push(["r, extended range", signed(e.r_extended) + " · " + A.ext[0].slice(0, 7) + " to " + A.ext[1].slice(0, 7) + ", description only"]);
      var dd = obj(e.deep_dive_protocol);
      if (dd && num(dd.r) != null) dl.push(["Deep-dive protocol", "r " + signed(dd.r) + (num(dd.p) != null ? ", p " + pct(dd.p) : "") + (num(dd.population) != null ? " of " + intf(dd.population) + " accounts" : "") + " · description only"]);
      if (e.topical_coupling) dl.push(["Topical coupling", str(e.topical_coupling)]);
      if (e.note) dl.push(["Note", str(e.note)]);
      sec.appendChild(el("dl", { class: "ctx act-dl" }, dl.map(function (r) { return [el("dt", { text: r[0] }), el("dd", { text: r[1] })]; })));
    }
    var vis = el("div", { class: "act-scroll act-dvis" });
    var name = identity(c).redacted ? identity(c).code : plainName(c);
    if (hasDaily) {
      var ed = dailyOf(e), em = monthlyOf(e), eh = heldFn(e);
      var lvl = quantLevel(Object.keys(ed).map(function (k) { return num(ed[k]); }));
      var ent = {
        name: name, short: name.length > 9 ? name.slice(0, 8) + "…" : name, cls: "c", value: function (ds) { var v = num(ed[ds]); if (v != null) return v; return eh(ds) ? 0 : null; }, level: lvl,
        missing: function (ds) { var mv = em ? num(em[ds.slice(0, 7)]) : null; return "daily not held" + (mv != null ? " (month: " + plural(mv, "event") + ")" : ""); }
      };
      vis.appendChild(yearCalendar([satSeries(), ent], { cell: 10, gap: 2, gutter: 62, right: 58, yearGap: 20, grow: 1.15, label: "Daily events, Satoshi above, " + name + " below, one pair of rows per year" }));
    } else if (st || A.satStrip) {
      vis.appendChild(drawerStrips(st, name));
    }
    sec.appendChild(vis);
    if (hasDaily || st) sec.appendChild(el("p", { class: "chart-cap", text: hasDaily ? "Amber: Satoshi; cyan: this entry; each scaled to its own quartiles of active days. Dashed cells: daily data not held. Rings mark Satoshi's key dates; faded cells lie outside W." :
      st && st.res === "quarterly3" ? "Quarterly cells, three levels (none, low, high against the entry's own median active quarter). Satoshi's strips are shown monthly and on the same 3-level rule, so the blocks compare like with like." :
      "Monthly counts, each strip scaled to its own maximum. Faded cells lie outside W." }));
    var yr = e && obj(e.years) ? yearsRibbon(e.years, name) : null;
    if (yr) sec.appendChild(el("div", { class: "act-years" }, [el("p", { class: "sens-title mono", text: "Long range · events per year, all years held" }), el("div", { class: "act-scroll" }, yr)]));
    sec.appendChild(el("p", { class: "act-note", text: "Activity is controllable (anyone can time his posting), so this family enters damped and can only raise a score. Co-activity never counts against an entry; it is often topical, e.g. for people active in Bitcoin venues." }));
    return sec;
  }
  function drawerStrips(st, name) {
    var n = A.months.length, cw = 24, gut = 92, W = gut + n * cw + 4, rh = 20;
    var rows = [{ st: A.satStrip, who: "sat", label: "Satoshi · M", tip: "Satoshi" }];
    if (st && st.res === "quarterly3") rows.push({ st: stripFor({ quarterly3: A.satQ }), who: "sat", label: "Satoshi · Q3", tip: "Satoshi" });
    rows.push({ st: st, who: "ent", label: (name.length > 12 ? name.slice(0, 11) + "…" : name) + (st ? " · " + (st.res === "quarterly3" ? "Q3" : "M") : ""), tip: name });
    var H = 40 + rows.length * (rh + 6);
    var svg = sv("svg", { class: "act-svg act-dstrips", viewBox: "0 0 " + W + " " + H, width: W, height: H, role: "img", "aria-label": "Satoshi's activity above, " + name + " below, on the same month axis" });
    monthAxis(svg, gut, 0, cw, true, "ax:");
    rows.forEach(function (r, k) {
      var y = 40 + k * (rh + 6);
      svg.appendChild(sv("text", { class: "cal-ser " + (r.who === "sat" ? "a" : "c"), x: 0, y: y + rh - 6, text: r.label }));
      if (!r.st) { svg.appendChild(sv("line", { class: "nd-line", x1: gut, x2: W - 4, y1: y + rh / 2, y2: y + rh / 2 })); return; }
      r.st.cells.forEach(function (c, j) {
        if (c.lv < 0) { svg.appendChild(sv("rect", { class: "nh", x: gut + c.i * cw + cw / 2 - 2, y: y + rh / 2 - 2, width: 4, height: 4, rx: 2, "data-i": k + "|" + j })); return; }
        svg.appendChild(sv("rect", { class: (r.who === "sat" ? "a" : "c") + c.lv + (c.q ? " qc" : "") + (c.q || inWin(c.key) ? "" : " ow"), x: gut + c.i * cw + 2, y: y, width: c.span * cw - 4, height: rh, rx: 3, "data-i": k + "|" + j }));
      });
    });
    svg._tip = function (key) {
      if (key.slice(0, 3) === "ax:") return axisTip(key.slice(3));
      var p = key.split("|"), r = rows[+p[0]];
      return r ? stripTip(r.st, r.tip, p[1]) : null;
    };
    return svg;
  }
  function yearsRibbon(years, name) {
    var ks = Object.keys(years).filter(function (k) { return /^\d{4}$/.test(k) && num(years[k]) != null; }).map(Number).sort(function (a, b) { return a - b; });
    if (ks.length < 2) return null;
    var lo = Math.min(ks[0], 2008), hi = Math.max(ks[ks.length - 1], 2011), n = hi - lo + 1;
    var bw = Math.max(9, Math.min(24, Math.floor(760 / n))), L = 4, W = L + n * bw + 4, H = 92, base = 66;
    var mx = Math.max.apply(null, ks.map(function (k) { return num(years[k]); })) || 1;
    var svg = sv("svg", { class: "act-svg act-ribbon", viewBox: "0 0 " + W + " " + H, width: W, height: H, role: "img", "aria-label": "Events per year for " + name + ", " + lo + " to " + hi });
    svg.appendChild(sv("rect", { class: "rib-era", x: L + (2008 - lo) * bw, y: 4, width: 4 * bw, height: base - 4 }));
    svg.appendChild(sv("text", { class: "rib-era-l", x: L + (2008 - lo) * bw + 2 * bw, y: 14, "text-anchor": "middle", text: "SATOSHI 2008–11" }));
    for (var y = lo; y <= hi; y++) {
      var v = num(years[String(y)]), x = L + (y - lo) * bw;
      if (v != null && v > 0) {
        var h = Math.max(2, Math.sqrt(v / mx) * (base - 20));
        svg.appendChild(sv("rect", { class: "rib-bar", x: x + 1.5, y: base - h, width: bw - 3, height: h, rx: 1.5, "data-i": String(y) }));
      } else svg.appendChild(sv("rect", { class: v == null ? "rib-nh" : "rib-zero", x: x + 1.5, y: base - 2, width: bw - 3, height: 2, "data-i": String(y) }));
      svg.appendChild(sv("rect", { class: "ax-hit", x: x, y: 4, width: bw, height: base, "data-i": String(y) }));
      if (y === lo || y === hi || (y % 5 === 0 && y - lo > 2 && hi - y > 2)) svg.appendChild(sv("text", { class: "ax-year", x: x + bw / 2, y: base + 14, "text-anchor": "middle", text: (y === lo || y === hi || bw >= 16) ? String(y) : "’" + String(y).slice(2) }));
    }
    svg.appendChild(sv("line", { class: "chart-grid", x1: L, x2: W - 4, y1: base + 0.5, y2: base + 0.5 }));
    svg._tip = function (k) {
      var v = num(years[k]);
      return [k, tipLine(name + ": " + (v == null ? "not held" : plural(v, "event")), "tt-c"), +k >= 2008 && +k <= 2011 ? tipLine("Satoshi active (" + plural(Object.keys(A.satMonthly).filter(function (m) { return m.slice(0, 4) === k; }).reduce(function (s, m) { return s + (num(A.satMonthly[m]) || 0); }, 0), "event") + " held)", "tt-a") : null].filter(Boolean);
    };
    svg.appendChild(sv("text", { class: "cal-totl", x: W - 6, y: H - 4, "text-anchor": "end", text: "bar height ∝ √count" }));
    return svg;
  }
  function activityFit(c) {
    var f = c.fit && num(c.fit.activity);
    if (f != null) return f;
    var e = A && A.cands[c.id];
    if (!e || e.testable !== true) return null;
    var d = num(e.lr_damped);
    return d == null ? null : Math.max(0, Math.min(1, Math.log10(Math.max(1, d)) / 2));
  }
  function renderActivityMethod() {
    var h = $("actMethodH"), box = $("actMethod");
    if (!h || !box) return;
    clear(box);
    h.hidden = box.hidden = !A;
    if (!A) return;
    var cal = Object.assign({ e0_damped: A.meta.E0_damped_main }, obj(A.meta.calibration) || {});
    var q = str((D.meta.settings || {}).Q != null ? D.meta.settings.Q : 0.8);
    box.appendChild(el("p", { class: "sub-p", text: A.meta.method && A.mode !== "mock" ? str(A.meta.method) :
      "For every listed entry, monthly event counts in the window W (" + A.win[0] + " to " + A.win[1] + ", one event per minute) are correlated with Satoshi's (Pearson r). The percentile p is the share of a population of accounts from the same source, with 0.5 to 2 times the entry's volume, whose r is at or below the entry's. The likelihood ratio comes from a planted calibration (a time-budget model in which Satoshi's workload displaces the other identity's posting), is made non-increasing in r and capped. Activity is controllable, so the LR enters damped as max(1, (1−Q)·LR + Q) with Q = " + q + ": it can only raise a score. Entries with fewer than 5 events in W are not testable (LR 1)." }));
    var bits = [];
    if (num(cal.planted_recovery_p05) != null) bits.push("planted recovery at p ≤ 0.05: " + pct(cal.planted_recovery_p05));
    if (num(cal.e0_damped) != null) bits.push("universe correction E₀[damped LR] = " + (+num(cal.e0_damped).toPrecision(4)));
    if (A.meta.levels_note) bits.push(str(A.meta.levels_note));
    if (A.mode === "mock") bits.unshift("MOCK DATA: candidate rows are placeholders");
    if (bits.length) box.appendChild(el("p", { class: "chart-cap act-mcap", text: bits.join(" · ") }));
  }

  /* ---------- timing profile and time zone (window.SATOSHI_TIMEZONE): DESCRIPTION ONLY ----------
     Hours, clocks and zones are controllable. Nothing here enters an LR, a fit axis or a status, and no
     text treats a zone difference as evidence against anyone. Privacy: without the local private overlay,
     codenamed leads keep only the region band, a binned event count, r, silent-window share and overlap. */
  var TZ = null;
  var TZS = { show: "top", sort: "rank", n: 25 };
  var TZ_KEEP = ["region_band", "region", "band", "n_events_bin", "n_bin", "r_hours", "r_profile_satoshi", "hour_r", "r_profile", "r_hour_profile", "silent_share", "share_silent", "silent_window_share", "overlap", "overlap_bhattacharyya", "bhattacharyya", "posterior_overlap", "too_few", "status", "reason",
    /* 2 Dec 2026: the zone estimate is public for codenamed leads too (no hour histogram, weekday grid or posterior curve) */
    "map_offset", "map_label", "map_posterior", "interval68", "interval68_width_h", "interval68_mass", "modes", "weekend_share", "zone_difference_h", "n_events", "band_mass"];
  var TZ_KEEP_OBJ = { interval68: 1, modes: 1, band_mass: 1 };
  var TZ_DESC = "Description only (controllable): posting hours, clocks and time zones can be disguised, so this never enters a score.";
  var TZ_BANDS = { "Americas": [-10, -3], "Europe/Africa": [-2, 3], "Asia-Pacific": [4, 14] };
  var TZ_OFF_LABEL = { "-10": "Hawaii", "-9": "Alaska", "-8": "US Pacific", "-7": "US Mountain", "-6": "US Central", "-5": "US Eastern", "-4": "Atlantic", "-3": "Brazil/Argentina", "0": "UK/West Africa", "1": "Central Europe", "2": "Eastern Europe", "3": "Moscow/East Africa", "4": "Gulf", "5": "Pakistan", "7": "Indochina", "8": "China/SE Asia", "9": "Japan/Korea", "10": "E Australia", "12": "New Zealand" };

  function g(e) { for (var i = 1; i < arguments.length; i++) { var v = e && e[arguments[i]]; if (v != null) return v; } return null; }
  function offTxt(k) { k = num(k); if (k == null) return "—"; var a = Math.abs(k), h = Math.floor(a), m = Math.round((a - h) * 60); return "UTC" + (k === 0 ? "±0" : (k > 0 ? "+" : "−") + h + (m ? ":" + p2(m) : "")); }
  function offLabel(k) { return offTxt(k) + (TZ_OFF_LABEL[String(num(k))] ? " · " + TZ_OFF_LABEL[String(num(k))] : ""); }
  function nBin(n) { return n < 30 ? "<30" : n < 100 ? "30–100" : n < 300 ? "100–300" : "300+"; }
  function hh(h) { return p2(((h % 24) + 24) % 24) + ":00"; }
  function normBand(b) {
    b = str(b);
    if (/americ/i.test(b)) return "Americas";
    if (/europe|africa/i.test(b)) return "Europe/Africa";
    if (/asia|pacific/i.test(b)) return "Asia-Pacific";
    return b || null;
  }
  function vec(x, len, keys) {
    if (Array.isArray(x)) return x.length === len ? x.map(function (v) { return num(v) || 0; }) : null;
    var o = obj(x);
    if (!o) return null;
    return keys.map(function (k) { return num(o[String(k)]) || num(o[(k > 0 ? "+" : "") + k]) || 0; });
  }
  /* one canonical shape for every entry, whatever spelling the data file uses */
  function tzNorm(e, offs) {
    if (!e) return null;
    var hours = vec(g(e, "hours_utc", "hour_profile", "profile_utc", "hours", "utc_hours"), 24, Array.from({ length: 24 }, function (_, i) { return i; }));
    var post = vec(g(e, "posterior", "offset_posterior", "post"), offs.length, offs);
    var nRaw = num(g(e, "n_events", "n"));
    var n = nRaw != null ? nRaw : hours ? hours.reduce(function (s, v) { return s + v; }, 0) : null;
    var nb = str(g(e, "n_events_bin", "n_bin")) || (n != null ? nBin(n) : "");
    var map = num(g(e, "map_offset", "map", "offset_map"));
    var ci = arr(g(e, "interval68", "interval", "ci68", "ci"));
    var minN = tzMinN();
    var status = str(e.status).toLowerCase();
    var hsum = hours ? hours.reduce(function (s, v) { return s + v; }, 0) : 0;
    var dc = g(e, "declared_clock", "date_offsets", "declared");
    var dcFacts = obj(dc) && dc.facts != null ? dc.facts : null;
    if (obj(dc) && obj(dc.offsets)) dc = dc.offsets;
    var decl = Array.isArray(dc) ? dc.map(function (x) { return Array.isArray(x) ? [str(x[0]), num(x[1]) || 0] : x && typeof x === "object" ? [str(x.offset != null ? x.offset : x.k), num(x.n != null ? x.n : x.count) || 0] : null; }).filter(Boolean) :
      obj(dc) ? Object.keys(dc).filter(function (k) { return num(dc[k]) != null; }).map(function (k) { return [k, num(dc[k])]; }) : [];
    var calAcc = num(g(e, "calibration_acc", "acc_pm1", "calibration_accuracy"));
    return {
      n: n, nBin: nb, hours: hours && hsum ? hours.map(function (v) { return v / hsum; }) : null, counts: hours,
      post: post, map: map, ci: ci.length === 2 ? [num(ci[0]), num(ci[1])] : null,
      label: str(g(e, "label", "map_label", "zone_label")) || (map != null ? offLabel(map) : ""),
      band: normBand(g(e, "region_band", "region", "band")) || (map != null ? bandOf(map) : null),
      r: num(g(e, "r_hours", "r_profile_satoshi", "hour_r", "r_profile", "r_hour_profile")),
      silent: num(g(e, "silent_share", "share_silent", "silent_window_share")),
      weekend: num(g(e, "weekend_share", "share_weekend")),
      overlap: num(g(e, "overlap", "overlap_bhattacharyya", "bhattacharyya", "posterior_overlap")),
      zdiff: num(g(e, "zone_diff", "zone_difference_h", "zone_difference", "dzone")),
      modes: arr(g(e, "modes", "top_modes")),
      decl: decl, declNote: str(g(e, "declared_clock_note", "clock_note")) || (Array.isArray(dcFacts) ? dcFacts.map(function (f) { return typeof f === "string" ? f : str(f.text || f.fact || JSON.stringify(f)); }).join("; ") : str(dcFacts)),
      acc: calAcc, source: str(g(e, "source", "population_label")),
      tooFew: !/no data|not applicable/.test(status) && (e.too_few === true || /too few/.test(status) || (n != null && n < minN && !post) || (n == null && /^</.test(nb) && !post)),
      noData: /no data|not applicable/.test(status),
      reason: str(g(e, "reason", "note")),
      coarse: !hours && !post && map == null
    };
  }
  function tzMinN() { return num(TZ && (TZ.meta.min_n != null ? TZ.meta.min_n : TZ.meta.min_events != null ? TZ.meta.min_events : obj(TZ.meta.calibration) && TZ.meta.calibration.min_events)) || 30; }
  function calRows() {
    var cal = TZ.meta.calibration;
    var rows = Array.isArray(cal) ? cal : obj(cal) && Array.isArray(cal.bins) ? cal.bins : obj(cal) && Array.isArray(cal.table) ? cal.table : [];
    return rows.filter(function (r) { return r && typeof r === "object"; });
  }
  /* index segments of a 68 % interval on the offset axis; a circular interval that wraps past +14 is split */
  function ciSegs(ci) {
    if (!ci || ci[0] == null || ci[1] == null) return [];
    var offs = TZ.offs, n = offs.length, lo = offs[0];
    function idx(k) { var i = Math.round(k) - lo; return i >= 0 && i < n ? i : ((i % 24) + 24) % 24; }
    var a = idx(ci[0]), b = idx(ci[1]);
    if (a >= n || b >= n) { a = Math.min(a, n - 1); b = Math.min(b, n - 1); }
    return a <= b ? [[a, b]] : [[a, n - 1], [0, b]];
  }
  function ciText(ci) { return offTxt(ci[0] > 14 ? ci[0] - 24 : ci[0]) + " to " + offTxt(ci[1] > 14 ? ci[1] - 24 : ci[1]) + (ci[0] > ci[1] ? " (wraps)" : ""); }
  function bandOf(k) {
    var b = TZ ? TZ.bands : TZ_BANDS, best = null;
    Object.keys(b).forEach(function (name) { if (k >= b[name][0] && k <= b[name][1]) best = name; });
    if (best) return best;
    return k < -10 ? "Asia-Pacific" : k < -2 ? "Americas" : k <= 3 ? "Europe/Africa" : "Asia-Pacific";
  }
  function prepareTimezone(info) {
    TZ = null;
    var pub = obj(window.SATOSHI_TIMEZONE), priv = obj(window.SATOSHI_TIMEZONE_PRIVATE);
    if (!pub && !priv) return;
    var meta = Object.assign({}, pub && obj(pub.meta) || {}, priv && obj(priv.meta) || {});
    var offs = arr(meta.offsets).map(num).filter(function (v) { return v != null; });
    if (offs.length < 5) offs = Array.from({ length: 27 }, function (_, i) { return i - 12; });
    var bands = {};
    var mb = meta.region_bands;
    if (Array.isArray(mb)) mb.forEach(function (b) { if (b && b.name && arr(b.range).length === 2) bands[normBand(b.name)] = b.range.map(Number); });
    else if (obj(mb)) Object.keys(mb).forEach(function (k) { var v = mb[k]; if (Array.isArray(v) && v.length === 2) bands[normBand(k)] = v.map(Number); else if (obj(v) && arr(v.range).length === 2) bands[normBand(k)] = v.range.map(Number); });
    if (Object.keys(bands).length < 2) bands = TZ_BANDS;
    TZ = { meta: meta, offs: offs, bands: bands, cands: {}, mode: priv ? "private" : (info && info.timezone === "mock") || meta.mock ? "mock" : "public" };
    var sw = arr(meta.silent_window_utc);
    TZ.silent = sw.length === 2 ? [num(sw[0]), num(sw[1])] : [7, 13];
    TZ.sat = tzNorm(Object.assign({}, pub && obj(pub.satoshi) || {}, priv && obj(priv.satoshi) || {}), offs);
    function index(src) { var c = src && src.candidates, o = {}; if (Array.isArray(c)) { c.forEach(function (x) { if (x && x.id != null) o[String(x.id)] = x; }); return o; } return obj(c) || {}; }
    var pc = index(pub), qc = index(priv);
    ALL.forEach(function (c) {
      var p = obj(pc[c.id]), q = obj(qc[c.id]);
      if (!p && !q) return;
      var e = Object.assign({}, p || {}, q || {});
      if (!q && c.named === false) {
        var s = {};
        TZ_KEEP.forEach(function (k) { if (e[k] != null && (typeof e[k] !== "object" || TZ_KEEP_OBJ[k])) s[k] = e[k]; });
        if (s.n_events_bin == null && s.n_bin == null && num(e.n_events) != null) s.n_events_bin = nBin(num(e.n_events));
        e = s;
      }
      TZ.cands[c.id] = tzNorm(e, offs);
      if (!q && c.named === false) { if (TZ.cands[c.id].map == null) TZ.cands[c.id].coarse = true; else TZ.cands[c.id].noHours = true; }
    });
  }
  function calAccFor(z) {
    if (z.acc != null) return z.acc;
    var rows = calRows();
    var n = z.n;
    if (n == null) return null;
    var hit = rows.filter(function (r) {
      var b = str(r.n_bin || r.bin || r.n).replace(/[–—]/g, "-").replace(/\s+/g, ""), m;
      if ((m = /^(\d+)\s*-\s*(\d+)$/.exec(b))) return n >= +m[1] && n < +m[2];
      if ((m = /^[≥>]=?\s*(\d+)$|^(\d+)\s*\+$/.exec(b))) return n >= +(m[1] || m[2]);
      return false;
    })[0];
    return hit ? num(g(hit, "map_within_1h", "acc_pm1", "acc", "accuracy", "share_within_1h")) : null;
  }
  function zoneShort(z) {
    if (!z) return null;
    if (z.noData && !z.hours) return { text: "—", cls: "z-none", title: z.reason || "No timing data held" };
    if (z.tooFew) return { text: "too few", cls: "z-few", title: "Too few dated events for a zone estimate" };
    if (!z.coarse && z.map != null) return { text: offTxt(z.map), cls: "z-map", title: (z.label || offLabel(z.map)) + (z.ci ? " (68 %: " + ciText(z.ci) + ")" : "") };
    if (z.band) return { text: z.band, cls: "z-band", title: "Region band " + z.band + " (coarse public data for a codenamed lead)" };
    return null;
  }
  function zoneCell(c) {
    var z = TZ && TZ.cands[c.id], s = zoneShort(z);
    return el("td", { class: "c-zone", "data-label": "Zone" }, s ? el("span", { class: "zone-chip " + s.cls, title: s.title + " · " + TZ_DESC, text: s.text }) : el("span", { class: "zone-chip z-none", title: "No timing data held", text: "—" }));
  }
  function zoneSortVal(c) {
    var z = TZ && TZ.cands[c.id];
    if (!z || z.tooFew) return null;
    if (!z.coarse && z.map != null) return z.map;
    var b = z.band && TZ.bands[z.band];
    return b ? (b[0] + b[1]) / 2 + 0.01 : null;
  }

  /* ---------- drawer panel: Clock & time zone ---------- */
  function hourChart(sat, ent, name, entMap) {
    var cw = 26, L = 58, W = L + 24 * cw + 8, half = 62, mid = 104, H = mid + half + 40;
    var svg = sv("svg", { class: "act-svg tz-hours", viewBox: "0 0 " + W + " " + H, width: W, height: H, role: "img", "aria-label": "24-hour UTC profiles: Satoshi above, " + name + " below; Satoshi's silent window " + hh(TZ.silent[0]) + " to " + hh(TZ.silent[1]) + " UTC shaded" });
    var mx = Math.max.apply(null, (sat.hours || [0]).concat(ent && ent.hours || [0])) || 1;
    var s0 = TZ.silent[0], s1 = TZ.silent[1];
    svg.appendChild(sv("rect", { class: "tz-silent", x: L + s0 * cw, y: 14, width: (s1 - s0) * cw, height: H - 30 }));
    svg.appendChild(sv("text", { class: "tz-silent-l", x: L + (s0 + s1) / 2 * cw, y: 10, "text-anchor": "middle", text: "SATOSHI SILENT " + p2(s0) + "–" + p2(s1) + " UTC" }));
    svg.appendChild(sv("text", { class: "cal-ser a", x: 0, y: mid - half / 2, text: "SATOSHI" }));
    svg.appendChild(sv("text", { class: "cal-ser c", x: 0, y: mid + half / 2 + 14, text: name.length > 9 ? name.slice(0, 8) + "…" : name }));
    for (var u = 0; u < 24; u++) {
      var x = L + u * cw;
      var sh = sat.hours ? sat.hours[u] / mx * (half - 8) : 0;
      if (sh > 0) svg.appendChild(sv("rect", { class: "tz-bar-a", x: x + 3, y: mid - 9 - sh, width: cw - 6, height: sh, rx: 2 }));
      if (ent && ent.hours) { var eh = ent.hours[u] / mx * (half - 8); if (eh > 0) svg.appendChild(sv("rect", { class: "tz-bar-c", x: x + 3, y: mid + 9, width: cw - 6, height: eh, rx: 2 })); }
      svg.appendChild(sv("text", { class: "ax-mon" + (u >= s0 && u < s1 ? " tz-in" : ""), x: x + cw / 2, y: mid + 3.5, "text-anchor": "middle", text: p2(u) }));
      if (entMap != null && u % 3 === 0) svg.appendChild(sv("text", { class: "tz-loc", x: x + cw / 2, y: mid + half + 22, "text-anchor": "middle", text: hh(u + Math.round(entMap)).slice(0, 2) }));
      if (sat.map != null && u % 3 === 0) svg.appendChild(sv("text", { class: "tz-loc a", x: x + cw / 2, y: mid - half - 6, "text-anchor": "middle", text: hh(u + Math.round(sat.map)).slice(0, 2) }));
      svg.appendChild(sv("rect", { class: "ax-hit", x: x, y: 14, width: cw, height: H - 30, "data-i": String(u) }));
    }
    svg.appendChild(sv("text", { class: "cal-totl", x: L - 6, y: mid + 3.5, "text-anchor": "end", text: "UTC" }));
    if (entMap != null) svg.appendChild(sv("text", { class: "cal-totl", x: L - 6, y: mid + half + 22, "text-anchor": "end", text: "local" }));
    if (sat.map != null) svg.appendChild(sv("text", { class: "cal-totl", x: L - 6, y: mid - half - 6, "text-anchor": "end", text: "local" }));
    svg._tip = function (k) {
      var u = +k, out = [hh(u) + "–" + hh(u + 1) + " UTC" + (u >= s0 && u < s1 ? " · Satoshi's silent window" : "")];
      if (sat.hours) out.push(tipLine("Satoshi: " + pct(sat.hours[u]) + (sat.counts ? " (" + plural(sat.counts[u], "event") + ")" : "") + (sat.map != null ? " · his local " + hh(u + Math.round(sat.map)) : ""), "tt-a"));
      if (ent && ent.hours) out.push(tipLine(name + ": " + pct(ent.hours[u]) + (ent.counts ? " (" + plural(ent.counts[u], "event") + ")" : "") + (entMap != null ? " · local " + hh(u + Math.round(entMap)) : ""), "tt-c"));
      return out;
    };
    return svg;
  }
  function bandsBg(svg, x0, cw, y, h, labels) {
    var offs = TZ.offs;
    Object.keys(TZ.bands).forEach(function (name, i) {
      var b = TZ.bands[name], i0 = offs.indexOf(b[0]), i1 = offs.indexOf(b[1]);
      if (i0 < 0) i0 = 0;
      if (i1 < 0) i1 = offs.length - 1;
      svg.appendChild(sv("rect", { class: "tz-band b" + i, x: x0 + i0 * cw, y: y, width: (i1 - i0 + 1) * cw, height: h }));
      if (labels) svg.appendChild(sv("text", { class: "tz-band-l", x: x0 + (i0 + i1 + 1) / 2 * cw, y: y + 10, "text-anchor": "middle", text: name.toUpperCase() }));
    });
  }
  function ridge(post, x0, cw, base, hgt, cls) {
    if (!post) return null;
    var mx = Math.max.apply(null, post) || 1, d = "M" + x0 + " " + base;
    post.forEach(function (p, i) { d += "L" + (x0 + (i + 0.5) * cw).toFixed(1) + " " + (base - p / mx * hgt).toFixed(1); });
    d += "L" + (x0 + post.length * cw) + " " + base + "Z";
    return sv("path", { class: cls, d: d });
  }
  function postStrip(z, name) {
    var offs = TZ.offs, cw = 26, L = 8, W = L + offs.length * cw + 8, top = 16, base = 96, H = base + 30;
    var svg = sv("svg", { class: "act-svg tz-post", viewBox: "0 0 " + W + " " + H, width: W, height: H, role: "img", "aria-label": "Posterior over UTC offsets " + offTxt(offs[0]) + " to " + offTxt(offs[offs.length - 1]) + " for " + name + ", Satoshi's overlaid in amber" });
    bandsBg(svg, L, cw, top - 14, base - top + 14, true);
    var r = ridge(TZ.sat.post, L, cw, base, base - top - 10, "tz-ridge");
    if (z && !z.coarse && z.post) {
      var mx = Math.max.apply(null, z.post) || 1;
      z.post.forEach(function (p, i) { var h = p / mx * (base - top - 10); if (h > 0.4) svg.appendChild(sv("rect", { class: "tz-pbar" + (offs[i] === z.map ? " is-map" : ""), x: L + i * cw + 4, y: base - h, width: cw - 8, height: h, rx: 2 })); });
    } else if (z && z.band && TZ.bands[z.band]) {
      var b = TZ.bands[z.band], i0 = Math.max(0, offs.indexOf(b[0])), i1 = offs.indexOf(b[1]);
      if (i1 < 0) i1 = offs.length - 1;
      svg.appendChild(sv("rect", { class: "tz-coarse", x: L + i0 * cw + 2, y: base - 34, width: (i1 - i0 + 1) * cw - 4, height: 30, rx: 6 }));
      svg.appendChild(sv("text", { class: "tz-coarse-l", x: L + (i0 + i1 + 1) / 2 * cw, y: base - 15, "text-anchor": "middle", text: "region band only" }));
    }
    if (r) svg.appendChild(r);
    if (z && !z.coarse) ciSegs(z.ci).forEach(function (sg) {
      svg.appendChild(sv("path", { class: "tz-ci", d: "M" + (L + sg[0] * cw + 3) + " " + (base + 8) + "v-4H" + (L + (sg[1] + 1) * cw - 3) + "v4" }));
    });
    offs.forEach(function (k, i) {
      if (k % 2 === 0 || offs.length < 15) svg.appendChild(sv("text", { class: "ax-mon", x: L + (i + 0.5) * cw, y: base + 22, "text-anchor": "middle", text: k > 0 ? "+" + k : k === 0 ? "0" : "−" + -k }));
      svg.appendChild(sv("rect", { class: "ax-hit", x: L + i * cw, y: top - 14, width: cw, height: base - top + 30, "data-i": String(i) }));
    });
    svg._tip = function (k) {
      var i = +k, out = [offLabel(offs[i])];
      if (z && !z.coarse && z.post) out.push(tipLine(name + ": " + pct(z.post[i]) + (offs[i] === z.map ? " · MAP" : ""), "tt-c"));
      if (TZ.sat.post) out.push(tipLine("Satoshi: " + pct(TZ.sat.post[i]) + (offs[i] === TZ.sat.map ? " · MAP" : ""), "tt-a"));
      out.push("band: " + bandOf(offs[i]));
      return out;
    };
    return svg;
  }
  function declBars(z) {
    if (!z.decl.length) return null;
    var tot = z.decl.reduce(function (s, d) { return s + d[1]; }, 0) || 1;
    var rows = z.decl.slice().sort(function (a, b) { return b[1] - a[1]; }).slice(0, 8);
    return el("div", { class: "tz-decl" }, [
      el("p", { class: "sens-title mono", text: "Declared clock · Date-header offsets of the entry's machine" }),
      el("ul", { class: "tz-decl-l" }, rows.map(function (d) {
        return el("li", null, [el("span", { class: "tz-decl-k", text: d[0] }), el("span", { class: "tz-decl-t" }, el("span", { class: "tz-decl-f", style: { width: (d[1] / tot * 100).toFixed(1) + "%" } })), el("span", { class: "tz-decl-v", text: pct(d[1] / tot) + " · " + intf(d[1]) })]);
      })),
      el("p", { class: "chart-cap", text: "Satoshi's clock, for context: " + (TZ.sat.declNote || str(TZ.meta.satoshi_clock) || "white-paper PDF timestamps −07/−06; his machine kept a UK-DST clock") + ". Clocks are set by the user: description only." })
    ]);
  }
  function tzPanel(c) {
    if (!TZ) return null;
    var z = TZ.cands[c.id], S = TZ.sat;
    var name = identity(c).redacted ? identity(c).code : plainName(c);
    var sec = el("section", { class: "panel d-section tz-dpanel", "aria-label": "Clock and time zone" }, [
      el("h3", { class: "panel-h" }, ["Clock & time zone", el("span", { class: "tz-desc-chip", text: "description only (controllable)" + (TZ.mode === "mock" ? " · MOCK DATA" : "") })])
    ]);
    if (!z || (z.noData && !z.hours)) { sec.appendChild(el("p", { class: "lst-empty", text: z && z.reason ? z.reason.charAt(0).toUpperCase() + z.reason.slice(1) + "." : c.kind === "group" ? "A group or composite: no single posting clock." : "No dated events held for a timing profile." })); sec.appendChild(el("p", { class: "act-note", text: TZ_DESC })); return sec; }
    if (z.tooFew) {
      sec.appendChild(el("div", { class: "act-nt" }, [el("span", { class: "stamp s-weak", text: "Too few events" }),
        el("div", null, [el("p", { class: "act-nt-r", text: (z.reason ? "Too few events for a zone estimate: " + z.reason : "Fewer than " + tzMinN() + " dated events" + (z.reason ? "" : (z.n != null ? " (" + intf(z.n) + " held)" : z.nBin ? " (" + z.nBin + ")" : "") + ": no zone estimate.")) }),
          el("p", { class: "chart-cap", text: "Below this size the calibration cannot place a known author within ±1 h often enough to be worth showing." })])]));
    }
    var acc = calAccFor(z);
    var stats = [];
    if (!z.coarse && !z.tooFew && z.map != null) stats.push(["Most likely zone", z.label || offLabel(z.map), z.ci ? "68 %: " + ciText(z.ci) : "", "is-zone"]);
    else if (z.band && !z.tooFew) stats.push(["Region band", z.band, z.coarse ? "coarse public data (privacy)" : "", "is-zone"]);
    if (z.r != null) stats.push(["Hour-profile r", signed(z.r), "24-bin UTC profiles vs Satoshi's"]);
    if (z.silent != null) stats.push(["In 07–13 UTC", pct(z.silent), "Satoshi: " + (S.silent != null ? pct(S.silent) : "—")]);
    if (z.weekend != null) stats.push(["Weekend share", pct(z.weekend), "Satoshi: " + (S.weekend != null ? pct(S.weekend) : "—")]);
    if (z.zdiff != null) stats.push(["Zone difference", (z.zdiff > 0 ? "+" : z.zdiff < 0 ? "−" : "±") + Math.abs(z.zdiff) + " h", "MAP vs Satoshi's " + offTxt(S.map)]);
    if (z.overlap != null) stats.push(["Posterior overlap", (+z.overlap).toFixed(2), "Bhattacharyya, 1 = identical"]);
    stats.push(["Events", z.n != null ? intf(z.n) : z.nBin || "—", acc != null ? "calibration: MAP within ±1 h for " + pct(acc) + " of known authors at this n" : z.source ? srcLabel(z.source) : ""]);
    sec.appendChild(el("div", { class: "tz-stats" }, stats.map(function (s) { return el("div", { class: s[3] || "" }, [el("p", { class: "post-lab", text: s[0] }), el("p", { class: "post-mid", text: s[1] }), s[2] ? el("p", { class: "act-dir", text: s[2] }) : null]); })));
    if (z.modes.length > 1 && !z.coarse) {
      var m2 = z.modes[1], k2 = num(g(m2, "offset", "k", "map")), mm = num(g(m2, "p", "mass", "mass_pm1h"));
      if (k2 != null && k2 !== z.map) sec.appendChild(el("p", { class: "chart-cap", text: "Second mode: " + (str(g(m2, "label")) || offLabel(k2)) + (mm != null ? " (" + pct(mm) + " of the posterior within ±1 h)" : "") + ", e.g. a night-owl or shift-work reading of the same hours." }));
    }
    if (!z.coarse && z.hours) {
      sec.appendChild(el("p", { class: "sens-title mono", text: "24-hour profile · share of events per UTC hour" }));
      sec.appendChild(el("div", { class: "act-scroll" }, hourChart(S, z, name, z.tooFew ? null : z.map)));
    }
    if (!z.tooFew) {
      sec.appendChild(el("p", { class: "sens-title mono", text: "Offset posterior · " + offTxt(TZ.offs[0]) + " to " + offTxt(TZ.offs[TZ.offs.length - 1]) + " · amber ridge = Satoshi" }));
      sec.appendChild(el("div", { class: "act-scroll" }, postStrip(z, name)));
    }
    if (z.coarse) sec.appendChild(el("p", { class: "chart-cap", text: "Public build: a codenamed lead shows only its region band and summary numbers. A time zone is coarse location data about a private person, and a fine hour profile helps re-identification." }));
    if (z.noHours) sec.appendChild(el("p", { class: "chart-cap", text: "Public build: for a codenamed lead the zone estimate and summary numbers are shown; its hour-by-hour profile is kept private, because a fine posting-time series could be matched back to the account in public dumps." }));
    var d = !z.coarse ? declBars(z) : null;
    if (d) sec.appendChild(d);
    sec.appendChild(el("p", { class: "act-note", text: TZ_DESC + " A different zone or hour profile never counts against anyone." }));
    return sec;
  }

  /* ---------- main section: Time-zone atlas ---------- */
  function rCol(r) {
    if (r == null) return "#5d6b80";
    var stops = [[-0.2, [93, 107, 128]], [0.3, [67, 185, 204]], [0.9, [246, 220, 150]]];
    if (r <= stops[0][0]) return "rgb(" + stops[0][1].join(",") + ")";
    for (var i = 1; i < stops.length; i++) if (r <= stops[i][0]) {
      var a = stops[i - 1], b = stops[i], f = (r - a[0]) / (b[0] - a[0]);
      return "rgb(" + a[1].map(function (v, k) { return Math.round(v + (b[1][k] - v) * f); }).join(",") + ")";
    }
    return "rgb(" + stops[2][1].join(",") + ")";
  }
  function tzRows() {
    var list;
    if (TZS.show === "all") list = ALL.filter(function (c) { return TZ.cands[c.id]; });
    else if (TZS.show === "named") list = ALL.filter(function (c) { return c.named !== false && TZ.cands[c.id]; });
    else list = ALL.filter(function (c) { return !c.beyond_top100; }).slice(0, TZS.n);
    if (TZS.sort === "zone") list = list.slice().sort(function (a, b) { var x = zoneSortVal(a), y = zoneSortVal(b); if (x == null && y == null) return a.rank - b.rank; if (x == null) return 1; if (y == null) return -1; return x - y || a.rank - b.rank; });
    return list;
  }
  function tzCW() {
    var w = $("tzGrid").clientWidth || 0, nw = window.innerWidth <= 720 ? 150 : 236, bw = window.innerWidth <= 720 ? 120 : 176;
    return Math.max(16, Math.min(30, Math.floor((w - nw - bw - 2) / TZ.offs.length)));
  }
  function renderAtlas() {
    var sec = $("atlas");
    if (!sec) return;
    var nav = document.querySelector('.nav a[href="#atlas"]');
    sec.hidden = !TZ;
    if (nav) nav.hidden = !TZ;
    if (!TZ) return;
    initTip();
    var flag = $("tzFlag");
    flag.hidden = TZ.mode === "public";
    flag.className = "act-flag " + (TZ.mode === "mock" ? "is-mock" : "is-private");
    flag.textContent = TZ.mode === "mock" ? "Mock time-zone data · entries are placeholders" : "Private build · full detail for every entry";
    var S = TZ.sat;
    $("tzSub").textContent = "Where in the world each entry's posting hours fit best, from a local-time diurnal template shifted across UTC offsets. Satoshi's own hours" +
      (S.map != null ? " fit " + (S.label || offLabel(S.map)) + " best" : "") + (S.silent != null ? "; only " + pct(S.silent) + " of his events fall in 07–13 UTC" : "") + ". " + TZ_DESC;
    renderTzGrid();
  }
  function renderTzGrid() {
    var box = $("tzGrid"), offs = TZ.offs, cw = tzCW();
    clear(box);
    var sw = offs.length * cw, rows = tzRows();
    var grid = el("div", { class: "act-grid tz-grid", style: { "--stripw": sw + "px" } });
    // header: offset axis, region bands, Satoshi's posterior ridge
    var HH = 70, head = sv("svg", { class: "act-svg tz-axis", viewBox: "0 0 " + sw + " " + HH, width: sw, height: HH, "aria-hidden": "true" });
    bandsBg(head, 0, cw, 2, HH - 18, true);
    var rg = ridge(TZ.sat.post, 0, cw, HH - 18, HH - 34, "tz-ridge");
    if (rg) head.appendChild(rg);
    offs.forEach(function (k, i) {
      if (k % 2 === 0) head.appendChild(sv("text", { class: "ax-mon", x: (i + 0.5) * cw, y: HH - 5, "text-anchor": "middle", text: k > 0 ? "+" + k : k === 0 ? "0" : "−" + -k }));
      head.appendChild(sv("rect", { class: "ax-hit", x: i * cw, y: 2, width: cw, height: HH - 4, "data-i": String(i) }));
    });
    head._tip = function (k) { var i = +k; return [offLabel(offs[i]), tipLine("Satoshi: " + (TZ.sat.post ? pct(TZ.sat.post[i]) : "—") + (offs[i] === TZ.sat.map ? " · MAP" : ""), "tt-a"), "band: " + bandOf(offs[i])]; };
    grid.appendChild(el("div", { class: "act-hrow", "aria-hidden": "true" }, [el("span", { class: "act-name", text: "Entry" }), head, el("span", { class: "act-rh", text: "hour r · events" })]));
    var body = el("div", { class: "act-body" });
    var cur = sv("svg", { class: "act-curtain", viewBox: "0 0 " + sw + " 10", preserveAspectRatio: "none", "aria-hidden": "true" });
    if (TZ.sat.post) { var mxp = Math.max.apply(null, TZ.sat.post) || 1; TZ.sat.post.forEach(function (p, i) { if (p / mxp > 0.04) cur.appendChild(sv("rect", { class: "tz-cu", x: i * cw, y: 0, width: cw, height: 10, style: { opacity: (0.04 + 0.2 * p / mxp).toFixed(3) } })); }); }
    body.appendChild(cur);
    function strip(z, nm) {
      var h = 18, s = sv("svg", { class: "act-svg act-strip tz-strip", viewBox: "0 0 " + sw + " " + h, width: sw, height: h, role: "img", "aria-label": nm });
      if (!z || z.tooFew || (z.coarse && !z.band) || (!z.coarse && z.map == null)) { s.appendChild(sv("line", { class: "nd-line", x1: 2, x2: sw - 2, y1: h / 2, y2: h / 2 })); return s; }
      var col = rCol(z.r);
      if (z.coarse || z.map == null) {
        var b = TZ.bands[z.band] || [0, 0], i0 = Math.max(0, offs.indexOf(b[0])), i1 = offs.indexOf(b[1]);
        if (i1 < 0) i1 = offs.length - 1;
        if (i1 < i0) i1 = i0;
        s.appendChild(sv("rect", { class: "tz-capsule", x: i0 * cw + 2, y: 4, width: (i1 - i0 + 1) * cw - 4, height: h - 8, rx: (h - 8) / 2, style: { stroke: col, fill: col }, "data-i": "b" }));
        return s;
      }
      var mi = offs.indexOf(Math.round(z.map));
      ciSegs(z.ci).forEach(function (sg) {
        s.appendChild(sv("rect", { class: "tz-int", x: sg[0] * cw + 3, y: h / 2 - 2.5, width: Math.max(2, (sg[1] - sg[0] + 1) * cw - 6), height: 5, rx: 2.5, style: { fill: col } }));
      });
      if (mi >= 0) s.appendChild(sv("circle", { class: "tz-dot", cx: (mi + 0.5) * cw, cy: h / 2, r: 5.5, style: { fill: col }, "data-i": "m" }));
      return s;
    }
    var satZ = TZ.sat, sStrip = strip(satZ, "Satoshi");
    [].forEach.call(sStrip.querySelectorAll("circle,rect"), function (n) { n.style.setProperty("fill", "var(--a4)"); });
    sStrip._tip = function () { return ["Satoshi", tipLine((satZ.label || offLabel(satZ.map)) + (satZ.ci ? " · 68 %: " + ciText(satZ.ci) : ""), "tt-a")]; };
    body.appendChild(el("div", { class: "act-row is-sat" }, [
      el("span", { class: "act-name" }, [el("span", { class: "act-rank", text: "◆" }), el("span", { class: "act-nm", text: "Satoshi" })]),
      sStrip, el("span", { class: "act-rh sat-note", text: satZ.map != null ? offTxt(satZ.map) + (satZ.n != null ? " · " + intf(satZ.n) + " ev." : "") : "" })
    ]));
    rows.forEach(function (c) {
      var z = TZ.cands[c.id], nm = plainName(c), short = identity(c).redacted ? identity(c).code : nm;
      var s = strip(z, nm + ": " + (z ? (z.tooFew ? "too few events" : z.coarse ? (z.band ? "region band " + z.band : "no timing profile") : z.label || offLabel(z.map)) : "no timing data"));
      s._tip = function () {
        if (!z) return [short, "no timing data held"];
        var out = [short, tipLine(z.coarse ? (z.band ? "region band " + z.band : "no timing profile") + " (coarse public data)" : (z.label || offLabel(z.map)) + (z.ci ? " · 68 %: " + ciText(z.ci) : ""), "tt-c")];
        if (z.r != null) out.push("hour-profile r with Satoshi " + signed(z.r));
        if (z.silent != null) out.push("in 07–13 UTC: " + pct(z.silent) + " (Satoshi " + (TZ.sat.silent != null ? pct(TZ.sat.silent) : "—") + ")");
        out.push(tipLine("description only (controllable)", "tt-a"));
        return out;
      };
      var right = !z || (z.noData && !z.hours) ? el("span", { class: "rb-nt", text: "no data" }) : z.tooFew ? el("span", { class: "rb-nt", text: "too few events" }) :
        el("span", { class: "tz-rh" }, [el("span", { class: "tz-rv", style: { color: rCol(z.r) }, text: z.r == null ? "—" : signed(z.r) }), el("span", { class: "rb-p", text: z.n != null ? intf(z.n) : z.nBin || "" })]);
      body.appendChild(el("a", { class: "act-row" + (!z || z.tooFew ? " is-nt" : ""), href: "#/c/" + encodeURIComponent(c.id), "data-id": c.id,
        "aria-label": "Rank " + c.rank + ", " + nm + ": " + (z ? (z.tooFew ? "too few events" : z.coarse ? (z.band ? "region band " + z.band : "no timing profile") : z.label || offLabel(z.map)) + (z.r != null ? ", hour-profile r " + signed(z.r) : "") : "no timing data") + ". Open case file." }, [
        el("span", { class: "act-name" }, [el("span", { class: "act-rank", text: "#" + c.rank }), el("span", { class: "act-nm" }, nameNode(c, false, true))]),
        s, el("span", { class: "act-rh" }, right)
      ]));
    });
    grid.appendChild(body);
    box.appendChild(grid);
    TZS.cw = cw;
    var nCoarse = rows.filter(function (c) { var z = TZ.cands[c.id]; return z && z.coarse && !z.tooFew && z.band; }).length;
    $("tzCount").textContent = rows.length + " row" + (rows.length === 1 ? "" : "s");
    $("tzFoot").textContent = "Dot: most likely offset (MAP); bar: 68 % interval; capsule: region band only" + (nCoarse && TZ.mode !== "private" ? " (" + nCoarse + " codenamed lead" + (nCoarse === 1 ? "" : "s") + ", public build)" : "") +
      ". Colour: Pearson r of the 24-hour UTC profile with Satoshi's. The amber ridge and curtain are Satoshi's own posterior. " + TZ_DESC + " Select a row for the case file.";
    document.querySelectorAll("#tzControls [data-show]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-show") === TZS.show)); });
    document.querySelectorAll("#tzControls [data-sort]").forEach(function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-sort") === TZS.sort)); });
  }
  function initTzControls() {
    var ctl = $("tzControls");
    if (!ctl || ctl._init) return;
    ctl._init = true;
    ctl.addEventListener("click", function (e) {
      var b = e.target.closest("button");
      if (!b || !TZ) return;
      if (b.hasAttribute("data-show")) TZS.show = b.getAttribute("data-show");
      else if (b.hasAttribute("data-sort")) TZS.sort = b.getAttribute("data-sort");
      renderTzGrid();
    });
    $("tzGrid").addEventListener("click", function () { openedInApp = true; });
    var raf = 0;
    window.addEventListener("resize", function () {
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(function () { if (TZ && !$("atlas").hidden && tzCW() !== TZS.cw) renderTzGrid(); });
    });
  }
  function renderTzMethod() {
    var h = $("tzMethodH"), box = $("tzMethod");
    if (!h || !box) return;
    clear(box);
    h.hidden = box.hidden = !TZ;
    if (!TZ) return;
    box.appendChild(el("p", { class: "sub-p", text: TZ.meta.method && TZ.mode !== "mock" ? str(TZ.meta.method) :
      "Every dated event held for an entry (UTC, one per minute; Slashdot times corrected by the calibrated site offset with ±1 h added uncertainty) forms a 24-bin hour histogram. A local-time diurnal template learned from Usenet authors with a stable Date-header offset is shifted across UTC offsets " + offTxt(TZ.offs[0]) + " to " + offTxt(TZ.offs[TZ.offs.length - 1]) + "; the multinomial likelihood under a uniform prior gives a posterior over the offset, its most likely value (MAP), a 68 % interval and a region band. The comparison with Satoshi uses the Pearson r of the two 24-hour profiles, the shares in his silent window 07–13 UTC and at weekends, the zone difference and the overlap of the two posteriors." }));
    box.appendChild(el("p", { class: "sub-p tz-strong", text: TZ_DESC + " Satoshi is assumed to have disguised his clock and hours, so no zone, hour profile or declared clock is ever read as evidence against anyone." }));
    var cal = TZ.meta.calibration, rows = calRows();
    var tmpl = TZ.meta.template || TZ.meta.template_source || (obj(cal) && cal.template_source);
    if (rows.length) {
      var cols = [];
      rows.forEach(function (r) { Object.keys(r).forEach(function (k) { if (cols.indexOf(k) < 0 && typeof r[k] !== "object") cols.push(k); }); });
      box.appendChild(el("p", { class: "sens-title mono", text: "Calibration · held-out authors with a known offset" + (tmpl ? " · template: " + str(tmpl) : "") }));
      box.appendChild(el("div", { class: "table-wrap sens-wrap" }, el("table", { class: "data-table" }, [
        el("thead", null, el("tr", null, cols.map(function (k, i) { return el("th", { scope: "col", class: i ? "num" : "", text: k.replace(/_/g, " ") }); }))),
        el("tbody", null, rows.map(function (r) { return el("tr", null, cols.map(function (k, i) { return el("td", { class: i ? "num" : "", text: r[k] == null ? "—" : i ? gnum(r[k], /acc|share|within|exact|correct/.test(k) ? "p_" : k) : str(r[k]) }); })); }))
      ])));
    }
    var mn = tzMinN(), ss = obj(cal) && obj(cal.satoshi_sized);
    box.appendChild(el("p", { class: "chart-cap", text: (ss && num(ss.map_within_1h) != null ? "Satoshi-sized samples (n = " + intf(ss.n) + "): MAP within ±1 h for " + pct(ss.map_within_1h) + " of authors. " : "") + (mn != null ? "Below " + mn + " events an entry is shown as “too few events”. " : "") + str(TZ.meta.disclaimer || "") + (TZ.mode === "mock" ? " MOCK DATA: entries are placeholders." : "") }));
  }

  /* ---------- start ---------- */
  function fail(msg) {
    var b = $("dataBadge");
    b.className = "data-badge is-none";
    b.textContent = "No data";
    var h = $("heroHeadline") || $("boardTitle"); if (h) h.textContent = msg;
  }
  function start(info) {
    info = info || { source: "public" };
    if (!window.SATOSHI_RANKING || !Array.isArray(window.SATOSHI_RANKING.candidates)) {
      fail("The ranking data (data/candidates.js) could not be loaded.");
      return;
    }
    try {
      prepare(info);
      SD = shareDomain();
      renderBadge();
      renderHero();
      initControls();
      try {
        prepareActivity(info);
        if (A && !FIT_AXES.some(function (a) { return a[0] === "activity"; })) FIT_AXES.push(["activity", "Activity", "complementary activity against Satoshi's monthly events, clip(log10 damped LR / 2); controllable, so it can only raise"]);
      } catch (e) { A = null; if (window.console) console.error(e); }
      try { prepareTimezone(info); } catch (e) { TZ = null; if (window.console) console.error(e); }
      renderTable();
      try { initActControls(); renderActivity(); } catch (e) { A = null; $("activity").hidden = true; if (window.console) console.error(e); }
      try { initTzControls(); renderAtlas(); } catch (e) { TZ = null; $("atlas").hidden = true; if (window.console) console.error(e); }
      renderMethod();
    } catch (e) {
      fail("The ranking data could not be rendered: " + e.message);
      if (window.console) console.error(e);
      return;
    }
    document.addEventListener("keydown", trapKeys);
    $("dossierLayer").addEventListener("click", function (e) { if (e.target.getAttribute && e.target.getAttribute("data-close")) closeDossier(); });
    document.addEventListener("click", function (e) {
      var a = e.target.closest && e.target.closest('a[href^="#/c/"]');
      if (a && !a.hasAttribute("data-nav")) openedInApp = true;
    });
    window.addEventListener("hashchange", route);
    route();
  }

  window.SatoshiSite = { start: start, _fmt: { pct: pct, signed: signed, sci: sci }, _act: function () { return A; }, _tz: function () { return TZ; } };
})();
