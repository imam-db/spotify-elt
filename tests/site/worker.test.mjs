// When the site's Worker starts the ingest (ADR 0010, 0012). Run with: node --test tests/site/*.test.*
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { triggerFor, workflowFor, HOURLY_CRON, ORIGINS_CRON } from "../../site/_worker.js";

const BACKUP_CRON = "*/10 * * * *";
const NOW = Date.parse("2026-12-19T05:17:00Z");
const run = (minutesAgo, status = "completed") => ({
  created_at: new Date(NOW - minutesAgo * 60000).toISOString(),
  status,
});

test("the hourly cron starts a run unless one started in the last 5 minutes", () => {
  assert.equal(triggerFor(HOURLY_CRON, run(60), NOW), "cloudflare");
  assert.equal(triggerFor(HOURLY_CRON, run(27), NOW), "cloudflare"); // a backup run at :50
  assert.equal(triggerFor(HOURLY_CRON, run(7), NOW), "cloudflare"); // a backup run at :10
  assert.equal(triggerFor(HOURLY_CRON, run(3), NOW), null); // e.g. a run by hand
  assert.equal(triggerFor(HOURLY_CRON, null, NOW), "cloudflare");
});

test("the backup cron waits 70 minutes after the last run", () => {
  assert.equal(triggerFor(BACKUP_CRON, run(69), NOW), null);
  assert.equal(triggerFor(BACKUP_CRON, run(70), NOW), "backup");
  assert.equal(triggerFor(BACKUP_CRON, null, NOW), "backup");
});

test("nothing starts while a run is queued or running", () => {
  for (const cron of [HOURLY_CRON, BACKUP_CRON]) {
    assert.equal(triggerFor(cron, run(120, "queued"), NOW), null);
    assert.equal(triggerFor(cron, run(120, "in_progress"), NOW), null);
  }
});

test("the Monday cron starts origins.yml, the others the ingest", () => {
  assert.equal(workflowFor(ORIGINS_CRON), "origins.yml");
  assert.equal(workflowFor(HOURLY_CRON), "ingest.yml");
  assert.equal(workflowFor(BACKUP_CRON), "ingest.yml");
});

// The Worker picks the workflow by the exact cron text, so both files must agree. Weekdays go by
// name: 1 is Sunday to Cloudflare but Monday to GitHub, which ran origins.yml a day early (#42).
test("wrangler.jsonc has the Worker's crons, with weekdays by name", () => {
  const config = readFileSync(new URL("../../wrangler.jsonc", import.meta.url), "utf8");
  const crons = JSON.parse(/"crons":\s*(\[[^\]]*\])/.exec(config)[1]);
  assert.deepEqual([...crons].sort(), [HOURLY_CRON, BACKUP_CRON, ORIGINS_CRON].sort());
  for (const cron of crons) assert.doesNotMatch(cron.split(" ")[4], /\d/);
  assert.equal(ORIGINS_CRON.split(" ")[4], "MON");
});
