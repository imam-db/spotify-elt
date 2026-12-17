-- Each play counted once per kind: its primary artist, its album and its track.
-- Rankings for all three kinds share this shape, so one query ranks them all.

with plays as (
    select * from {{ ref('int_plays') }}
)

select
    'artist' as kind, artist_id as item_id, artist_name as item_name,
    artist_id, artist_name, played_at, played_date, week_start, month_start, played_year, minutes
from plays
union all
select
    'album', album_id, album_name,
    artist_id, artist_name, played_at, played_date, week_start, month_start, played_year, minutes
from plays
union all
select
    'track', track_id, track_name,
    artist_id, artist_name, played_at, played_date, week_start, month_start, played_year, minutes
from plays
