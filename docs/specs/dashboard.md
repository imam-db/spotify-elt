# Spec: dashboard at listening.vvizh.com

The host was `spotify.vvizh.com` until ADR 0007; that name now redirects.

- Status: Replaced by the [listening stats site](listening-stats.md) (phase 4, #19). `dashboard.json`, `pipeline/export_site.py` and its tests were removed in #21; the marts below stay.
- Date: 2026-12-17
- Decision: [ADR 0006](../adr/0006-static-dashboard-on-cloudflare.md)

## Goal

One public page that shows what the pipeline produces, so a visitor can see the result without cloning the repo. It must say plainly how fresh the data is, and show an empty state, not sample data, while there are no plays.

## Design

```
ingest.yml: extract → commit raw → dbt build → export_site.py → commit site/data/dashboard.json (if changed)
                                                                    │
Cloudflare Workers Builds (watch site/**) ◀──────────────────────┘ → listening.vvizh.com
```

### New marts

| Model | Grain | Columns |
| --- | --- | --- |
| `daily_listening` | one row per calendar day from `dim_dates`, days without plays included | `date_day`, `play_count`, `total_minutes`, `unique_tracks`, `unique_artists` |
| `artist_totals` | one row per artist | `artist_id`, `artist_name`, `play_count`, `total_minutes`, `unique_tracks`, `days_played`, `first_played_at`, `last_played_at` |

Both get `unique` / `not_null` tests on their key.

### Export (`pipeline/export_site.py`)

Reads `DUCKDB_PATH` (default `spotify.duckdb`) and writes `site/data/dashboard.json` (`--out` to override), pretty-printed with sorted keys so diffs stay readable:

| Key | Source | Content |
| --- | --- | --- |
| `schema_version` | constant | `1` |
| `timezone` | dbt var | `Asia/Jakarta` |
| `as_of` | newest `played_at` | ISO 8601 UTC, or `null` with no plays |
| `totals` | `daily_listening`, `artist_totals`, `track_popularity` | plays, minutes, artists, tracks, first and last day |
| `daily` | `daily_listening` | last 90 days: date, plays, minutes |
| `hourly` | `listening_patterns` | 7 × 24 grid of plays (zeros filled in), Monday first |
| `top_artists` | `artist_totals` | top 10 by plays, then minutes, then name |
| `top_tracks` | `track_popularity` | top 10 by plays, then last played |

No raw rows, no `ingested_at`, no wall-clock time. A missing database or zero plays writes the empty shape.

### Site (`site/`)

- `index.html`, `styles.css`, `app.js`: no framework, no build. Colours follow vvizh.com (dark green-black surface, `#39FF8F` accent).
- Header: title, "Data up to {as_of}, times in WIB (UTC+7)", link to the repo.
- Four stat tiles: plays, hours listened, artists, tracks.
- Charts (SVG, drawn by `app.js`), each with a hover tooltip and a "Show as table" view:
  1. Plays per day, last 90 days (columns, one series).
  2. When I listen: weekday × hour heatmap (one-hue sequential ramp).
  3. Top 10 artists (horizontal bars, values labelled).
- Top 10 tracks as a table.
- Empty state when `totals.plays` is 0: "No plays collected yet", with the reason and a link to the ingest workflow.

### Workflow

- `ingest.yml`: after `dbt build`, run the export and commit `site/data/` only if `git diff` shows a change.
- `ci.yml`: export from the fixture database to a temp file and check that it parses.
- `wrangler.jsonc` at the root: `assets.directory: ./site`.

## Tests

- `tests/test_export_site.py`: builds a small DuckDB with the mart tables in memory and checks the JSON shape, the zero-filled 7 × 24 grid, ordering and the 90-day window, the empty state, and that output is byte-identical across two runs.
- dbt tests on the new marts.
- Manual: open the site locally with a sample export and with the empty state; check tooltips, tables, mobile width.

## Done when

- [ ] Marts, export and tests merged; CI green.
- [ ] Ingest commits `site/data/dashboard.json` after a run with new plays.
- [x] `spotify.vvizh.com` serves the site (first deploy by hand, 2026-12-17).
- [x] Workers Builds connected to this repo (2026-12-17): branch `main`, no build command, `npx wrangler deploy`, watch paths `site/**` and `wrangler.jsonc`, its own build token.
- [x] Page shows real data (first ingest 2026-12-17, 50 plays).
- [ ] `listening.vvizh.com` serves the site, `spotify.vvizh.com` answers 301 to it, names link to Spotify and the logo is shown (ADR 0007).
