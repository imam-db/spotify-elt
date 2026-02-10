{{
    config(
        materialized='table',
        description='Dimension table untuk artist information'
    )
}}

with artists as (
    select distinct
        artist_id,
        artist_name
    from {{ ref('stg_spotify_tracks') }}
)

select
    artist_id,
    artist_name,
    current_timestamp() as updated_at
from artists
