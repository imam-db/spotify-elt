// Hourly slot logic for /pipeline (spec listening-angles). Pure functions only, so
// tests/site/slots.test.cjs can check them in Node on a fixed list of runs.
"use strict";

const SLOT_MINUTE = 17; // ingest.yml runs at minute 17 of every hour, UTC
const HOUR_MS = 3600 * 1000;
const WIB_MS = 7 * HOUR_MS; // Asia/Jakarta has no daylight saving

// What started a run: the Worker's hourly cron, GitHub's own schedule, the Cloudflare
// backup, or someone by hand. Runs since #27 carry it in their title, "ingest (backup)";
// older ones only in `event`.
const TRIGGERS = ["cloudflare", "schedule", "backup"];
const SCHEDULED = new Set(["cloudflare", "schedule"]); // the planned runs (ADR 0012)

function triggerOf(run) {
  const m = /\((\w+)\)\s*$/.exec(run.display_title ?? "");
  const word = m ? m[1] : run.event;
  return TRIGGERS.includes(word) ? word : "manual";
}

// The strip covers the last `days` calendar days in WIB, today included: one row per
// day, one cell per hour. Each cell is the slot at minute 17 of that hour.
// A run fills one slot: the hour it started in, from :17 to the next :17. So a late
// scheduled run still counts for its hour, and the backup, which starts 70 minutes after
// the last run (ADR 0010), fills the hour it makes up for. A slot is on time when a planned
// run filled it: the Worker's hourly cron, or GitHub's schedule (ADR 0012).
// Status: ontime, madeup, missed, failed (only failed runs in its hour), pending (the
// hour is not over), future, or before (the pipeline did not exist yet).
function slotStrip(runs, now, { days = 7, start = null } = {}) {
  const ok = [];
  const failed = [];
  for (const run of runs) {
    const at = Date.parse(run.created_at);
    if (run.conclusion === "success") ok.push({ at, trigger: triggerOf(run) });
    else if (run.status === "completed") failed.push(at);
  }
  const todayWib = Math.floor((now + WIB_MS) / (24 * HOUR_MS));
  const rows = [];
  for (let d = days - 1; d >= 0; d -= 1) {
    const dayStart = (todayWib - d) * 24 * HOUR_MS - WIB_MS; // 00:00 WIB as a UTC instant
    const day = new Date(dayStart + WIB_MS).toISOString().slice(0, 10);
    const cells = [];
    for (let h = 0; h < 24; h += 1) {
      const slot = dayStart + h * HOUR_MS + SLOT_MINUTE * 60 * 1000;
      const inWindow = (at) => at >= slot && at < slot + HOUR_MS;
      const hits = ok.filter((r) => inWindow(r.at));
      let status;
      if (start !== null && slot + HOUR_MS <= start) status = "before";
      else if (hits.some((r) => SCHEDULED.has(r.trigger))) status = "ontime";
      else if (hits.length) status = "madeup";
      else if (slot > now) status = "future";
      else if (slot + HOUR_MS > now) status = "pending";
      else if (failed.some(inWindow)) status = "failed";
      else status = "missed";
      cells.push({ hour: h, slot, status, triggers: [...new Set(hits.map((r) => r.trigger))] });
    }
    rows.push({ day, cells });
  }
  return rows;
}

// Counts for the strip's window: slots by status, successful runs by trigger, failed
// runs, and the longest stretch without a successful run (up to now).
function slotSummary(runs, rows, now) {
  const from = rows[0].cells[0].slot;
  const statuses = { ontime: 0, madeup: 0, missed: 0, failed: 0 };
  for (const row of rows) for (const c of row.cells) if (c.status in statuses) statuses[c.status] += 1;
  const triggers = { cloudflare: 0, schedule: 0, backup: 0, manual: 0 };
  let failures = 0;
  const times = [];
  for (const run of runs) {
    const at = Date.parse(run.created_at);
    if (at < from) continue;
    if (run.conclusion === "success") {
      triggers[triggerOf(run)] += 1;
      times.push(at);
    } else if (run.status === "completed") {
      failures += 1;
    }
  }
  times.sort((a, b) => a - b);
  let longestGap = 0;
  for (let i = 1; i < times.length; i += 1) longestGap = Math.max(longestGap, times[i] - times[i - 1]);
  if (times.length) longestGap = Math.max(longestGap, now - times[times.length - 1]);
  const lastSuccess = times.length ? times[times.length - 1] : null;
  return { statuses, triggers, failures, longestGap, lastSuccess };
}

if (typeof module === "object") module.exports = { triggerOf, slotStrip, slotSummary };
