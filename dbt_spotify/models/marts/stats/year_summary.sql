-- One row per local calendar year: totals, the busiest day, the top artist,
-- album and track, and plays per hour of day as a 24-item list (hour 0 first).

with plays as (
    select * from {{ ref('int_plays') }}
),

totals as (
    select
        played_year as year,
        count(*) as plays,
        round(sum(minutes), 2) as minutes,
        count(distinct artist_id) as artists,
        count(distinct album_id) as albums,
        count(distinct track_id) as tracks,
        count(distinct played_date) as days_played,
        min(played_at) as first_played_at,
        max(played_at) as last_played_at
    from plays
    group by played_year
),

busiest as (
    select
        played_year as year,
        played_date as busiest_day,
        count(*) as busiest_day_plays
    from plays
    group by played_year, played_date
    qualify row_number() over (partition by played_year order by count(*) desc, played_date) = 1
),

hours as (
    select
        y.year,
        h.hour,
        count(p.played_at) as plays
    from totals as y
    cross join range(24) as h (hour)
    left join plays as p on p.played_year = y.year and p.played_hour = h.hour
    group by y.year, h.hour
),

hour_profile as (
    select
        year,
        list(plays order by hour) as hourly_plays
    from hours
    group by year
),

tops as (
    select
        cast(period as integer) as year,
        max(item_id) filter (where kind = 'artist') as top_artist_id,
        max(item_name) filter (where kind = 'artist') as top_artist_name,
        max(plays) filter (where kind = 'artist') as top_artist_plays,
        max(item_id) filter (where kind = 'album') as top_album_id,
        max(item_name) filter (where kind = 'album') as top_album_name,
        max(plays) filter (where kind = 'album') as top_album_plays,
        max(item_id) filter (where kind = 'track') as top_track_id,
        max(item_name) filter (where kind = 'track') as top_track_name,
        max(plays) filter (where kind = 'track') as top_track_plays
    from {{ ref('top_by_period') }}
    where period_type = 'year' and rank = 1
    group by period
)

select *
from totals
left join busiest using (year)
left join hour_profile using (year)
left join tops using (year)
