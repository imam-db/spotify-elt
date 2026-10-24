# Prefect Setup Guide - Local Server

> **Legacy / historical.** This document describes an older setup (Prefect server/worker, service-account key files, `YYYY/MM/DD` raw layout, or menu scripts) that the pipeline no longer uses. The current setup is in the [README](../../README.md): single CLI `python -m flows.spotify_etl`, Cloud Scheduler → Cloud Run Job, Application Default Credentials, Spotify refresh token from env, and `dt=` partitioned raw files read through a BigQuery external table.

Guide for setting up Prefect with a local server (without Prefect Cloud).

## Prerequisites

- Python 3.12+
- Dependencies installed (`uv sync` or `pip install -r requirements.txt`)

## Setup Prefect Local Server

### 1. Start Prefect Server

Open a first terminal and run:

```bash
# Start Prefect server
prefect server start
```

The server will run at `http://127.0.0.1:4200`

**Expected output:**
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

If it is not set yet, run:

```bash
prefect config set PREFECT_API_URL=http://127.0.0.1:4200/api
```

Check the configuration:
```bash
prefect config view
```

### 3. Create Work Pool

Open a second terminal (keep the server running):

```bash
# Create default work pool
prefect work-pool create default --type process
```

Skip this step if it already exists.

### 4. Deploy Flow

```bash
# Deploy the flow from prefect.yaml
prefect deploy --all

# Or deploy a specific flow
prefect deploy flows/spotify_etl.py:spotify_elt_flow -n spotify-etl-daily
```

**Expected output:**
```
Successfully created/updated deployment 'spotify-elt-flow/spotify-etl-daily'
```

### 5. Start Worker

Open a third terminal:

```bash
# Start a worker to execute flows
prefect worker start --pool default
```

**Expected output:**
```
Starting worker for work pool 'default'...
Worker started! Polling for work...
```

## Running Flows

### Option 1: Manual Run (Without a Deployment)

Langsung run Python script:

```bash
uv run python flows/spotify_etl.py
# Or: python flows/spotify_etl.py
```

**Keuntungan:**
- Simple, langsung run
- Good for testing

**Kekurangan:**
- No scheduling
- No automatic retries
- No monitoring in the UI

### Option 2: Run via Prefect UI

1. Open the browser: `http://127.0.0.1:4200`
2. Click "Deployments"
3. Select "spotify-etl-daily"
4. Click "Run" → "Quick Run"

### Option 3: Run via CLI

```bash
# Run deployment
prefect deployment run 'spotify-elt-flow/spotify-etl-daily'

# Run with custom parameters
prefect deployment run 'spotify-elt-flow/spotify-etl-daily' --param limit=30
```

### Option 4: Scheduled Run

The flow runs automatically on the schedule in `prefect.yaml`:
- **Schedule**: Every day at 2 AM UTC
- **Cron**: `0 2 * * *`

## Monitoring

### Prefect UI Dashboard

Open `http://127.0.0.1:4200` to see:

- **Flow Runs**: History of all runs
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

# The flow runs automatically on schedule
# Or trigger it manually via the UI/CLI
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
# Prefect configuration (optional for local)
PREFECT_API_URL=http://127.0.0.1:4200/api
```

## Troubleshooting

### "Connection refused" Error
```bash
# Make sure the server is running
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
# Check logs in the UI or CLI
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
# Stop server: Ctrl+C in the server terminal
# Stop worker: Ctrl+C in the worker terminal

# Or kill the process
# Windows
taskkill /F /IM prefect.exe

# Linux/Mac
pkill -f "prefect server"
pkill -f "prefect worker"
```

## Next Steps

- [ ] Setup monitoring alerts
- [ ] Add more flows (top tracks, audio features, etc.)
- [ ] Configure retry policies
- [ ] Add data quality checks
- [ ] Setup backup/restore procedures

## Prefect Cloud (Optional)

If you want to use Prefect Cloud (managed service):

```bash
# Login
prefect cloud login

# Deploy (same as local)
prefect deploy --all

# Start worker (on any laptop/server)
prefect worker start --pool default
```

**Keuntungan Prefect Cloud:**
- No need to run local server
- Better monitoring & alerting
- Team collaboration
- Automations & webhooks
- Free tier available

For this project, though, **a local server is enough**.
