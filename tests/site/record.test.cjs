// Sums and places on the home page's record. Run with: node --test tests/site/*.test.cjs
"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const { readPlays, daysThatFit, dialStyle, placeBeads, nearestBead, hoursByOrigin, hourAt, DISC } = require("../../site/js/record.js");

const record = {
  tracks: [
    { id: "a", name: "A", artist: "X", origin: "local" },
    { id: "b", name: "B", artist: "Y", origin: "abroad" },
  ],
  // Two songs four minutes apart on day 0, one alone on day 0, one on day 19.
  plays: ["0 480 0", "0 484 1", "0 1200 0", "19 1265 1"],
};
const plays = readPlays(record);

test("a packed play becomes a day, an hour and a track", () => {
  assert.deepEqual(plays[3], { day: 19, hour: 1265 / 60, track: record.tracks[1] });
  assert.deepEqual(readPlays(null), []);
});

test("a phone shows fewer days than a desktop, never fewer than ten when there are more", () => {
  assert.equal(daysThatFit(1180, 30), 25);
  assert.equal(daysThatFit(363, 30), 10);
  assert.equal(daysThatFit(100, 30), 10);
  assert.equal(daysThatFit(700, 3), 3);
});

test("the newest day is on the outside and older days drop off the inside", () => {
  const all = placeBeads(plays, 20, 20).beads;
  assert.ok(all[3].radius > all[0].radius);
  assert.ok(all.every((b) => b.radius > DISC.inner && b.radius < DISC.outer));
  assert.deepEqual(placeBeads(plays, 20, 14).beads.map((b) => b.day), [19]);
});

test("songs in a row leave a gap: round dots on a large dial, slim notches on a small one", () => {
  for (const width of [1180, 363]) {
    const style = dialStyle(width);
    const [first, second, alone] = placeBeads(plays, 20, 20, style).beads;
    const between = (second.angle - first.angle) * first.radius;
    assert.ok(first.width < between, `no gap at ${width}px`);
    assert.equal(alone.width === alone.height, style.round);
  }
});

test("the nearest song answers, and none when the pointer is far away", () => {
  const { beads } = placeBeads(plays, 20, 20);
  const { angle, radius } = beads[2];
  assert.equal(nearestBead(beads, Math.sin(angle) * radius + 0.01, Math.cos(angle) * radius, 0.05), 2);
  assert.equal(nearestBead(beads, 0, 1, 0.05), -1);
});

test("plays per hour, split by origin", () => {
  const hours = hoursByOrigin(placeBeads(plays, 20, 20).beads);
  assert.deepEqual(hours[8], { total: 2, local: 1, abroad: 1, unknown: 0 });
  assert.equal(hours.reduce((sum, h) => sum + h.total, 0), 4);
});

test("an angle names its hour, also after a full turn and below zero", () => {
  const turn = Math.PI * 2;
  assert.equal(hourAt((21.5 / 24) * turn), 21);
  assert.equal(hourAt(turn + (6 / 24) * turn), 6);
  assert.equal(hourAt(-0.01), 23);
});
