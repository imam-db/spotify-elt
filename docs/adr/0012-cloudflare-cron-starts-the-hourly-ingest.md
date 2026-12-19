# 0012. The Cloudflare cron starts the hourly ingest; GitHub's schedule is the fallback

- Status: Accepted; the 30-minute gap superseded by [0013](0013-hourly-trigger-five-minute-gap.md)
- Date: 2026-12-19

## Context

[0009](0009-cloudflare-cron-backup-trigger.md) and [0010](0010-backup-cron-every-ten-minutes.md) kept GitHub's `schedule` (`17 * * * *`) as the main trigger, with a Cloudflare cron that starts the ingest when nothing ran for 70 minutes. In practice GitHub's schedule is the exception. From 06:00 UTC on 2026-12-18 to the morning of the 19th, `ingest.yml` ran 15 times from the backup and only 4 times (plus 3 untitled runs) from GitHub's schedule. On the 19th GitHub skipped the 02:17, 03:17 and 04:17 slots in a row, so the site waited about 80 minutes between updates: the 70-minute threshold plus up to 10 minutes until the next check.

## Decision

- The site's Worker gets a second cron, `17 * * * *`. It starts `ingest.yml` with `workflow_dispatch` and `trigger: cloudflare`, unless a run is queued, running or started in the last 30 minutes.
- The 10-minute backup from 0010 stays as it is, now covering a failed hourly call.
- GitHub's own schedule moves to `47 */3 * * *`: every three hours, about as long as Spotify's last 50 plays cover. It does not depend on the Worker's token, so the pipeline keeps going if the token expires or Cloudflare stops calling.
- On `/pipeline` a slot is *on time* when a planned run filled it, from either the Worker's hourly cron or GitHub's schedule; *made up* still means the backup or a run by hand.

## Options considered

- Keep 0010 and lower the 70-minute threshold: GitHub's late slots would then often meet a backup run in the same hour, and the wait would still be at least the threshold.
- Drop GitHub's schedule entirely, as 0010 also considered: one fewer run every three hours, but an expired token would stop the pipeline with no fallback.
- Keep GitHub's schedule hourly next to the Worker's: two planned runs every hour, and twice the runs for `/pipeline` to read.

## Consequences

- Runs start at :17 within a minute or so, because Cloudflare's cron is punctual and `workflow_dispatch` queues at once.
- Every run depends on the `GH_DISPATCH_TOKEN` secret except the three-hourly fallback. If the token expires, the strip on `/pipeline` turns into made-up and missed slots with a GitHub run every three hours, which is the signal to renew it.
- About 32 planned runs a day instead of 24, so `/pipeline` now reads up to three pages of 100 runs for its 8 days.
- 0009 and 0010 stay in force for the backup; only their "GitHub's schedule is the main trigger" part is replaced by this record.
