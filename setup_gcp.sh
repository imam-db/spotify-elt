#!/bin/bash

# Script untuk setup Google Cloud resources

set -e

echo "🔧 Setting up Google Cloud resources..."

# Check if gcloud is installed
if ! command -v gcloud &> /dev/null; then
    echo "❌ gcloud CLI not found. Please install it first:"
    echo "https://cloud.google.com/sdk/docs/install"
    exit 1
fi

# Check environment variables
if [ -z "$GCP_PROJECT_ID" ]; then
    echo "❌ GCP_PROJECT_ID not set"
    exit 1
fi

if [ -z "$GCS_BUCKET_NAME" ]; then
    echo "❌ GCS_BUCKET_NAME not set"
    exit 1
fi

# Set project
echo "📋 Setting GCP project to $GCP_PROJECT_ID..."
gcloud config set project $GCP_PROJECT_ID

# Enable required APIs
echo "🔌 Enabling required APIs..."
gcloud services enable storage.googleapis.com
gcloud services enable bigquery.googleapis.com
gcloud services enable bigquerydatatransfer.googleapis.com

# Create GCS bucket
echo "🪣 Creating GCS bucket: $GCS_BUCKET_NAME..."
if gsutil ls -b gs://$GCS_BUCKET_NAME 2>/dev/null; then
    echo "✅ Bucket already exists"
else
    gsutil mb -l US gs://$GCS_BUCKET_NAME
    echo "✅ Bucket created"
fi

# Set lifecycle policy to auto-delete old files (keep costs at $0)
echo "♻️  Setting lifecycle policy (auto-delete after 90 days)..."
cat > /tmp/lifecycle.json << 'EOF'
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

gsutil lifecycle set /tmp/lifecycle.json gs://$GCS_BUCKET_NAME
rm /tmp/lifecycle.json
echo "✅ Lifecycle policy set"

# Create BigQuery dataset
echo "📊 Creating BigQuery dataset: spotify_data..."
bq mk --dataset \
    --location=US \
    --description="Spotify listening data" \
    $GCP_PROJECT_ID:spotify_data || echo "✅ Dataset already exists"

echo ""
echo "✅ GCP setup complete!"
echo ""
echo "💰 Cost Optimization:"
echo "   - Lifecycle policy: Auto-delete files after 90 days"
echo "   - Region: US (free tier eligible)"
echo "   - Expected cost: $0/month (within free tier)"
echo ""
echo "Next steps:"
echo "1. Create a service account:"
echo "   gcloud iam service-accounts create spotify-pipeline \\"
echo "     --display-name='Spotify Data Pipeline'"
echo ""
echo "2. Grant permissions:"
echo "   gcloud projects add-iam-policy-binding $GCP_PROJECT_ID \\"
echo "     --member='serviceAccount:spotify-pipeline@$GCP_PROJECT_ID.iam.gserviceaccount.com' \\"
echo "     --role='roles/storage.admin'"
echo ""
echo "   gcloud projects add-iam-policy-binding $GCP_PROJECT_ID \\"
echo "     --member='serviceAccount:spotify-pipeline@$GCP_PROJECT_ID.iam.gserviceaccount.com' \\"
echo "     --role='roles/bigquery.admin'"
echo ""
echo "3. Create and download key:"
echo "   gcloud iam service-accounts keys create spotify-sa-key.json \\"
echo "     --iam-account=spotify-pipeline@$GCP_PROJECT_ID.iam.gserviceaccount.com"
