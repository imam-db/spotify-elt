{{
    config(
        materialized='table',
        description='Analisis popularitas track berdasarkan play frequency'
    )
}}

with track_stats as (
    select
        track_id,
        track_name,
        artist_name,
        album_name,
        count(*) as total_plays,
        min(played_at) as first_played,
        max(played_at) as last_played,
        avg(popularity) as avg_popularity,
        avg(duration_minutes) as avg_duration_minutes
    from {{ ref('stg_spotify_tracks') }}
    group by 1, 2, 3, 4
),

with_metrics as (
    select
        *,
        timestamp_diff(last_played, first_played, day) as days_in_rotation,
        case
            when total_plays >= 10 then 'Heavy Rotation'
            when total_plays >= 5 then 'Regular Play'
            when total_plays >= 2 then 'Occasional'
            else 'One-time'
        end as play_frequency_category
    from track_stats
)

select
    track_id,
    track_name,
    artist_name,
    album_name,
    total_plays,
    first_played,
    last_played,
    days_in_rotation,
    round(avg_popularity, 1) as avg_popularity,
    round(avg_duration_minutes, 2) as avg_duration_minutes,
    play_frequency_category
from with_metrics
order by total_plays desc, last_played desc
