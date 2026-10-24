# Cost Optimization Guide - Target: $0/month

Guide to keeping GCP costs at **$0** by staying within the free tier.

## GCP Free Tier Limits (Always Free)

### Cloud Storage
- ✅ **5 GB** storage/month (Standard class, US regions)
- ✅ **5,000** Class A operations/month (writes, lists)
- ✅ **50,000** Class B operations/month (reads)
- ✅ **1 GB** network egress/month to Americas/Asia

### BigQuery
- ✅ **10 GB** storage/month
- ✅ **1 TB** query processing/month

### Compute (legacy: only if you ran Prefect on a VM; not needed with Cloud Run Jobs)
- ✅ **1 e2-micro** instance/month (US regions only)
- ✅ **30 GB** standard persistent disk

## Project Usage Estimation

### Daily Run (for comparison)
```
Data per run:
- 50 tracks × ~1 KB = 50 KB

Monthly (30 days):
- Storage: 50 KB × 30 = 1.5 MB
- Operations: 30 uploads = 30 Class A ops
- BigQuery storage: ~1.5 MB
- BigQuery queries: ~30 queries × 1 MB = 30 MB processed

Status: ✅ 100% FREE (well within limits)
```

### Current Setup (Hourly Run)
```
Data per run:
- 50 tracks × ~1 KB = 50 KB

Monthly (24 runs/day × 30 days = 720 runs):
- Storage: 50 KB × 720 = 36 MB
- Operations: 720 uploads = 720 Class A ops
- BigQuery storage: ~36 MB
- BigQuery queries: ~720 queries × 1 MB = 720 MB processed

Status: ✅ Still FREE (still within limits)
```

### Break-Even Point
You would need to run **100+ times per day** to exceed free tier!

## Cost Optimization Strategies

### 1. Use Standard Storage Class (Default)
```bash
# Already configured in setup
# Standard class is included in free tier
gsutil mb -l US gs://your-bucket
```

### 2. Set Lifecycle Policy (Auto-cleanup)

Delete old files after 90 days to stay under 5 GB:

```bash
# Create lifecycle policy
cat > lifecycle.json << 'EOF'
{
  "lifecycle": {
    "rule": [
      {
        "action": {"type": "Delete"},
        "condition": {
          "age": 90,
          "matchesPrefix": ["raw/spotify/"]
        }
      }
    ]
  }
}
EOF

# Apply to bucket
gsutil lifecycle set lifecycle.json gs://your-bucket-name

# Verify
gsutil lifecycle get gs://your-bucket-name
```

### 3. Optimize BigQuery Queries

The dbt models are already lean, but make sure to:

```sql
-- ✅ GOOD: Filter by date partition
SELECT * FROM table
WHERE DATE(played_at) >= DATE_SUB(CURRENT_DATE(), INTERVAL 7 DAY)

-- ❌ BAD: Full table scan
SELECT * FROM table
```

### 4. Use Partitioned Tables in BigQuery

Update dbt models to use partitioning:

```sql
-- In dbt model config
{{ config(
    materialized='incremental',
    partition_by={
      "field": "played_at",
      "data_type": "timestamp",
      "granularity": "day"
    }
) }}
```

### 5. Compress Data (Optional)

For more efficient storage:

```python
# In gcs_client.py - add compression
import gzip

def upload_json_compressed(self, data: list, prefix: str = "raw") -> str:
    """Upload compressed JSONL"""
    jsonl_content = '\n'.join([json.dumps(record) for record in data])
    
    # Compress
    compressed = gzip.compress(jsonl_content.encode('utf-8'))
    
    filename = f"{prefix}/{date_partition}/spotify_tracks_{timestamp}.jsonl.gz"
    
    blob = self.bucket.blob(filename)
    blob.upload_from_string(
        compressed,
        content_type='application/x-ndjson',
        content_encoding='gzip'
    )
```

**Benefit:** ~70% storage reduction (1.5 MB → 0.5 MB)

### 6. Use a Cloud Run Job (No Always-On Compute)

```bash
# Cloud Scheduler triggers this hourly in a Cloud Run Job; no VM, no Prefect server
python -m flows.spotify_etl --limit 50
```

A run takes seconds, which is far inside the Cloud Run and Cloud Scheduler free tiers (3 free scheduler jobs per billing account). The only likely charge is Artifact Registry storage for the image above 0.5 GB.

**Cost:** ~$0 (set a budget alert anyway)

### 7. Limit Data Retention

Keep only recent data:

