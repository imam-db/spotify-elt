# Google Cloud Storage Setup Guide

> **Legacy / historical.** This document describes an older setup (Prefect server/worker, service-account key files, `YYYY/MM/DD` raw layout, or menu scripts) that the pipeline no longer uses. The current setup is in the [README](../../README.md): single CLI `python -m flows.spotify_etl`, Cloud Scheduler → Cloud Run Job, Application Default Credentials, Spotify refresh token from env, and `dt=` partitioned raw files read through a BigQuery external table.

Step-by-step guide for setting up the GCS bucket and service account.

## Prerequisites

- Google Cloud Project (create one at [console.cloud.google.com](https://console.cloud.google.com))
- Billing enabled on the project
- Google Cloud SDK installed

## Step 1: Install Google Cloud SDK

### Windows
```powershell
# Download the installer from:
# https://cloud.google.com/sdk/docs/install

# Or use Chocolatey
choco install gcloudsdk
```

### Verify Installation
```bash
gcloud --version
```

## Step 2: Login & Setup Project

```bash
# Log in to Google Cloud
gcloud auth login

# List projects
gcloud projects list

# Set active project
gcloud config set project YOUR_PROJECT_ID

# Verify
gcloud config get-value project
```

## Step 3: Enable Required APIs

```bash
# Enable Cloud Storage API
gcloud services enable storage.googleapis.com

# Enable BigQuery API (for dbt later)
gcloud services enable bigquery.googleapis.com

# Verify enabled services
gcloud services list --enabled
```

## Step 4: Create GCS Bucket

```bash
# Set bucket name (must be globally unique)
export GCS_BUCKET_NAME="spotify-data-$(whoami)-$(date +%s)"

# Windows PowerShell
$env:GCS_BUCKET_NAME="spotify-data-yourusername"

# Create bucket
gsutil mb -l US gs://$GCS_BUCKET_NAME

# Verify bucket created
gsutil ls

# Check bucket details
gsutil ls -L -b gs://$GCS_BUCKET_NAME
```

### Bucket Naming Rules:
- Must be globally unique
- 3-63 characters
- Lowercase letters, numbers, hyphens, underscores
- Cannot start with "goog" prefix
- Cannot contain "google"

**Recommended format:** `spotify-data-yourname` or `spotify-data-yourcompany`

## Step 5: Create Service Account

```bash
# Create service account
gcloud iam service-accounts create spotify-pipeline \
  --display-name="Spotify Data Pipeline" \
  --description="Service account for Spotify ELT pipeline"

# Verify created
gcloud iam service-accounts list
```

## Step 6: Grant Permissions

```bash
# Get project ID
export GCP_PROJECT_ID=$(gcloud config get-value project)

# Grant Storage Admin role
gcloud projects add-iam-policy-binding $GCP_PROJECT_ID \
  --member="serviceAccount:spotify-pipeline@$GCP_PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/storage.admin"

# Verify permissions
gcloud projects get-iam-policy $GCP_PROJECT_ID \
  --flatten="bindings[].members" \
  --filter="bindings.members:spotify-pipeline@*"
```

## Step 7: Create & Download Key

```bash
# Create key file
gcloud iam service-accounts keys create spotify-sa-key.json \
  --iam-account=spotify-pipeline@$GCP_PROJECT_ID.iam.gserviceaccount.com

# Verify key created
ls -lh spotify-sa-key.json

# IMPORTANT: Keep this file secure!
# Add to .gitignore (already done)
```

## Step 8: Configure Environment

Update `.env` file:

```bash
# Google Cloud Storage
GOOGLE_APPLICATION_CREDENTIALS=./spotify-sa-key.json
GCS_BUCKET_NAME=your-bucket-name
```

## Step 9: Test Connection

```bash
# Run test script
uv run python test_gcs_connection.py

# Or with python
python test_gcs_connection.py
```

Expected output:
```
🧪 Testing GCS connection to bucket: spotify-data-yourname
--------------------------------------------------

1️⃣ Initializing GCS client...
✅ Client initialized

2️⃣ Checking if bucket exists...
✅ Bucket 'spotify-data-yourname' exists

3️⃣ Testing upload...
✅ Uploaded test file to: gs://spotify-data-yourname/test/2024/01/15/...

4️⃣ Getting file metadata...
✅ File size: 0.0 MB
   Created: 2024-01-15T10:30:00Z
   Content-Type: application/x-ndjson

5️⃣ Testing download...
✅ Downloaded 2 records
   First record: Test Song

6️⃣ Listing files in 'test' prefix...
✅ Found 1 files
   1. gs://spotify-data-yourname/test/2024/01/15/...

7️⃣ Cleaning up test file...
✅ Deleted test file

==================================================
🎉 All GCS tests passed!
==================================================
```

## Bucket Structure

After a pipeline run, the folder structure in GCS is:

```
gs://your-bucket-name/
├── raw/
│   └── spotify/
│       └── 2024/
│           └── 01/
│               └── 15/
│                   ├── spotify_tracks_20240115_020000.jsonl
│                   ├── spotify_tracks_20240115_020100.jsonl
│                   └── ...
└── test/  (for testing, can be deleted)
```

## Useful Commands

### List files in bucket
```bash
gsutil ls gs://your-bucket-name/

# Recursive
gsutil ls -r gs://your-bucket-name/

# With details
gsutil ls -l gs://your-bucket-name/raw/spotify/
```

### Download file
```bash
gsutil cp gs://your-bucket-name/raw/spotify/2024/01/15/file.jsonl ./
```

### Delete file
```bash
gsutil rm gs://your-bucket-name/path/to/file.jsonl
```

### Delete folder
```bash
gsutil rm -r gs://your-bucket-name/test/
```

### Get bucket info
```bash
gsutil du -sh gs://your-bucket-name/
```

### Set lifecycle policy (auto-delete old files)
```bash
# Create lifecycle.json
cat > lifecycle.json << EOF
{
  "lifecycle": {
    "rule": [
      {
        "action": {"type": "Delete"},
        "condition": {"age": 90}
      }
    ]
  }
}
EOF

# Apply policy
gsutil lifecycle set lifecycle.json gs://your-bucket-name/
```

## Cost Optimization

### Storage Classes
- **Standard**: Frequent access (default)
- **Nearline**: Access < 1x/month (cheaper)
- **Coldline**: Access < 1x/quarter (cheapest)
- **Archive**: Long-term backup

### Lifecycle Rules
Auto-delete or move to cheaper storage after X days:

```json
{
  "lifecycle": {
    "rule": [
      {
        "action": {"type": "SetStorageClass", "storageClass": "NEARLINE"},
        "condition": {"age": 30}
      },
      {
        "action": {"type": "Delete"},
        "condition": {"age": 365}
      }
    ]
  }
}
```

### Estimated Costs (US region)
- Storage: $0.020/GB/month (Standard)
- Operations: ~$0.05/10k operations
- Network: Free within GCP

**Example:** 1GB data/day = ~30GB/month = ~$0.60/month

## Troubleshooting

### "Permission denied" error
```bash
# Check service account permissions
gcloud projects get-iam-policy $GCP_PROJECT_ID \
  --flatten="bindings[].members" \
  --filter="bindings.members:spotify-pipeline@*"

# Re-grant permissions
gcloud projects add-iam-policy-binding $GCP_PROJECT_ID \
  --member="serviceAccount:spotify-pipeline@$GCP_PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/storage.admin"
```

### "Bucket not found" error
```bash
# List all buckets
gsutil ls

# Create bucket if missing
gsutil mb -l US gs://your-bucket-name
```

### "Invalid credentials" error
```bash
# Check credentials file exists
ls -l spotify-sa-key.json

# Verify GOOGLE_APPLICATION_CREDENTIALS in .env
cat .env | grep GOOGLE_APPLICATION_CREDENTIALS

# Test authentication
gcloud auth application-default print-access-token
```

### "Bucket name already exists"
Bucket names are globally unique. Try:
- Add your username: `spotify-data-yourname`
- Add timestamp: `spotify-data-$(date +%s)`
- Add random suffix: `spotify-data-abc123`

## Security Best Practices

1. **Never commit service account key to git**
   - Already in `.gitignore`
   - Use secret management in production

2. **Use least privilege**
   - Only grant necessary permissions
   - Use separate service accounts per environment

3. **Rotate keys regularly**
   ```bash
   # Delete old key
   gcloud iam service-accounts keys delete KEY_ID \
     --iam-account=spotify-pipeline@$GCP_PROJECT_ID.iam.gserviceaccount.com
   
   # Create new key
   gcloud iam service-accounts keys create spotify-sa-key-new.json \
     --iam-account=spotify-pipeline@$GCP_PROJECT_ID.iam.gserviceaccount.com
   ```

4. **Enable audit logging**
   - Already enabled by default for admin activities
   - Monitor access in Cloud Console

## Next Steps

- [ ] GCS bucket created
- [ ] Service account configured
- [ ] Test connection successful
- [ ] Ready to run pipeline!

Run the pipeline:
```bash
uv run python flows/spotify_etl.py
```

Check data in GCS:
```bash
gsutil ls -r gs://your-bucket-name/raw/spotify/
```
