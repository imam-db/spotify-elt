-- Two sessions never stand closer together than the silence that separates them.
with pairs as (
    select
        session_number,
        started_at,
        lag(ended_at) over (order by session_number) as previous_end
    from {{ ref('listening_sessions') }}
)

select *
from pairs
where started_at - previous_end < to_minutes({{ var('session_gap_minutes') }})
