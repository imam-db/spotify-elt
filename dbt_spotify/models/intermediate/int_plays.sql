-- One row per play, the single input for the stats marts (spec listening-stats).
-- Today it holds the hourly API plays only. Phase 1 adds the Extended Streaming
-- History rows from before the first API play (ADR 0008) as a second branch.
-- `ms_played` is null for API rows, so their minutes are the track length.

select
    played_at,
    played_at_local,
    played_date,
    played_hour,
    day_of_week,
    cast(date_trunc('week', played_date) as date) as week_start,
    cast(date_trunc('month', played_date) as date) as month_start,
    year(played_date) as played_year,
    track_id,
    track_name,
    artist_id,
    artist_name,
    album_id,
    album_name,
    isrc,
    duration_ms,
    cast(null as bigint) as ms_played,
    duration_ms / 60000.0 as minutes,
    'api' as source
from {{ ref('stg_spotify__recently_played') }}
