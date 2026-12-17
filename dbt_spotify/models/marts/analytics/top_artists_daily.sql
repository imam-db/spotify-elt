-- 10 artis teratas per hari (waktu lokal).
with daily as (
    select
        played_date,
        artist_id,
        artist_name,
        count(*) as play_count,
        round(sum(duration_minutes), 2) as total_minutes,
        count(distinct track_id) as unique_tracks
    from {{ ref('stg_spotify__recently_played') }}
    group by all
)

select
    *,
    row_number() over (
        partition by played_date order by play_count desc, total_minutes desc, artist_name
    ) as daily_rank
from daily
qualify daily_rank <= 10
