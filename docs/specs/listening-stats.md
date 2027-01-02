# Spec: listening stats (a Last.fm-style listening.vvizh.com)

Status: Draft, 2026-12-17. Builds on the [dashboard spec](dashboard.md) and ADRs [0006](../adr/0006-static-dashboard-on-cloudflare.md), [0007](../adr/0007-listening-subdomain-and-spotify-attribution.md) and [0008](../adr/0008-extended-streaming-history-backfill.md).

## Goal

Turn the one-page dashboard into a small listening-stats site in the spirit of Last.fm profiles. It should give years of history, rankings by period, weekly charts that move, recent plays, a page per artist and a year in review. It stays a static site fed by JSON exports, with no server and no database to host. The visual bar is a page that a design-minded visitor would screenshot. It keeps the vvizh look; it does not copy Last.fm's or Spotify's.

Out of scope: accounts, other people's data, scrobbling from other services, playback controls, and recommendations.

## Phases

Each phase is one or more PRs, and each phase ships on its own.

1. **Full history** (ADR 0008): importer, catalog enrichment, staging that unions both sources.
2. **Stats marts and export:** the data the pages below need, as JSON.
3. **Visual design:** desktop and mobile mock-ups of the overview, artist page and year page, agreed before the site is rebuilt.
4. **Site:** build the pages to the agreed design.

## 1. Full history

**Request the export (manual).** On spotify.com, open Account, then Privacy settings, tick *Extended streaming history*, and request it. Spotify confirms by email and sends a link, usually within days and at most 30. Unzip it outside the repo.

### Importer: `pipeline/import_history.py`

- Input: a folder; it reads `Streaming_History_Audio_*.json` (a JSON array per file).
- Each row maps to `{played_at, track_id, ms_played, track_name, artist_name, album_name, reason_start, reason_end, shuffle, skipped}`:
  - `played_at` is `ts` normalised to `YYYY-MM-DDTHH:MM:SSZ`;
  - `track_id` is the last part of `spotify:track:<id>`.
- Rows are dropped when they have no `spotify_track_uri` (episodes, audiobooks, local files) or when `incognito_mode` is true. Every field outside the allowlist is dropped (ADR 0008).
- Output: `data/raw/streaming_history/YYYY-MM.jsonl`, sorted, LF line endings, keys sorted. The merge is idempotent on `(played_at, track_id)`.
- Command: `uv run python -m pipeline.import_history <folder>`. It prints the rows read, the rows kept, the rows dropped and why, and the rows added.

### Catalog: `pipeline/catalog.py`

- `data/raw/catalog/tracks.jsonl` holds one row per track: `{track_id, track_name, artists[{id,name}], album_id, album_name, album_type, album_release_date, duration_ms, image_url, fetched_at}`. The `image_url` is the about-300 px image from `album.images`.
- `uv run python -m pipeline.catalog fill`:
  - looks up every `track_id` in the raw files that is not yet in the catalog, using `GET /v1/tracks/{id}`;
  - makes at most about 3 requests a second and honours `Retry-After` on 429;
  - appends rows as it goes, so it can stop and resume;
  - records a 404 as `{track_id, missing: true}`, so it is not asked again.
- The hourly `extract` writes catalog rows from the responses it already has.

### dbt

- New source `streaming_history` and model `stg_spotify__streaming_history`. It sets `is_play = ms_played >= 30000` and joins the catalog for IDs.
- New model `int_plays`: the union of history plays before the first API play and all API plays (ADR 0008). It has one column set: `played_at`, `track_id`, `artist_id`, `album_id`, the names, `duration_ms`, `ms_played` (null for API rows) and `source`.
- `fct_listening_history` and the marts read `int_plays` instead of the API staging model.
- Tests:
  - `int_plays.played_at` is unique within each source;
  - there is no history row at or after the cut-off;
  - every `track_id` is in the catalog or marked missing;
  - `is_play` matches the threshold.

## 2. Stats marts and export

Periods are `7d`, `30d`, `90d`, `365d` and `all`. Each one ends at the latest play, not the current time, so exports stay deterministic (as in the dashboard spec).

Status: built in #18 on the API plays. `int_plays` was created here, ahead of phase 1, with the API branch only, so phase 1 only adds the history branch. Decisions made while building:

- `top_by_period` also has one period per local calendar year (`period = '2026'`, `period_type = 'year'`); the year pages read their top lists from it.
- Weeks are ISO weeks that start on Monday, in local time. Ties in every ranking are broken by minutes, then the latest play, then the ID, so ranks are stable.
- Movement compares with the calendar week before. An item that charted earlier but not last week is a `re-entry`.
- Three intermediate models sit under the marts: `int_plays`, `int_play_items` (each play once per kind) and `int_weekly_item_plays` (plays per week per item, also used for the 12-week sparklines).
- Artist pages carry `top_tracks` and `top_albums` (10 each) and a monthly series without gaps, starting from the artist's first month.
- The export reads the marts and the intermediate models. `recent.json` lists individual plays, which are public in the raw files already.

| Mart | Grain | Feeds |
| --- | --- | --- |
| `top_by_period` | period × kind (artist, album, track) × rank, top 50 | Overview rankings |
| `weekly_charts` | ISO week × kind × rank, top 20 | Weekly chart with movement |
| `chart_movement` | week × kind × item: rank, previous rank, weeks on chart, peak | ▲ / ▼ / NEW / RE-ENTRY |
| `artist_stats` | artist | Artist page header: plays, minutes, first and last play, peak week |
| `artist_monthly` | artist × month | Artist page timeline |
| `listening_streaks` | streak | Longest and current streak of days with plays |
| `discoveries_monthly` | month | New artists and tracks per month |
| `year_summary` | year | Year page: totals, top items, busiest day, hour profile |

