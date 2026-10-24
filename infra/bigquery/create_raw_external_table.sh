#!/usr/bin/env bash
# Create/refresh the raw external table. Uses your gcloud ADC login; no keys.
set -euo pipefail
: "${GCP_PROJECT_ID:?set GCP_PROJECT_ID}" "${GCS_BUCKET_NAME:?set GCS_BUCKET_NAME}"
export BQ_RAW_DATASET="${BQ_RAW_DATASET:-spotify_raw}" BQ_LOCATION="${BQ_LOCATION:-US}"
envsubst < "$(dirname "$0")/raw_external_table.sql" \
  | bq query --project_id="$GCP_PROJECT_ID" --location="$BQ_LOCATION" --use_legacy_sql=false
