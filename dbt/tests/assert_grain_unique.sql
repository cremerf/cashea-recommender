-- The grain of each feature table and of the training set must be unique. A duplicate would be
-- hidden by the lateral join (LIMIT 1) or would multiply rows in the range join.
select 'feat_customer_daily' as model, customer_id::text as entity, feature_ts::text as at_ts, count(*) as n
from {{ ref('feat_customer_daily') }} group by 2, 3 having count(*) > 1
union all
select 'feat_product_daily', product_id, feature_ts::text, count(*)
from {{ ref('feat_product_daily') }} group by 2, 3 having count(*) > 1
union all
select 'feat_customer_product', customer_id::text || '|' || product_id, valid_from::text, count(*)
from {{ ref('feat_customer_product') }} group by 2, 3 having count(*) > 1
union all
select 'ml_train_pit', customer_id::text || '|' || product_id, cutoff_date::text, count(*)
from {{ ref('ml_train_pit') }} group by 2, 3 having count(*) > 1
