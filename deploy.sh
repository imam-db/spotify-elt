#!/bin/bash

# Deployment script untuk Spotify Data Pipeline

echo "🚀 Deploying Spotify Data Pipeline..."

# Check environment variables
if [ -z "$SPOTIFY_CLIENT_ID" ] || [ -z "$GCP_PROJECT_ID" ]; then
    echo "❌ Error: Required environment variables not set"
    echo "Please set: SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET, GCP_PROJECT_ID, GCS_BUCKET_NAME"
    exit 1
fi

# Install dependencies
echo "📦 Installing Python dependencies..."
pip install -r requirements.txt

# Setup dbt
echo "🔧 Setting up dbt..."
cd dbt_spotify
dbt deps
dbt debug

# Run dbt models
echo "🏗️  Building dbt models..."
dbt run
dbt test

cd ..

# Deploy Prefect flow
echo "☁️  Deploying Prefect flow..."
prefect deploy --all

echo "✅ Deployment complete!"
echo ""
echo "Next steps:"
echo "1. Start a Prefect worker: prefect worker start --pool default"
echo "2. Monitor flows at: https://app.prefect.cloud"
echo "3. Connect Looker Studio to BigQuery marts tables"
