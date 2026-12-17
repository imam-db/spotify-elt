-- One row per play. Duplicates are dropped here too, so the model stays
-- correct even if a raw file was edited by hand.

with source as (
    select * from {{ source('spotify_raw', 'recently_played') }}
),

deduped as (
    select *
    from source
    qualify row_number() over (partition by played_at order by ingested_at desc) = 1
),

final as (
    select
        played_at,
        timezone('{{ var("timezone") }}', played_at) as played_at_local,
        cast(timezone('{{ var("timezone") }}', played_at) as date) as played_date,
        hour(timezone('{{ var("timezone") }}', played_at)) as played_hour,
        isodow(timezone('{{ var("timezone") }}', played_at)) as day_of_week,
        dayname(timezone('{{ var("timezone") }}', played_at)) as day_name,

        track_id,
        trim(track_name) as track_name,
        duration_ms,
        round(duration_ms / 60000.0, 2) as duration_minutes,
        popularity,
        explicit,
        isrc,

        artist_id,
        trim(artist_name) as artist_name,
        len(artists) as artist_count,

        album_id,
        trim(album_name) as album_name,
        album_type,
        album_release_date,

        context_type,
        context_uri,
        ingested_at
    from deduped
)

select * from final
