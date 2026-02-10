{{
    config(
        materialized='table',
        description='Aggregated fact table - track play counts and metrics'
    )
}}

select
    track_id,
    artist_id,
    count(*) as total_plays,
    count(distinct date(played_at)) as days_played,
    min(played_at) as first_played_at,
    max(played_at) as last_played_at,
    avg(duration_ms) as avg_duration_ms,
    current_timestamp() as updated_at
from {{ ref('stg_spotify_tracks') }}
group by track_id, artist_id
