{{
    config(
        materialized='table',
        description='Pola mendengarkan musik per jam dan hari'
    )
}}

with hourly_patterns as (
    select
        played_hour,
        day_name,
        day_of_week,
        count(*) as play_count,
        count(distinct track_id) as unique_tracks,
        count(distinct artist_id) as unique_artists,
        sum(duration_minutes) as total_minutes,
        avg(popularity) as avg_popularity
    from {{ ref('stg_spotify_tracks') }}
    group by 1, 2, 3
)

select
    played_hour,
    day_name,
    day_of_week,
    play_count,
    unique_tracks,
    unique_artists,
    round(total_minutes, 2) as total_minutes,
    round(avg_popularity, 1) as avg_popularity,
    round(play_count * 100.0 / sum(play_count) over (), 2) as pct_of_total_plays
from hourly_patterns
order by day_of_week, played_hour
