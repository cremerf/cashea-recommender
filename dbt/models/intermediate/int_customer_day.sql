-- Daily activity of identified customers (sales only).
select
    customer_id,
    invoice_ts::date as day,
    count(distinct invoice_id)::integer as n_invoices,
    sum(amount)::numeric as amount,
    max(invoice_ts) as max_ts
from {{ ref('fct_sales_lines') }}
where customer_id is not null
group by 1, 2
