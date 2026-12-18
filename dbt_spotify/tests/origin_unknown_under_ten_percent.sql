-- Warns (does not fail) when artists of unknown origin carry more than 10% of
-- all plays: time to run pipeline/suggest_origins.py and fill the seed.
{{ config(severity='warn') }}
select period, share
from {{ ref('origin_by_period') }}
where period = 'all' and origin_group = 'unknown' and share > 0.10
