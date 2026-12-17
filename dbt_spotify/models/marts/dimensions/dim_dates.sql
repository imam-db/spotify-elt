-- Kalender penuh dari hari pertama sampai terakhir ada data, termasuk hari tanpa putar.
with bounds as (
    select min(played_date) as first_day, max(played_date) as last_day
    from {{ ref('stg_spotify__recently_played') }}
),

days as (
    select cast(unnest(generate_series(first_day, last_day, interval 1 day)) as date) as date_day
    from bounds
)

select
    date_day,
    year(date_day) as year,
    month(date_day) as month,
    day(date_day) as day,
    quarter(date_day) as quarter,
    isodow(date_day) as day_of_week,
    dayname(date_day) as day_name,
    monthname(date_day) as month_name,
    weekofyear(date_day) as week_of_year,
    isodow(date_day) in (6, 7) as is_weekend
from days
