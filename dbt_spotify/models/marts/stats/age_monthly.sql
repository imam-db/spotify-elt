-- Median age of the music played per local month, gap-free from the first to
-- the last month with plays. Months with fewer than 10 dated plays are flagged
-- low_sample; the site draws them hollow.

with plays as (
    select * from {{ ref('int_plays') }}
),

months as (
    select cast(range as date) as month_start
    from range(
        (select min(month_start) from plays),
        (select max(month_start) from plays) + interval 1 month,
        interval 1 month
    )
),

monthly as (
    select
        month_start,
        count(*) as dated_plays,
        median(music_age_years) as median_age_years
    from plays
    where album_release_year is not null
    group by month_start
)

select
    m.month_start,
    coalesce(s.dated_plays, 0) as dated_plays,
    s.median_age_years,
    coalesce(s.dated_plays, 0) < 10 as low_sample
from months as m
left join monthly as s using (month_start)
