-- Header numbers for an artist page.

with totals as (
    select
        artist_id,
        arg_max(artist_name, played_at) as artist_name,
        count(*) as plays,
        round(sum(minutes), 2) as minutes,
        count(distinct track_id) as tracks,
        count(distinct album_id) as albums,
        count(distinct played_date) as days_played,
        min(played_at) as first_played_at,
        max(played_at) as last_played_at
    from {{ ref('int_plays') }}
    group by artist_id
),

peak_week as (
    select
        item_id as artist_id,
        week_start as peak_week_start,
        plays as peak_week_plays
    from {{ ref('int_weekly_item_plays') }}
    where kind = 'artist'
    qualify row_number() over (partition by item_id order by plays desc, week_start) = 1
),

chart as (
    select
        item_id as artist_id,
        min(rank) as best_chart_rank,
        count(*) as weeks_on_chart
    from {{ ref('weekly_charts') }}
    where kind = 'artist'
    group by item_id
)

select
    t.*,
    row_number() over (
        order by t.plays desc, t.minutes desc, t.last_played_at desc, t.artist_id
    ) as all_time_rank,
    p.peak_week_start,
    p.peak_week_plays,
    c.best_chart_rank,
    coalesce(c.weeks_on_chart, 0) as weeks_on_chart
from totals as t
left join peak_week as p using (artist_id)
left join chart as c using (artist_id)
