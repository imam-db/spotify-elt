-- Plays per release decade per period, with the share of the period's plays
-- that have a known release year.

with plays as (
    select * from {{ ref('int_plays') }}
    where release_decade is not null
),

scoped as (
    {{ scope_by_period('plays') }}
)

select
    period,
    any_value(period_type) as period_type,
    release_decade,
    count(*) as plays,
    round(count(*) / sum(count(*)) over (partition by period), 4) as share
from scoped
group by period, release_decade
