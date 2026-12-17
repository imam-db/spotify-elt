-- Top 50 artists, albums and tracks per period. Rolling periods end at the
-- latest play, not the current time, so the export stays deterministic.
-- Each local calendar year is a period too, named after the year.

with items as (
    select * from {{ ref('int_play_items') }}
),

as_of as (
    select max(played_at) as as_of from items
),

rolling as (
    select * from (
        values ('7d', 7), ('30d', 30), ('90d', 90), ('365d', 365), ('all', null)
    ) as p (period, days)
),

scoped as (
    select r.period, 'rolling' as period_type, i.*
    from items as i
    cross join rolling as r
    cross join as_of as a
    where r.days is null or i.played_at > a.as_of - to_days(r.days)
    union all
    select cast(i.played_year as varchar), 'year', i.*
    from items as i
),

totals as (
    select
        period,
        any_value(period_type) as period_type,
        kind,
        item_id,
        arg_max(item_name, played_at) as item_name,
        arg_max(artist_id, played_at) as artist_id,
        arg_max(artist_name, played_at) as artist_name,
        count(*) as plays,
        round(sum(minutes), 2) as minutes,
        min(played_at) as first_played_at,
        max(played_at) as last_played_at
    from scoped
    group by period, kind, item_id
),

ranked as (
    select
        *,
        row_number() over (
            partition by period, kind
            order by plays desc, minutes desc, last_played_at desc, item_id
        ) as rank
    from totals
)

select * from ranked
where rank <= 50
