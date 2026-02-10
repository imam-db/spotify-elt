# Quick Start Guide

Panduan cepat untuk menjalankan Spotify ELT Pipeline dalam 15 menit.

## Prerequisites

- Python 3.12+
- Google Cloud Project
- Spotify Developer Account
- Git

## Step 1: Clone & Setup (2 menit)

### Option A: Menggunakan uv (Recommended - Super Cepat!)

```bash
# Install uv (jika belum)
# Windows (PowerShell)
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

# Clone repository
git clone <your-repo-url>
cd spotify-data-pipeline

# Sync dependencies (otomatis create venv + install)
uv sync

# Activate virtual environment
# Windows
.venv\Scripts\activate
```

### Option B: Menggunakan pip (Traditional)

```bash
# Clone repository
git clone <your-repo-url>
cd spotify-data-pipeline

# Create virtual environment
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Step 2: Spotify API Setup (3 menit)

1. Buka [Spotify Developer Dashboard](https://developer.spotify.com/dashboard)
2. Klik "Create App"
3. Isi form:
   - App name: "Spotify Data Pipeline"
   - Redirect URI: `http://localhost:8888/callback`
4. Copy **Client ID** dan **Client Secret**

## Step 3: Google Cloud Setup (5 menit)

```bash
# Set environment variables
export GCP_PROJECT_ID="your-project-id"
export GCS_BUCKET_NAME="spotify-data-$(date +%s)"

# Run setup script
chmod +x setup_gcp.sh
./setup_gcp.sh

# Create service account
gcloud iam service-accounts create spotify-pipeline \
  --display-name="Spotify Data Pipeline"

# Grant permissions (hanya GCS untuk ELT, BigQuery diakses oleh dbt)
gcloud projects add-iam-policy-binding $GCP_PROJECT_ID \
  --member="serviceAccount:spotify-pipeline@$GCP_PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/storage.admin"

# Download key
gcloud iam service-accounts keys create spotify-sa-key.json \
  --iam-account=spotify-pipeline@$GCP_PROJECT_ID.iam.gserviceaccount.com

export GOOGLE_APPLICATION_CREDENTIALS="$(pwd)/spotify-sa-key.json"
```

## Step 4: Configure Environment (1 menit)

```bash
# Copy example env file
cp .env.example .env

# Edit .env dengan credentials kamu
nano .env  # atau text editor favorit
```

Isi dengan:
```bash
SPOTIFY_CLIENT_ID=your_client_id
SPOTIFY_CLIENT_SECRET=your_client_secret
SPOTIFY_REDIRECT_URI=http://localhost:8888/callback

GOOGLE_APPLICATION_CREDENTIALS=./spotify-sa-key.json
GCS_BUCKET_NAME=your-bucket-name
```

## Step 5: Test Run (2 menit)

```bash
# Dengan uv
uv run python flows/spotify_etl.py

# Atau dengan python biasa (pastikan venv aktif)
python flows/spotify_etl.py
```

Expected output:
```
🎵 Starting Spotify ELT Pipeline...
📥 Extracting data from Spotify API...
✅ Extracted 50 tracks
☁️  Uploading to Google Cloud Storage...
✅ Uploaded to gs://your-bucket/raw/spotify/2024/01/15/...
🎉 Pipeline completed successfully!
💡 Run 'dbt run' to transform data in BigQuery
```

## Step 6: Setup dbt (2 menit)

dbt akan membaca data dari GCS dan melakukan transformasi di BigQuery.

```bash
cd dbt_spotify

# Test connection
dbt debug

# Run models (ini akan load dari GCS ke BigQuery dan transform)
dbt run

# Run tests
dbt test
```

## Step 7: Deploy to Prefect (Optional)

### Setup Prefect Local Server

**Terminal 1 - Start Server:**
```bash
prefect server start
```
Server akan running di `http://127.0.0.1:4200`

**Terminal 2 - Deploy & Start Worker:**
```bash
# Create work pool
prefect work-pool create default --type process

# Deploy flow
prefect deploy --all

# Start worker
prefect worker start --pool default
```

Flow akan otomatis run setiap hari jam 2 pagi UTC.

**Monitoring:**
- Buka `http://127.0.0.1:4200` untuk Prefect UI
- Lihat flow runs, logs, dan metrics

Lihat [PREFECT_SETUP.md](PREFECT_SETUP.md) untuk dokumentasi lengkap.

## Step 8: Setup Looker Studio

1. Buka [Looker Studio](https://lookerstudio.google.com)
2. Create new report
3. Add data source → BigQuery
4. Select project: `your-project-id`
5. Select dataset: `spotify_data`
6. Select table: `marts_top_artists_daily` atau `marts_listening_patterns`

### Recommended Charts

**Top Artists Dashboard**:
- Bar chart: Top 10 artists (by play_count)
- Time series: Plays over time
- Scorecard: Total unique artists

**Listening Patterns Dashboard**:
- Heatmap: Hour vs Day of Week
- Line chart: Plays by hour
- Pie chart: Weekend vs Weekday

## Verification Checklist

- [ ] Spotify API credentials working
- [ ] GCS bucket created
- [ ] Pipeline runs successfully (data di GCS)
- [ ] dbt models run successfully
- [ ] Data visible in BigQuery (setelah dbt run)
- [ ] Looker Studio connected

## Troubleshooting

### "Spotify authentication failed"
```bash
# Delete cache and re-authenticate
rm -rf .cache .spotify_caches/
python flows/spotify_etl.py
```

### "GCS permission denied"
```bash
# Verify service account permissions
gcloud projects get-iam-policy $GCP_PROJECT_ID \
  --flatten="bindings[].members" \
  --filter="bindings.members:spotify-pipeline@*"
```

### "BigQuery table not found"
```bash
# Table dibuat oleh dbt, pastikan sudah run dbt
cd dbt_spotify && dbt run
```

### "dbt connection failed"
```bash
# Check profiles.yml
cat dbt_spotify/profiles.yml

# Test connection
cd dbt_spotify && dbt debug
```

## Next Steps

1. **Schedule daily runs**: Pipeline sudah configured untuk run jam 2 pagi
2. **Customize dbt models**: Edit SQL di `dbt_spotify/models/marts/`
3. **Build dashboards**: Create visualizations di Looker Studio
4. **Add monitoring**: Setup alerts di Prefect Cloud
5. **Extend pipeline**: Add more Spotify endpoints (playlists, audio features)

## Support

- Prefect Docs: https://docs.prefect.io
- dbt Docs: https://docs.getdbt.com
- Spotify API: https://developer.spotify.com/documentation/web-api
- BigQuery: https://cloud.google.com/bigquery/docs

Happy analyzing! 🎵📊
