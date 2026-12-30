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

A new option of `suggest_origins`: writes a Markdown table of the artists without an origin, most played first, with plays, ISRC prefixes, the default guess and the suggested country with its source, and the steps for the owner (fill `origin`, correct name-only matches, merge).

### Lookup by Spotify artist ID (#44)

A name-only match can be another artist, and in #43 it was the only suggestion for half of the matched artists. Both Wikidata (property P1902) and MusicBrainz (its links to Spotify artist pages) store the Spotify artist ID, so `--musicbrainz` now starts there:

1. Wikidata, in one query: country of origin, else the country where the group was formed, else citizenship. Two countries on the level used means no answer.
2. MusicBrainz, 20 Spotify links per request. A failed batch or a Wikidata outage does not stop the run.
3. If both answer and disagree, there is no suggestion, and no fallback to a name search either.
4. Artists neither source links go through the earlier lookup, by ISRC and then by exact name.

The note reads `wikidata ID via spotify id: Q…` or `musicbrainz ID via spotify id: name (MBID)`. It replaces an older note only when that one was matched by name only. `origin` is still never written.

Checked on 2026-12-30 against the origins already in the seed: Wikidata agreed on 120 of 120, MusicBrainz on 42 of 42 in a sample of 60. The MusicBrainz figure is weaker evidence, because some of those origins came from MusicBrainz in the first place.

### `pipeline/origin_pr.py`

`python -m pipeline.origin_pr changelog --pr N --new X --found Y` adds a row to the CHANGELOG table and a section at the top, the same format the owner's own entries use.

### Repo setting

"Allow GitHub Actions to create and approve pull requests" (Settings → Actions → General → Workflow permissions) must be on. The owner turns it on; the workflow does not need any other secret.

### CI on the bot's pull request

A pull request opened with the workflow's `GITHUB_TOKEN` does not start other workflows, so `ci.yml` does not run on it at first. It runs once the owner pushes their review (filling `origin`) to the branch, which they have to do before merging anyway.

## Tests

- `tests/test_origin_pr.py`: the report lists artists in order with their suggestions; an empty list gives no report; the CHANGELOG entry lands under the table header and above the first section.
- `tests/test_wikidata.py`, `tests/test_musicbrainz.py`, `tests/test_suggest_origins.py`: lookups by Spotify ID, sources that disagree, one source failing, and which notes may be replaced.
- The workflow itself is checked by a `workflow_dispatch` run after merging.

## Done when

- [x] `--report` and `pipeline/origin_pr.py` with tests.
- [x] `origins.yml` merged.
- [x] The owner has turned on the repo setting, and a run by hand either opens a pull request or reports that nothing is new (2026-12-22: opened #41).
