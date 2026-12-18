-- Where each played artist is from (ADR 0011, spec listening-angles).
-- 1. The hand-kept seed, when it gives an origin for the artist.
-- 2. Else 'ID' when any play of the artist has an ISRC starting with ID.
-- 3. Else unknown. Other ISRC prefixes name the registrant, often a
--    distributor abroad, so they are never taken to mean foreign.

with plays as (
    select * from {{ ref('int_plays') }}
),

seed as (
    select artist_id, upper(trim(origin)) as origin
    from {{ ref('artist_origin') }}
    where nullif(trim(origin), '') is not null
),

artists as (
    select
        artist_id,
        arg_max(artist_name, played_at) as artist_name,
        bool_or(upper(left(isrc, 2)) = 'ID') as has_id_isrc
    from plays
    group by artist_id
),

resolved as (
    select
        a.artist_id,
        a.artist_name,
        case
            when s.origin is not null then s.origin
            when a.has_id_isrc then 'ID'
            else 'unknown'
        end as origin,
        case
            when s.origin is not null then 'seed'
            when a.has_id_isrc then 'isrc'
            else 'none'
        end as origin_source
    from artists as a
    left join seed as s using (artist_id)
)

select
    *,
    case
        when origin = 'ID' then 'local'
        when origin = 'unknown' then 'unknown'
        else 'abroad'
    end as origin_group
from resolved
