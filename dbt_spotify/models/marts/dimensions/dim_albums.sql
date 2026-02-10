{{
    config(
        materialized='table',
        description='Dimension table untuk album information'
    )
}}

with albums as (
    select distinct
        album_id,
        album_name,
        artist_id,
        artist_name
    from {{ ref('stg_spotify_tracks') }}
)

select
    album_id,
    album_name,
    artist_id,
    artist_name,
    current_timestamp() as updated_at
from albums
