select
    album_id,
    album_name,
    album_type,
    album_release_date,
    artist_id
from {{ ref('stg_spotify__recently_played') }}
where album_id is not null
qualify row_number() over (partition by album_id order by played_at desc) = 1
