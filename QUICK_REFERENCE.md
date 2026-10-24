# Quick Reference

## Run

```bash
python -m flows.spotify_etl --limit 50     # extract + load raw to GCS
```

`--limit` is 1 to 50 (the Spotify API maximum for recently played).

## Auth

```bash
gcloud auth application-default login                                   # GCP (ADC)
SPOTIFY_CLIENT_ID=... SPOTIFY_CLIENT_SECRET=... python scripts/get_refresh_token.py   # Spotify, once
```

## Environment variables

| Variable | Used by | Notes |
|---|---|---|
| `SPOTIFY_CLIENT_ID` | pipeline | |
| `SPOTIFY_CLIENT_SECRET` | pipeline | secret |
| `SPOTIFY_REFRESH_TOKEN` | pipeline | secret |
| `GCP_PROJECT_ID` | pipeline, dbt, scripts | |
| `GCS_BUCKET_NAME` | pipeline, scripts | |
| `BQ_RAW_DATASET` | external table, dbt | default `spotify_raw` |
| `BQ_LOCATION` | external table, dbt | |
| `DBT_TARGET` | dbt | `dev` or `prod` |

## GCS layout

```
raw/spotify/recently_played/dt=YYYY-MM-DD/<UTC-timestamp>_<batch_id>.jsonl
state/last_sync.json
```

```bash
gsutil ls gs://$GCS_BUCKET_NAME/raw/spotify/recently_played/
gsutil cat gs://$GCS_BUCKET_NAME/state/last_sync.json
```

## BigQuery

```bash
./infra/bigquery/create_raw_external_table.sh
bq query --use_legacy_sql=false \
  "SELECT dt, COUNT(*) FROM \`$GCP_PROJECT_ID.spotify_raw.recently_played\` GROUP BY dt ORDER BY dt DESC"
```

## dbt

```bash
cd dbt_spotify
dbt build --profiles-dir .            # models + tests
dbt source freshness --profiles-dir .
dbt docs generate --profiles-dir . && dbt docs serve --profiles-dir .
```

## Tests

```bash
python -m pytest -q
```

## Schedule

Production: Cloud Scheduler (hourly) → Cloud Run Job running `python -m flows.spotify_etl --limit 50`. No Prefect server or worker.
