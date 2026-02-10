{{
    config(
        materialized='table',
        description='Dimension table untuk track information'
    )
}}

with tracks as (
    select distinct
        track_id,
        track_name,
        duration_ms,
        popularity,
        explicit
    from {{ ref('stg_spotify_tracks') }}
)

select
    track_id,
    track_name,
    duration_ms,
    round(duration_ms / 1000.0 / 60, 2) as duration_minutes,
    popularity,
    explicit,
    current_timestamp() as updated_at
from tracks
