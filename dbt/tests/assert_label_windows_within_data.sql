-- A training/evaluation cutoff whose 30-day label window runs past the loaded data would count
-- missing data as "did not buy". Fails for any such cutoff.
select c.cutoff_date, m.last_day
from {{ ref('ml_cutoffs') }} c
cross join (select max(invoice_ts)::date as last_day from {{ ref('fct_sales_lines') }}) m
where not c.is_scoring and c.cutoff_date + 30 > m.last_day
