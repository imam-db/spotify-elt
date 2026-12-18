-- How old the music played in each period is (spec listening-angles, time
-- machine). Only plays with a known release year count; dated_plays says how
-- many. The median is the headline: a few very old songs move the mean a lot.
-- New music: the album came out at most 365 days before the play.

with plays as (
    select * from {{ ref('int_plays') }}
    where album_release_year is not null
),

scoped as (
    {{ scope_by_period('plays') }}
),

stats as (
    select
        period,
        any_value(period_type) as period_type,
        count(*) as dated_plays,
        median(music_age_years) as median_age_years,
        round(avg(music_age_years), 1) as mean_age_years,
        round(count(*) filter (where played_date - album_release_day <= 365) / count(*), 4)
            as new_music_share,
        round(count(*) filter (where is_reissue) / count(*), 4) as reissue_share
    from scoped
    group by period
),

-- The oldest release played in the period: earliest year, then the track
-- played most, then the latest play, then the id.
tracks as (
    select
        period,
        track_id,
        arg_max(track_name, played_at) as track_name,
        arg_max(artist_id, played_at) as artist_id,
        arg_max(artist_name, played_at) as artist_name,
        min(album_release_year) as album_release_year,
        bool_or(is_reissue) as is_reissue,
        count(*) as plays,
        max(played_at) as last_played_at
    from scoped
    group by period, track_id
),

oldest as (
    select *
    from tracks
    qualify row_number() over (
        partition by period
        order by album_release_year, plays desc, last_played_at desc, track_id
    ) = 1
)

select
    s.*,
    o.track_id as oldest_track_id,
    o.track_name as oldest_track_name,
    o.artist_id as oldest_artist_id,
    o.artist_name as oldest_artist_name,
    o.album_release_year as oldest_release_year,
    o.is_reissue as oldest_is_reissue,
    o.plays as oldest_plays
from stats as s
inner join oldest as o using (period)
