# Spec: local vs abroad, the time machine, and the data kitchen

Status: Built, 2026-12-18 (phases 1–5: #25, #26, #27, #29). Builds on the [listening stats spec](listening-stats.md) and ADRs [0006](../adr/0006-static-dashboard-on-cloudflare.md), [0009](../adr/0009-cloudflare-cron-backup-trigger.md), [0010](../adr/0010-backup-cron-every-ten-minutes.md) and [0011](../adr/0011-artist-origin-from-a-seed.md).

## Goal

Three views that Last.fm's reports do not have, each answering a question about this one listener or this one pipeline:

1. **Local vs abroad:** how much of what I play is Indonesian music, and which local artists carry it.
2. **Time machine:** how old the music I play is, and when I drift back to older songs.
3. **Data kitchen:** how the pipeline itself is doing: runs that GitHub skipped and the backup made up, how fresh the data is, and the tests behind every number.

They use the data already in `data/raw/`, plus a small seed kept by hand and GitHub's public API. No new paid or keyed source. The look follows the current site and the agreed design; it does not borrow Last.fm's.

Out of scope: genres and tags (Spotify no longer gives them to new apps reliably), artist maps, comparisons with other listeners.

## What the data allows (checked 2026-12-18 on 115 plays)

- `isrc` is on 113 of 115 plays. Its first two letters name the country of the **registrant**, not of the artist, and that misleads for Indonesian music. Anggun, Mahalini, Dewa 19, Tarrarin and Monita Tahalea come as `FR` (their distributor is French), Skastra and Donne Maula as `DG`, Rio Clappy as `AE`, and others carry the distributor ranges `QM`, `QZ`, `QT`. Only 66 plays (57%) start with `ID`, though most of the rest are Indonesian too. One code is lower case (`us`).
- `album_release_date` has day precision on 109 plays and year only (`YYYY`) on 6. The oldest is 1983. It is the release date of the **album the play came from**, so a 2021 remaster of a 1991 song counts as 2021.
- `popularity` is present but not used here.

## 1. Local vs abroad

### Origin of an artist

ISRC alone would undercount local music badly (see above), so origin comes from a seed kept by hand, with ISRC only as the default guess ([ADR 0011](../adr/0011-artist-origin-from-a-seed.md)).

`dbt_spotify/seeds/artist_origin.csv`:

| Column | Meaning |
| --- | --- |
| `artist_id` | Spotify artist id, the key |
| `artist_name` | For the person editing the file; not joined on |
| `origin` | `ID` for Indonesian, `XX` for any other country (ISO 3166-1 alpha-2), or `unknown` |
| `note` | Optional, e.g. "Malaysian; sings in Malay" |

Rule, per play, on the **primary artist** (the first one in `artists`):

1. The seed has the artist → its `origin`, source `seed`.
2. Otherwise the ISRC starts with `ID` (case ignored) → `ID`, source `isrc`.
3. Otherwise `unknown`, source `none`. A non-`ID` ISRC is **not** taken as foreign, since distributors abroad register many local releases.

The site shows three groups, Indonesian, abroad (every other country) and not yet known, and always shows the third one with its share. It never folds unknown into abroad.

### Keeping the seed current: `pipeline/suggest_origins.py`

Lists artists that are not in the seed, most played first, with play count, ISRC prefixes seen and the default guess. `--append` adds them to the seed with `origin` empty, for the owner to fill. An empty `origin` means "not decided yet": the play falls through to the ISRC rule. The script never writes a country by itself.

`--musicbrainz` (added after phase 5, #31) also asks MusicBrainz for each listed artist's country: by ISRC first, where the recording's credited artist must carry our artist's name, then by an exact-name search that must have a single top hit. The country, or the ISO code of the artist's area, goes into `note` as a suggestion; a match by name only says "check", because another artist can share the name (the Indonesian band Alexa matched a Korean singer). The client sends a User-Agent naming the repo, waits 1.1 s between calls and retries a 503 with back-off. Since #44 an exact lookup by Spotify artist ID, on Wikidata and MusicBrainz, comes before both ([spec](weekly-origin-suggestions.md)).

### Models

- `int_artist_origin` (table): one row per artist that has a play, with `origin`, `origin_group` (`local`, `abroad`, `unknown`) and `origin_source`. Tests: unique `artist_id`; `origin_group` in the three values; `origin` matches `^[A-Z]{2}$` or is `unknown`.
- `origin_by_period` (mart): per `period_key` of `top_by_period` (7d, 30d, 90d, 365d, all and each year) and `origin_group`: plays, minutes, artists, share of plays. Shares in a period sum to 1 (test).
- `origin_monthly` (mart): the same per local month, for a line of the local share over time.
- `top_local_artists` (mart): top 10 `local` artists per period, ranked like `top_by_period`.

Coverage check: a dbt test with `severity: warn` when `unknown` is above 10% of plays in the `all` period, so the job stays green but the gap shows up in the logs.

## 2. Time machine

### Columns on `int_plays`

- `album_release_year` (integer): the first four characters of `album_release_date`; null when it does not parse.
- `release_precision`: `day`, `month` or `year`, from the length of the string.
- `music_age_years` (integer): `played_year - album_release_year`; null with the year. Never negative: a play of a pre-release single dated next year is clamped to 0 (test: `>= 0`).
- `release_decade` (integer): `album_release_year // 10 * 10`.
- `album_release_day` (date): the earliest day the release can be (1 January for a year, the 1st for a month), used for "new music".
- `is_reissue` (boolean): the track or album name contains "Remaster", "Deluxe" or "Anniversary", or "Live" as a release marker: "(Live", "- Live", "Live at/in/from" (case ignored). A bare "live" would also catch an album named "Live to Love". Shown as a note; ages are not corrected, because the original year is not in the data.
- Release years before 1900 (placeholders like `0000`) count as unknown.

### Marts

- `age_by_period`: per period, median and mean `music_age_years` (median is the headline: a few old songs move the mean a lot), share of plays from the last 12 months ("new music"), the oldest track played (ties by plays, then latest play), and the reissue share.
- `decades_by_period`: plays and share per `release_decade` per period.
- `age_monthly`: median age per local month, with the plays it is based on. Months under 10 plays get `low_sample = true`, and the site draws them hollow.

## 3. Data kitchen

### Telling the triggers apart

`ingest.yml` gets `run-name: "ingest (${{ inputs.trigger || github.event_name }})"` and an optional `workflow_dispatch` input `trigger`. The backup Worker sends `trigger: backup`; a run started by hand shows `workflow_dispatch`, and GitHub's own `schedule`. GitHub's API returns that as `display_title`.

### Runs: read live in the browser

The page reads `https://api.github.com/repos/imam-db/spotify-elt/actions/workflows/ingest.yml/runs?per_page=100&created=>=…` from the visitor's browser, for the last 8 days, in at most two pages: with backup and manual runs a week can pass 100 runs. The repo is public, so no token is needed. The limit of 60 calls an hour per visitor IP is plenty for two calls per page view. Nothing about runs is committed, so a run with no new plays still makes no commit and no deploy.

From the runs the page shows, for the last 7 days:

- **Slots:** every hour at :17 UTC is a slot, and a run fills the slot of the hour it started in (from :17 to the next :17). A slot is *on time* when a `schedule` run filled it (since [ADR 0012](../adr/0012-cloudflare-cron-starts-the-hourly-ingest.md) also a `cloudflare` run, the Worker's hourly cron), *made up* when only a `backup` or manual run did, *failed* when only failed runs started in it, and *missed* otherwise. Shown as a strip of 168 small cells, one per hour, with a table view. (The first draft said "within 70 minutes after it"; that let one run fill two slots, so phase 5 changed it.)
- **Counts:** runs by trigger, failures, and the longest gap between two successful runs.
- **Freshness:** time since the last successful run and since the last play (`overview.json`), in the visitor's clock.

When the API call fails or hits the limit, the section says so and keeps the rest of the page.

### Build facts: `site/data/pipeline.json`

`export_stats.py` also writes `pipeline.json` from dbt's `target/manifest.json` and `target/run_results.json` after `dbt build`:

- models by layer (staging, intermediate, marts), tests, sources and seeds;
- the result of the last build: passed, warned, failed, by test;
- the source freshness rule for `recently_played`.

It holds no timings and no wall-clock times, so the file changes only when models or test results change, and it keeps the "rewrite only on change" rule of the export. When `target/` is missing, `pipeline.json` is left as it is.

### Page: `/pipeline`

One page, linked from the footer and the overview's "how this works" line:

1. The flow, as a plain diagram: Spotify API → GitHub Actions (hourly, plus the Cloudflare backup) → raw JSON Lines in git → dbt on DuckDB → JSON export → Cloudflare.
2. The slot strip and counts.
3. Freshness.
4. Build facts: counts and the test results, each test name linking to its YAML on GitHub.

## Where the views appear

- **Overview:** two figures under the totals that follow the period tabs: *local share* (with the unknown share beside it) and *median music age*.
- **Year page:** a "Local vs abroad" section (shares, local share per month, top local artists) and a "Time machine" section (decades as bars, median age per month, the oldest track).
- **Pipeline page:** new, as above.

Charts follow the existing bar chart and tooltip helpers in `js/common.js`, with a "Show as table" view for each. Colours follow the site's palette; local and abroad must also differ by label, not only by colour.

## Exports

- `overview.json`: per period, `origin` (`local`, `abroad`, `unknown` shares) and `age` (median, share of new music).
- `years/YYYY.json`: `origin` (shares, monthly series, top local artists) and `time_machine` (decades, monthly medians, oldest track, reissue share).
- `pipeline.json`: as above.

`SCHEMA_VERSION` goes to 2. The site keeps working when these keys are missing, so it can deploy before the data does.

## Tests

- dbt: the tests named above, plus `accepted_values` on `origin_group` and `release_precision`, and `not_null` on `release_decade` where `album_release_year` is not null.
- dbt unit test `origin_rules` on `int_artist_origin`: the three rules (seed wins over ISRC, `ID` ISRC, anything else unknown), lower-case `id`, a missing ISRC, an artist with both `FR` and `ID` ISRCs, and an artist in the seed with an empty origin.
- dbt unit test `release_dates` on `int_plays`: year, month and day precision, a placeholder year, a missing date, a release after the play, remaster, deluxe and live markers, and "Live to Love".
- `tests/test_export_stats.py`: shares sum to 1; the year-only release date; a remaster gets `is_reissue`; `pipeline.json` is byte-identical across two exports of the same build.
- `tests/test_suggest_origins.py`: ordering by plays, `--append` keeps existing rows and adds new ones with an empty origin.
- Site: the slot logic as a pure function checked on a fixed list of runs (on time, made up, missed, a failed run, a gap across midnight).

## Phases

1. **Origin:** seed, `suggest_origins.py`, `int_artist_origin` and the origin marts, export (#25). The owner fills the seed for the current artists.
2. **Time machine:** the `int_plays` columns and the age marts, export (#26).
3. **Pipeline facts:** `run-name` and the Worker input, `pipeline.json` (#27).
4. **Design:** add the three views to the design canvas and agree them (done 2026-12-18).
5. **Site:** overview figures, year sections, `/pipeline` (#29). The slot rules are pure functions in `site/js/slots.js`, tested by `tests/site/slots.test.cjs`.

## Done when

- [ ] `unknown` is under 10% of all plays after the owner fills the seed.
- [x] Overview and year pages show the local share and music age for every period, each with a table view.
- [x] `/pipeline` shows the 7-day slot strip from live runs, and backup runs are labelled as such.
- [ ] `pipeline.json` does not change between two hourly runs that add no plays.
- [ ] CI green; ruff and pytest pass; README and CHANGELOG updated.
