// Sums and places on the sessions page's tape. Run with: node --test tests/site/*.test.cjs
"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const { readSessions, median, sessionLength, cutTape, windPath, evenPath, placeOn } = require("../../site/js/sessions.js");

const file = {
  tracks: [
    { id: "a", name: "A", artist: "X", origin: "local" },
    { id: "b", name: "B", artist: "Y", origin: "abroad" },
  ],
  sessions: [
    { start: "2026-12-26T23:50", minutes: 20, plays: ["0.0 4.0 0", "15.0 5.0 1"] },
    { start: "2026-12-28T08:00", minutes: 3, plays: ["0.0 3.0 1"] },
  ],
};
const sessions = readSessions(file);

test("a packed session gives its songs, and its time is not shifted by a time zone", () => {
  assert.equal(new Date(sessions[0].at).toISOString(), "2026-12-26T23:50:00.000Z");
  assert.deepEqual(sessions[0].songs[1], { start: 15, length: 5, track: file.tracks[1] });
  assert.deepEqual(readSessions(null), []);
});

test("half of the sessions are longer than the median", () => {
  assert.equal(median([30, 1, 2]), 2);
  assert.equal(median([4, 1, 2, 30]), 3);
  assert.equal(median([]), 0);
});

test("a length in words rounds before it is split into hours", () => {
  assert.deepEqual([3, 59.4, 59.6, 213.2].map(sessionLength), ["3 min", "59 min", "1 h 00", "3 h 33"]);
});

test("the tape runs backwards in time without holes, silence stays bare", () => {
  const { parts, places, length } = cutTape(sessions, { scale: 10, leader: 5, start: 50 });
  for (let i = 1; i < parts.length; i++) assert.ok(Math.abs(parts[i][0] - parts[i - 1][1]) < 1e-9, `hole before part ${i}`);
  assert.deepEqual(parts.map((p) => p[2]), [3, 1, 4, 1, 3, 0, 4]);
  // 23 minutes of sessions, two white pieces and the start
  assert.equal(length, 50 + 230 + 10);
  assert.deepEqual(places.map((p) => [p.session.id, p.to - p.from]), [[1, 30], [0, 200]]);
});

for (const [name, size] of [
  ["desktop", { out: [940, 490], row0: 580, bend: 190, left: 120, right: 1320, gap: 116 }],
  ["phone", { out: [300, 720], row0: 790, bend: 90, left: 71, right: 304, gap: 76 }],
]) {
  test(`the way of the tape is long enough and stays on the page (${name})`, () => {
    for (const length of [60, 900, 24000]) {
      const way = windPath({ ...size, length });
      assert.ok(way.length >= length);
      const edge = size.gap / 2 + 1;
      assert.ok(way.points.every(([x]) => x > size.left - edge && x < size.right + edge));
      const { path, step } = evenPath(way, 4096);
      const at = (s) => placeOn({ path, step }, s);
      // Equal distances along the tape are equal distances on the page, also in the turns
      for (const s of [0, length / 3, length / 2, length - 20]) {
        const [a, b] = [at(Math.max(0, s)), at(Math.max(0, s) + 10)];
        const gap = Math.hypot(b[0] - a[0], b[1] - a[1]);
        assert.ok(gap > 9 && gap < 10.01, `${gap} at ${s} of ${length}`);
      }
      for (const row of way.rows) assert.ok(Math.abs(at((row.from + row.to) / 2)[1] - row.y) < 0.5);
    }
  });
}
