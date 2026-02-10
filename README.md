# Spotify Data Pipeline - End to End Data Engineering

Pipeline data engineering untuk mengambil data recently played dari Spotify API, menyimpannya ke Google Cloud Storage, memproses di BigQuery dengan dbt, dan visualisasi di Looker Studio.

## Arsitektur

```
Spotify API → Prefect → GCS → BigQuery → dbt → Looker Studio
```

## Tech Stack

- **Orchestration**: Prefect 3.x
- **Storage**: Google Cloud Storage (GCS)
- **Data Warehouse**: BigQuery
- **Transformation**: dbt
- **Visualization**: Looker Studio
- **Language**: Python 3.12+

## Prerequisites

- Python 3.12+
- Google Cloud Project dengan billing enabled
- Spotify Developer Account
- Service Account GCP dengan permissions:
  - Storage Admin (untuk GCS)
  - BigQuery Admin
  - BigQuery Data Editor

## Setup

### 1. Install Dependencies

#### Option A: Menggunakan uv (Recommended - Super Cepat!)

```bash
# Install uv (jika belum)
# Windows (PowerShell)
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

# Sync dependencies (otomatis create venv + install)
uv sync

# Activate virtual environment
.venv\Scripts\activate
```

#### Option B: Menggunakan pip (Traditional)

```bash
# Create virtual environment
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Konfigurasi Spotify API

1. Buat aplikasi di [Spotify Developer Dashboard](https://developer.spotify.com/dashboard)
2. Copy Client ID dan Client Secret
3. Set environment variables:

```bash
export SPOTIFY_CLIENT_ID="your_client_id"
export SPOTIFY_CLIENT_SECRET="your_client_secret"
export SPOTIFY_REDIRECT_URI="http://localhost:8888/callback"
```

### 3. Konfigurasi Google Cloud

1. Buat service account di GCP Console
2. Download JSON key file
3. Set environment variable:

```bash
export GOOGLE_APPLICATION_CREDENTIALS="path/to/service-account-key.json"
export GCP_PROJECT_ID="your-project-id"
export GCS_BUCKET_NAME="your-bucket-name"
export BQ_DATASET="spotify_data"
```

### 4. Setup dbt

```bash
cd dbt_spotify
dbt deps
dbt debug
```

## Struktur Project

```
.
├── flows/                      # Prefect flows
│   ├── spotify_etl.py         # Main ETL flow
│   └── config.py              # Configuration
├── dbt_spotify/               # dbt project
│   ├── models/
│   │   ├── staging/          # Raw data models
│   │   └── marts/            # Business logic models
│   └── dbt_project.yml
├── utils/                     # Helper functions
│   ├── spotify_client.py     # Spotify API wrapper
│   └── gcs_client.py         # GCS operations
├── requirements.txt
└── README.md
```

## Running the Pipeline

### Manual Run

```bash
# Dengan uv
uv run python flows/spotify_etl.py

# Atau dengan python biasa (pastikan venv aktif)
python flows/spotify_etl.py
```

### Deploy dengan Prefect

```bash
# Deploy flow
prefect deploy flows/spotify_etl.py:spotify_etl_flow

# Start worker
prefect worker start --pool default
```

### Schedule

Pipeline bisa dijadwalkan untuk run setiap hari:

```python
# Dalam deployment
schedule={"cron": "0 2 * * *"}  # Run setiap hari jam 2 pagi
```

## Data Flow

1. **Extract**: Ambil recently played tracks dari Spotify API (last 50 tracks)
2. **Load to GCS**: Simpan raw JSON ke GCS dengan partisi tanggal
3. **Load to BigQuery**: Load data dari GCS ke BigQuery raw table
4. **Transform (dbt)**: 
   - Staging: Clean dan normalize data
   - Marts: Agregasi untuk analytics (top artists, listening patterns, dll)
5. **Visualize**: Connect Looker Studio ke BigQuery marts

## dbt Models

- `staging/stg_spotify_tracks.sql`: Clean raw data
- `marts/top_artists_daily.sql`: Top artists per hari
- `marts/listening_patterns.sql`: Pola mendengarkan per jam/hari
- `marts/track_popularity.sql`: Popularitas track

## Monitoring

Prefect UI menyediakan:
- Flow run history
- Error tracking
- Execution time metrics
- Retry logic

## Troubleshooting

### Spotify Token Expired
Refresh token otomatis di-handle oleh `spotify_client.py`

### GCS Permission Error
Pastikan service account punya role Storage Admin

### BigQuery Load Failed
Check schema compatibility di `flows/config.py`

## Next Steps

- [ ] Add data quality checks dengan Great Expectations
- [ ] Implement incremental loading
- [ ] Add alerting via Slack/Email
- [ ] Setup CI/CD untuk dbt models
- [ ] Add more transformations untuk deeper insights
