{{ config(severity='warn') }}
-- Quarters are normally published within about 3 months. Warn if the newest is over 9 months old.
select max(quarter) as latest_quarter
from {{ ref('fct_ed_quarterly') }}
having max(quarter) < current_date - interval 9 month
