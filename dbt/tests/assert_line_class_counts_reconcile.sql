-- The audit of line classes must account for every deduplicated line: nothing is dropped silently.
select a.total_audit, l.total_lines
from (select sum(n_rows) as total_audit from {{ ref('audit_line_classes') }}) a
cross join (select count(*) as total_lines from {{ ref('int_lines') }}) l
where a.total_audit <> l.total_lines
