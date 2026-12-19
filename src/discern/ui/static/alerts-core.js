/* Logic for sound alerts and the first-run guide, kept free of page code so it can be tested with Node (D035).
   In a page it is available as window.DiscernCore; in Node it is the module's export. */
(function (root, factory) {
  "use strict";
  var api = factory();
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.DiscernCore = api;
}(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  // One distinct pattern per call, so the call can be told apart by ear: three sharp beeps (resistant),
  // two medium beeps (send for lab test), one soft tone (susceptible). Times in milliseconds.
  var PATTERNS = {
    R: { wave: "square", gain: 0.16, notes: [[880, 170], [880, 170], [880, 170]], gap: 90 },
    U: { wave: "triangle", gain: 0.2, notes: [[660, 260], [520, 260]], gap: 140 },
    S: { wave: "sine", gain: 0.18, notes: [[440, 380]], gap: 0 }
  };

  function patternFor(call) {
    return Object.prototype.hasOwnProperty.call(PATTERNS, call) ? PATTERNS[call] : null;
  }

  function patternMs(pattern) {
    if (!pattern) return 0;
    var total = 0;
    for (var i = 0; i < pattern.notes.length; i += 1) total += pattern.notes[i][1];
    return total + pattern.gap * Math.max(0, pattern.notes.length - 1);
  }

  function norm(tag) { return String(tag || "").replace("_", "-").toLowerCase(); }

  // Pick the best installed voice for a language tag such as "te-IN". Offline (local) voices win, because the tool
  // is meant to work without a network. Returns {voice, exact, offline} or null when nothing fits the language.
  function chooseVoice(voices, tag) {
    var want = norm(tag), base = want.split("-")[0];
    var list = Array.prototype.slice.call(voices || []);
    function find(test) {
      var hits = list.filter(test);
      var local = hits.filter(function (v) { return v.localService; });
      return local[0] || hits[0] || null;
    }
    var exact = find(function (v) { return norm(v.lang) === want; });
    var voice = exact || find(function (v) { return norm(v.lang).split("-")[0] === base; });
    return voice ? { voice: voice, exact: !!exact, offline: !!voice.localService } : null;
  }

  // Guide (tour) steps: 1-based, never outside 1..total.
  function clampStep(step, total) {
    var n = Math.floor(Number(step));
    if (!isFinite(n) || n < 1) return 1;
    return n > total ? total : n;
  }
  function nextStep(step, total) { return clampStep(step + 1, total); }
  function prevStep(step, total) { return clampStep(step - 1, total); }
  function isLast(step, total) { return step >= total; }

  // The guide opens by itself once; a stored flag stops it. Opening it by hand always works.
  function shouldAutoOpen(flag, enabledOnPage) { return !!enabledOnPage && flag !== "1"; }

  function fill(text, vars) {
    return String(text).replace(/\{(\w+)\}/g, function (whole, name) {
      return Object.prototype.hasOwnProperty.call(vars || {}, name) ? String(vars[name]) : whole;
    });
  }

  return {
    PATTERNS: PATTERNS, patternFor: patternFor, patternMs: patternMs, chooseVoice: chooseVoice,
    clampStep: clampStep, nextStep: nextStep, prevStep: prevStep, isLast: isLast,
    shouldAutoOpen: shouldAutoOpen, fill: fill
  };
}));
