-- Primary artist per track. Name taken from the latest play.
select
    artist_id,
    artist_name
from {{ ref('stg_spotify__recently_played') }}
qualify row_number() over (partition by artist_id order by played_at desc) = 1
