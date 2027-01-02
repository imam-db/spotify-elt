// Sums and shapes of the listening clock. Run with: node --test tests/site/*.test.cjs
"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const { clockFacts, dialPoint, ringPath, DIAL } = require("../../site/js/clock.js");

const hours = (plays) => Array.from({ length: 24 }, (_, h) => plays[h] ?? 0);
const near = (actual, expected) => actual.forEach((n, i) => assert.ok(Math.abs(n - expected[i]) < 1e-9, `${actual} is not ${expected}`));

test("busiest hour and the share of plays after dark", () => {
  const facts = clockFacts(hours({ 5: 1, 6: 2, 17: 2, 18: 1, 21: 4 }));
  assert.deepEqual(facts, { total: 10, max: 4, peak: 21, tied: false, nightShare: 0.6 });
});

test("a tie names the earliest hour and says so", () => {
  const facts = clockFacts(hours({ 9: 3, 20: 3 }));
  assert.equal(facts.peak, 9);
  assert.equal(facts.tied, true);
});

test("no plays, no busiest hour", () => {
  assert.deepEqual(clockFacts(hours({})), { total: 0, max: 0, peak: null, tied: false, nightShare: 0 });
});

test("midnight is on top and the dial runs clockwise", () => {
  const c = DIAL.size / 2;
  near(dialPoint(0, 100), [c, c - 100]);
  near(dialPoint(6, 100), [c + 100, c]);
  near(dialPoint(12, 100), [c, c + 100]);
  near(dialPoint(18, 100), [c - 100, c]);
});

test("only a segment longer than half the dial takes the long way round", () => {
  assert.match(ringPath(0, 1, 60, 180), /A180 180 0 0 1 /);
  assert.match(ringPath(0, 13, 60, 180), /A180 180 0 1 1 /);
});
