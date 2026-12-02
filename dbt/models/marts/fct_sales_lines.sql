-- Sale lines of real products. invoice_ts is the invoice's first timestamp (83 invoices carry
-- more than one, at most 9 minutes apart). Anonymous lines are kept (customer_id null).
select
    line_id,
    invoice_id,
    min(invoice_ts) over (partition by invoice_id) as invoice_ts,
    customer_id,
    product_id,
    quantity,
    unit_price,
    (quantity * unit_price)::numeric(14, 3) as amount
from {{ ref('int_sales_lines') }}
