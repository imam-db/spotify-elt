# Architecture

## Overview

This project implements a modern ELT stack for analyzing Spotify listening data end to end. Raw data lands untouched in a data lake (GCS), and all transformations happen in the warehouse (BigQuery) with dbt.

![Architecture](docs/architecture.png)

## Data flow

```
Cloud Scheduler (hourly cron)
        │ triggers
        ▼
Cloud Run Job: python -m flows.spotify_etl
        │ Extract: /v1/me/player/recently-played (after = last_played_at)
        ▼
GCS raw zone (bronze, immutable)
  raw/spotify/recently_played/dt=YYYY-MM-DD/<ts>_<batch_id>.jsonl
  state/last_sync.json
        │ BigQuery external table (hive partition: dt)
        ▼
BigQuery spotify_raw.recently_played
        │ dbt build (staging → marts, tests, freshness)
        ▼
BigQuery staging + marts
        │
        ▼
Looker Studio
```

## Components

### 1. Orchestration (Cloud Scheduler → Cloud Run Job)

- Cloud Scheduler triggers the job every hour, because the recently-played endpoint returns only the last 50 tracks.
- The job runs one command: `python -m flows.spotify_etl --limit 50`.
- The code uses Prefect `@flow`/`@task` for structure, retries, and logging, in local ephemeral mode. There is no Prefect server, worker, or deployment.

Tasks:
- `extract_spotify_data`: fetch new plays since `last_played_at`
- `load_to_gcs`: write raw JSONL to GCS (write-once)
- state update: save the max `played_at` to `state/last_sync.json`

### 2. Raw layer (GCS, bronze)

```
gs://<bucket>/
├── raw/spotify/recently_played/
│   └── dt=YYYY-MM-DD/
│       └── <UTC-timestamp>_<batch_id>.jsonl
└── state/last_sync.json
```

- Records are stored as returned by the API, plus `_loaded_at` and `_batch_id` lineage columns.
- Files are never overwritten (`if_generation_match=0`), so any model can be rebuilt by replaying raw.

### 3. Warehouse (BigQuery)

- `spotify_raw.recently_played` is an external table over the raw files, partitioned by `dt`. There is no load job and no copy cost.
- dbt builds staging and marts tables in BigQuery.

### 4. Transformation (dbt)

- **Staging:** `stg_spotify_tracks` parses and types the raw records and deduplicates on `played_at`.
- **Marts:** dimensions (`dim_tracks`, `dim_artists`, `dim_albums`, `dim_dates`), facts (`fct_listening_history`, `fct_track_plays`), and aggregates (`top_artists_daily`, `listening_patterns`, `track_popularity`).
- **Quality:** dbt tests (`unique`, `not_null`, relationships) and source freshness on `_loaded_at`.

### 5. Visualization (Looker Studio)

Suggested dashboards:
1. Listening overview: plays per day, top artists, listening time trends
2. Artist analysis: popularity over time, genre distribution
3. Temporal patterns: hour vs day-of-week heatmap, weekday vs weekend

## Security

- GCP access uses Application Default Credentials: `gcloud auth application-default login` locally, the job's service account on Cloud Run. No key files.
- Spotify uses a refresh token from env (Secret Manager in production). The access token is kept in memory only.
- Least-privilege IAM roles for the runner service account.
- No PII beyond the owner's own listening history.

## Cost

Everything fits in the GCP free tier at hourly frequency. Artifact Registry storage for the container image is the only likely charge. Set a budget alert. See [COST_OPTIMIZATION.md](COST_OPTIMIZATION.md).

## Recovery

1. Failed run: Cloud Run Job retries; the next hourly run picks up from `last_played_at`.
2. Bad transformation: fix the dbt model and rebuild from raw.
3. Full rebuild: drop the dbt tables and run `dbt build`; raw is unchanged.

## Future work

- Intermediate dbt layer and richer marts
- CI for tests and dbt
- Failure alerting
- More sources (top tracks, playlists) as separate raw tables
