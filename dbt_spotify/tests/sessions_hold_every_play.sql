-- Each play is in exactly one session: the sessions add up to all plays.
with counts as (
    select
        (select sum(plays) from {{ ref('listening_sessions') }}) as in_sessions,
        (select count(*) from {{ ref('int_plays') }}) as all_plays
)

select *
from counts
where coalesce(in_sessions, 0) != all_plays
