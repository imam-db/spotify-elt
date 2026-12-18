-- One row per play, the single input for the stats marts (spec listening-stats).
-- Today it holds the hourly API plays only. Phase 1 adds the Extended Streaming
-- History rows from before the first API play (ADR 0008) as a second branch.
-- `ms_played` is null for API rows, so their minutes are the track length.
-- The release columns date the album the play came from (spec listening-angles,
-- time machine): a remaster counts from its own release, flagged by is_reissue.

with plays as (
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
        album_release_date,
        duration_ms,
        cast(null as bigint) as ms_played,
        duration_ms / 60000.0 as minutes,
        'api' as source
    from {{ ref('stg_spotify__recently_played') }}
),

dated as (
    select
        *,
        -- Spotify gives YYYY, YYYY-MM or YYYY-MM-DD; anything else, or a year
        -- before 1900 (placeholders like 0000), is treated as unknown.
        case
            when regexp_full_match(album_release_date, '\d{4}(-\d{2}(-\d{2})?)?')
                and cast(left(album_release_date, 4) as integer) >= 1900
                then cast(left(album_release_date, 4) as integer)
        end as album_release_year,
        case length(album_release_date)
            when 4 then 'year'
            when 7 then 'month'
            when 10 then 'day'
        end as release_precision_raw
    from plays
)

select
    * exclude (release_precision_raw),
    case when album_release_year is not null then release_precision_raw end
        as release_precision,
    -- The earliest day the release can be, for "released in the last 12 months".
    case
        when album_release_year is null then null
        when release_precision_raw = 'year' then make_date(album_release_year, 1, 1)
        when release_precision_raw = 'month' then try_cast(album_release_date || '-01' as date)
        else try_cast(album_release_date as date)
    end as album_release_day,
    -- A pre-release single dated next year would be negative: clamp to 0.
    -- (DuckDB's greatest() skips nulls, so an unknown year needs its own case.)
    case
        when album_release_year is not null
            then greatest(played_year - album_release_year, 0)
    end as music_age_years,
    album_release_year // 10 * 10 as release_decade,
    regexp_matches(
        coalesce(track_name, '') || ' ' || coalesce(album_name, ''),
        -- "Live" only as a release marker, so an album named "Live to Love" is not one.
        '(?i)remaster|deluxe|anniversary|\(live\b|- live\b|\blive (at|in|from)\b'
    ) as is_reissue
from dated
