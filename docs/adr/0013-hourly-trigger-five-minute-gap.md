# 0013. The hourly trigger yields only to a run from the last 5 minutes

- Status: Accepted
- Date: 2026-12-19

## Context

[0012](0012-cloudflare-cron-starts-the-hourly-ingest.md) made the Worker's cron at :17 the main trigger, skipping the hour when a run had started in the last 30 minutes, so that a run by hand would not be followed by a second one. Right after it was deployed, the last run was a backup at 11:50 UTC: the 12:17 cron would have skipped, the backup would have run again at 13:00, the 13:17 cron would have skipped again, and so on. The backup ([0010](0010-backup-cron-every-ten-minutes.md)) fires 70 to 80 minutes after the last run, which puts it at :00 to :10 of an hour once the hourly cron misses a slot, always less than 30 minutes before :17. The hourly cron would never have taken over.

## Decision

The hourly cron skips only when a run is queued, running, or started in the last 5 minutes. The backup's 70-minute threshold stays.

## Options considered

- No gap at all, skipping only queued or running runs: simplest, but a run started by hand at :15 and already finished would be followed by a second run at :17.
- Make the backup avoid the minutes before :17: the backup would then be late exactly when it is needed.

## Consequences

- After a backup run at :00 to :10, the next :17 still runs, and from then on runs are hourly at :17. The backup does not fire while that holds, because the next :17 always comes before its 70 minutes are up.
- A backup at :10 and the hourly run at :17 can both run in the same hour; that is harmless (duplicate plays are skipped).
- 0012 stays in force apart from the 30-minute gap.
