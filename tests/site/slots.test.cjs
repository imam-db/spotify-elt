// Slot logic of /pipeline on a fixed list of runs. Run with: node --test tests/site/
"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const { triggerOf, slotStrip, slotSummary } = require("../../site/js/slots.js");

const run = (created_at, display_title, event = "workflow_dispatch", conclusion = "success") => ({
  created_at,
  display_title,
  event,
  status: "completed",
  conclusion,
});

// "Now" is 18 Dec 2026, 21:30 WIB (14:30 UTC).
const NOW = Date.parse("2026-12-18T14:30:00Z");
const cell = (rows, day, hour) => rows.find((r) => r.day === day).cells[hour];

test("trigger comes from the run title, else from the event", () => {
  assert.equal(triggerOf(run("2026-12-18T01:00:00Z", "ingest (backup)")), "backup");
  assert.equal(triggerOf(run("2026-12-18T01:00:00Z", "ingest (schedule)", "schedule")), "schedule");
  assert.equal(triggerOf(run("2026-12-18T01:00:00Z", "ingest (workflow_dispatch)")), "manual");
  assert.equal(triggerOf(run("2026-12-18T01:00:00Z", "ingest", "schedule")), "schedule");
  assert.equal(triggerOf(run("2026-12-18T01:00:00Z", "ingest")), "manual");
});

test("seven WIB days of 24 slots, today last", () => {
  const rows = slotStrip([], NOW);
  assert.equal(rows.length, 7);
  assert.deepEqual(rows.map((r) => r.day), ["2026-12-12", "2026-12-13", "2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18"]);
  assert.ok(rows.every((r) => r.cells.length === 24));
  // 21:17 WIB today is 14:17 UTC.
  assert.equal(cell(rows, "2026-12-18", 21).slot, Date.parse("2026-12-18T14:17:00Z"));
});

test("on time, made up, missed, failed, pending and future", () => {
  const runs = [
    run("2026-12-18T05:58:00Z", "ingest (schedule)", "schedule"), // 12:17 WIB slot, 41 minutes late
    run("2026-12-18T07:30:00Z", "ingest (backup)"), // 14:17 WIB slot
    run("2026-12-18T09:20:00Z", "ingest (workflow_dispatch)"), // 16:17 WIB slot
    run("2026-12-18T11:20:00Z", "ingest (schedule)", "schedule", "failure"), // 18:17 WIB slot
  ];
  const rows = slotStrip(runs, NOW);
  assert.equal(cell(rows, "2026-12-18", 12).status, "ontime");
  assert.equal(cell(rows, "2026-12-18", 14).status, "madeup");
  assert.deepEqual(cell(rows, "2026-12-18", 14).triggers, ["backup"]);
  assert.equal(cell(rows, "2026-12-18", 16).status, "madeup");
  assert.equal(cell(rows, "2026-12-18", 15).status, "missed");
  assert.equal(cell(rows, "2026-12-18", 18).status, "failed");
  assert.equal(cell(rows, "2026-12-18", 21).status, "pending"); // 21:17 to 22:17 is not over
  assert.equal(cell(rows, "2026-12-18", 22).status, "future");
});

test("a run fills only the hour it started in", () => {
  const rows = slotStrip([run("2026-12-18T06:20:00Z", "ingest (backup)")], NOW); // 13:20 WIB
  assert.equal(cell(rows, "2026-12-18", 12).status, "missed");
  assert.equal(cell(rows, "2026-12-18", 13).status, "madeup");
});

test("a schedule run wins over a backup run in the same slot", () => {
  const runs = [run("2026-12-18T05:20:00Z", "ingest (backup)"), run("2026-12-18T05:50:00Z", "ingest (schedule)", "schedule")];
  const c = cell(slotStrip(runs, NOW), "2026-12-18", 12);
  assert.equal(c.status, "ontime");
  assert.deepEqual(c.triggers.sort(), ["backup", "schedule"]);
});

test("the Worker's hourly run counts as on time (ADR 0012)", () => {
  assert.equal(triggerOf(run("2026-12-18T05:17:00Z", "ingest (cloudflare)")), "cloudflare");
  const c = cell(slotStrip([run("2026-12-18T05:17:30Z", "ingest (cloudflare)")], NOW), "2026-12-18", 12);
  assert.equal(c.status, "ontime");
  assert.deepEqual(c.triggers, ["cloudflare"]);
});

test("slots before the pipeline started are marked as such", () => {
  const start = Date.parse("2026-12-17T08:28:00Z"); // 15:28 WIB
  const rows = slotStrip([], NOW, { start });
  assert.equal(cell(rows, "2026-12-17", 14).status, "before"); // 14:17 to 15:17, over before the start
  assert.equal(cell(rows, "2026-12-17", 15).status, "missed"); // the start falls inside this hour
});

test("a gap across midnight WIB is one gap", () => {
  const runs = [
    run("2026-12-17T16:20:00Z", "ingest (schedule)", "schedule"), // 23:20 WIB on the 17th
    run("2026-12-17T21:20:00Z", "ingest (backup)"), // 04:20 WIB on the 18th
    run("2026-12-18T14:20:00Z", "ingest (schedule)", "schedule"),
  ];
  const rows = slotStrip(runs, NOW);
  assert.equal(cell(rows, "2026-12-17", 23).status, "ontime");
  assert.equal(cell(rows, "2026-12-18", 0).status, "missed");
  assert.equal(cell(rows, "2026-12-18", 4).status, "madeup");
  const s = slotSummary(runs, rows, NOW);
  assert.equal(s.longestGap, 17 * 3600 * 1000); // 04:20 to 21:20 WIB on the 18th
  assert.deepEqual(s.triggers, { cloudflare: 0, schedule: 2, backup: 1, manual: 0 });
  assert.equal(s.lastSuccess, Date.parse("2026-12-18T14:20:00Z"));
});

test("summary counts failures and leaves out runs before the window", () => {
  const runs = [
    run("2026-12-01T00:00:00Z", "ingest", "schedule"),
    run("2026-12-18T11:20:00Z", "ingest (schedule)", "schedule", "failure"),
    run("2026-12-18T12:20:00Z", "ingest (backup)"),
  ];
  const rows = slotStrip(runs, NOW);
  const s = slotSummary(runs, rows, NOW);
  assert.equal(s.failures, 1);
  assert.deepEqual(s.triggers, { cloudflare: 0, schedule: 0, backup: 1, manual: 0 });
  assert.equal(s.statuses.failed, 1);
  assert.equal(s.statuses.madeup, 1);
  assert.equal(s.longestGap, NOW - Date.parse("2026-12-18T12:20:00Z"));
});
