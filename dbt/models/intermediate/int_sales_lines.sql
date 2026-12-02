{{ config(materialized='view') }}
select * from {{ ref('int_lines') }} where line_class = 'sale'
