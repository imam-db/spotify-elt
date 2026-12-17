# 0001. First stack: Prefect, GCS, BigQuery, dbt, Looker Studio

- Status: Superseded by 0002
- Date: 2026-02-10 (recorded on 2026-12-17 from the repo history)

## Context

The project started as practice for a Google Cloud data engineering stack, following the DE Zoomcamp pattern: orchestrator, data lake, warehouse, transformation, dashboard.

## Decision

A daily Prefect deployment fetched `recently-played` from Spotify and wrote JSONL to GCS, with the cursor state also in GCS. BigQuery was the warehouse, dbt built staging, dimension, fact and mart models, and Looker Studio was the dashboard.

## Options considered

Not recorded.

## Consequences

- Needed a GCP project, a service account key, a bucket, datasets and an always-on Prefect worker.
- The GCS → BigQuery step was never written as code, and the daily schedule lost every play beyond the latest 50.
- Superseded by [0002](0002-cloud-run-and-external-table.md).
