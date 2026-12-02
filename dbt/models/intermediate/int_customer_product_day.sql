-- Daily customer x product events: purchases and cancellations, each with its own timestamp.
with sales as (
    select customer_id, product_id, invoice_ts::date as day,
           count(distinct invoice_id) as n_purchases, sum(quantity) as qty_sold,
           0::bigint as qty_cancelled, max(invoice_ts) as max_purchase_ts, max(invoice_ts) as max_ts
    from {{ ref('fct_sales_lines') }}
    where customer_id is not null
    group by 1, 2, 3
),

cancels as (
    select customer_id, product_id, invoice_ts::date as day,
           0::bigint, 0::bigint, sum(-quantity), null::timestamp, max(invoice_ts)
    from {{ ref('int_cancellation_lines') }}
    where customer_id is not null
    group by 1, 2, 3
)

select customer_id, product_id, day,
       sum(n_purchases)::integer as n_purchases,
       sum(qty_sold)::integer as qty_sold,
       sum(qty_cancelled)::integer as qty_cancelled,
       max(max_purchase_ts) as max_purchase_ts,
       max(max_ts) as max_ts
from (select * from sales union all select * from cancels) e
group by 1, 2, 3
