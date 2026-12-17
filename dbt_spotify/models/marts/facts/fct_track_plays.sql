select
    track_id,
    count(*) as total_plays,
    count(distinct played_date) as days_played,
    min(played_at) as first_played_at,
    max(played_at) as last_played_at
from {{ ref('fct_listening_history') }}
group by track_id
