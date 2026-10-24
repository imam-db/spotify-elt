-- Raw layer: BigQuery external table over the immutable GCS landing zone.
-- Replace the placeholders, or run infra/bigquery/create_raw_external_table.sh.
--   ${GCP_PROJECT_ID}   e.g. my-project
--   ${BQ_RAW_DATASET}   e.g. spotify_raw
--   ${GCS_BUCKET_NAME}  e.g. my-bucket
-- No data is copied; queries read the JSONL files directly. `dt` comes from
-- the dt=YYYY-MM-DD folder (hive partitioning), so filtering on dt prunes files.

CREATE SCHEMA IF NOT EXISTS `${GCP_PROJECT_ID}.${BQ_RAW_DATASET}`;

CREATE OR REPLACE EXTERNAL TABLE `${GCP_PROJECT_ID}.${BQ_RAW_DATASET}.recently_played`
(
  played_at STRING,
  track_id STRING,
  track_name STRING,
  artist_id STRING,
  artist_name STRING,
  album_id STRING,
  album_name STRING,
  duration_ms INT64,
  popularity INT64,
  explicit BOOL,
  ingestion_timestamp STRING,
  _loaded_at STRING,
  _batch_id STRING
)
WITH PARTITION COLUMNS (dt DATE)
OPTIONS (
  format = 'NEWLINE_DELIMITED_JSON',
  uris = ['gs://${GCS_BUCKET_NAME}/raw/spotify/recently_played/*'],
  hive_partition_uri_prefix = 'gs://${GCS_BUCKET_NAME}/raw/spotify/recently_played',
  require_hive_partition_filter = false,
  ignore_unknown_values = true
);
