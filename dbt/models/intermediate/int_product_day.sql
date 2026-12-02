-- Daily activity per product, identified customers only (the same population that is evaluated).
select
    product_id,
    invoice_ts::date as day,
    count(*)::integer as n_lines,
    sum(quantity)::numeric as qty,
    sum(amount)::numeric as amount,
    max(invoice_ts) as max_ts
from {{ ref('fct_sales_lines') }}
where customer_id is not null
group by 1, 2
