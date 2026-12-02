{{ config(post_hook=["create index on {{ this }} (product_id, cutoff_date)", "analyze {{ this }}"]) }}
-- Product features valid at each cutoff, for every candidate product.
{%- set prod_cols = ['n_buyers_30d', 'n_buyers_90d', 'n_lines_30d', 'trend_30d',
                     'avg_unit_price_90d', 'days_since_first_sale'] %}
select p.product_id, p.cutoff_date, {{ pit_columns('prod', prod_cols) }}
from (select distinct product_id, cutoff_date from {{ ref('ml_candidates') }}) p
{{ pit_join(ref('feat_product_daily'), {'p.product_id': 'product_id'}, 'feature_ts',
            'p.cutoff_date::timestamp', 'prod', prod_cols) }}
