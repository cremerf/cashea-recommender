select line_class, count(*) as n_rows
from {{ ref('int_lines') }}
group by 1
