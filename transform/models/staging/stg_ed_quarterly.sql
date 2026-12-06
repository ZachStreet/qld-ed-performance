-- One typed row per hospital (or statewide total), quarter and triage category.
-- Missing values arrive as '-', blanks or text notes: try_cast turns them into nulls.
with src as (select * from {{ source('raw', 'ed_quarterly') }})

select
    quarter::date                                       as quarter,
    cast(cast(trim(code) as double) as integer)         as code,
    trim(facility)                                      as facility_raw,
    upper(trim(triage))                                 as triage,
    try_cast(trim(attendances) as double)               as attendances,
    try_cast(trim(variation_pct) as double)             as variation_pct,
    try_cast(trim(median_wait_min) as double)           as median_wait_min,
    try_cast(trim(seen_in_time_pct) as double)          as seen_in_time_pct,
    try_cast(trim(admitted_pct) as double)              as admitted_pct,
    try_cast(trim(admit_within_4h_pct) as double)       as admit_within_4h_pct,
    try_cast(trim(stay_within_4h_pct) as double)        as stay_within_4h_pct,
    try_cast(trim(left_after_tx_n) as double)           as left_after_tx_n,
    try_cast(trim(left_after_tx_pct) as double)         as left_after_tx_pct,
    try_cast(trim(dnw_n) as double)                     as dnw_n,
    try_cast(trim(dnw_pct) as double)                   as dnw_pct,
    source_file,
    source_row
from src
