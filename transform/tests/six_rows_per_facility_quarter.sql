-- Every facility in a quarter has triage categories 1-5 plus ALL.
select quarter, code, count(*) as n
from {{ ref('fct_ed_quarterly') }}
group by all
having count(*) <> 6
