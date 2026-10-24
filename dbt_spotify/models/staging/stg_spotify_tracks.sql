{{
    config(
        materialized='view',
        description='Staging model that cleans and normalizes Spotify track data'
    )
}}

with source_data as (
    select
        played_at,
        track_id,
        track_name,
        artist_id,
        artist_name,
        album_id,
        album_name,
        duration_ms,
        popularity,
        explicit,
        ingestion_timestamp
    from {{ source('spotify_data', 'raw_recently_played') }}
),

cleaned as (
    select
        -- Timestamps
        timestamp(played_at) as played_at,
        timestamp(ingestion_timestamp) as ingestion_timestamp,
        
        -- Track info
        track_id,
        trim(track_name) as track_name,
        duration_ms,
        round(duration_ms / 1000.0, 2) as duration_seconds,
        round(duration_ms / 60000.0, 2) as duration_minutes,
        popularity,
        explicit,
        
        -- Artist info
        artist_id,
        trim(artist_name) as artist_name,
        
        -- Album info
        album_id,
        trim(album_name) as album_name,
        
        -- Derived fields
        extract(date from timestamp(played_at)) as played_date,
        extract(hour from timestamp(played_at)) as played_hour,
        extract(dayofweek from timestamp(played_at)) as day_of_week,
        format_timestamp('%A', timestamp(played_at)) as day_name
        
    from source_data
)

select * from cleaned
