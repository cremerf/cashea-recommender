-- Product attributes as of the data loaded so far (they change between load windows, which is
-- what the snapshot records).
with sales as (
    select * from {{ ref('int_sales_lines') }}
),

desc_counts as (
    select product_id, description_norm, count(*) as n, max(invoice_ts) as last_seen
    from sales
    where description_norm is not null
    group by 1, 2
),

canonical as (
    -- Most frequent description; ties: most recent, then alphabetical.
    select distinct on (product_id) product_id, description_norm as canonical_description
    from desc_counts
    order by product_id, n desc, last_seen desc, description_norm
),

bounds as (
    select product_id, min(invoice_ts) as first_sale_ts, max(invoice_ts) as last_sale_ts
    from sales
    group by 1
),

ref_price as (
    -- Median unit price over the product's last 90 days of sales (robust to wholesale tiers).
    select s.product_id,
           percentile_cont(0.5) within group (order by s.unit_price)::numeric(12, 3) as reference_price
    from sales s
    join bounds b using (product_id)
    where s.invoice_ts > b.last_sale_ts - interval '90 days'
    group by 1
)

select b.product_id, c.canonical_description, r.reference_price, b.first_sale_ts, b.last_sale_ts
from bounds b
left join canonical c using (product_id)
left join ref_price r using (product_id)
