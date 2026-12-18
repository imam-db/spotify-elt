-- The three origin groups of a period cover all its plays.
select period, sum(share) as total
from {{ ref('origin_by_period') }}
group by period
having abs(sum(share) - 1) > 0.001
