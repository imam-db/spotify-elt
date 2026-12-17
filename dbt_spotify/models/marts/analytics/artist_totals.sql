-- All-time totals per primary artist (for the dashboard).
select
    artist_id,
    any_value(artist_name order by played_at desc) as artist_name,
    count(*) as play_count,
    round(sum(duration_minutes), 2) as total_minutes,
    count(distinct track_id) as unique_tracks,
    count(distinct played_date) as days_played,
    min(played_at) as first_played_at,
    max(played_at) as last_played_at
from {{ ref('stg_spotify__recently_played') }}
group by artist_id
