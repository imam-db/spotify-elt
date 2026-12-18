-- The decades of a period cover all its dated plays.
select period, sum(share) as total
from {{ ref('decades_by_period') }}
group by period
having abs(sum(share) - 1) > 0.001
