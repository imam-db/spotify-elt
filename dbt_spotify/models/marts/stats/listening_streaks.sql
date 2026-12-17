-- Runs of consecutive local days with at least one play (gaps and islands).
-- `is_current` marks the run that ends on the day of the latest play.

with days as (
    select
        played_date,
        count(*) as plays
    from {{ ref('int_plays') }}
    group by played_date
),

islands as (
    select
        *,
        played_date - cast(row_number() over (order by played_date) as integer) as island
    from days
),

streaks as (
    select
        min(played_date) as streak_start,
        max(played_date) as streak_end,
        count(*) as days,
        cast(sum(plays) as bigint) as plays
    from islands
    group by island
)

select
    *,
    streak_end = (select max(played_date) from days) as is_current,
    row_number() over (order by days desc, streak_end desc) as length_rank
from streaks
