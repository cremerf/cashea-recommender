{%- set lag = var('feature_lag_days') -%}
with activity as (
    select * from {{ ref('int_product_day') }}
),

calendar as (
    select b.product_id, g::date as day, b.first_day
    from (select product_id, min(day) as first_day from activity group by 1) b
    cross join (select max(day) + 1 as end_day from activity) m
    cross join lateral generate_series(b.first_day, m.end_day, interval '1 day') g
),

daily as (
    select c.product_id, c.day, c.first_day,
           coalesce(a.n_lines, 0) as n_lines,
           coalesce(a.qty, 0) as qty,
           coalesce(a.amount, 0) as amount,
           a.max_ts
    from calendar c
    left join activity a using (product_id, day)
),

-- Distinct buyers in [d - W, d - lag] with non-overlapping coverage intervals (see feat_customer_daily).
purchases as (
    select product_id, customer_id, day as p_day,
           lead(day) over (partition by product_id, customer_id order by day) as next_day
    from {{ ref('int_customer_product_day') }}
    where n_purchases > 0
),

{% for w in [30, 90] %}
coverage_{{ w }} as (
    select product_id, day, sum(delta) as delta
    from (
        select product_id, p_day + {{ lag }} as day, 1 as delta from purchases
        union all
        select product_id,
               least(p_day + {{ w }}, coalesce(next_day + {{ lag }} - 1, p_day + {{ w }})) + 1 as day,
               -1 as delta
        from purchases
    ) e
    group by 1, 2
){{ "," if not loop.last }}
{% endfor %}

select
    d.product_id,
    d.day::timestamp as feature_ts,
    coalesce(sum(coalesce(c30.delta, 0)) over (w rows between unbounded preceding and current row), 0)::integer as n_buyers_30d,
    coalesce(sum(coalesce(c90.delta, 0)) over (w rows between unbounded preceding and current row), 0)::integer as n_buyers_90d,
    coalesce(sum(d.n_lines) over (w rows between 30 preceding and {{ lag }} preceding), 0)::integer as n_lines_30d,
    (coalesce(sum(d.n_lines) over (w rows between 30 preceding and {{ lag }} preceding), 0)
     - coalesce(sum(d.n_lines) over (w rows between 60 preceding and {{ 30 + lag }} preceding), 0))::integer as trend_30d,
    (sum(d.amount) over (w rows between 90 preceding and {{ lag }} preceding)
     / nullif(sum(d.qty) over (w rows between 90 preceding and {{ lag }} preceding), 0))::numeric as avg_unit_price_90d,
    (d.day - d.first_day)::integer as days_since_first_sale,
    max(d.max_ts) over (w rows between unbounded preceding and {{ lag }} preceding) as _max_source_ts
from daily d
left join coverage_30 c30 on c30.product_id = d.product_id and c30.day = d.day
left join coverage_90 c90 on c90.product_id = d.product_id and c90.day = d.day
window w as (partition by d.product_id order by d.day)
