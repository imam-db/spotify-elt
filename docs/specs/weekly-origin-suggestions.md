# Spec: weekly pull request with origin suggestions

Status: Built, 2026-12-19 (#39; started from Cloudflare since #40). Builds on [ADR 0011](../adr/0011-artist-origin-from-a-seed.md) and the `--musicbrainz` option of `pipeline/suggest_origins.py` (#31).

## Goal

New artists show up as "Not yet known" on the site until the owner gives them an origin in `dbt_spotify/seeds/artist_origin.csv`. Today that means remembering to run `suggest_origins --musicbrainz --append` on a laptop. A weekly job does the running; the owner only reviews a pull request. The owner still decides every `origin` (ADR 0011): the job never fills it.

## Design

### Workflow `.github/workflows/origins.yml`

- Triggers: `workflow_dispatch`, from the site's Worker on Mondays at 01:37 UTC (08:37 WIB; cron `37 1 * * MON`, by name because 1 is Sunday to Cloudflare) or by hand, and `schedule` at 04:37 UTC as a fallback. GitHub's schedule ran only a fraction of its hourly slots on 2026-12-18 and 19 (ADR 0012), so it cannot be the main trigger even for a weekly job (changed in #40). When both run, the second finds the pull request open, or nothing new, and stops.
- Permissions: `contents: write`, `pull-requests: write`.
- Steps:
  1. If an open pull request from the branch `bot/origin-suggestions` exists, stop: the owner has not finished last week's, and their edits on that branch must not be overwritten.
  2. Run `python -m pipeline.suggest_origins --musicbrainz --append --report origin-report.md`.
  3. If the seed did not change, stop: nothing new.
  4. Commit the seed to `bot/origin-suggestions` (recreated from `main`), push, and open a pull request whose body is the report.
  5. Add a CHANGELOG entry with the pull request's number and push it to the same branch, so the PR follows the rule that every commit updates the CHANGELOG.
  6. If GitHub refuses to open the pull request (the repo setting below is off), write a compare link to the job summary and fail the run, so the owner gets a notification and can open it by hand.

### `--report PATH`

A new option of `suggest_origins`: writes a Markdown table of the artists without an origin, most played first, with plays, ISRC prefixes, the default guess and the MusicBrainz suggestion, and the steps for the owner (fill `origin`, correct name-only matches, merge).

### `pipeline/origin_pr.py`

`python -m pipeline.origin_pr changelog --pr N --new X --found Y` adds a row to the CHANGELOG table and a section at the top, the same format the owner's own entries use.

### Repo setting

"Allow GitHub Actions to create and approve pull requests" (Settings → Actions → General → Workflow permissions) must be on. The owner turns it on; the workflow does not need any other secret.

### CI on the bot's pull request

A pull request opened with the workflow's `GITHUB_TOKEN` does not start other workflows, so `ci.yml` does not run on it at first. It runs once the owner pushes their review (filling `origin`) to the branch, which they have to do before merging anyway.

## Tests

- `tests/test_origin_pr.py`: the report lists artists in order with their suggestions; an empty list gives no report; the CHANGELOG entry lands under the table header and above the first section.
- The workflow itself is checked by a `workflow_dispatch` run after merging.

## Done when

- [x] `--report` and `pipeline/origin_pr.py` with tests.
- [x] `origins.yml` merged.
- [x] The owner has turned on the repo setting, and a run by hand either opens a pull request or reports that nothing is new (2026-12-22: opened #41).
