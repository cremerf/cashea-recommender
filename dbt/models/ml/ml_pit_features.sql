-- Candidates with the feature values valid at each cutoff (point-in-time join, macro pit_join).
-- Shared by the training set (ml_train_pit) and the scoring set (ml_score_set): one definition of
-- every feature. Customer and product values are joined at the (entity, cutoff) grain first.
{%- set cp_cols = ['n_purchases', 'last_purchase_ts', 'net_qty'] %}
with pairs as (
    select c.customer_id, c.product_id, c.cutoff_date, c.from_history, c.from_popular,
           {{ pit_columns('cp', cp_cols) }}
    from {{ ref('ml_candidates') }} c
    {{ pit_join(ref('feat_customer_product'), {'c.customer_id': 'customer_id', 'c.product_id': 'product_id'},
                'valid_from', 'c.cutoff_date::timestamp', 'cp', cp_cols, valid_to_col='valid_to') }}
)

select
    pr.*,
    -- recency of the pair, computed at the event from the joined last purchase
    (pr.cutoff_date - pr.cp_last_purchase_ts::date)::integer as cp_days_since_last_purchase,
    ce.cust_feature_ts, ce.cust_max_source_ts, ce.cust_n_invoices_30d, ce.cust_n_invoices_90d,
    ce.cust_n_invoices_365d, ce.cust_n_products_90d, ce.cust_amount_90d,
    ce.cust_days_since_last_purchase, ce.cust_tenure_days,
    po.prod_feature_ts, po.prod_max_source_ts, po.prod_n_buyers_30d, po.prod_n_buyers_90d,
    po.prod_n_lines_30d, po.prod_trend_30d, po.prod_avg_unit_price_90d, po.prod_days_since_first_sale
from pairs pr
join {{ ref('ml_customer_at_cutoff') }} ce using (customer_id, cutoff_date)
join {{ ref('ml_product_at_cutoff') }} po using (product_id, cutoff_date)
