{{ config(post_hook=["create index on {{ this }} (customer_id, cutoff_date)", "analyze {{ this }}"]) }}
-- Customer features valid at each cutoff, for every customer that has candidates.
{%- set cust_cols = ['n_invoices_30d', 'n_invoices_90d', 'n_invoices_365d', 'n_products_90d',
                     'amount_90d', 'days_since_last_purchase', 'tenure_days'] %}
select e.customer_id, e.cutoff_date, {{ pit_columns('cust', cust_cols) }}
from (select distinct customer_id, cutoff_date from {{ ref('ml_candidates') }}) e
{{ pit_join(ref('feat_customer_daily'), {'e.customer_id': 'customer_id'}, 'feature_ts',
            'e.cutoff_date::timestamp', 'cust', cust_cols) }}
