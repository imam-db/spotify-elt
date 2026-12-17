# Spec: DuckDB + GitHub Actions pipeline

- Status: In progress
- Date: 2026-12-17
- Decisions: [ADR 0004](../adr/0004-duckdb-and-github-actions.md), [ADR 0005](../adr/0005-raw-ndjson-in-repo.md)

## Goal

A Spotify listening-history pipeline that **runs without servers or a cloud account**, that anyone can clone and run with one command, and that never loses a play.

What it fixes in the October version ([ADR 0002](../adr/0002-cloud-run-and-external-table.md)):

1. Running or reproducing it needs a GCP project, Cloud Run, Cloud Scheduler, a bucket, BigQuery and Secret Manager.
2. CI cannot build the dbt models without cloud credentials, so there was no CI.
3. The client still calls `audio-features`, closed to new Spotify apps since November 2024.
4. `dim_tracks` uses `select distinct` with `popularity`, which changes over time, so the `unique` test on `track_id` fails as soon as a track is played at two popularity values.

## Design

```
Spotify Web API ──(GitHub Actions, hourly)──▶ data/raw/recently_played/YYYY-MM.jsonl ──▶ dbt-duckdb ──▶ spotify.duckdb
   refresh token in GitHub Secrets               committed to the repo                    staging → dim/fct → marts
```

### Extract (`pipeline/extract.py`)

- Exchange `SPOTIFY_REFRESH_TOKEN` for an access token (`POST https://accounts.spotify.com/api/token`).
- Cursor = newest `played_at` in the raw files. **No state file**: the data is the state.
- Call `GET /v1/me/player/recently-played?limit=50&after=<cursor ms>` and follow `next` (at most 10 pages).
- Flatten each item to one row: `played_at`, track, primary and all artists, album, duration, popularity, explicit, ISRC, play context, `ingested_at`.
- Merge into the monthly file for `played_at` (UTC), drop duplicates on `played_at`, sort. Idempotent.
- Exit 0 when there is nothing new.

### Legacy import (`pipeline/import_legacy.py`)

Reads JSONL downloaded from the Feb and Oct GCS layouts, maps the flat legacy rows to the current schema (no play context; naive timestamps read as UTC) and merges them with the same code.

### Transform (`dbt_spotify/`, `dbt-duckdb`)

- Source `spotify_raw.recently_played` reads the raw files with `read_json` and typed columns. `SPOTIFY_RAW_GLOB` sets the path (default `../data/raw/recently_played/*.jsonl`); CI points it at the fixtures.
- `stg_spotify__recently_played`: de-duplicate, local-time fields from the `timezone` var (default `Asia/Jakarta`). Materialized as a table so later queries do not depend on the raw path.
- Dimensions take the latest attributes per id; `dim_dates` is gap-free.
- Facts: `fct_listening_history` (incremental, one row per play) and `fct_track_plays`.
- Marts: `listening_patterns`, `top_artists_daily`, `track_popularity`.
- Tests: unique/not null keys, fact → dimension relationships, accepted values and ranges, unique combinations in marts, source freshness (warn after 6 hours).

### Orchestration (`.github/workflows/`)

- `ingest.yml`: hourly cron (minute 17) and manual. Extract → commit `data/` if anything changed → `dbt build` and source freshness. Data is committed **before** dbt.
- `ci.yml`: on pushes to `main` and on PRs. `ruff`, `pytest`, `dbt build` on fixtures.

### Removed

Prefect, GCS, BigQuery, Cloud Run setup, unused Spotify endpoints (audio features, top items, saved tracks, playlists, playback), the old docs and diagram, and `llms-full.txt` (a 4 MB copy of the Prefect docs).

## Tests

- `pytest`: flattening (missing context, local files), cursor on empty and filled folders, merge with duplicates across months, idempotency, token exchange and revoked token, `next` paging, the run with fake HTTP, legacy mapping and import.
- `dbt build` on fixtures: all models and tests pass.

## Done when

- [x] No Prefect, GCS or BigQuery dependencies.
- [x] `pytest` and `dbt build` (fixtures) pass locally.
- [ ] CI passes on the PR.
- [ ] The ingest workflow runs hourly and commits new plays (needs three GitHub secrets).
- [ ] History from GCS imported, if the bucket still has it.

## Out of scope (see roadmap)

- Backfill from Spotify's *Extended Streaming History* export.
- Dashboard and write-up on vvizh.com.
