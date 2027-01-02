# Architecture Decision Records

Why the big decisions were made. Accepted ADRs are not edited; when a decision changes, write a new ADR and mark the old one "Superseded by NNNN". Start from [template.md](template.md).

| No | Title | Status | Date |
| --- | --- | --- | --- |
| [0001](0001-prefect-gcs-bigquery.md) | First stack: Prefect, GCS, BigQuery, dbt, Looker Studio | Superseded by 0002 | 2026-02-10 |
| [0002](0002-cloud-run-and-external-table.md) | Cloud Run Job on an hourly Cloud Scheduler, raw GCS behind a BigQuery external table | Superseded by 0004 | 2026-10-24 |
| [0003](0003-english-only.md) | Code, docs and commit messages in English | Accepted | 2026-10-24 |
| [0004](0004-duckdb-and-github-actions.md) | DuckDB and GitHub Actions replace BigQuery and Cloud Run | Accepted | 2026-12-17 |
| [0005](0005-raw-ndjson-in-repo.md) | Raw data as monthly NDJSON in the repo; the cursor comes from the data | Accepted | 2026-12-17 |
| [0006](0006-static-dashboard-on-cloudflare.md) | Static dashboard at spotify.vvizh.com, fed by a JSON export committed by the ingest job | Accepted; host superseded by 0007 | 2026-12-17 |
| [0007](0007-listening-subdomain-and-spotify-attribution.md) | Dashboard moves to listening.vvizh.com and follows Spotify's design guidelines | Accepted | 2026-12-17 |
| [0008](0008-extended-streaming-history-backfill.md) | Backfill from Spotify's Extended Streaming History, stripped and enriched | Accepted | 2026-12-17 |
| [0009](0009-cloudflare-cron-backup-trigger.md) | A Cloudflare cron backs up GitHub's hourly schedule | Accepted; schedule superseded by 0010, main trigger by 0012 | 2026-12-17 |
| [0010](0010-backup-cron-every-ten-minutes.md) | The backup cron checks every 10 minutes, with a 70-minute threshold | Accepted; main trigger superseded by 0012 | 2026-12-18 |
| [0011](0011-artist-origin-from-a-seed.md) | Artist origin comes from a seed kept by hand; ISRC is only a default | Accepted | 2026-12-18 |
| [0012](0012-cloudflare-cron-starts-the-hourly-ingest.md) | The Cloudflare cron starts the hourly ingest; GitHub's schedule is the fallback | Accepted; 30-minute gap superseded by 0013 | 2026-12-19 |
| [0013](0013-hourly-trigger-five-minute-gap.md) | The hourly trigger yields only to a run from the last 5 minutes | Accepted | 2026-12-19 |
| [0014](0014-a-lit-record-as-the-site-look.md) | The site gets its own look: a lit vinyl record on yellow | Accepted | 2027-01-02 |
