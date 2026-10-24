#!/bin/bash

# Set up BigQuery datasets for the Spotify data pipeline
# Run: bash setup_bigquery.sh

PROJECT_ID="spotify-data-pipeline-447607"
LOCATION="us-central1"

echo "🔧 Setting up BigQuery datasets..."

# Create raw dataset
echo "Creating spotify_raw dataset..."
bq mk --dataset \
  --location=$LOCATION \
  --description="Raw Spotify data from GCS" \
  $PROJECT_ID:spotify_raw

# Create staging dataset
echo "Creating spotify_staging dataset..."
bq mk --dataset \
  --location=$LOCATION \
  --description="Staging tables for dbt transformations" \
  $PROJECT_ID:spotify_staging

# Create marts dataset
echo "Creating spotify_marts dataset..."
bq mk --dataset \
  --location=$LOCATION \
  --description="Final analytics tables" \
  $PROJECT_ID:spotify_marts

echo "✅ BigQuery datasets created successfully!"
echo ""
echo "Datasets:"
echo "  - $PROJECT_ID:spotify_raw"
echo "  - $PROJECT_ID:spotify_staging"
echo "  - $PROJECT_ID:spotify_marts"
