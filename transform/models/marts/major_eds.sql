-- The 26 hospitals Queensland Health reports as its largest EDs (fixed list in
-- seeds/major_ed_hospitals.csv, so the set doesn't shift when attendance rankings change).
-- Same columns as the original analysis's major_eds.csv, which qld-ramping reuses.
select
    strftime(f.quarter, '%Y-%m') as quarter,
    f.facility,
    f.attendances,
    f.seen_in_time_pct,
    f.median_wait_min,
    f.stay_within_4h_pct,
    f.admit_within_4h_pct,
    f.left_after_tx_pct
from {{ ref('fct_ed_quarterly') }} f
join {{ ref('major_ed_hospitals') }} m using (code)
where f.triage = 'ALL'
