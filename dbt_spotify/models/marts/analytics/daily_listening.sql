-- Plays per local calendar day, days without plays included (for the dashboard).
with plays as (
    select
        played_date,
        count(*) as play_count,
        sum(duration_minutes) as total_minutes,
        count(distinct track_id) as unique_tracks,
        count(distinct artist_id) as unique_artists
    from {{ ref('stg_spotify__recently_played') }}
    group by played_date
)

select
    d.date_day,
    coalesce(p.play_count, 0) as play_count,
    round(coalesce(p.total_minutes, 0), 2) as total_minutes,
    coalesce(p.unique_tracks, 0) as unique_tracks,
    coalesce(p.unique_artists, 0) as unique_artists
from {{ ref('dim_dates') }} as d
left join plays as p on p.played_date = d.date_day
order by d.date_day
