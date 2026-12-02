-- The join must take the value valid at the event, not an older one: fails if a newer feature row
-- exists at or before the cutoff than the one that was joined.
with ev as (
    select distinct customer_id, cutoff_date, cust_feature_ts from {{ ref('ml_train_pit') }}
),
pe as (
    select distinct product_id, cutoff_date, prod_feature_ts from {{ ref('ml_train_pit') }}
)
select 'customer' as feature_set, ev.customer_id::text as entity, ev.cutoff_date
from ev
where exists (
    select 1 from {{ ref('feat_customer_daily') }} f
    where f.customer_id = ev.customer_id
      and f.feature_ts > coalesce(ev.cust_feature_ts, '-infinity') and f.feature_ts <= ev.cutoff_date
)
union all
select 'product', pe.product_id, pe.cutoff_date
from pe
where exists (
    select 1 from {{ ref('feat_product_daily') }} f
    where f.product_id = pe.product_id
      and f.feature_ts > coalesce(pe.prod_feature_ts, '-infinity') and f.feature_ts <= pe.cutoff_date
)
