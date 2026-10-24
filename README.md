# Spotify Data Pipeline - End to End Data Engineering

Pipeline data engineering untuk mengambil data lengkap dari Spotify API, menyimpannya ke Google Cloud Storage, memproses di BigQuery dengan dbt, dan visualisasi di Looker Studio.


## Architecture (ELT, medallion)

![Architecture](docs/architecture.png)

Source: [`docs/architecture.excalidraw`](docs/architecture.excalidraw) (open at excalidraw.com).

### Raw layer (bronze)

Each run lands the API response unchanged in an immutable, hive-partitioned path:

```
gs://$GCS_BUCKET_NAME/raw/spotify/recently_played/dt=YYYY-MM-DD/<UTC-timestamp>_<batch_id>.jsonl
```

Every record gets two lineage columns: `_loaded_at` (UTC ISO timestamp) and `_batch_id`. Files are write-once (`if_generation_match=0`), so the raw zone can always be replayed.

BigQuery reads these files through an **external table** (no load job, no copy):

```bash
export GCP_PROJECT_ID=... GCS_BUCKET_NAME=... BQ_RAW_DATASET=spotify_raw BQ_LOCATION=US
./infra/bigquery/create_raw_external_table.sh   # uses infra/bigquery/raw_external_table.sql
```

dbt reads it as `source('spotify_data', 'raw_recently_played')` → `${BQ_RAW_DATASET}.recently_played`, with source freshness on `_loaded_at` (warn 6h, error 24h): `dbt source freshness`.

## 🎵 What's New in v2.0

**Data yang ditarik sekarang jauh lebih lengkap!**

```
┌─────────────────────────────────────────────────────────────┐
│  BEFORE (v1.0)          →        AFTER (v2.0)              │
├─────────────────────────────────────────────────────────────┤
│  ❌ Basic track info    →   ✅ 25+ track fields            │
│  ❌ Single artist       →   ✅ Multiple artists            │
│  ❌ No audio features   →   ✅ 13 audio features           │
│  ❌ No playback context →   ✅ Full playback info          │
│  ❌ No top tracks       →   ✅ Top tracks & artists        │
│  ❌ No playlists        →   ✅ User playlists              │
│  ❌ No current playing  →   ✅ Real-time playback          │
└─────────────────────────────────────────────────────────────┘
```

📖 **[See CHANGELOG_DATA_ENHANCEMENT.md for full details](CHANGELOG_DATA_ENHANCEMENT.md)**

## 📚 Quick Links

- 🚀 **[Quick Reference](QUICK_REFERENCE.md)** - Quick start & common commands
- 📊 **[Data Fields](DATA_FIELDS.md)** - Complete field documentation
- 💡 **[Examples](examples_usage.py)** - Code examples for all features
- 🏗️ **[Architecture](ARCHITECTURE.md)** - System architecture
- 💰 **[Cost Optimization](COST_OPTIMIZATION.md)** - Cost optimization guide

## Menjalankan pipeline (tanpa Prefect server/worker)

Satu entrypoint saja:

```bash
python -m flows.spotify_etl --limit 50
```

Kode tetap memakai `@flow`/`@task` Prefect, tapi flow dijalankan langsung di proses
(Prefect memakai mode ephemeral lokal). **Jangan set `PREFECT_API_URL`**; tidak perlu
`prefect server start`, worker, atau `prefect deploy`. Penjadwalan dilakukan oleh
Cloud Scheduler yang memicu Cloud Run Job.

### Auth Spotify tanpa browser

1. Sekali saja di laptop: `SPOTIFY_CLIENT_ID=... SPOTIFY_CLIENT_SECRET=... python scripts/get_refresh_token.py`
   (login di browser, token dicetak ke terminal, tidak disimpan ke file).
2. Simpan hasilnya sebagai secret `SPOTIFY_REFRESH_TOKEN` (Secret Manager / env).
3. Pipeline membaca `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET`, `SPOTIFY_REFRESH_TOKEN`
   dari env, menyimpan access token hanya di memori, dan tidak pernah membuka browser.
   Tidak ada lagi file `.spotify_cache`.

### Auth GCP tanpa file key

GCS dan dbt (BigQuery `method: oauth`) memakai Application Default Credentials.
Lokal: `gcloud auth application-default login`. Di Cloud Run: service account milik job.
Project diambil dari env `GCP_PROJECT_ID` (dbt juga `BQ_LOCATION`, `DBT_TARGET`).
Langkah membuat `spotify-sa-key.json` di GCS_SETUP.md/QUICKSTART.md sudah tidak dipakai.

### Atribusi

Sebagian kode `utils/spotify_client.py` diadaptasi dari: _TODO: isi sumber, penulis, dan lisensi_.

State incremental (`last_played_at`) hanya disimpan di GCS: `state/last_sync.json`.
Tidak ada file state lokal, jadi aman untuk container stateless.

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
export SPOTIFY_REFRESH_TOKEN="your_refresh_token"  # dari scripts/get_refresh_token.py
```

### 3. Konfigurasi Google Cloud

1. Buat service account di GCP Console
2. Download JSON key file
3. Set environment variable:

```bash
gcloud auth application-default login   # ADC, tanpa file key
export GCP_PROJECT_ID="your-gcp-project-id"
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

#### Mode 1: Recently Played Only (Default)
Mengambil 50 recently played tracks dengan audio features lengkap:

```bash
# Dengan uv
uv run python flows/spotify_etl.py

# Atau dengan python biasa (pastikan venv aktif)
python flows/spotify_etl.py

# Dengan custom limit
python flows/spotify_etl.py recently_played 30
```

#### Mode 2: Complete Snapshot
Mengambil SEMUA data listening activity (recently played, top tracks, top artists, playlists, dll):

```bash
# Complete snapshot
python flows/spotify_etl.py complete_snapshot

# Dengan custom limit untuk recently played
python flows/spotify_etl.py complete_snapshot 50
```

**Data yang ditarik di Complete Snapshot:**
- Recently played tracks (50) dengan audio features
- Current playback (jika sedang playing)
- Top tracks (short & medium term)
- Top artists (short & medium term)
- Saved tracks sample
- User playlists

Lihat [DATA_FIELDS.md](DATA_FIELDS.md) untuk detail lengkap semua field yang tersedia.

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

1. **Extract**: Ambil data dari Spotify API
   - **Recently Played Mode**: 50 tracks terakhir dengan audio features
   - **Complete Snapshot Mode**: Recently played + top tracks + top artists + playlists + current playback
2. **Load to GCS**: Simpan raw JSON ke GCS dengan partisi tanggal
3. **Load to BigQuery**: Load data dari GCS ke BigQuery raw table
4. **Transform (dbt)**: 
   - Staging: Clean dan normalize data
   - Marts: Agregasi untuk analytics (top artists, listening patterns, dll)
5. **Visualize**: Connect Looker Studio ke BigQuery marts

### Data yang Tersedia

Pipeline ini mengambil data lengkap dari Spotify:

**Track Information:**
- Basic: name, duration, popularity, explicit
- Audio Features: danceability, energy, tempo, valence, acousticness, dll
- Multiple artists per track
- Album details: release date, type, label, total tracks
- ISRC code, preview URL, available markets

**Artist Information:**
- Genres, popularity, follower count
- Top artists (short & medium term)

**Listening Context:**
- Playback context (playlist/album yang sedang diputar)
- Device information
- Shuffle/repeat state
- Current playback status

**User Data:**
- Playlists (public & private)
- Saved/liked tracks
- Top tracks by time range

Lihat [DATA_FIELDS.md](DATA_FIELDS.md) untuk dokumentasi lengkap semua field.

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
