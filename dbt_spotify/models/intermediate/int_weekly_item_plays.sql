-- Plays per ISO week (Monday start, local time) per item, for every item.
-- Weekly charts rank it; the export reads it for 12-week sparklines.

select
    week_start,
    strftime(week_start, '%G-W%V') as iso_week,
    kind,
    item_id,
    arg_max(item_name, played_at) as item_name,
    arg_max(artist_id, played_at) as artist_id,
    arg_max(artist_name, played_at) as artist_name,
    count(*) as plays,
    round(sum(minutes), 2) as minutes,
    max(played_at) as last_played_at
from {{ ref('int_play_items') }}
group by week_start, kind, item_id
