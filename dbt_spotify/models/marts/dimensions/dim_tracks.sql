-- Popularitas berubah dari waktu ke waktu: ambil nilai dari putaran terakhir.
select
    track_id,
    track_name,
    artist_id,
    album_id,
    duration_ms,
    duration_minutes,
    explicit,
    isrc,
    popularity as latest_popularity
from {{ ref('stg_spotify__recently_played') }}
qualify row_number() over (partition by track_id order by played_at desc) = 1
