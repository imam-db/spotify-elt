# Spotify Data Pipeline: End-to-End ELT on GCP

An ELT pipeline that pulls my Spotify listening history from the Spotify Web API, lands it unchanged in Google Cloud Storage, exposes it to BigQuery through an external table, transforms it with dbt, and visualizes it in Looker Studio.

## Architecture (ELT, medallion)

![Architecture](docs/architecture.png)

Source: [`docs/architecture.excalidraw`](docs/architecture.excalidraw) (open at excalidraw.com).

```
Cloud Scheduler (hourly) → Cloud Run Job → Spotify API → GCS raw (dt=) → BigQuery external table → dbt (staging → marts) → Looker Studio
```

- **Extract + Load (Python):** `python -m flows.spotify_etl` calls `/v1/me/player/recently-played` and writes the response as raw JSONL to GCS.
- **Raw (bronze):** immutable files in GCS, queried by BigQuery through an external table (no load job, no copy).
- **Transform (dbt):** staging and marts models run inside BigQuery.
- **Orchestration:** Cloud Scheduler triggers a Cloud Run Job every hour. The code keeps Prefect `@flow`/`@task` decorators for structure, retries, and logging, but there is no Prefect server, worker, or deployment.

Hourly runs matter because the recently-played endpoint only returns the last 50 tracks.

### Raw layer (bronze)

Each run lands the API response unchanged in an immutable, hive-partitioned path:

```
gs://$GCS_BUCKET_NAME/raw/spotify/recently_played/dt=YYYY-MM-DD/<UTC-timestamp>_<batch_id>.jsonl
```

Every record gets two lineage columns: `_loaded_at` (UTC ISO timestamp) and `_batch_id`. Files are write-once (`if_generation_match=0`), so the raw zone can always be replayed.

BigQuery reads these files through an **external table**:

```bash
export GCP_PROJECT_ID=... GCS_BUCKET_NAME=... BQ_RAW_DATASET=spotify_raw BQ_LOCATION=US
./infra/bigquery/create_raw_external_table.sh   # uses infra/bigquery/raw_external_table.sql
```

dbt reads it as `source('spotify_data', 'raw_recently_played')` → `${BQ_RAW_DATASET}.recently_played`, with source freshness on `_loaded_at` (warn 6h, error 24h): `dbt source freshness`.

Incremental state (`last_played_at`, the max `played_at` seen) is stored only in GCS at `state/last_sync.json`. There is no local state file, so the job is safe to run in a stateless container.

## Running the pipeline

There is a single entrypoint:

```bash
python -m flows.spotify_etl --limit 50
```

The flow runs in-process (Prefect uses its local ephemeral mode). **Do not set `PREFECT_API_URL`**; you do not need `prefect server start`, a worker, or `prefect deploy`.

### Spotify auth (headless)

1. Once, on your laptop: `SPOTIFY_CLIENT_ID=... SPOTIFY_CLIENT_SECRET=... python scripts/get_refresh_token.py`
   (you log in in the browser; the token is printed to the terminal and never written to a file).
2. Store the result as the `SPOTIFY_REFRESH_TOKEN` secret (Secret Manager or env).
3. The pipeline reads `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET`, and `SPOTIFY_REFRESH_TOKEN` from env, keeps the access token in memory only, and never opens a browser. There is no `.spotify_cache` file.

### GCP auth (no key files)

GCS and dbt (BigQuery `method: oauth`) use Application Default Credentials (ADC).

- Locally: `gcloud auth application-default login`
- On Cloud Run: the job's service account

The project comes from `GCP_PROJECT_ID` (dbt also reads `BQ_LOCATION` and `DBT_TARGET`). Do not create or download service-account key files.

## Tech stack

- **Orchestration:** Cloud Scheduler → Cloud Run Job (Prefect 3 flow code, no server)
- **Storage / data lake:** Google Cloud Storage
- **Warehouse:** BigQuery (external table for raw)
- **Transformation and tests:** dbt
- **Visualization:** Looker Studio
- **Language:** Python 3.12+

## Prerequisites

- Python 3.12+
- A Google Cloud project with billing enabled
- A Spotify Developer account
- `gcloud` CLI

