-- Each weekly chart entry with its movement, Last.fm style: new (first time on
-- the chart), re-entry (charted before but not last week), or up, down or same
-- against last week's rank.

with history as (
    select
        *,
        lag(week_start) over item_weeks as previous_chart_week,
        lag(rank) over item_weeks as previous_chart_rank,
        count(*) over (item_weeks rows unbounded preceding) as weeks_on_chart,
        min(rank) over (item_weeks rows unbounded preceding) as peak_rank
    from {{ ref('weekly_charts') }}
    window item_weeks as (partition by kind, item_id order by week_start)
)

select
    week_start,
    iso_week,
    kind,
    item_id,
    item_name,
    artist_id,
    artist_name,
    rank,
    plays,
    minutes,
    case
        when previous_chart_week = week_start - interval 7 day then previous_chart_rank
    end as previous_rank,
    weeks_on_chart,
    peak_rank,
    case
        when previous_chart_week is null then 'new'
        when previous_chart_week <> week_start - interval 7 day then 're-entry'
        when rank < previous_chart_rank then 'up'
        when rank > previous_chart_rank then 'down'
        else 'same'
    end as movement
from history
