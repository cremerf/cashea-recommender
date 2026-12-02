-- Recompute EVERY feature by brute force (straight from the sale and cancellation lines, with
-- invoice_ts < d) at the first day of each month, and compare with the feature store using
-- IS DISTINCT FROM (a NULL vs 0 mismatch counts). A leak or an off-by-one in any single feature's
-- window fails this test, even when _max_source_ts is still correct.
with cutoffs as (
    select generate_series('2010-03-01'::date, '2011-12-01'::date, interval '1 month')::date as d
),

sales as (
    select customer_id, product_id, invoice_id, invoice_ts, quantity, amount
    from {{ ref('fct_sales_lines') }}
    where customer_id is not null
),

cust as (
    select f.customer_id, c.d,
           count(distinct s.invoice_id) filter (where s.invoice_ts >= c.d - 30)  as n_invoices_30d,
           count(distinct s.invoice_id) filter (where s.invoice_ts >= c.d - 90)  as n_invoices_90d,
           count(distinct s.invoice_id) filter (where s.invoice_ts >= c.d - 365) as n_invoices_365d,
           count(distinct s.product_id) filter (where s.invoice_ts >= c.d - 90)  as n_products_90d,
           coalesce(sum(s.amount) filter (where s.invoice_ts >= c.d - 90), 0)   as amount_90d,
           c.d - max(s.invoice_ts)::date                                        as days_since_last_purchase,
           c.d - min(s.invoice_ts)::date                                        as tenure_days
    from cutoffs c
    join {{ ref('feat_customer_daily') }} f on f.feature_ts = c.d
    join sales s on s.customer_id = f.customer_id and s.invoice_ts < c.d
    group by 1, 2
),

prod as (
    select f.product_id, c.d,
           count(distinct s.customer_id) filter (where s.invoice_ts >= c.d - 30) as n_buyers_30d,
           count(distinct s.customer_id) filter (where s.invoice_ts >= c.d - 90) as n_buyers_90d,
           count(*) filter (where s.invoice_ts >= c.d - 30)                      as n_lines_30d,
           count(*) filter (where s.invoice_ts >= c.d - 30)
             - count(*) filter (where s.invoice_ts >= c.d - 60 and s.invoice_ts < c.d - 30) as trend_30d,
           sum(s.amount) filter (where s.invoice_ts >= c.d - 90)
             / nullif(sum(s.quantity) filter (where s.invoice_ts >= c.d - 90), 0) as avg_unit_price_90d,
           c.d - min(s.invoice_ts)::date                                         as days_since_first_sale
    from cutoffs c
    join {{ ref('feat_product_daily') }} f on f.feature_ts = c.d
    join sales s on s.product_id = f.product_id and s.invoice_ts < c.d
    group by 1, 2
),

-- customer x product: the version valid at d, for a sample of three cutoffs
pair_cutoffs as (
    select unnest(array['2010-06-01', '2011-01-01', '2011-09-01'])::date as d
),

pair_versions as (
    select c.d, v.*
    from pair_cutoffs c
    join {{ ref('feat_customer_product') }} v
      on v.valid_from <= c.d and (v.valid_to is null or v.valid_to > c.d)
),

pair_sales as (
    select v.d, v.customer_id, v.product_id,
           count(distinct s.invoice_id) as n_purchases,
           max(s.invoice_ts) as last_purchase_ts,
           sum(s.quantity) as qty_sold
    from pair_versions v
    join sales s on s.customer_id = v.customer_id and s.product_id = v.product_id and s.invoice_ts < v.d
    group by 1, 2, 3
),

pair_cancels as (
    select v.d, v.customer_id, v.product_id, sum(x.quantity) as qty_cancelled_signed
    from pair_versions v
    join {{ ref('int_cancellation_lines') }} x
      on x.customer_id = v.customer_id and x.product_id = v.product_id and x.invoice_ts < v.d
    group by 1, 2, 3
),

pair_brute as (
    select v.d, v.customer_id, v.product_id,
           coalesce(ps.n_purchases, 0) as n_purchases,
           ps.last_purchase_ts,
           coalesce(ps.qty_sold, 0) + coalesce(pc.qty_cancelled_signed, 0) as net_qty
    from pair_versions v
    left join pair_sales ps using (d, customer_id, product_id)
    left join pair_cancels pc using (d, customer_id, product_id)
)

select 'customer' as kind, b.customer_id::text as entity, b.d
from cust b
join {{ ref('feat_customer_daily') }} f on f.customer_id = b.customer_id and f.feature_ts = b.d
where (f.n_invoices_30d, f.n_invoices_90d, f.n_invoices_365d, f.n_products_90d,
       round(f.amount_90d, 3), f.days_since_last_purchase, f.tenure_days)
      is distinct from
      (b.n_invoices_30d::int, b.n_invoices_90d::int, b.n_invoices_365d::int, b.n_products_90d::int,
       round(b.amount_90d, 3), b.days_since_last_purchase, b.tenure_days)

union all

select 'product', b.product_id, b.d
from prod b
join {{ ref('feat_product_daily') }} f on f.product_id = b.product_id and f.feature_ts = b.d
where (f.n_buyers_30d, f.n_buyers_90d, f.n_lines_30d, f.trend_30d,
       round(f.avg_unit_price_90d, 6), f.days_since_first_sale)
      is distinct from
      (b.n_buyers_30d::int, b.n_buyers_90d::int, b.n_lines_30d::int, b.trend_30d::int,
       round(b.avg_unit_price_90d, 6), b.days_since_first_sale)

union all

select 'customer_product', b.customer_id::text || '|' || b.product_id, b.d
from pair_brute b
join pair_versions v using (d, customer_id, product_id)
where (v.n_purchases, v.last_purchase_ts, v.net_qty)
      is distinct from (b.n_purchases::int, b.last_purchase_ts, b.net_qty::int)
