-- Monthly evaluation/training cutoffs from 2010-06-01, only while the 30-day label window fits in
-- the loaded data (after the first load window there are fewer cutoffs), plus the scoring cutoff
-- (day after the last loaded sale).
with bounds as (
    select max(invoice_ts)::date as last_day from {{ ref('fct_sales_lines') }}
)

select g::date as cutoff_date, false as is_scoring
from bounds b
cross join lateral generate_series('2010-06-01'::date, b.last_day - 30, interval '1 month') g
where g::date + 30 <= b.last_day

union all

select last_day + 1 as cutoff_date, true as is_scoring
from bounds
