-- Plays per artist per local month; months without plays are left out.

select
    artist_id,
    month_start,
    count(*) as plays,
    round(sum(minutes), 2) as minutes,
    count(distinct track_id) as tracks
from {{ ref('int_plays') }}
group by artist_id, month_start
