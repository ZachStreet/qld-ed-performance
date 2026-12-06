-- Statewide quarterly summary (Queensland Health's own published total, code 99999).
with s as (select * from {{ ref('fct_ed_quarterly') }} where code = 99999),

piv as (
    select
        quarter,
        max(case when triage = 'ALL' then attendances end)                        as attendances,
        sum(case when triage in ('1', '2', '3') then attendances end)            as urgent_cat1_3,
        sum(case when triage in ('4', '5') then attendances end)                 as less_urgent_cat4_5,
        max(case when triage = 'ALL' then seen_in_time_pct end)                  as seen_in_time_pct,
        max(case when triage = 'ALL' then median_wait_min end)                   as median_wait_min,
        max(case when triage = 'ALL' then stay_within_4h_pct end)                as stay_within_4h_pct,
        max(case when triage = 'ALL' then admit_within_4h_pct end)               as admit_within_4h_pct,
        max(case when triage = 'ALL' then left_after_tx_pct end)                 as left_after_tx_pct,
        max(case when triage = 'ALL' then dnw_pct end)                           as dnw_pct
    from s
    group by quarter
)

select
    strftime(quarter, '%Y-%m') as quarter,
    strftime(quarter, '%b %Y') as label,
    attendances, urgent_cat1_3, less_urgent_cat4_5,
    seen_in_time_pct, median_wait_min, stay_within_4h_pct, admit_within_4h_pct,
    left_after_tx_pct, dnw_pct
from piv
