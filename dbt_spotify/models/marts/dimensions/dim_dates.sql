{{
    config(
        materialized='table',
        description='Date dimension table untuk time-based analysis'
    )
}}

with dates as (
    select distinct
        date(played_at) as date_day
    from {{ ref('stg_spotify_tracks') }}
)

select
    date_day,
    extract(year from date_day) as year,
    extract(month from date_day) as month,
    extract(day from date_day) as day,
    extract(dayofweek from date_day) as day_of_week,
    format_date('%A', date_day) as day_name,
    format_date('%B', date_day) as month_name,
    extract(quarter from date_day) as quarter,
    extract(week from date_day) as week_of_year,
    case 
        when extract(dayofweek from date_day) in (1, 7) then true 
        else false 
    end as is_weekend
from dates
