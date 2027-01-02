# Changelog

Notable changes to spotify-elt, newest first.

| Date | PR / commit | Change | Spec / ADR |
| --- | --- | --- | --- |
| 2027-01-02 | [#52](https://github.com/imam-db/spotify-elt/pull/52) | Docs: the listening sessions are live and run smoothly on the owner's phone | [Spec](docs/specs/listening-sessions.md) |
| 2027-01-02 | [#51](https://github.com/imam-db/spotify-elt/pull/51) | New page `/sessions`: the listening sessions of the last 30 days on one long cassette tape, with the dbt models `int_session_plays` and `listening_sessions` and the export `sessions.json` behind it | [Spec](docs/specs/listening-sessions.md) |
| 2027-01-02 | [#51](https://github.com/imam-db/spotify-elt/pull/51) | Samples of a listening-sessions chart as cassette tape (a first one and three versions of it), with their spec; made-up data, not part of the site | [Spec](docs/specs/listening-sessions.md) |
| 2027-01-02 | [#50](https://github.com/imam-db/spotify-elt/pull/50) | Docs: README and architecture diagram match the pipeline again: 30 models, 116 data tests and 2 unit tests, Cloudflare cron as the trigger, and the record as the first picture | [Spec](docs/specs/duckdb-pipeline.md) |
| 2027-01-02 | [#49](https://github.com/imam-db/spotify-elt/pull/49) | Docs: the new look is done and runs smoothly on the owner's phone | [Spec](docs/specs/visual-style.md) |
| 2027-01-02 | [#48](https://github.com/imam-db/spotify-elt/pull/48) | New look for the whole site: the home page opens with the last 30 days as a lit vinyl record | [Spec](docs/specs/visual-style.md), [ADR 0014](docs/adr/0014-a-lit-record-as-the-site-look.md) |
| 2027-01-02 | [#47](https://github.com/imam-db/spotify-elt/pull/47) | Listening clock: plays by hour on a 24-hour dial, on the overview and the year page | [Spec](docs/specs/listening-stats.md) |
| 2027-01-02 | [#46](https://github.com/imam-db/spotify-elt/pull/46) | Seed: `origin` filled by the owner for 16 more artists | [ADR 0011](docs/adr/0011-artist-origin-from-a-seed.md) |
| 2027-01-02 | [#45](https://github.com/imam-db/spotify-elt/pull/45) | Seed: 62 new artists; `origin` filled for 46 found by Spotify artist ID | [ADR 0011](docs/adr/0011-artist-origin-from-a-seed.md) |
| 2026-12-31 | — | Link preview picture on every page | — |
| 2026-12-30 | [#44](https://github.com/imam-db/spotify-elt/pull/44) | Origin suggestions by Spotify artist ID, from Wikidata and MusicBrainz; `origin` filled for 36 more artists | [Spec](docs/specs/weekly-origin-suggestions.md), [ADR 0011](docs/adr/0011-artist-origin-from-a-seed.md) |
| 2026-12-28 | [#43](https://github.com/imam-db/spotify-elt/pull/43) | Seed: 107 artists without an origin from the weekly job, 56 with a MusicBrainz suggestion; `origin` filled for 28, 79 left undecided | [ADR 0011](docs/adr/0011-artist-origin-from-a-seed.md) |
| 2026-12-22 | [#42](https://github.com/imam-db/spotify-elt/pull/42) | The weekly origins job runs on Mondays, not Sundays | [Spec](docs/specs/weekly-origin-suggestions.md) |
| 2026-12-22 | [#41](https://github.com/imam-db/spotify-elt/pull/41) | Seed: 113 artists without an origin from the weekly job, 74 with a MusicBrainz suggestion; `origin` filled for 104 after review, 9 left undecided | [ADR 0011](docs/adr/0011-artist-origin-from-a-seed.md) |
| 2026-12-19 | [#40](https://github.com/imam-db/spotify-elt/pull/40) | The Worker starts the weekly origins job on Mondays; GitHub's schedule for it becomes a fallback three hours later | [Spec](docs/specs/weekly-origin-suggestions.md), [ADR 0012](docs/adr/0012-cloudflare-cron-starts-the-hourly-ingest.md) |
| 2026-12-19 | [#39](https://github.com/imam-db/spotify-elt/pull/39) | Weekly workflow that opens a pull request with origin suggestions for new artists | [Spec](docs/specs/weekly-origin-suggestions.md), [ADR 0011](docs/adr/0011-artist-origin-from-a-seed.md) |
| 2026-12-19 | [#38](https://github.com/imam-db/spotify-elt/pull/38) | The hourly trigger skips only for a run from the last 5 minutes, not 30, so the backup cannot keep it from ever running | [ADR 0013](docs/adr/0013-hourly-trigger-five-minute-gap.md) |
| 2026-12-19 | [#37](https://github.com/imam-db/spotify-elt/pull/37) | The Worker's cron starts the ingest at :17 every hour; GitHub's schedule drops to a three-hourly fallback | [ADR 0012](docs/adr/0012-cloudflare-cron-starts-the-hourly-ingest.md) |
| 2026-12-19 | [#36](https://github.com/imam-db/spotify-elt/pull/36) | Seed: `ID` for the last 17 artists without an origin; every played artist now has one | [ADR 0011](docs/adr/0011-artist-origin-from-a-seed.md) |
| 2026-12-19 | [#35](https://github.com/imam-db/spotify-elt/pull/35) | Seed: Of Monsters and Men `IS` | [ADR 0011](docs/adr/0011-artist-origin-from-a-seed.md) |
| 2026-12-19 | [#34](https://github.com/imam-db/spotify-elt/pull/34) | Seed: origin for the last seven unknown artists, looked up by the owner; no plays left as unknown | [ADR 0011](docs/adr/0011-artist-origin-from-a-seed.md) |
| 2026-12-19 | [#33](https://github.com/imam-db/spotify-elt/pull/33) | MusicBrainz client retries dropped connections; seed origin `ID` for 6 artists whose lookup failed before | [ADR 0011](docs/adr/0011-artist-origin-from-a-seed.md) |
| 2026-12-19 | [#32](https://github.com/imam-db/spotify-elt/pull/32) | Seed: MusicBrainz suggestions in `note` for 27 artists; `origin` filled from 26 of them after review (not Alexa) | [ADR 0011](docs/adr/0011-artist-origin-from-a-seed.md) |
| 2026-12-19 | [#31](https://github.com/imam-db/spotify-elt/pull/31) | `suggest_origins --musicbrainz`: country suggestions from MusicBrainz, written into the seed's `note`, never `origin` | [Spec](docs/specs/listening-angles.md), [ADR 0011](docs/adr/0011-artist-origin-from-a-seed.md) |
| 2026-12-19 | [#30](https://github.com/imam-db/spotify-elt/pull/30) | Seed: origins for twelve new rock and emo artists; unknown back under 10% | [ADR 0011](docs/adr/0011-artist-origin-from-a-seed.md) |
| 2026-12-18 | [#29](https://github.com/imam-db/spotify-elt/pull/29) | Site: local share and music age on the overview, "Local vs abroad" and "Time machine" on the year page, and a new `/pipeline` page with the hourly runs of the last week and the dbt tests | [Spec](docs/specs/listening-angles.md) |
| 2026-12-18 | [#28](https://github.com/imam-db/spotify-elt/pull/28) | Seed: origins for five new artists; unknown back under 10% | [ADR 0011](docs/adr/0011-artist-origin-from-a-seed.md) |
| 2026-12-18 | [#27](https://github.com/imam-db/spotify-elt/pull/27) | Pipeline facts: runs labelled by trigger, `pipeline.json` with dbt models and test results | [Spec](docs/specs/listening-angles.md) |
| 2026-12-18 | [#26](https://github.com/imam-db/spotify-elt/pull/26) | Time machine: release year and music age per play, age and decade marts, export | [Spec](docs/specs/listening-angles.md) |
| 2026-12-18 | [#25](https://github.com/imam-db/spotify-elt/pull/25) | Artist origin: seed kept by hand, suggestions script, origin marts and export (local vs abroad, phase 1) | [Spec](docs/specs/listening-angles.md), [ADR 0011](docs/adr/0011-artist-origin-from-a-seed.md) |
| 2026-12-18 | [#24](https://github.com/imam-db/spotify-elt/pull/24) | Spec for three new views: local vs abroad, time machine, data kitchen | [Spec](docs/specs/listening-angles.md), [ADR 0011](docs/adr/0011-artist-origin-from-a-seed.md) |
| 2026-12-18 | [#23](https://github.com/imam-db/spotify-elt/pull/23) | The backup cron checks every 10 minutes instead of once an hour at :47 | [ADR 0010](docs/adr/0010-backup-cron-every-ten-minutes.md) |
| 2026-12-17 | [#22](https://github.com/imam-db/spotify-elt/pull/22) | A Cloudflare cron starts the ingest when GitHub skips its hourly slot | [ADR 0009](docs/adr/0009-cloudflare-cron-backup-trigger.md) |
| 2026-12-17 | [#21](https://github.com/imam-db/spotify-elt/pull/21) | Removes the unused `dashboard.json` and the export that wrote it | [Spec](docs/specs/listening-stats.md) |
| 2026-12-17 | [#20](https://github.com/imam-db/spotify-elt/pull/20) | Adds the stats site files that #19 left out (styles, scripts and four pages), which broke listening.vvizh.com for a few minutes | [Spec](docs/specs/listening-stats.md) |
| 2026-12-17 | [#19](https://github.com/imam-db/spotify-elt/pull/19) | listening.vvizh.com rebuilt as a Last.fm-style stats site to the agreed mock-ups: overview with period tabs, weekly charts, artist index and pages, year in review | [Spec](docs/specs/listening-stats.md) |
| 2026-12-17 | [#18](https://github.com/imam-db/spotify-elt/pull/18) | Stats marts (period rankings, weekly charts with movement, artist, streak, discovery and year models) on a new `int_plays`, and a stats export that writes one JSON file per page; the hourly job runs it | [Spec](docs/specs/listening-stats.md) |
| 2026-12-17 | [#17](https://github.com/imam-db/spotify-elt/pull/17) | Spec for Last.fm-style listening stats; importer for Spotify's Extended Streaming History that keeps only an allowlist of fields | [Spec](docs/specs/listening-stats.md), [ADR 0008](docs/adr/0008-extended-streaming-history-backfill.md) |
| 2026-12-17 | [#16](https://github.com/imam-db/spotify-elt/pull/16) | Dashboard follows Spotify's design guidelines: moves to `listening.vvizh.com` (old host redirects), shows the official Spotify logo, and links every artist and track name to Spotify | [ADR 0007](docs/adr/0007-listening-subdomain-and-spotify-attribution.md) |
| 2026-12-17 | [#15](https://github.com/imam-db/spotify-elt/pull/15) | Plays-per-day bars capped at 16 px, with a centred label under each day while there are few days of data | [Spec](docs/specs/dashboard.md) |
| 2026-12-17 | [#14](https://github.com/imam-db/spotify-elt/pull/14) | Canonical URL and link-preview tags on the dashboard; the Cloudflare GitHub app now has access to this repo, so Workers Builds receives pushes; `previews: {}` in `wrangler.jsonc`, which preview builds for pull requests require | [ADR 0006](docs/adr/0006-static-dashboard-on-cloudflare.md) |
| 2026-12-17 | [#13](https://github.com/imam-db/spotify-elt/pull/13) | Workers Builds connected to the repo (watch paths `site/**` and `wrangler.jsonc`), so new dashboard data deploys itself | [ADR 0006](docs/adr/0006-static-dashboard-on-cloudflare.md) |
| 2026-12-17 | [#12](https://github.com/imam-db/spotify-elt/pull/12) | `spotify.vvizh.com` as a custom domain in `wrangler.jsonc`; first deploy done by hand with `wrangler deploy` (empty state). Auto-deploy from GitHub is not connected yet | [ADR 0006](docs/adr/0006-static-dashboard-on-cloudflare.md) |
| 2026-12-17 | [#11](https://github.com/imam-db/spotify-elt/pull/11) | Dashboard for spotify.vvizh.com: two new marts, a JSON export run by the hourly job, and a build-free static site with SVG charts, deployed by Cloudflare Workers Builds | [Spec](docs/specs/dashboard.md), [ADR 0006](docs/adr/0006-static-dashboard-on-cloudflare.md) |
| 2026-12-17 | [#10](https://github.com/imam-db/spotify-elt/pull/10) | Architecture diagram for the DuckDB pipeline (Excalidraw source + SVG) in the README, replacing the text sketch | [ADR 0004](docs/adr/0004-duckdb-and-github-actions.md) |
| 2026-12-17 | [#9](https://github.com/imam-db/spotify-elt/pull/9) | Spotify API errors in extract show Spotify's own message instead of a bare HTTP status | — |
| 2026-12-17 | [#8](https://github.com/imam-db/spotify-elt/pull/8) | Replace Cloud Run, GCS and BigQuery with DuckDB + GitHub Actions; hourly ingest into NDJSON in the repo; dbt models ported and fixed; legacy GCS import; CI | [Spec](docs/specs/duckdb-pipeline.md), [ADR 0004](docs/adr/0004-duckdb-and-github-actions.md), [ADR 0005](docs/adr/0005-raw-ndjson-in-repo.md) |
| 2026-10-24 | [#7](https://github.com/imam-db/spotify-elt/pull/7) | Docs translated to English and updated to the Cloud Run setup | [ADR 0003](docs/adr/0003-english-only.md) |
| 2026-10-24 | [#6](https://github.com/imam-db/spotify-elt/pull/6) | Immutable raw landing in GCS behind a BigQuery external table | [ADR 0002](docs/adr/0002-cloud-run-and-external-table.md) |
| 2026-10-24 | [#5](https://github.com/imam-db/spotify-elt/pull/5) | GCP auth via Application Default Credentials, no key file | [ADR 0002](docs/adr/0002-cloud-run-and-external-table.md) |
| 2026-10-24 | [#4](https://github.com/imam-db/spotify-elt/pull/4) | Headless Spotify auth with a refresh token | [ADR 0002](docs/adr/0002-cloud-run-and-external-table.md) |
| 2026-10-24 | [#1](https://github.com/imam-db/spotify-elt/pull/1) | Single CLI entrypoint, cursor in GCS from max `played_at`, Prefect deployment removed | [ADR 0002](docs/adr/0002-cloud-run-and-external-table.md) |
| 2026-02-10 | `91d42cb` | Richer API fields, incremental cursor, dimension and fact models | [ADR 0001](docs/adr/0001-prefect-gcs-bigquery.md) |
| 2026-02-10 | `0b9e0ae` | First version: daily Prefect flow Spotify → GCS, dbt models for BigQuery | [ADR 0001](docs/adr/0001-prefect-gcs-bigquery.md) |

## 2027-01-02: listening sessions ([#51](https://github.com/imam-db/spotify-elt/pull/51))

### Added

- `int_session_plays` and `listening_sessions`: plays grouped into sessions, a new one after 30 minutes of silence (var `session_gap_minutes`), with two unit tests and 13 data tests. Measured on the real data: `played_at` is the end of a play, not its start.
- `sessions.json`: the sessions of the last 30 days and their plays.
- `/sessions`: every session on one cassette tape that a roll lays down as the reader scrolls. Each song answers with its links, a table holds the same sessions, and the page works without WebGL2 and with reduced motion.

### Changed

- The menu has a fifth link, Sessions; on a phone its links stand a little closer together to stay on one line.

## 2027-01-02: new look ([#48](https://github.com/imam-db/spotify-elt/pull/48))

### Added
- The home page opens with a vinyl record on yellow: one ring per day, one dot per song, amber for Indonesian artists and pale blue for artists from abroad. On wide screens the record takes nearly the full width. A lamp follows the pointer, a dot names its song on a card, and "Play the day" turns 24 hours into 26 seconds of music box.
- `record.json`: every play of the last 30 days with its minute, track and origin.
- `site/js/record.js` and `site/record.css`, with tests in `tests/site/record.test.cjs`; the Spotify logo in black for light pages.
- Albums without artwork are drawn as records with their rank on the label.
- The Archivo font files and their licence in `site/fonts/`, kept by browsers for a year (`site/_headers`), with a test that no page asks Google for a font.
- `tools/link-preview.html`, which draws the picture for shared links with the site's own record.
- ADR 0014 on the site's own look, its spec with four stages, and the approved sample in `tools/style-sample.html`.

### Changed
- The rest of the home page follows the record: local share, music age and rankings on blue, the weekly chart and the last songs on black. The four totals are one sentence below the record.
- The period buttons no longer scroll sideways on a phone; all five are in sight.
- The listening clock leaves the home page and stays there only as the fallback. The year page keeps it.
- `site/styles.css` is written again: one palette and one typeface (Archivo) for every page, as full-width yellow, blue and black blocks. The green on black and the three DM typefaces are gone.
- Charts, artists, artist, year, pipeline and 404 use the new look. The artist index is a festival poster: the more plays, the larger the name.
- Weekly chart on a phone: peak and weeks sit under the artist's name instead of squeezing it.
- Shared links show the record (`site/preview.png`) instead of a bar chart of hours. Like the old one, it is a still picture from real plays and names no song.
- Pages no longer call Google's font servers.

### Fixed
- Text in the bar charts shrank to a few pixels on a phone. The charts are now drawn at the width they are shown at.
- A release decade with less than half a percent of the plays showed as 0%; it now says <1%.

## 2027-01-02: listening clock ([#47](https://github.com/imam-db/spotify-elt/pull/47))

### Added
- "When I listen" on the overview: every play so far on a 24-hour clock, midnight on top, with the busiest hour in the accent colour and the half from 18:00 to 06:00 shaded. It stays hidden until the next hourly run writes the numbers.
- `hourly_plays` in `overview.json`: 24 counts in WIB, hour 0 first.
- `site/js/clock.js`, with tests for its sums and shapes in `tests/site/clock.test.cjs`.

### Changed
- The year page shows the same clock instead of its bar chart by hour.

## 2027-01-02: origins the owner knew ([#46](https://github.com/imam-db/spotify-elt/pull/46))

### Changed
- `dbt_spotify/seeds/artist_origin.csv`: `origin` filled for 16 artists, all Indonesian, from the owner's own answers. 43 stay empty.
- Plays by artists of unknown origin go from 8.2% to 5.2%.

## 2027-01-02: origins for 46 new artists ([#45](https://github.com/imam-db/spotify-elt/pull/45))

### Changed
- `dbt_spotify/seeds/artist_origin.csv`: 62 artists played since the last update are added. `origin` is filled for the 46 that Wikidata or MusicBrainz link to their Spotify artist ID (9 Indonesian, 37 from abroad), approved by the owner; the source is in `note`. The other 16 are empty, which makes 59 undecided in the whole seed.
- Plays by artists of unknown origin go from 18.9% to 8.2%, back under the 10% at which dbt warns.

## 2026-12-31: link preview picture

### Added
- `site/preview.png` (1200 × 630): the site title and my plays by hour of day, from the 2026 data. It is a still picture and does not follow the hourly data.
- `og:image` tags on the six pages, and `tests/site/preview.test.cjs` to check them.

### Changed
- `twitter:card` is `summary_large_image`, so shared links show the picture at full width.

## 2026-12-30: origins by Spotify artist ID ([#44](https://github.com/imam-db/spotify-elt/pull/44))

### Added
- `pipeline/wikidata.py`, and `by_spotify_ids` in `pipeline/musicbrainz.py`: look up an artist's country by Spotify artist ID, which cannot match another artist with the same name.

### Changed
- `suggest_origins --musicbrainz` asks by Spotify ID first and uses ISRC and name only for the rest. It suggests nothing when Wikidata and MusicBrainz disagree, and an exact match replaces a note that was matched by name only.
- The weekly pull request names the source of each suggestion.
- `dbt_spotify/seeds/artist_origin.csv`: `origin` filled for 36 artists found by Spotify ID (22 Indonesian, 14 from abroad), approved by the owner; the source is in `note`. 43 stay empty.

## 2026-12-28: weekly origin suggestions ([#43](https://github.com/imam-db/spotify-elt/pull/43))

### Changed
- `dbt_spotify/seeds/artist_origin.csv`: `.github/workflows/origins.yml` found 107 artists with plays and no origin and added the new ones; 56 got a MusicBrainz suggestion in `note`. `origin` is filled by the owner before merging.
- `origin` filled for 28 of them, 19 Indonesian and 9 from abroad, by a script the owner approved: only suggestions matched by ISRC (10), or by name with a country that agrees with the ISRC prefix (18). The other 79 stay empty: 28 name matches that disagree with the ISRC, and 51 without a suggestion.

## 2026-12-22: the origins job runs on Mondays ([#42](https://github.com/imam-db/spotify-elt/pull/42))

### Fixed
- `site/_worker.js` and `wrangler.jsonc`: the weekly cron is now `37 1 * * MON`. Cloudflare counts weekdays from 1 = Sunday, so `37 1 * * 1` from #40 ran on Sunday 2026-12-20. GitHub's fallback in `origins.yml` stays `37 4 * * 1`, where 1 is Monday.

### Added
- `tests/site/worker.test.mjs`: the crons in `wrangler.jsonc` match the Worker's, and weekdays are written by name.

### Changed
- Spec and roadmap: the repo setting is on, and a run by hand opened the first pull request (#41).

## 2026-12-22: weekly origin suggestions ([#41](https://github.com/imam-db/spotify-elt/pull/41))

### Changed
- `dbt_spotify/seeds/artist_origin.csv`: `.github/workflows/origins.yml` found 113 artists with plays and no origin and added the new ones; 74 got a MusicBrainz suggestion in `note`. `origin` was filled by the owner before merging.
- `origin` filled for 104 of them after review: 26 Indonesian, 78 from abroad. Aaron Rowe is `IE`, not the `US` MusicBrainz gives. Nine stay empty because their origin could not be confirmed: CLAUDIA, dearest, Julia Campbell, Leanys, noatress, Pandawa, Ronia, sriyam and violet. Unknown plays drop from 35% to 2%.

## 2026-12-19: Cloudflare starts the weekly origins job ([#40](https://github.com/imam-db/spotify-elt/pull/40))

### Changed
- `site/_worker.js` and `wrangler.jsonc`: a third cron, `37 1 * * 1`, dispatches `origins.yml` on Mondays at 08:37 WIB. GitHub's own schedule skipped most hourly slots in the days before (ADR 0012), so a weekly cron on GitHub alone could go weeks without running.
- `origins.yml`: its `schedule` moves to `37 4 * * 1`, a fallback three hours after the Worker; after a Worker run it finds the pull request open, or nothing new, and stops.
- `tests/site/worker.test.mjs`: which workflow each cron starts.

## 2026-12-19: weekly origin suggestions ([#39](https://github.com/imam-db/spotify-elt/pull/39))

### Added
- `.github/workflows/origins.yml`: every Monday at 01:37 UTC (and by hand), runs `suggest_origins --musicbrainz --append` and, when the seed changed, opens a pull request from `bot/origin-suggestions` with a table of the artists and their MusicBrainz suggestions, plus a CHANGELOG entry. It skips the week while last week's pull request is still open. `origin` stays for the owner (ADR 0011).
- `suggest_origins --report PATH` writes that table as Markdown, and the job's outputs `artists` and `found`.
- `pipeline/origin_pr.py`: the pull request body and the CHANGELOG entry, with `tests/test_origin_pr.py`.
- Spec `docs/specs/weekly-origin-suggestions.md` and a roadmap row.

## 2026-12-19: the hourly trigger's gap ([#38](https://github.com/imam-db/spotify-elt/pull/38))

### Fixed
- `site/_worker.js`: the :17 cron from #37 skipped the hour when any run had started in the last 30 minutes. A backup run always lands at :00 to :10 once an hour is missed, so the hourly cron would have skipped every hour and the backup would have kept running every 70 to 80 minutes. The gap is now 5 minutes (ADR 0013), with tests for a backup run at :50 and at :10.

## 2026-12-19: Cloudflare starts the hourly ingest ([#37](https://github.com/imam-db/spotify-elt/pull/37))

### Changed
- `site/_worker.js` and `wrangler.jsonc`: a new cron at `17 * * * *` starts `ingest.yml` with `trigger: cloudflare`, unless a run is queued, running or started in the last 30 minutes. The 10-minute backup with its 70-minute threshold stays (ADR 0010).
- `ingest.yml`: GitHub's schedule moves from every hour to `47 */3 * * *`, a fallback that does not need the Worker's token.
- `/pipeline`: runs from the Worker's hourly cron count as on time, next to GitHub's schedule; the runs list now reads up to three pages for its 8 days.

### Added
- ADR 0012, with the numbers behind it: in the day before, 15 runs came from the backup and 4 from GitHub's schedule.
- `tests/site/worker.test.mjs` for when the Worker starts a run, and a slot test for `cloudflare` runs; CI runs both kinds of site test.

## 2026-12-19: origin for every played artist ([#36](https://github.com/imam-db/spotify-elt/pull/36))

### Changed
- `dbt_spotify/seeds/artist_origin.csv`: the owner confirmed the last 17 artists without an origin as Indonesian (Padi, Dewa, Gigi, Andra & The Backbone, Al-Ghazali, Dipha Barus and others). All carried an ID ISRC, so the site's shares do not move; `origin_source` is now the seed instead of the ISRC rule. `suggest_origins` lists no artists.

## 2026-12-19: Of Monsters and Men ([#35](https://github.com/imam-db/spotify-elt/pull/35))

### Changed
- `dbt_spotify/seeds/artist_origin.csv`: Of Monsters and Men, first played after #34, is `IS` (Iceland); their ISRC is registered in the US, so the default rule left them unknown. No plays are unknown again.

## 2026-12-19: origin for the last unknown artists ([#34](https://github.com/imam-db/spotify-elt/pull/34))

### Changed
- `dbt_spotify/seeds/artist_origin.csv`: the owner looked up the seven artists that were still unknown or wrongly matched. `ID`: Alexa (MusicBrainz had matched the Korean singer AleXa), Rnjb Beats (ISRC from SG), Semora, Neo Funk Therapy, Juliette and Dina (ISRC from FR). `MY`: MISTER TWO FIVE. Locally no plays are left as unknown: local 95 (69%), abroad 42 (31%).

## 2026-12-19: MusicBrainz retry ([#33](https://github.com/imam-db/spotify-elt/pull/33))

### Fixed
- `pipeline/musicbrainz.py`: a dropped connection is now retried with back-off, like a 503. In #32 eight lookups failed this way or on 503s.

### Changed
- `dbt_spotify/seeds/artist_origin.csv`: a rerun of the eight gave a suggestion in `note` for six (Iwan Fals via ISRC; Ari Lasso, Kla Project, Citra Scholastika, Marcello Tahitoe and Tompi by name, all `ID`). After review the owner filled `origin` with `ID` for all six; they were already counted as Indonesian through their ISRC, so the site's shares do not move. Andra & The Backbone and Semora have no match on MusicBrainz.

## 2026-12-19: MusicBrainz notes in the seed ([#32](https://github.com/imam-db/spotify-elt/pull/32))

### Changed
- `dbt_spotify/seeds/artist_origin.csv`: `suggest_origins --musicbrainz --append` wrote a suggestion into `note` for 27 of the 56 artists without an origin (3 by ISRC, 24 by name only). After review the owner filled `origin` from 26 of them (25 `ID`, Arkarna `GB`). Alexa stays empty: MusicBrainz matched the Korean singer AleXa, not the Indonesian band. Most of the 26 were already counted as Indonesian through their ID ISRC, so locally unknown plays fall from 8 to 7 (5.1%). Eight lookups failed on MusicBrainz errors and can be retried.

## 2026-12-19: country suggestions from MusicBrainz ([#31](https://github.com/imam-db/spotify-elt/pull/31))

### Added
- `pipeline/musicbrainz.py`: looks up an artist's country on MusicBrainz, by the ISRC of a played track first and then by an unambiguous exact name. One request every 1.1 s, a User-Agent naming the repo, and retries on 503.
- `suggest_origins --musicbrainz` shows the country in its own column (starred when matched by name only). With `--append`, the match goes into `note` of new rows and of existing rows with an empty origin and note; `origin` stays for the owner (ADR 0011).
- `tests/test_musicbrainz.py` on canned answers, and new cases in `tests/test_suggest_origins.py`.

### Changed
- `--append` keeps the seed's existing line ending, so it never mixes LF and CRLF (see #30).

A first real run found a country for 32 of the 56 artists without an origin. One was wrong: the Indonesian band Alexa matched a Korean singer by name, which is why name matches say "check".

## 2026-12-19: seed update ([#30](https://github.com/imam-db/spotify-elt/pull/30))

### Changed
- `artist_origin.csv`: Avenged Sevenfold, Gerard Way, Green Day, My Chemical Romance, Panic! At The Disco, Paramore, Pierce The Veil, Sleeping With Sirens, The Academy Is... and The All-American Rejects (US), Muse and Neck Deep (GB), confirmed by the owner. Overnight plays of these artists took unknown to 15% and raised the dbt warning; it is now 6%.

### Fixed
- The seed keeps one line ending throughout (CRLF in the Windows working copy). Rows added with LF next to CRLF rows made DuckDB's CSV sniffer fail and `dbt seed` stop.

## 2026-12-18: local vs abroad, time machine and data kitchen on the site ([#29](https://github.com/imam-db/spotify-elt/pull/29))

Phase 5 of the listening angles spec, built to the phase 4 mock-ups.

### Added
- Overview: two cards under the period tabs that follow the selected period: the Indonesian share (one bar split into Indonesian, abroad and not yet known, with a legend) and the median age of the music with the share of new music.
- Year page: "Local vs abroad" (shares, Indonesian share by month, top Indonesian artists) and "Time machine" (median age, oldest track, plays by release decade, median age by month with months under 10 dated plays outlined). Each chart has a table view.
- `/pipeline`: the flow from Spotify to this site; a strip of 168 hourly slots for the last 7 days (on time, made up by the backup or by hand, missed, failed), read live from GitHub's API in the visitor's browser; counts, the longest gap and freshness; the dbt build facts from `pipeline.json` with every test linked to its file.
- `site/js/slots.js`, the slot rules as pure functions, and `tests/site/slots.test.cjs`, run by CI with `node --test`.

### Changed
- A run fills one slot: the hour it started in, from :17 to the next :17. The spec's first rule, any run within 70 minutes after a slot, let one run fill two slots.
- The footer's "How it works" link on every page goes to `/pipeline` instead of the architecture SVG; the overview's intro links there too.
- `barChart` in `js/common.js` takes a value format, a table column name, outlined bars and a narrower width for half-width columns.

## 2026-12-18: seed update ([#28](https://github.com/imam-db/spotify-elt/pull/28))

### Changed
- `artist_origin.csv`: Norah Jones, Boney James and Dave Koz (US) and Jonas Wall (SE), confirmed by the owner; Semora added with an empty origin. The first run after #27 raised the dbt warning when these took unknown to 11% of plays; it is now 7%.

## 2026-12-18: pipeline facts, phase 3 ([#27](https://github.com/imam-db/spotify-elt/pull/27))

### Added
- `ingest.yml` has `run-name: ingest (<trigger>)` and an optional `workflow_dispatch` input `trigger`. Runs now read `ingest (schedule)`, `ingest (backup)` or `ingest (workflow_dispatch)`, which GitHub's API returns as `display_title`.
- `pipeline/pipeline_facts.py`: reads dbt's `manifest.json` and `run_results.json` and gives models per layer, data and unit tests, seeds, sources, each test's last status with a link to its file on GitHub, and the source freshness rule. No timings or timestamps, so the file only changes when the project or a result does.
- `export_stats` writes it as `site/data/pipeline.json` (`--dbt-target`, default `dbt_spotify/target`); without `target/` the file is left as it is. Tests in `tests/test_pipeline_facts.py`; CI checks the file parses.

### Changed
- The backup Worker sends `trigger: backup` with its `workflow_dispatch`.

### Fixed (before release)
- dbt on Windows writes backslashes in file paths, which broke the GitHub links; they are turned into slashes.

## 2026-12-18: time machine, phase 2 ([#26](https://github.com/imam-db/spotify-elt/pull/26))

### Added
- `int_plays` columns `album_release_date`, `album_release_year`, `release_precision`, `album_release_day`, `music_age_years`, `release_decade` and `is_reissue`, with the dbt unit test `release_dates` (8 cases).
- Marts `age_by_period` (median and mean age, new music and reissue shares, oldest track), `decades_by_period` and `age_monthly`, with tests and a singular test that decade shares sum to 1.
- Export: `overview.json` gets `age` per rolling period (median age, new music share); `years/YYYY.json` gets `time_machine` (ages, decades, monthly medians with `low_sample`, oldest track). Not shown on the site yet (phase 5).
- README model table lists the stats, origin and age models.

### Fixed (before release)
- DuckDB's `greatest()` skips nulls, so a play without a release year got age 0; the unit test caught it.
- "Live" alone flagged the album *Live to Love* as a reissue; it now has to be a release marker.

On the current 116 plays: median age 18 years, 9% new music, oldest track *Semesra Pesona* by Rafika Duri (1983), 32% from the 2020s and 28% from the 1990s.

## 2026-12-18: artist origin, phase 1 ([#25](https://github.com/imam-db/spotify-elt/pull/25))

### Added
- `dbt_spotify/seeds/artist_origin.csv`: the 83 artists played so far. The owner confirmed an origin for 28 of them whose ISRC does not start with `ID` (17 Indonesian, among them Anggun, Mahalini and Skastra; 11 from abroad). Six stay empty until checked. Result on 115 plays: 77% local, 17% abroad, 6% unknown.
- `pipeline/suggest_origins.py`: lists artists without an origin, most played first, with ISRC prefixes and the default guess; `--append` adds them to the seed with an empty origin. Tests in `tests/test_suggest_origins.py`.
- `int_artist_origin`: seed first, then an `ID` ISRC, else unknown, with the dbt unit test `origin_rules`.
- Marts `origin_by_period`, `origin_monthly` and `top_local_artists`, with tests; singular tests that the shares of a period sum to 1, and a warning when unknown passes 10% of all plays.
- Export: `overview.json` gets `origin` per rolling period; `years/YYYY.json` gets `origin` (groups, monthly plays per group, top local artists). `SCHEMA_VERSION` is 2. The site does not show these yet (phase 5).

### Changed
- `int_plays` carries `isrc`.
- The period scoping of `top_by_period` moved into the macro `scope_by_period`, shared with the new marts.
- The stats export test seeds dbt before building the models.

## 2026-12-18: spec for local vs abroad, time machine and data kitchen ([#24](https://github.com/imam-db/spotify-elt/pull/24))

### Added
- [docs/specs/listening-angles.md](docs/specs/listening-angles.md): the share of Indonesian music, the age of the music played, and a `/pipeline` page about the pipeline itself (skipped and made-up runs, freshness, dbt test results). Five phases, from the origin seed to the site.
- [ADR 0011](docs/adr/0011-artist-origin-from-a-seed.md): artist origin comes from a seed kept by hand, because the ISRC prefix names the registrant (`FR` for Anggun, Mahalini and Dewa 19) and would undercount local music.
- Roadmap row.

## 2026-12-18: backup cron every 10 minutes ([#23](https://github.com/imam-db/spotify-elt/pull/23))

### Changed
- The Worker cron runs `*/10 * * * *` instead of `47 * * * *`, and starts the ingest when no run started in the last 70 minutes (was 50). A skipped GitHub slot is now made up within about 10 minutes instead of 30, and runs are at most about 80 minutes apart.

## 2026-12-17: backup trigger for the hourly ingest ([#22](https://github.com/imam-db/spotify-elt/pull/22))

### Added
- `scheduled` handler in `site/_worker.js` with the cron `47 * * * *` in `wrangler.jsonc`. It starts `ingest.yml` with `workflow_dispatch` when the newest run is finished and is 50 minutes old or more, and does nothing while a run is queued or running. It reads the secret `GH_DISPATCH_TOKEN`; without it, it only logs.
- [ADR 0009](docs/adr/0009-cloudflare-cron-backup-trigger.md) and a note in the README on how to set the secret.

## 2026-12-17: drop dashboard.json ([#21](https://github.com/imam-db/spotify-elt/pull/21))

### Removed
- `site/data/dashboard.json`: no page has read it since the stats site (#19).
- `pipeline/export_site.py` and `tests/test_export_site.py`, together with their steps in the hourly job and in CI. The marts they read (`daily_listening`, `listening_patterns`, `artist_totals`, `track_popularity`) stay.

### Changed
- `export_stats.py` keeps its own `TIMEZONE`, `_iso_utc` and `_iso_day`, which it used to import from `export_site`.

## 2026-12-17: missing stats site files ([#20](https://github.com/imam-db/spotify-elt/pull/20))

### Fixed
- `site/styles.css`, `site/js/` and `chart.html`, `artists.html`, `artist.html` and `year.html` were never committed in #19. Its first commit was made after a failed lint step had skipped `git add`, and the second used `commit -a`, which leaves new files out. Production served the new `index.html` without its stylesheet and scripts until this fix.

## 2026-12-17: stats site ([#19](https://github.com/imam-db/spotify-elt/pull/19))

Phases 3 and 4 of the [listening stats spec](docs/specs/listening-stats.md).

### Added
- Pages `chart.html`, `artists.html`, `artist.html` and `year.html` next to a new `index.html`. They share `styles.css` and `js/common.js`, and each page has one small script under `site/js/`.
- Overview:
  - totals;
  - period tabs (7 days to all time; arrow keys work, and the choice is kept in `?period=`);
  - top five albums, then top artists and tracks with this week's movement and 12-week sparklines;
  - the current weekly chart, recent plays and the listening streak.
- Weekly chart pages with older/newer navigation, movement, peak and weeks on chart.
- Artist pages: rank, six stats, plays by month, top tracks and albums. An artist index lists every artist with a page.
- Year page: a one-sentence summary, the top artist, album and track, plays by hour and by month, and top artists and albums.

### Changed
- `site/app.js` (the one-page dashboard) is removed. `dashboard.json` is still exported, but no page reads it.
- `years/YYYY.json` holds its top lists under `top_artists`, `top_albums` and `top_tracks`. Before, they used the same keys as the counts and overwrote them, which showed "NaN artists".
- 404 page restyled.
- README: the site section, and `npx wrangler dev` for a local look with the production URLs.

## 2026-12-17: stats marts and split export ([#18](https://github.com/imam-db/spotify-elt/pull/18))

Phase 2 of the [listening stats spec](docs/specs/listening-stats.md), built on the hourly API plays while the Extended Streaming History export is on its way.

### Added
- Intermediate models (schema `intermediate`):
  - `int_plays`: one row per play, the single input for the stats marts. For now it holds API plays only; phase 1 adds history rows.
  - `int_play_items`: each play once per kind (artist, album, track).
  - `int_weekly_item_plays`: plays per ISO week per item, used for charts and sparklines.
- Stats marts in `marts/stats/`, with dbt tests:
  - `top_by_period`: top 50 per kind for `7d`, `30d`, `90d`, `365d`, `all` and each calendar year;
  - `weekly_charts` and `chart_movement`: top 20 per ISO week, with previous rank, weeks on chart, peak and `new` / `re-entry` / `up` / `down` / `same`;
  - `artist_stats`, `artist_monthly`, `listening_streaks`, `discoveries_monthly`, `year_summary`.
- `pipeline/export_stats.py`: writes `overview.json`, `recent.json`, `index.json`, `charts/YYYY-Www.json`, `artists/<id>.json` and `years/YYYY.json` under `site/data/`. A file is rewritten only when it changes, and stale page files are deleted. Six tests in `tests/test_export_stats.py`, which build the real dbt models on synthetic plays.

### Changed
- The hourly `ingest` job runs the stats export after the dashboard export and commits new files too (it checks `git status`, not `git diff`, so untracked pages are caught).
- CI runs `dbt deps` before pytest and exports the stats pages from the fixture build.
- The hourly schedule had not fired once since the workflow was added (only manual runs on 17 Dec). Merging this change to `ingest.yml` registers the schedule again.

## 2026-12-17: listening stats spec and full-history importer ([#17](https://github.com/imam-db/spotify-elt/pull/17))

### Added
- `docs/specs/listening-stats.md`: the plan for a Last.fm-style site in four phases (full history, stats marts and a split export, visual design, site).
- ADR 0008: how the Extended Streaming History is imported. It covers the field allowlist, the 30-second play rule, the cut-off at the first API play, and a track catalog for IDs and artwork.
- `pipeline/import_history.py`: reads `Streaming_History_Audio_*.json` and writes `data/raw/streaming_history/YYYY-MM.jsonl`. It drops private fields, episodes, audiobooks, local files and incognito streams, and its merge is idempotent on `(played_at, track_id)`. Six tests in `tests/test_import_history.py`.
- README section on requesting and importing the export.

## 2026-12-17: Spotify's design guidelines ([#16](https://github.com/imam-db/spotify-elt/pull/16))

### Added
- The full Spotify logo (official white RGB file, unmodified) in the header with "Listening data from" and an "Open Spotify" link.
- Spotify IDs in the export: `id` on top artists and tracks, `artist_id` on tracks. `track_popularity` gains an `artist_id` column.
- `site/_worker.js`: answers `301` from `spotify.vvizh.com` to the same path on `listening.vvizh.com`; kept out of the public files by `site/.assetsignore`.
- ADR 0007.

### Changed
- Host is `listening.vvizh.com`; `wrangler.jsonc` routes both host names to the Worker, with `run_worker_first`.
- Title and crumb no longer use the Spotify name ("What I listen to · vvizh.", "vvizh. / listening").
- Artist and track names in the tables, and each row of the top-artists chart, open the item on `open.spotify.com`.
- README, spec, roadmap and the architecture diagram name the new host.

## 2026-12-17: dashboard at spotify.vvizh.com ([#11](https://github.com/imam-db/spotify-elt/pull/11))

### Added

- Marts `daily_listening` (gap-free days, zero-play days included) and `artist_totals`, with 7 tests.
- `pipeline/export_site.py`: reads the marts and writes `site/data/dashboard.json` (totals, last 90 days, the weekday × hour grid, top 10 artists and tracks). Aggregates only, sorted keys, and no wall-clock time, so the file only changes when plays change. 6 tests.
- `site/`: plain HTML, CSS and JavaScript with SVG charts (plays per day, a weekday × hour heatmap, top artists), hover tooltips and a table view for each chart, in vvizh.com colours. Chart colours were checked with a palette validator against the card surface.
- An honest empty state: while no plays are stored, the committed JSON has zero plays and the page says so, with a link to the ingest runs.
- `wrangler.jsonc` for Cloudflare Workers static assets (`./site`).

### Changed

- `ingest` workflow: after `dbt build`, export the dashboard data and commit `site/data/` when it changed.
- `ci` workflow: export from the fixture database and check the JSON parses.
- README: dashboard link and how to run the site locally.

## 2026-12-17: DuckDB + GitHub Actions ([#8](https://github.com/imam-db/spotify-elt/pull/8))

### Added

- `pipeline/extract.py`: refresh-token exchange, `recently-played` after the cursor (following `next`), one flat row per play, merged into `data/raw/recently_played/YYYY-MM.jsonl` without duplicates. The cursor comes from the data; no state file.
- `pipeline/import_legacy.py`: imports JSONL downloaded from the Feb and Oct GCS layouts.
- `ingest` workflow (hourly: extract, commit data, `dbt build`, source freshness) and `ci` workflow (ruff, pytest, `dbt build` on fixtures).
- 18 unit tests and NDJSON fixtures for dbt.
- New fields: all artists, ISRC, album type and release date, play context (playlist/album/artist).
- dbt tests: fact → dimension relationships, hour range, accepted values, unique combinations in marts, source freshness.
- ADRs 0001–0005 (0001–0003 recorded from history), spec, roadmap, `CLAUDE.md`.

### Changed

- Warehouse from BigQuery to DuckDB (`dbt-duckdb`), scheduling from Cloud Scheduler + Cloud Run to GitHub Actions.
- Listening hour and day in local time (`timezone` var, default `Asia/Jakarta`) instead of UTC.
- Staging materialized as a table; schemas named `staging` and `marts`.
- `dim_dates` is a gap-free calendar.
- `dbt-core` pinned `<1.12`: its new dependency fails to build behind TLS-inspecting networks.
- Python pinned to 3.12 (`.python-version`, `requires-python <3.14`): dbt 1.11 does not run on Python 3.14, which uv picked on the CI runner.

### Fixed

- `dim_tracks` failed its `unique` test once a track was played at two popularity values; dimensions now keep the latest attributes per id.
- Clear error when Spotify rejects the refresh token (`invalid_grant`).

### Removed

- Prefect, GCS, BigQuery, Cloud Run setup and their scripts, tests and docs, including the architecture diagram of the old stack.
- Unused Spotify endpoints: audio features (closed to new apps since November 2024), top items, saved tracks, playlists, playback.
- `llms-full.txt` (a 4 MB copy of the Prefect docs).