## Setup

### 1. Install dependencies

With [uv](https://docs.astral.sh/uv/) (recommended):

```bash
uv sync
source .venv/bin/activate      # Windows: .venv\Scripts\activate
```

Or with pip:

```bash
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure the Spotify API

1. Create an app in the [Spotify Developer Dashboard](https://developer.spotify.com/dashboard) with redirect URI `http://localhost:8888/callback`.
2. Copy the Client ID and Client Secret.
3. Generate a refresh token (see "Spotify auth" above) and set:

```bash
export SPOTIFY_CLIENT_ID="your_client_id"
export SPOTIFY_CLIENT_SECRET="your_client_secret"
export SPOTIFY_REFRESH_TOKEN="your_refresh_token"   # from scripts/get_refresh_token.py
```

### 3. Configure Google Cloud

```bash
gcloud auth application-default login   # ADC, no key file
export GCP_PROJECT_ID="your-project-id"
export GCS_BUCKET_NAME="your-bucket-name"
export BQ_RAW_DATASET="spotify_raw"
export BQ_LOCATION="US"
./setup_gcp.sh                           # bucket + APIs
./infra/bigquery/create_raw_external_table.sh
```

### 4. Set up dbt

```bash
cd dbt_spotify
dbt deps
dbt debug --profiles-dir .
dbt build --profiles-dir .
```

## Project structure

```
.
├── flows/
│   ├── spotify_etl.py         # Extract + load flow and CLI entrypoint
│   └── config.py              # Env-based configuration
├── utils/
│   ├── spotify_client.py      # Spotify API wrapper (spotipy, headless auth)
│   ├── gcs_client.py          # GCS operations (ADC)
│   └── state_manager.py       # Incremental state in GCS
├── infra/bigquery/            # Raw external table DDL + script
├── scripts/get_refresh_token.py
├── dbt_spotify/               # dbt project (staging, marts, tests)
├── tests/                     # Unit tests (mocked, no network)
└── docs/                      # Architecture diagram, legacy docs
```

## dbt models

- `staging/stg_spotify_tracks`: cleans and normalizes the raw data
- `marts/dimensions`: `dim_tracks`, `dim_artists`, `dim_albums`, `dim_dates`
- `marts/facts`: `fct_listening_history`, `fct_track_plays`
- `marts/top_artists_daily`: top artists per day
- `marts/listening_patterns`: listening patterns by hour and day
- `marts/track_popularity`: track popularity by play frequency

## Data

The scheduled pipeline lands recently played tracks. The Spotify client also exposes top tracks, top artists, saved tracks, playlists, current playback, and audio features for ad hoc use. See [DATA_FIELDS.md](DATA_FIELDS.md) and [`examples_usage.py`](examples_usage.py).

## Monitoring

- Cloud Run Job execution history and Cloud Logging for each run
- `dbt source freshness` and dbt tests for data quality
- A GCP budget alert to catch unexpected cost

## Troubleshooting

- **Spotify auth fails:** regenerate the refresh token with `scripts/get_refresh_token.py` and update the secret.
- **GCS permission error:** check that ADC is set up (`gcloud auth application-default login`) or that the job's service account can write to the bucket.
- **External table returns no rows:** confirm files exist under `raw/spotify/recently_played/dt=.../`; files in the old `YYYY/MM/DD` layout are not read.

## Docs

- [Architecture](ARCHITECTURE.md)
- [Quick start](QUICKSTART.md)
- [Quick reference](QUICK_REFERENCE.md)
- [Data fields](DATA_FIELDS.md)
- [Cost optimization](COST_OPTIMIZATION.md)
- [Legacy docs](docs/legacy/) (old Prefect server, key-file, and changelog docs)

## Attribution

Part of `utils/spotify_client.py` is adapted from: _TODO: add source repo, author, and license_.

## Next steps

- [ ] Dockerfile and Cloud Run Job + Cloud Scheduler deploy scripts
- [ ] Rework dbt into staging, intermediate, and marts on the external table
- [ ] CI for tests and dbt
- [ ] Alerting on job failures
