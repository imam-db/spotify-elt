{#-
    Every row of `relation` once per period it falls in: the rolling periods
    7d, 30d, 90d, 365d and all, which end at the latest play (not the current
    time, so exports stay deterministic), and its local calendar year.
    Adds `period` and `period_type` ('rolling' or 'year') in front of the columns.
    The relation needs `played_at` and `played_year`.
-#}
{% macro scope_by_period(relation) -%}
    select r.period, 'rolling' as period_type, x.*
    from {{ relation }} as x
    cross join (
        values ('7d', 7), ('30d', 30), ('90d', 90), ('365d', 365), ('all', null)
    ) as r (period, days)
    cross join (select max(played_at) as as_of from {{ relation }}) as a
    where r.days is null or x.played_at > a.as_of - to_days(r.days)
    union all
    select cast(x.played_year as varchar), 'year', x.*
    from {{ relation }} as x
{%- endmacro %}
