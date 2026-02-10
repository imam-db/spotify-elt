{{
    config(
        materialized='incremental',
        unique_key='play_id',
        description='Fact table untuk listening history - one row per play event'
    )
}}

with listening_events as (
    select
        {{ dbt_utils.generate_surrogate_key(['played_at', 'track_id']) }} as play_id,
        played_at,
        date(played_at) as play_date,
        extract(hour from played_at) as play_hour,
        track_id,
        artist_id,
        album_id,
        duration_ms,
        ingestion_timestamp
    from {{ ref('stg_spotify_tracks') }}
    
    {% if is_incremental() %}
        where ingestion_timestamp > (select max(ingestion_timestamp) from {{ this }})
    {% endif %}
)

select
    play_id,
    played_at,
    play_date,
    play_hour,
    track_id,
    artist_id,
    album_id,
    duration_ms,
    ingestion_timestamp
from listening_events
