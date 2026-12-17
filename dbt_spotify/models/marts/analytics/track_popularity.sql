-- How often each track is played, next to its Spotify popularity.
select
    t.track_id,
    t.track_name,
    t.artist_id,
    a.artist_name,
    al.album_name,
    p.total_plays,
    p.days_played,
    p.first_played_at,
    p.last_played_at,
    date_diff('day', p.first_played_at, p.last_played_at) as days_in_rotation,
    t.latest_popularity,
    case
        when p.total_plays >= 10 then 'Heavy Rotation'
        when p.total_plays >= 5 then 'Regular Play'
        when p.total_plays >= 2 then 'Occasional'
        else 'One-time'
    end as play_frequency_category
from {{ ref('fct_track_plays') }} as p
join {{ ref('dim_tracks') }} as t using (track_id)
left join {{ ref('dim_artists') }} as a on a.artist_id = t.artist_id
left join {{ ref('dim_albums') }} as al on al.album_id = t.album_id
