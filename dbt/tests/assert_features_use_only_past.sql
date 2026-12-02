-- A feature value valid from feature_ts may only use data strictly before feature_ts.
-- _max_source_ts is the latest source timestamp that went into the value.
select 'feat_customer_daily' as model, customer_id::text as entity, feature_ts, _max_source_ts
from {{ ref('feat_customer_daily') }}
where _max_source_ts >= feature_ts
union all
select 'feat_product_daily', product_id, feature_ts, _max_source_ts
from {{ ref('feat_product_daily') }}
where _max_source_ts >= feature_ts
union all
select 'feat_customer_product', customer_id::text || '|' || product_id, valid_from, _max_source_ts
from {{ ref('feat_customer_product') }}
where _max_source_ts >= valid_from
