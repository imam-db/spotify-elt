# 0009. A Cloudflare cron backs up GitHub's hourly schedule

- Status: Accepted; schedule superseded by 0010, main trigger superseded by [0012](0012-cloudflare-cron-starts-the-hourly-ingest.md)
- Date: 2026-12-17

## Context

The ingest workflow runs on GitHub's `schedule` event (`17 * * * *`). GitHub runs scheduled workflows on a best-effort basis: on 2026-12-17 the first scheduled run started at 14:23 UTC, six minutes late, and the 15:17 slot had still not run at 15:35. Spotify keeps only the last 50 plays (see [0004](0004-duckdb-and-github-actions.md)), so a few skipped hours in a row during heavy listening lose plays for good.

## Decision

The Worker that already serves the site (`site/_worker.js`, [0006](0006-static-dashboard-on-cloudflare.md)) gets a `scheduled` handler on the cron `47 * * * *`, thirty minutes after the GitHub slot. It reads the newest run of `ingest.yml` from the GitHub API and calls `workflow_dispatch` on `main` only when that run is finished and started 50 minutes ago or more. A queued or running run means nothing to do.

It authenticates with a Worker secret, `GH_DISPATCH_TOKEN`: a fine-grained token limited to `imam-db/spotify-elt` with "Actions: read and write". Without the secret the handler logs and does nothing. GitHub's own schedule stays as the main trigger.

## Options considered

- Rely on GitHub's schedule alone: no extra moving part, but a skipped slot cannot be noticed or made up.
- Move the trigger entirely to Cloudflare and drop `schedule`: one trigger only, but then the pipeline depends on a token and on Cloudflare even when GitHub works fine.
- A separate Worker just for the cron: cleaner split, but one more project to deploy and watch for about thirty lines of code.
- A cron on the laptop: not running when the laptop is off.

## Consequences

- A skipped or very late GitHub slot is made up within about 30 minutes, so at most about one hour passes between runs.
- Duplicate runs stay harmless: the merge skips plays already stored, and the workflow's `concurrency` group queues a second run instead of running two at once.
- The token must be renewed when it expires; when it does, the handler logs `401` and GitHub's schedule carries on alone.
- The Worker's logs (Workers Observability) show each decision, starting with `backup cron:`.
