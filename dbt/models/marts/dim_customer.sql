select distinct on (customer_id)
    customer_id,
    min(invoice_ts) over (partition by customer_id) as first_purchase_ts,
    country as country_last
from {{ ref('int_sales_lines') }}
where customer_id is not null
order by customer_id, invoice_ts desc, line_id
