-- Every play with the listening session it belongs to (spec listening-sessions).
-- Spotify stamps a play when it ends, so its start is the end minus the time listened.
-- A skipped song would then start before the one in front of it had ended: such a
-- start moves up to that end. Silence of `session_gap_minutes` or more opens a session.

with plays as (
    select
        played_at as ended_at,
        track_id,
        artist_id,
        played_at - to_milliseconds(coalesce(ms_played, duration_ms, 0)) as full_start,
        lag(played_at) over (order by played_at) as previous_end
    from {{ ref('int_plays') }}
),

timed as (
    select
        *,
        greatest(full_start, coalesce(previous_end, full_start)) as started_at
    from plays
),

numbered as (
    select
        *,
        sum(
            case
                when previous_end is null
                    or started_at - previous_end
                        >= to_minutes({{ var('session_gap_minutes') }})
                    then 1
                else 0
            end
        ) over (order by ended_at rows unbounded preceding) as session_number
    from timed
)

select
    cast(session_number as integer) as session_number,
    row_number() over (partition by session_number order by ended_at) as position,
    started_at,
    ended_at,
    date_diff('millisecond', started_at, ended_at) / 60000.0 as minutes,
    track_id,
    artist_id
from numbered
