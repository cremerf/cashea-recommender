{%- set lag = var('feature_lag_days') -%}
-- Event-time versions: after each event day, a new value becomes valid from the start of the
-- next day (lag = 1) until the next version. Recency is computed at join time from last_purchase_ts.
with versions as (
    select
        customer_id,
        product_id,
        (day + {{ lag }})::timestamp as valid_from,
        sum(n_purchases) over w as n_purchases,
        max(max_purchase_ts) over w as last_purchase_ts,
        sum(qty_sold - qty_cancelled) over w as net_qty,
        max(max_ts) over w as _max_source_ts
    from {{ ref('int_customer_product_day') }}
    window w as (partition by customer_id, product_id order by day rows between unbounded preceding and current row)
)

select
    customer_id,
    product_id,
    valid_from,
    lead(valid_from) over (partition by customer_id, product_id order by valid_from) as valid_to,
    n_purchases::integer as n_purchases,
    last_purchase_ts,
    net_qty::integer as net_qty,
    _max_source_ts
from versions
