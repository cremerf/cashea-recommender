{{ config(materialized='view') }}
select distinct on (customer_id) * from {{ ref('feat_customer_daily') }} order by customer_id, feature_ts desc