```python
# Optional cleanup task. Prefer a GCS lifecycle rule; note that deleting raw files removes the ability to replay them
@task
def cleanup_old_files():
    """Delete files older than 90 days"""
    from datetime import datetime, timedelta
    
    cutoff_date = datetime.now() - timedelta(days=90)
    # Delete old files
```

## Monitoring Usage

### 1. Check Storage Usage

```bash
# Total bucket size
gsutil du -sh gs://your-bucket-name/

# By folder
gsutil du -sh gs://your-bucket-name/raw/spotify/
```

### 2. Check BigQuery Usage

```bash
# Storage usage
bq ls --format=pretty --max_results=1000 spotify_data

# Query usage (last 30 days)
bq ls -j --max_results=100 --format=prettyjson
```

### 3. GCP Console

Visit: https://console.cloud.google.com/billing

- **Billing Reports** → See actual costs
- **Budgets & Alerts** → Set alerts at $1, $5, $10

### 4. Set Budget Alert

```bash
# Create budget alert at $1
gcloud billing budgets create \
  --billing-account=YOUR_BILLING_ACCOUNT_ID \
  --display-name="Spotify Pipeline Budget" \
  --budget-amount=1USD \
  --threshold-rule=percent=50 \
  --threshold-rule=percent=90 \
  --threshold-rule=percent=100
```

## Cost Breakdown (Realistic)

### Scenario 1: Daily Run
```
GCS Storage:     1.5 MB/month    = $0.00 (free tier)
GCS Operations:  30 ops/month    = $0.00 (free tier)
BigQuery Storage: 1.5 MB/month   = $0.00 (free tier)
BigQuery Queries: 30 MB/month    = $0.00 (free tier)
Compute:         Local           = $0.00 (no VM)
Network:         Internal only   = $0.00 (free)
─────────────────────────────────────────────────
TOTAL:                           = $0.00/month ✅
```

### Scenario 2: Hourly Run
```
GCS Storage:     36 MB/month     = $0.00 (free tier)
GCS Operations:  720 ops/month   = $0.00 (free tier)
BigQuery Storage: 36 MB/month    = $0.00 (free tier)
BigQuery Queries: 720 MB/month   = $0.00 (free tier)
Compute:         Local           = $0.00 (no VM)
Network:         Internal only   = $0.00 (free)
─────────────────────────────────────────────────
TOTAL:                           = $0.00/month ✅
```

### Scenario 3: Every 5 Minutes (Extreme)
```
GCS Storage:     432 MB/month    = $0.00 (free tier)
GCS Operations:  8,640 ops/month = $0.17 (exceeds free tier)
BigQuery Storage: 432 MB/month   = $0.00 (free tier)
BigQuery Queries: 8.6 GB/month   = $0.00 (free tier)
Compute:         Local           = $0.00 (no VM)
Network:         Internal only   = $0.00 (free)
─────────────────────────────────────────────────
TOTAL:                           = $0.17/month ⚠️
```

## Recommendations for $0 Cost

### ✅ DO:
1. **Run hourly at most** - 720 runs/month (hourly is needed because the API only returns the last 50 plays)
2. **Use US region** - free tier only in US
3. **Run locally** - no compute costs
4. **Set lifecycle policy** - auto-delete old files
5. **Use partitioned tables** - efficient queries
6. **Monitor usage** - set budget alerts

### ❌ DON'T:
1. **Run too frequently** - stay under 5,000 ops/month
2. **Store forever** - delete old data after 90 days
3. **Use non-US regions** - free tier only in US
4. **Use Nearline/Coldline** - not in free tier
5. **Export data externally** - network egress costs
6. **Use Compute Engine** - unless you need 24/7 worker

## Alternative: Fully Local (100% Free)

If you want **absolute zero cost**:

```bash
# Store locally instead of GCS
# Use DuckDB/SQLite instead of BigQuery
# Run the CLI from cron on your own machine
```

But you lose:
- Cloud backup
- Scalability
- dbt cloud features
- Looker Studio integration

## Conclusion

**With the current setup (hourly Cloud Run Job):**
- ✅ **Cost: $0/month**
- ✅ Well within free tier limits
- ✅ Room to scale 10x before any cost
- ✅ No credit card charges

**To maintain $0 cost:**
1. Keep the hourly schedule (720 runs/month is well within limits)
2. Use a lifecycle policy to move or expire old raw files if storage grows
3. Use a Cloud Run Job, not a VM
4. Set a budget alert and check usage monthly

**You're safe!** 🎉
