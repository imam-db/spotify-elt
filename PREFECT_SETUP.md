# Prefect Setup Guide - Local Server

Guide untuk setup Prefect dengan local server (tanpa Prefect Cloud).

## Prerequisites

- Python 3.12+
- Dependencies sudah terinstall (`uv sync` atau `pip install -r requirements.txt`)

## Setup Prefect Local Server

### 1. Start Prefect Server

Buka terminal pertama dan jalankan:

```bash
# Start Prefect server
prefect server start
```

Server akan running di `http://127.0.0.1:4200`

**Output yang diharapkan:**
```
 ___ ___ ___ ___ ___ ___ _____
| _ \ _ \ __| __| __/ __|_   _|
|  _/   / _|| _|| _| (__  | |
|_| |_|_\___|_| |___\___| |_|

Configure Prefect to communicate with the server with:

    prefect config set PREFECT_API_URL=http://127.0.0.1:4200/api

View the API reference documentation at http://127.0.0.1:4200/docs

Check out the dashboard at http://127.0.0.1:4200
```

### 2. Configure Prefect API URL (Optional)

Jika belum set, jalankan:

```bash
prefect config set PREFECT_API_URL=http://127.0.0.1:4200/api
```

Cek konfigurasi:
```bash
prefect config view
```

### 3. Create Work Pool

Buka terminal kedua (biarkan server tetap running):

```bash
# Create default work pool
prefect work-pool create default --type process
```

Atau kalau sudah ada, skip step ini.

### 4. Deploy Flow

```bash
# Deploy flow dari prefect.yaml
prefect deploy --all

# Atau deploy specific flow
prefect deploy flows/spotify_etl.py:spotify_elt_flow -n spotify-etl-daily
```

**Output yang diharapkan:**
```
Successfully created/updated deployment 'spotify-elt-flow/spotify-etl-daily'
```

### 5. Start Worker

Buka terminal ketiga:

```bash
# Start worker untuk execute flows
prefect worker start --pool default
```

**Output yang diharapkan:**
```
Starting worker for work pool 'default'...
Worker started! Polling for work...
```

## Running Flows

### Option 1: Manual Run (Tanpa Deployment)

Langsung run Python script:

```bash
uv run python flows/spotify_etl.py
# Atau: python flows/spotify_etl.py
```

**Keuntungan:**
- Simple, langsung run
- Bagus untuk testing

**Kekurangan:**
- Tidak ada scheduling
- Tidak ada retry otomatis
- Tidak ada monitoring di UI

### Option 2: Run via Prefect UI

1. Buka browser: `http://127.0.0.1:4200`
2. Klik "Deployments"
3. Pilih "spotify-etl-daily"
4. Klik "Run" → "Quick Run"

### Option 3: Run via CLI

```bash
# Run deployment
prefect deployment run 'spotify-elt-flow/spotify-etl-daily'

# Run dengan custom parameters
prefect deployment run 'spotify-elt-flow/spotify-etl-daily' --param limit=30
```

### Option 4: Scheduled Run

Flow akan otomatis run sesuai schedule di `prefect.yaml`:
- **Schedule**: Setiap hari jam 2 pagi UTC
- **Cron**: `0 2 * * *`

## Monitoring

### Prefect UI Dashboard

Buka `http://127.0.0.1:4200` untuk melihat:

- **Flow Runs**: History semua runs
- **Deployments**: Deployed flows
- **Work Pools**: Worker status
- **Logs**: Real-time logs
- **Task Run Details**: Individual task status

### CLI Monitoring

```bash
# List recent flow runs
prefect flow-run ls

# Get flow run details
prefect flow-run inspect <flow-run-id>

# View logs
prefect flow-run logs <flow-run-id>
```

## Architecture

```
┌─────────────────────┐
│  Prefect Server     │  ← http://127.0.0.1:4200
│  (Orchestration)    │
└──────────┬──────────┘
           │
           │ API
           │
┌──────────▼──────────┐
│   Work Pool         │
│   (default)         │
└──────────┬──────────┘
           │
           │ Polling
           │
┌──────────▼──────────┐
│   Worker Process    │  ← prefect worker start
│   (Execute Flows)   │
└──────────┬──────────┘
           │
           │ Run
           │
┌──────────▼──────────┐
│  spotify_elt_flow   │  ← Your flow
│  (Extract → GCS)    │
└─────────────────────┘
```

## Typical Workflow

### Development
```bash
# Terminal 1: Start server (once)
prefect server start

# Terminal 2: Run flow directly for testing
uv run python flows/spotify_etl.py
```

### Production (Local)
```bash
# Terminal 1: Start server
prefect server start

# Terminal 2: Deploy
prefect deploy --all

# Terminal 3: Start worker
prefect worker start --pool default

# Flow akan run otomatis sesuai schedule
# Atau trigger manual via UI/CLI
```

## Configuration Files

### prefect.yaml
```yaml
deployments:
  - name: spotify-etl-daily
    entrypoint: flows/spotify_etl.py:spotify_elt_flow
    work_pool:
      name: default
    schedule:
      cron: "0 2 * * *"  # Daily at 2 AM UTC
      timezone: "UTC"
    parameters:
      limit: 50
```

### .env (Optional)
```bash
# Prefect configuration (optional untuk local)
PREFECT_API_URL=http://127.0.0.1:4200/api
```

## Troubleshooting

### "Connection refused" Error
```bash
# Pastikan server running
prefect server start

# Set API URL
prefect config set PREFECT_API_URL=http://127.0.0.1:4200/api
```

### Worker Not Picking Up Runs
```bash
# Check work pool exists
prefect work-pool ls

# Create if not exists
prefect work-pool create default --type process

# Restart worker
prefect worker start --pool default
```

### Flow Run Failed
```bash
# Check logs di UI atau CLI
prefect flow-run logs <flow-run-id>

# Check task details
prefect flow-run inspect <flow-run-id>
```

### Database Issues
```bash
# Reset Prefect database (WARNING: deletes all data)
prefect server database reset -y
```

## Stopping Services

```bash
# Stop server: Ctrl+C di terminal server
# Stop worker: Ctrl+C di terminal worker

# Atau kill process
# Windows
taskkill /F /IM prefect.exe

# Linux/Mac
pkill -f "prefect server"
pkill -f "prefect worker"
```

## Next Steps

- [ ] Setup monitoring alerts
- [ ] Add more flows (top tracks, audio features, dll)
- [ ] Configure retry policies
- [ ] Add data quality checks
- [ ] Setup backup/restore procedures

## Prefect Cloud (Optional)

Kalau mau pakai Prefect Cloud (managed service):

```bash
# Login
prefect cloud login

# Deploy (sama seperti local)
prefect deploy --all

# Start worker (bisa di laptop/server manapun)
prefect worker start --pool default
```

**Keuntungan Prefect Cloud:**
- No need to run local server
- Better monitoring & alerting
- Team collaboration
- Automations & webhooks
- Free tier available

Tapi untuk project ini, **local server sudah cukup**.
