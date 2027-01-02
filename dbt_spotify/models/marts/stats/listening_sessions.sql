-- One row per listening session: songs with less than `session_gap_minutes` of silence
-- between them. A session belongs to the local day on which it starts, also past midnight.

with sessions as (
    select
        p.session_number,
        min(p.started_at) as started_at,
        max(p.ended_at) as ended_at,
        count(*) as plays,
        sum(p.minutes) as listened_minutes,
        count(*) filter (where o.origin_group = 'local') as local_plays,
        count(*) filter (where o.origin_group = 'abroad') as abroad_plays
    from {{ ref('int_session_plays') }} as p
    left join {{ ref('int_artist_origin') }} as o using (artist_id)
    group by p.session_number
)

select
    session_number,
    started_at,
    ended_at,
    timezone('{{ var("timezone") }}', started_at) as started_at_local,
    cast(timezone('{{ var("timezone") }}', started_at) as date) as session_date,
    hour(timezone('{{ var("timezone") }}', started_at)) as start_hour,
    date_diff('millisecond', started_at, ended_at) / 60000.0 as minutes,
    listened_minutes,
    plays,
    local_plays,
    abroad_plays,
    plays - local_plays - abroad_plays as unknown_plays,
    row_number() over (order by ended_at - started_at desc, started_at desc) as length_rank
from sessions
