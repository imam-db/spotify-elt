# 0010. The backup cron checks every 10 minutes, with a 70-minute threshold

- Status: Accepted; main trigger superseded by [0012](0012-cloudflare-cron-starts-the-hourly-ingest.md)
- Date: 2026-12-18

## Context

[0009](0009-cloudflare-cron-backup-trigger.md) added a Cloudflare cron at :47 that starts the ingest when nothing ran in the last 50 minutes. On 2026-12-17 and 18 GitHub ran only 4 of about 22 hourly slots, with gaps of 4 to 7 hours. With a single check at :47, a missed slot waits up to 30 minutes for the backup, and the owner found that too slow.

## Decision

The cron runs `*/10 * * * *`. Each time it starts `ingest.yml` with `workflow_dispatch` only when the newest run is finished and started 70 minutes ago or more. The rest of 0009 (token, skip while a run is queued or running, GitHub's schedule as the main trigger) stays.

## Options considered

- Keep :47 with 50 minutes: one API call an hour, but up to 30 minutes late.
- Every 10 minutes with 50 minutes: catches up sooner, but would often start a run just before GitHub's own :17 slot, doubling runs whenever GitHub is on time.
- Drop GitHub's schedule and let Cloudflare run the ingest hourly on its own: simplest timing, but the pipeline would stop entirely whenever the token expires.

## Consequences

- Runs are at most about 80 minutes apart (70 plus one check interval), well inside the roughly three hours Spotify's 50-play window covers.
- When GitHub's slot is more than about 10 minutes late, the backup and the late slot can both run; that is harmless (duplicate plays are skipped, the `concurrency` group queues the second run).
- Six GitHub API calls an hour, far below the rate limit.
