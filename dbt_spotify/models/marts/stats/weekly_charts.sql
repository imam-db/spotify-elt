-- Top 20 artists, albums and tracks per ISO week (Monday start, local time).

with ranked as (
    select
        *,
        row_number() over (
            partition by week_start, kind
            order by plays desc, minutes desc, last_played_at desc, item_id
        ) as rank
    from {{ ref('int_weekly_item_plays') }}
)

select * from ranked
where rank <= 20
