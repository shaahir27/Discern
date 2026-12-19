/* Sound alerts (buzzer and voice) and the first-run guide (D035). Plain script, no network. */
(function () {
  "use strict";
  var core = window.DiscernCore;
  var T = window.T || function (key) { return key; };
  var SOUND_KEY = "discern_sound", TOUR_KEY = "discern_tour_done";

  function store(key, value) {
    try {
      if (value === undefined) return window.localStorage.getItem(key);
      window.localStorage.setItem(key, value);
    } catch (error) { /* storage can be blocked; the page still works */ }
    return null;
  }

  // ------------------------------------------------------------------ sound switch
  var soundOn = store(SOUND_KEY) !== "0";
  var toggles = document.querySelectorAll("[data-sound-toggle]");
  function paintToggle() {
    toggles.forEach(function (button) {
      button.setAttribute("aria-pressed", soundOn ? "true" : "false");
      button.textContent = soundOn ? button.getAttribute("data-label-on") : button.getAttribute("data-label-off");
    });
  }
  toggles.forEach(function (button) {
    button.addEventListener("click", function () {
      soundOn = !soundOn;
      store(SOUND_KEY, soundOn ? "1" : "0");
      paintToggle();
      if (!soundOn && window.speechSynthesis) window.speechSynthesis.cancel();
    });
  });
  paintToggle();

  // ------------------------------------------------------------------ buzzer (Web Audio)
  var audio = null;
  function context() {
    var Ctor = window.AudioContext || window.webkitAudioContext;
    if (!Ctor) return null;
    if (!audio) audio = new Ctor();
    return audio;
  }

  function buzz(call) {
    var pattern = core.patternFor(call), ctx = context();
    if (!pattern || !ctx) return Promise.resolve(false);
    return ctx.resume().then(function () {
      if (ctx.state !== "running") return false;
      var at = ctx.currentTime + 0.05;
      pattern.notes.forEach(function (note) {
        var osc = ctx.createOscillator(), gain = ctx.createGain();
        osc.type = pattern.wave;
        osc.frequency.value = note[0];
        gain.gain.setValueAtTime(0.0001, at);
        gain.gain.exponentialRampToValueAtTime(pattern.gain, at + 0.02);
        gain.gain.setValueAtTime(pattern.gain, at + note[1] / 1000 - 0.03);
        gain.gain.exponentialRampToValueAtTime(0.0001, at + note[1] / 1000);
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start(at);
        osc.stop(at + note[1] / 1000 + 0.02);
        at += note[1] / 1000 + pattern.gap / 1000;
      });
      return true;
    }).catch(function () { return false; });
  }

  // ------------------------------------------------------------------ voice (Web Speech)
  function voicesReady() {
    var synth = window.speechSynthesis;
    return new Promise(function (resolve) {
      if (!synth) { resolve([]); return; }
      var now = synth.getVoices();
      if (now.length) { resolve(now); return; }
      var done = false;
      function finish() { if (!done) { done = true; resolve(synth.getVoices()); } }
      synth.addEventListener("voiceschanged", finish, { once: true });
      window.setTimeout(finish, 1500);
    });
  }

  // Resolves to "spoken", "no-voice", "blocked" or "unsupported".
  function speak(text, tag) {
    var synth = window.speechSynthesis;
    if (!synth || typeof window.SpeechSynthesisUtterance !== "function") return Promise.resolve("unsupported");
    return voicesReady().then(function (voices) {
      var choice = core.chooseVoice(voices, tag);
      if (!choice) return "no-voice";
      return new Promise(function (resolve) {
        var utterance = new window.SpeechSynthesisUtterance(text);
        utterance.voice = choice.voice;
        utterance.lang = choice.voice.lang;
        utterance.onend = function () { resolve("spoken"); };
        utterance.onerror = function (event) { resolve(event && event.error === "not-allowed" ? "blocked" : "spoken"); };
        synth.cancel();
        synth.speak(utterance);
        window.setTimeout(function () { resolve("spoken"); }, 12000);
      });
    });
  }

  // ------------------------------------------------------------------ alert cue on a result
  var cue = document.querySelector("[data-alert-call]");
  var statusLine = document.querySelector("[data-alert-status]");
  function say(message) { if (statusLine) statusLine.textContent = message || ""; }

  function playCue(call, userAction) {
    var tag = document.body.getAttribute("data-speech-lang") || "en-IN";
    say("");
    return buzz(call).then(function (played) {
      if (!played && !userAction) { say(T("sound_blocked")); return null; }
      return speak(T("voice_" + call), tag).then(function (result) {
        if (result === "no-voice") say(T("voice_missing", { language: document.body.getAttribute("data-lang-name") || tag }));
        else if (result === "unsupported") say(T("voice_unsupported"));
        else if (result === "blocked" && !userAction) say(T("sound_blocked"));
        return result;
      });
    });
  }

  if (cue) {
    var call = cue.getAttribute("data-alert-call");
    document.querySelectorAll("[data-play-alert]").forEach(function (button) {
      button.addEventListener("click", function () { playCue(call, true); });
    });
    if (soundOn) window.setTimeout(function () { playCue(call, false); }, 350);
  }

  // ------------------------------------------------------------------ first-run guide
  var tour = document.querySelector("[data-tour]");
  if (tour) {
    var total = parseInt(tour.getAttribute("data-steps"), 10) || 5;
    var steps = tour.querySelectorAll("[data-tour-step]");
    var count = tour.querySelector("#tour-count");
    var back = tour.querySelector("[data-tour-back]");
    var next = tour.querySelector("[data-tour-next]");
    var current = 1;

    var show = function (step) {
      current = core.clampStep(step, total);
      steps.forEach(function (section) {
        section.hidden = Number(section.getAttribute("data-tour-step")) !== current;
      });
      count.textContent = core.fill(tour.getAttribute("data-step-label"), { n: current });
      back.disabled = current === 1;
      next.textContent = core.isLast(current, total) ? next.getAttribute("data-label-done") : next.getAttribute("data-label-next");
    };
    var open = function () {
      show(1);
      if (typeof tour.showModal === "function") { if (!tour.open) tour.showModal(); } else tour.setAttribute("open", "");
    };
    var close = function () {
      store(TOUR_KEY, "1");
      if (typeof tour.close === "function") { if (tour.open) tour.close(); } else tour.removeAttribute("open");
    };

    document.querySelectorAll("[data-tour-open]").forEach(function (button) { button.addEventListener("click", open); });
    back.addEventListener("click", function () { show(core.prevStep(current, total)); });
    next.addEventListener("click", function () {
      if (core.isLast(current, total)) close(); else show(core.nextStep(current, total));
    });
    tour.querySelector("[data-tour-close]").addEventListener("click", close);
    tour.addEventListener("cancel", function () { store(TOUR_KEY, "1"); });       // Escape key
    tour.addEventListener("click", function (event) { if (event.target === tour) close(); });   // click outside the card

    if (core.shouldAutoOpen(store(TOUR_KEY), !!document.querySelector("[data-tour-auto]"))) open();
    show(1);
  }
}());
