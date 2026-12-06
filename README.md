# Why Queensland emergency departments keep missing the 4-hour target

An end-to-end analysis of five years of Queensland Health emergency department (ED) open data, Dec 2020 to Sep 2025: 20 quarterly files, 105 hospitals, 12,600 rows.

**Finding:** the share of patients leaving the ED within 4 hours fell from **74.1% to 55.8%** statewide, and from **69.5% to 46.8%** across the 26 major EDs. Over the same period, urgent (category 1–3) attendances rose **22%**. Patients are still seen roughly on time, but they wait longer for a ward bed.

![4-hour rate](figures/fig1_four_hour_rate.png)

## The question

Is the fall in the 4-hour rate caused by more patients, sicker patients, or something further down the line?

## Data

Queensland Health, *Emergency departments – quarterly data*, via [data.qld.gov.au](https://www.data.qld.gov.au/dataset/emergency-departments-quarterly-data). Each file gives, per hospital and triage category: attendances, % seen within the recommended time, median wait, % admitted, % of admissions within 4 hours, % of ED stays within 4 hours, and patients who left before or during treatment.

## Automated pipeline

This analysis now runs as a scheduled data pipeline. Every week GitHub Actions checks the Queensland Health portal; when a new quarterly release (or a revision of an old one) appears, it rebuilds everything and commits the refreshed data and figures.

```
data.qld.gov.au (CKAN API)
   │  pipeline/fetch.py     pull every release via the DataStore API, record SHA-256 in data/raw/manifest.json
   ▼
data/raw/                   source files as published (DataStore CSV dumps, Mar 2023 on)
data/raw/legacy/            Dec 2020 – Dec 2022 rows (those files can't be downloaded automatically)
   │  pipeline/load.py      line up the two file layouts, parse quarter labels → raw.ed_quarterly
   ▼
DuckDB  ──  dbt (transform/)
   │  staging   stg_ed_quarterly      type casting; '-', blanks and notes → null
   │  marts     fct_ed_quarterly      tidy table, one canonical name per hospital
   │            statewide, major_eds, major_eds_summary
   │  tests     32 data tests (below); any failure stops the run before anything is published
   ▼
pipeline/export.py → data/processed/*.csv,  src/make_figures.py → figures/
pipeline/verify.py → every previously published value checked against the new build
```

**Data tests that gate every release:**
- Hospitals' attendances add up exactly to the statewide total Queensland Health publishes (code 99999), for every quarter and triage category.
- Triage categories 1–5 add up exactly to each facility's ALL row.
- One row per facility, quarter and triage category; six rows per facility-quarter; no missing quarter in the series.
- Percentages within 0–100, counts and waits non-negative; all 26 major EDs present every quarter.
- The headline figures in this README (74.1% → 55.8%, 69.5% → 46.8%, 312,547 → 380,873, Princess Alexandra 30.2%) still come out the same.
- Warnings (don't block): the number of reporting facilities changes, or the newest quarter is over 9 months old.

A failed scheduled run opens a GitHub issue. The figures and CSVs update automatically; the numbers quoted in the text below are from the Sep 2025 analysis.

## Method

1. **Ingest** (`pipeline/load.py` and `transform/models/staging/`). The files aren't consistent:
   - Dec 2020 – Dec 2022 files have **no header row** and a **different column order** (median wait comes before % seen on time).
   - Mar 2023 onward have named headers that drift (`Triage Category` vs `Triage_Category`, a byte-order mark, an `_id` column, zero-padded hospital codes).
   - Quarter labels arrive as Excel dates, `MAR 2022` and `Mar-23`.
   - Missing values appear as `-`, blanks or text notes.

   The script maps both layouts to one schema, parses every quarter format, converts missing values to nulls, and gives each hospital code one canonical name.
2. **Validate.** The dbt tests above. In the Sep 2025 analysis every quarter had 630 rows (105 hospitals × 5 triage categories plus an all-categories row).
3. **Store** one tidy table in DuckDB and as CSV (`data/processed/`).
4. **Analyse** statewide trends, the triage mix, and the 26 major EDs (Queensland Health's "top 26" reporting hospitals, fixed in `transform/seeds/major_ed_hospitals.csv`), weighting by attendances.
5. **Context.** Each trend is matched against the policy changes and events in `data/policy_events.csv`.

## Findings

**1. The squeeze is at the back door.** Patients seen within the recommended time recovered to 74–76% in 2024–25, before the 2025 flu season knocked it to 70.5%. The share of admitted patients who got a ward bed within 4 hours fell from 53% to 31%.

**2. Urgent demand rose 22%; low-urgency counts fell in steps.** Category 1–3 attendances grew from 312,500 to 380,900 a quarter.

![Triage mix](figures/fig2_triage_mix.png)

**3. Every one of the 26 major EDs got worse.** The median fall was 22.5 percentage points. Princess Alexandra is lowest at 30.2%.

![Major EDs](figures/fig3_major_eds.png)

## Data-quality problems found

| Issue | Evidence | How I handled it |
|---|---|---|
| COVID fever-clinic visits recorded as ED attendances | RBWH category 5 visits near 23,000 a quarter in 2021, collapsing after the fever clinic closed (Jan 2022); Gold Coast category 4 down 10,000–12,000 per hospital in 2022 | Flagged; trends reported for urgent categories, where the artefact doesn't apply |
| Broken series at Mackay | "Left after treatment started" fell from 940 to 1 between the Mar and Jun 2023 quarters | Flagged; no published explanation found |
| A minor injury clinic reported as an ED | Caloundra has no admissions and a near-100% 4-hour rate | Excluded from hospital comparisons |
| Format changes | Mar 2022 file has no year-on-year variation; Mar 2023 – Mar 2024 files are rounded to whole numbers | Variation column not used; noted |

## Policy context

| When | Event | Effect on the data |
|---|---|---|
| 2021 | Fever clinics logged in ED data | Low-urgency counts inflated |
| Jan–Jun 2022 | Omicron waves, worst flu season in years | 4-hour rate falls from 71% to 61% |
| Aug 2023 | First satellite-hospital clinic (Caboolture) and Medicare Urgent Care Clinic (Logan) | Minor cases diverted out of ED data |
| 2023–24 | $764m *Putting Patients First* package | Seen-on-time recovers; 4-hour rate doesn't |
| 2025 | Record flu season; long-stay patients awaiting aged care or NDIS placement over 1,100 | Series low of 55.8% |

**Implication:** most of the decline comes from bed block (hospitals running near full and patients unable to be discharged), not ED processes. The evidence supports managing occupancy per hospital, moving long-stay patients into appropriate care, and reporting targets that separate admitted from non-admitted patients, as in the Australasian College for Emergency Medicine's Hospital Access Targets.

## Limitations

- Quarterly aggregates only: no patient-level data, so findings are associations, not causes.
- Clinics that take diverted patients aren't in this dataset.
- The written findings cover Dec 2020 to Sep 2025; the data and figures extend as new quarters are released.

## Run it

```bash
pip install -r requirements.txt
python pipeline/fetch.py data/raw                       # download releases
python pipeline/load.py data/raw data/ed.duckdb         # raw files -> DuckDB
dbt build --project-dir transform --profiles-dir transform   # models + data tests
python pipeline/export.py data/ed.duckdb data/processed
python src/make_figures.py
```

## Repository

```
.github/workflows/    weekly pipeline: fetch, load, dbt build, verify, commit
pipeline/             fetch, load, export, verify, dbt result reporting
transform/            dbt project: staging and mart models, seeds, data tests
src/make_figures.py   the figures in this README
data/raw/             mirrored source files + manifest.json
data/processed/       tidy CSV and summary tables (qld-ramping reuses major_eds.csv)
data/policy_events.csv policy and data-event timeline
figures/              charts
```

Author: Zachary Street · [zachstreet.github.io](https://zachstreet.github.io) · [LinkedIn](https://www.linkedin.com/in/zachary-street/)
