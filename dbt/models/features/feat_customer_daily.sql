{#- Window frames end `lag` rows (days) before feature_ts: with lag = 1 the value at day d only
    sees days < d. A leak through the shared bound shows up in _max_source_ts
    (assert_features_use_only_past); a leak in a single feature's frame is caught by
    assert_features_match_bruteforce, which recomputes every feature from the source lines. -#}
{%- set lag = var('feature_lag_days') -%}
with activity as (
    select * from {{ ref('int_customer_day') }}
),

calendar as (
    select b.customer_id, g::date as day, b.first_day
    from (select customer_id, min(day) as first_day from activity group by 1) b
    cross join (select max(day) + 1 as end_day from activity) m
    cross join lateral generate_series(b.first_day, m.end_day, interval '1 day') g
),

daily as (
    select c.customer_id, c.day, c.first_day,
           coalesce(a.n_invoices, 0) as n_invoices,
           coalesce(a.amount, 0) as amount,
           a.max_ts,
           case when a.day is not null then a.day end as active_day
    from calendar c
    left join activity a using (customer_id, day)
),

-- Distinct products bought in [d - 90, d - lag]: each purchase covers the days [p + lag, p + 90],
-- cut where the next purchase of the same product starts covering, so intervals never overlap.
purchases as (
    select customer_id, product_id, day as p_day,
           lead(day) over (partition by customer_id, product_id order by day) as next_day
    from {{ ref('int_customer_product_day') }}
    where n_purchases > 0
),

coverage as (
    select customer_id, day, sum(delta) as delta
    from (
        select customer_id, p_day + {{ lag }} as day, 1 as delta from purchases
        union all
        select customer_id,
               least(p_day + 90, coalesce(next_day + {{ lag }} - 1, p_day + 90)) + 1 as day,
               -1 as delta
        from purchases
    ) e
    group by 1, 2
)

select
    d.customer_id,
    d.day::timestamp as feature_ts,
    sum(d.n_invoices) over (w rows between 30 preceding and {{ lag }} preceding)::integer as n_invoices_30d,
    sum(d.n_invoices) over (w rows between 90 preceding and {{ lag }} preceding)::integer as n_invoices_90d,
    sum(d.n_invoices) over (w rows between 365 preceding and {{ lag }} preceding)::integer as n_invoices_365d,
    coalesce(sum(coalesce(cv.delta, 0)) over (w rows between unbounded preceding and current row), 0)::integer as n_products_90d,
    coalesce(sum(d.amount) over (w rows between 90 preceding and {{ lag }} preceding), 0)::numeric as amount_90d,
    (d.day - max(d.active_day) over (w rows between unbounded preceding and {{ lag }} preceding))::integer as days_since_last_purchase,
    (d.day - d.first_day)::integer as tenure_days,
    max(d.max_ts) over (w rows between unbounded preceding and {{ lag }} preceding) as _max_source_ts
from daily d
left join coverage cv on cv.customer_id = d.customer_id and cv.day = d.day
window w as (partition by d.customer_id order by d.day)
