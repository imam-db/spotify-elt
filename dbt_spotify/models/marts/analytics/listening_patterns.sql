-- Pola dengar per hari dalam seminggu dan jam (waktu lokal).
with hourly as (
    select
        day_of_week,
        day_name,
        played_hour,
        count(*) as play_count,
        count(distinct track_id) as unique_tracks,
        count(distinct artist_id) as unique_artists,
        sum(duration_minutes) as total_minutes
    from {{ ref('stg_spotify__recently_played') }}
    group by all
)

select
    *,
    round(play_count * 100.0 / sum(play_count) over (), 2) as pct_of_total_plays
from hourly
order by day_of_week, played_hour