The export is split by page, so each page fetches only what it shows:

- `data/record.json`: every play of the last 30 days, for the record on the home page ([visual style](visual-style.md)).
- `data/overview.json`: totals, plays per hour of day over all plays (#47), period rankings, recent plays, the current weekly chart, streaks.
- `data/recent.json`: the last 100 plays, each with its play time.
- `data/charts/YYYY-Www.json`: one weekly chart per file, each covering the 52 most recent weeks.
- `data/artists/<artist_id>.json`: one per artist with at least 5 plays.
- `data/years/YYYY.json`: one per year.
- `data/index.json`: lists of the weeks, artists and years that exist, used for navigation.

Every file is written only when its content changes, as `write()` does today. The export deletes files for items that dropped out, so the folder matches the marts.

## 3. Visual design

Status: mock-ups agreed on 17 December 2026 (a design canvas with the overview, an artist page and a year page on desktop, and the overview at 390 px, all drawn from the real export). The site follows them; the mobile artist and year pages use the same stacking as the mobile overview.

Mock-ups come first, for approval. The direction:

- **Album art as the visual anchor.** The overview opens with a grid of the period's top albums. Artwork is shown whole, with 8 px corners (4 px on mobile), never cropped, overlaid or blurred, and each cover links to the album on Spotify (ADR 0007). Artists have no art in the data, so their ranks use type and numbers, not photos.
- **Editorial type.** The vvizh serif carries headings and big numbers, a mono face carries data and labels, and the sans carries body text. Tabular figures are used in all rankings.
- **Rankings as the core component.** Each row has a rank, a movement marker, the name with its secondary line, a play count, and a 12-week sparkline. The same row is used for artists, albums and tracks.
- **One accent.** The vvizh green marks data and focus states; everything else is greys on the dark surface. Charts follow the dataviz rules already in the dashboard spec: thin marks, a table view, hover details, and a palette check with the validator.
- **Navigation:** Overview, Charts (by week), Artists, Years. Period tabs sit in one row above the rankings. URLs carry state (`?period=30d`, `/artist.html?id=…`), so every view can be shared.
- **Link previews:** a static OG image per year page, rendered at export time, if it stays cheap. Otherwise one site-wide image.
- **Performance budget:** under 100 KB of JS and CSS, no framework, and lazy-loaded artwork at its rendered size.

## Tests

- **Importer:**
  - a fixture export with an episode row, an incognito row, a row with `ip_addr` and other private fields, a sub-30-second stream and a duplicate;
  - it asserts the output has only allowlisted keys, the expected rows, the drop counts, and nothing new on a second run.
- **Catalog:** a mocked HTTP client covers a normal track, a 404, a 429 with `Retry-After`, and resume after a partial file.
- **dbt:** the tests listed in phase 1, plus accepted ranges on the new marts. The CI fixtures gain a small streaming-history file that overlaps the API fixture, to prove the cut-off.
- **Export:** one test per new file shape, deterministic output, and stale files removed.
- **Site:** a manual check on desktop and at 375 px with real data, keyboard navigation through tabs and rankings, and no console errors.

## Done when

- [ ] Importer and its tests merged; the real export imported and committed with no private fields (checked with `jq 'keys'` over every file).
- [ ] Catalog filled for every imported track, or the track marked missing.
- [ ] `int_plays` in place, marts read it, and dbt builds with the new tests.
- [x] Stats marts and the split export merged (#18).
- [x] Mock-ups agreed (17 Dec 2026).
- [x] Site rebuilt to the mock-ups (#19). Live on listening.vvizh.com once merged.

## 4. Site (built in #19)

- Pages: `/` (overview), `/chart?week=YYYY-Www`, `/artists`, `/artist?id=<id>`, `/year?y=YYYY`. Cloudflare serves `artist.html` at `/artist`.
- `js/common.js` holds the helpers: links, covers, movement markers, sparklines, ranking tables and bar charts with hover tooltips and a table view. Each page has one small script. All JS and CSS together is about 33 KB before compression.
- Links: an artist with a page links to it, and every other name opens on Spotify, as do all albums and tracks (ADR 0007).
- Album art shows a tinted square with the album's first letter until the catalog adds `image` URLs. Covers then render as `<img>` at their rendered size, lazy-loaded, never cropped.
- Period tabs follow the ARIA tabs pattern (arrow keys, Home, End), and the period is kept in `?period=`.
- **Listening clock (#47):** `js/clock.js` draws plays per hour on a 24-hour dial, on the overview (all plays, whatever period tab is picked) and on the year page (that year). A bar's length from the inner ring is its number of plays. Only the busiest hour takes the accent colour; on a tie the earliest hour is named and the sentence says so. The half from 18:00 to 06:00 is shaded. Every hour has a tooltip, zeros included, and a table follows. The overview keeps all plays on one clock because a 7-day period has too few plays per hour to show a habit. With the new look (branch `feat/record-home`) the overview shows the record instead, and the clock only where the record cannot be drawn.
- The year page's top lists are `top_artists`, `top_albums` and `top_tracks` in `years/YYYY.json`. The plain `artists`, `albums` and `tracks` keys are counts. The first version of the export reused the same keys, and the lists overwrote the counts.
