-- Plays per origin group per local month, for the local share over time.
-- Months run gap-free from the first to the last month with plays; a month
-- without plays has zero plays and a null share.

with plays as (
    select p.month_start, o.origin_group
    from {{ ref('int_plays') }} as p
    inner join {{ ref('int_artist_origin') }} as o using (artist_id)
),

months as (
    select cast(range as date) as month_start
    from range(
        (select min(month_start) from plays),
        (select max(month_start) from plays) + interval 1 month,
        interval 1 month
    )
),

counts as (
    select
        month_start,
        count(*) as plays,
        count(*) filter (where origin_group = 'local') as local_plays,
        count(*) filter (where origin_group = 'abroad') as abroad_plays,
        count(*) filter (where origin_group = 'unknown') as unknown_plays
    from plays
    group by month_start
)

select
    m.month_start,
    coalesce(c.plays, 0) as plays,
    coalesce(c.local_plays, 0) as local_plays,
    coalesce(c.abroad_plays, 0) as abroad_plays,
    coalesce(c.unknown_plays, 0) as unknown_plays,
    round(c.local_plays / nullif(c.plays, 0), 4) as local_share
from months as m
left join counts as c using (month_start)
