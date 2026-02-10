{{
    config(
        materialized='table',
        description='Top artists per hari berdasarkan jumlah plays'
    )
}}

with daily_plays as (
    select
        played_date,
        artist_id,
        artist_name,
        count(*) as play_count,
        sum(duration_minutes) as total_minutes_listened,
        avg(popularity) as avg_popularity,
        count(distinct track_id) as unique_tracks_played
    from {{ ref('stg_spotify_tracks') }}
    group by 1, 2, 3
),

ranked as (
    select
        *,
        row_number() over (partition by played_date order by play_count desc) as daily_rank
    from daily_plays
)

select
    played_date,
    artist_id,
    artist_name,
    play_count,
    round(total_minutes_listened, 2) as total_minutes_listened,
    round(avg_popularity, 1) as avg_popularity,
    unique_tracks_played,
    daily_rank
from ranked
where daily_rank <= 10
order by played_date desc, daily_rank
