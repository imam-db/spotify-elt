-- Plays, minutes and artists per origin group (local, abroad, unknown) per
-- period, with each group's share of the period's plays. Every period has all
-- three groups, with zeros where nothing was played.

with plays as (
    select p.*, o.origin_group
    from {{ ref('int_plays') }} as p
    inner join {{ ref('int_artist_origin') }} as o using (artist_id)
),

scoped as (
    {{ scope_by_period('plays') }}
),

periods as (
    select period, any_value(period_type) as period_type, count(*) as period_plays
    from scoped
    group by period
),

groups as (
    select * from (values ('local'), ('abroad'), ('unknown')) as g (origin_group)
),

totals as (
    select
        period,
        origin_group,
        count(*) as plays,
        round(sum(minutes), 2) as minutes,
        count(distinct artist_id) as artists
    from scoped
    group by period, origin_group
)

select
    p.period,
    p.period_type,
    g.origin_group,
    coalesce(t.plays, 0) as plays,
    coalesce(t.minutes, 0) as minutes,
    coalesce(t.artists, 0) as artists,
    round(coalesce(t.plays, 0) / p.period_plays, 4) as share
from periods as p
cross join groups as g
left join totals as t using (period, origin_group)
