# Quick Start

Get the Spotify ELT pipeline running locally in about 15 minutes.

## Prerequisites

- Python 3.12+
- A Google Cloud project with billing enabled and the `gcloud` CLI
- A Spotify Developer account

## Step 1: Clone and install (2 minutes)

```bash
git clone <your-repo-url>
cd spotify-elt
uv sync                       # or: python -m venv venv && pip install -r requirements.txt
source .venv/bin/activate     # Windows: .venv\Scripts\activate
```

## Step 2: Spotify app and refresh token (3 minutes)

1. Open the [Spotify Developer Dashboard](https://developer.spotify.com/dashboard) and click "Create App".
2. Set the redirect URI to `http://localhost:8888/callback`.
3. Copy the **Client ID** and **Client Secret**.
4. Get a refresh token (opens a browser once; the token is printed, not saved):

```bash
SPOTIFY_CLIENT_ID=... SPOTIFY_CLIENT_SECRET=... python scripts/get_refresh_token.py
```

## Step 3: Google Cloud (5 minutes)

```bash
gcloud auth application-default login     # ADC, no key file
export GCP_PROJECT_ID="your-project-id"
export GCS_BUCKET_NAME="your-bucket-name"
export BQ_RAW_DATASET="spotify_raw"
export BQ_LOCATION="US"
./setup_gcp.sh
```

## Step 4: Environment variables

Create a `.env` file (it is git-ignored) or export the values:

```bash
SPOTIFY_CLIENT_ID=your_client_id
SPOTIFY_CLIENT_SECRET=your_client_secret
SPOTIFY_REFRESH_TOKEN=your_refresh_token
GCP_PROJECT_ID=your-project-id
GCS_BUCKET_NAME=your-bucket-name
```

## Step 5: Run the pipeline (1 minute)

```bash
python -m flows.spotify_etl --limit 50
```

New plays land in `gs://$GCS_BUCKET_NAME/raw/spotify/recently_played/dt=YYYY-MM-DD/`.

## Step 6: Raw external table and dbt (4 minutes)

```bash
./infra/bigquery/create_raw_external_table.sh
cd dbt_spotify
dbt deps
dbt build --profiles-dir .
```

## Run the tests

```bash
python -m pytest -q
```

Tests are fully mocked and need no network or credentials.

## Production

In production, Cloud Scheduler triggers a Cloud Run Job every hour that runs the same command. Secrets come from Secret Manager and GCP access from the job's service account. Deploy scripts are planned in an upcoming PR.

## Troubleshooting

- `SPOTIFY_REFRESH_TOKEN` missing or invalid: rerun `scripts/get_refresh_token.py`.
- `DefaultCredentialsError`: run `gcloud auth application-default login`.
- No rows in BigQuery: check that files exist under the `dt=` path and rerun the external table script.
