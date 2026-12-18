-- Top 10 Indonesian artists per period, with the same periods and tie-breaks
-- as top_by_period.

with plays as (
    select p.*
    from {{ ref('int_plays') }} as p
    inner join {{ ref('int_artist_origin') }} as o using (artist_id)
    where o.origin_group = 'local'
),

scoped as (
    {{ scope_by_period('plays') }}
),

totals as (
    select
        period,
        any_value(period_type) as period_type,
        artist_id,
        arg_max(artist_name, played_at) as artist_name,
        count(*) as plays,
        round(sum(minutes), 2) as minutes,
        max(played_at) as last_played_at
    from scoped
    group by period, artist_id
),

ranked as (
    select
        *,
        row_number() over (
            partition by period
            order by plays desc, minutes desc, last_played_at desc, artist_id
        ) as rank
    from totals
)

select * from ranked
where rank <= 10
