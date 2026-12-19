// Run with: node --test tests/js/alerts-core.test.js   (also run by tests/test_i18n.py when Node is installed)
const test = require("node:test");
const assert = require("node:assert/strict");
const core = require("../../src/discern/ui/static/alerts-core.js");

test("each call has its own pattern, and the three can be told apart", () => {
  for (const call of ["R", "U", "S"]) assert.ok(core.patternFor(call), call);
  assert.equal(core.patternFor("X"), null);
  const sig = (c) => JSON.stringify(core.patternFor(c).notes.map((n) => n[0]));
  assert.notEqual(sig("R"), sig("U"));
  assert.notEqual(sig("U"), sig("S"));
  assert.equal(core.patternFor("R").notes.length, 3);   // resistant: three beeps
  assert.equal(core.patternFor("U").notes.length, 2);
  assert.equal(core.patternFor("S").notes.length, 1);
});

test("an alert is short enough to be a cue and not a nuisance", () => {
  for (const call of ["R", "U", "S"]) {
    const ms = core.patternMs(core.patternFor(call));
    assert.ok(ms > 0 && ms < 1500, `${call} lasts ${ms} ms`);
  }
  assert.equal(core.patternMs(null), 0);
});

test("voice choice prefers an offline voice in the exact language", () => {
  const voices = [
    { name: "online-hi", lang: "hi-IN", localService: false },
    { name: "local-hi", lang: "hi-IN", localService: true },
    { name: "local-en", lang: "en-IN", localService: true },
  ];
  const pick = core.chooseVoice(voices, "hi-IN");
  assert.equal(pick.voice.name, "local-hi");
  assert.equal(pick.exact, true);
  assert.equal(pick.offline, true);
});

test("a regional variant is used when the exact one is missing", () => {
  const pick = core.chooseVoice([{ name: "te-x", lang: "te_IN", localService: false }], "te-IN");
  assert.equal(pick.voice.name, "te-x");
  const near = core.chooseVoice([{ name: "hi-generic", lang: "hi", localService: true }], "hi-IN");
  assert.equal(near.exact, false);
  assert.equal(near.voice.name, "hi-generic");
});

test("no voice for the language gives null, so the page can say so", () => {
  const voices = [{ name: "en", lang: "en-US", localService: true }, { name: "ta", lang: "ta-IN", localService: true }];
  assert.equal(core.chooseVoice(voices, "te-IN"), null);
  assert.equal(core.chooseVoice([], "te-IN"), null);
  assert.equal(core.chooseVoice(undefined, "te-IN"), null);
});

test("guide steps never leave 1..5 and the last step is detected", () => {
  assert.equal(core.clampStep(0, 5), 1);
  assert.equal(core.clampStep(9, 5), 5);
  assert.equal(core.clampStep("x", 5), 1);
  assert.equal(core.nextStep(5, 5), 5);
  assert.equal(core.prevStep(1, 5), 1);
  assert.equal(core.nextStep(2, 5), 3);
  assert.equal(core.isLast(5, 5), true);
  assert.equal(core.isLast(4, 5), false);
});

test("the guide opens by itself once, then only by hand", () => {
  assert.equal(core.shouldAutoOpen(null, true), true);
  assert.equal(core.shouldAutoOpen("1", true), false);
  assert.equal(core.shouldAutoOpen(null, false), false);
});

test("text fill keeps unknown placeholders", () => {
  assert.equal(core.fill("Step {n} of {total}", { n: 2, total: 5 }), "Step 2 of 5");
  assert.equal(core.fill("Step {n} of {total}", { n: 2 }), "Step 2 of {total}");
});
