{{ config(materialized='incremental', unique_key='play_id') }}

select
    {{ dbt_utils.generate_surrogate_key(['played_at']) }} as play_id,
    played_at,
    played_at_local,
    played_date,
    played_hour,
    track_id,
    artist_id,
    album_id,
    duration_ms,
    context_type,
    ingested_at
from {{ ref('stg_spotify__recently_played') }}

{% if is_incremental() %}
where played_at > (select coalesce(max(played_at), '1970-01-01'::timestamptz) from {{ this }})
{% endif %}
