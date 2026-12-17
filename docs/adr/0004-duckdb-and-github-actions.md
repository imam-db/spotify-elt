# 0004. DuckDB and GitHub Actions replace BigQuery and Cloud Run

- Status: Accepted
- Date: 2026-12-17

## Context

The data is small: at most 50 plays an hour, a few thousand rows a year. The Cloud Run setup ([0002](0002-cloud-run-and-external-table.md)) works, but it needs a GCP project, Cloud Run, Cloud Scheduler, a bucket, BigQuery datasets and Secret Manager. That is far more to keep alive than the data needs, and nobody can clone the repo and run it without their own GCP project.

The repo is a portfolio piece: anyone should be able to clone it and run the full pipeline, and CI should run the transformations, not only unit tests.

## Decision

- **Warehouse:** DuckDB, one local file (`spotify.duckdb`, not committed), rebuilt from the raw data.
- **Transformation:** dbt with `dbt-duckdb`. The existing models are ported to DuckDB SQL.
- **Scheduling:** a GitHub Actions cron every hour. No orchestrator: two steps (extract, then `dbt build`) do not need a DAG.
- **Secrets:** only `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET` and `SPOTIFY_REFRESH_TOKEN` as GitHub secrets.
- **History:** files from the old GCS pipelines can be imported with `pipeline/import_legacy.py`.

## Options considered

- **Keep Cloud Run + BigQuery:** already works and shows GCP skills, but costs a GCP project to run or reproduce, and CI cannot build the models without cloud credentials.
- **GitHub Actions + BigQuery load jobs:** drops Cloud Run but keeps the GCP setup for a single-file dataset.
- **Airflow / Dagster:** a full orchestrator for two steps.
- **SQLite:** works, but DuckDB reads JSON directly, is built for analytics and has a mature dbt adapter.

## Consequences

- No cost and no servers; anyone can run `dbt build` on a laptop.
- CI builds and tests every model on fixtures.
- This repo no longer shows GCP or BigQuery; that skill needs another project.
- GitHub cron can start a few minutes late. That is fine: Spotify keeps the last 50 plays, about three hours of music.
- In a public repo GitHub disables scheduled workflows after 60 days without activity; the hourly data commits keep the repo active while there is listening.
