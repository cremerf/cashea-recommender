{{ config(materialized='view') }}
-- Cancellations are events with their own timestamp; sales are never deleted because they were
-- cancelled later (that would rewrite the past with future information).
select * from {{ ref('int_lines') }} where line_class = 'cancellation'
