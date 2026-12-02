{{ config(materialized='view') }}
select distinct on (product_id) * from {{ ref('feat_product_daily') }} order by product_id, feature_ts desc
