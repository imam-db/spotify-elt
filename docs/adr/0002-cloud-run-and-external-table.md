# 0002. Cloud Run Job on an hourly Cloud Scheduler, raw GCS behind a BigQuery external table

- Status: Superseded by 0004
- Date: 2026-10-24 (recorded on 2026-12-17 from PRs #1, #4, #5 and #6)

## Context

The first stack ([0001](0001-prefect-gcs-bigquery.md)) needed an always-on Prefect worker, a service account key file and a browser login for Spotify, and it lost plays because it ran once a day.

## Decision

- Cloud Scheduler triggers a Cloud Run Job every hour; Prefect decorators stay for retries and logging, with no server or deployment.
- Spotify auth uses a refresh token from the environment, without a browser or cache file.
- GCP auth uses Application Default Credentials; no key files.
- Each run lands the batch unchanged in a write-once, hive-partitioned GCS path with `_loaded_at` and `_batch_id`; BigQuery reads it through an external table.
- The cursor (max `played_at`) is stored in GCS.

## Options considered

Not recorded.

## Consequences

- Fixed the lost plays, the missing load step and the key file.
- Still needs a GCP project, Cloud Run, Cloud Scheduler, a bucket, BigQuery datasets and Secret Manager for a dataset of a few thousand rows a year.
- Superseded by [0004](0004-duckdb-and-github-actions.md).
