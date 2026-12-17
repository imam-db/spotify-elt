-- New artists and tracks per local month: items whose first play falls in it.
-- Months run gap-free from the first to the last month with plays.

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
        count(*) as plays
    from plays
    group by month_start
),

first_artist as (
    select
        min(month_start) as month_start,
        artist_id
    from plays
    group by artist_id
),

first_track as (
    select
        min(month_start) as month_start,
        track_id
    from plays
    group by track_id
),

new_artists as (
    select month_start, count(*) as new_artists from first_artist group by month_start
),

new_tracks as (
    select month_start, count(*) as new_tracks from first_track group by month_start
)

select
    m.month_start,
    coalesce(p.plays, 0) as plays,
    coalesce(a.new_artists, 0) as new_artists,
    coalesce(t.new_tracks, 0) as new_tracks
from months as m
left join monthly as p using (month_start)
left join new_artists as a using (month_start)
left join new_tracks as t using (month_start)
