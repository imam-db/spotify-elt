# Architecture Documentation

## Overview

Pipeline ini mengimplementasikan modern ELT stack untuk menganalisis data listening Spotify secara end-to-end.

## Data Flow

```
┌─────────────┐
│ Spotify API │
└──────┬──────┘
       │ Extract (Prefect Task)
       │ Recently Played Tracks (JSON)
       ▼
┌─────────────────┐
│ Google Cloud    │
│ Storage (GCS)   │ ← Raw Data Lake
└──────┬──────────┘
       │
       │ dbt Source (External Table)
       │ Load + Transform
       ▼
┌─────────────────┐
│ BigQuery        │
│ Staging Tables  │ ← Data Warehouse
└──────┬──────────┘
       │ Transform (dbt)
       │ SQL Models
       ▼
┌─────────────────┐
│ BigQuery        │
│ Marts Tables    │ ← Analytics Layer
└──────┬──────────┘
       │ Visualize
       ▼
┌─────────────────┐
│ Looker Studio   │ ← BI Layer
└─────────────────┘
```

## Components

### 1. Orchestration Layer (Prefect)

**Purpose**: Workflow orchestration, scheduling, monitoring

**Key Features**:
- Task retries dengan exponential backoff
- Caching untuk menghindari duplicate API calls
- Logging dan monitoring
- Scheduled runs (daily at 2 AM UTC)

**Tasks**:
- `extract_spotify_data`: Fetch dari Spotify API
- `load_to_gcs`: Upload JSON ke GCS

**Note**: Load ke BigQuery dan transformasi dilakukan oleh dbt, bukan Prefect

### 2. Storage Layer (GCS)

**Purpose**: Raw data lake, immutable storage

**Structure**:
```
gs://bucket-name/
└── raw/
    └── spotify/
        └── YYYY/
            └── MM/
                └── DD/
                    └── spotify_tracks_YYYYMMDD_HHMMSS.json
```

**Benefits**:
- Audit trail (semua raw data tersimpan)
- Reprocessing capability
- Cost-effective storage
- Partitioned by date untuk efficient querying

### 3. Data Warehouse (BigQuery)

**Purpose**: Scalable analytics database

**Schema**:

Data di-load dari GCS ke BigQuery melalui dbt external tables atau sources.
dbt membaca JSON dari GCS dan melakukan transformasi langsung di BigQuery.

#### Staging Tables
Dibuat oleh dbt dari GCS sources

#### Marts Tables
Hasil transformasi dbt

### 4. Transformation Layer (dbt)

**Purpose**: Data modeling, business logic, data quality

**Models**:

#### Staging Layer
- `stg_spotify_tracks`: Clean dan normalize raw data
  - Trim whitespace
  - Convert durations
  - Extract date/time components

#### Marts Layer
- `top_artists_daily`: Top 10 artists per hari
- `listening_patterns`: Pola mendengarkan per jam/hari
- `track_popularity`: Analisis popularitas track

**Benefits**:
- Version controlled transformations
- Data lineage
- Built-in testing
- Documentation

### 5. Visualization Layer (Looker Studio)

**Purpose**: Business intelligence dan dashboards

**Recommended Dashboards**:
1. **Listening Overview**
   - Total plays per day
   - Top artists
   - Listening time trends

2. **Artist Analysis**
   - Artist popularity over time
   - Genre distribution
   - Discovery patterns

3. **Temporal Patterns**
   - Heatmap: Hour vs Day of Week
   - Peak listening times
   - Weekend vs weekday patterns

## Data Quality

### dbt Tests
- Not null checks pada key fields
- Uniqueness tests
- Referential integrity
- Custom business logic tests

### Prefect Monitoring
- Task failure alerts
- Execution time tracking
- Data volume monitoring

## Scalability Considerations

### Current Scale
- ~50 tracks per run
- Daily schedule
- ~18,250 tracks/year

### Future Scaling
1. **Increase frequency**: Hourly runs untuk near real-time
2. **Add data sources**: 
   - Spotify audio features
   - User playlists
   - Saved tracks
3. **Incremental loading**: Only fetch new data
4. **Partitioning**: BigQuery table partitioning by date
5. **Clustering**: Cluster by artist_id, track_id

## Cost Optimization

### GCS
- Lifecycle policies untuk archive old data
- Standard storage class untuk recent data
- Nearline/Coldline untuk historical data

### BigQuery
- Partitioned tables untuk efficient querying
- Clustered tables untuk common filters
- Materialized views untuk expensive queries
- Query result caching

### Prefect
- Task caching untuk avoid redundant work
- Efficient retry strategies
- Resource-based work pools

## Security

### Authentication
- Service Account untuk GCP access
- OAuth2 untuk Spotify API
- Secrets management via environment variables

### Access Control
- IAM roles untuk GCP resources
- Least privilege principle
- Audit logging enabled

### Data Privacy
- No PII stored
- Aggregate analytics only
- Compliance with Spotify ToS

## Monitoring & Alerting

### Prefect Cloud
- Flow run status
- Task execution times
- Failure notifications

### GCP Monitoring
- BigQuery query performance
- GCS storage usage
- API quota usage

### Recommended Alerts
- Pipeline failure
- Data quality issues
- Unusual data volumes
- API rate limits

## Disaster Recovery

### Backup Strategy
- GCS versioning enabled
- BigQuery snapshots
- dbt model version control

### Recovery Procedures
1. **Pipeline failure**: Automatic retries
2. **Data corruption**: Reprocess from GCS
3. **Schema changes**: dbt migrations
4. **Complete rebuild**: Replay from raw data

## Future Enhancements

1. **Data Quality Framework**
   - Great Expectations integration
   - Automated data profiling
   - Anomaly detection

2. **Advanced Analytics**
   - ML models untuk music recommendations
   - Mood/genre classification
   - Listening pattern predictions

3. **Real-time Processing**
   - Streaming pipeline dengan Pub/Sub
   - Real-time dashboards
   - Live notifications

4. **Additional Integrations**
   - Last.fm scrobbles
   - YouTube Music
   - Apple Music (if available)
