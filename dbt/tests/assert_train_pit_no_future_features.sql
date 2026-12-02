-- §6.10: fails if any feature value joined to a training event has a timestamp after the event,
-- or was computed from source data at or after the event (_max_source_ts).
-- `make demo-leak` (pit_leak_days = 7) must make this test fail.
select customer_id, product_id, cutoff_date, 'customer' as feature_set, cust_feature_ts as feature_ts, cust_max_source_ts as max_source_ts
from {{ ref('ml_train_pit') }}
where cust_feature_ts > cutoff_date or cust_max_source_ts >= cutoff_date
union all
select customer_id, product_id, cutoff_date, 'product', prod_feature_ts, prod_max_source_ts
from {{ ref('ml_train_pit') }}
where prod_feature_ts > cutoff_date or prod_max_source_ts >= cutoff_date
union all
select customer_id, product_id, cutoff_date, 'customer_product', cp_feature_ts, cp_max_source_ts
from {{ ref('ml_train_pit') }}
where cp_feature_ts > cutoff_date or cp_max_source_ts >= cutoff_date
