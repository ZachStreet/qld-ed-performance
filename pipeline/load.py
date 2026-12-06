"""Load the raw quarterly ED files into DuckDB, unchanged except for layout.

The portal's files come in two layouts:
  * Legacy (Dec 2020 .. Dec 2022): no header row, 15 fixed columns.
  * Headed (Mar 2023 ..): named columns whose spelling drifts between releases.
Releases the pipeline can't download (Dec 2020 .. Dec 2022) come from
data/raw/legacy/; see its README.
This step only lines both layouts up under one set of column names and turns the
quarter label (Excel date, "MAR 2022", "Mar-23") into a date. Every value stays as
text; typing, cleaning and tests happen in dbt (transform/).

Writes table raw.ed_quarterly (one row per source row) to the DuckDB file.
Usage: python pipeline/load.py [raw_dir] [duckdb_path]
"""
import glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gha import report_errors, notice  # noqa: E402
import duckdb
import pandas as pd

COLS = ["code", "facility", "quarter_raw", "triage", "attendances", "variation_pct",
        "median_wait_min", "seen_in_time_pct", "admitted_pct", "admit_within_4h_pct",
        "stay_within_4h_pct", "left_after_tx_n", "left_after_tx_pct", "dnw_n", "dnw_pct"]

# Header spellings seen so far, matched after lower-casing and collapsing spaces/underscores.
HEADERS = {
    "facility/hhs code": "code", "facility/hhs desc": "facility", "last month in qtr": "quarter_raw",
    "triage category": "triage", "number of attendances": "attendances",
    "variation in the number of attendances (%)": "variation_pct",
    "patients seen within clinically recommended times (%)": "seen_in_time_pct",
    "median waiting time to treatment (minutes)": "median_wait_min",
    "patients who did not wait for treatment (%)": "dnw_pct",
    "patients admitted from the emergency department (%)": "admitted_pct",
    "admissions to hospital within 4 hours (%)": "admit_within_4h_pct",
    "patients whose ed stay was within 4 hours (%)": "stay_within_4h_pct",
    "number of patients who left after treatment commenced": "left_after_tx_n",
    "percentage of patients who left after treatment commenced (%)": "left_after_tx_pct",
    "number of patients who did not wait for treatment": "dnw_n",
}
# "_id" (DataStore row id, after normalising) and the traffic-light rating columns
# some releases carry (a colour band derived from the median wait).
IGNORED_HEADERS = {"id", "median wait traffic light"}
MONTHS = {m: i for i, m in enumerate(
    ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"], 1)}


class LayoutError(Exception):
    pass


def norm(h):
    return re.sub(r"[\s_]+", " ", str(h).replace("﻿", "")).strip().lower()


def parse_quarter(v):
    """Return the first day of the quarter's last month."""
    if isinstance(v, (pd.Timestamp,)) or hasattr(v, "year"):
        return pd.Timestamp(v.year, v.month, 1)
    s = str(v).strip().upper()
    m = re.match(r"(\d{4})-(\d{2})-\d{2}", s)  # ISO date written out as text
    if m:
        return pd.Timestamp(int(m.group(1)), int(m.group(2)), 1)
    m = re.match(r"([A-Z]{3})[A-Z]*[ -](\d{2,4})$", s)
    if not m or m.group(1) not in MONTHS:
        raise LayoutError(f"unrecognised quarter label {v!r}")
    yr = int(m.group(2))
    yr = yr + 2000 if yr < 100 else yr
    return pd.Timestamp(yr, MONTHS[m.group(1)], 1)


def read_one(path):
    name = os.path.basename(path)
    if path.lower().endswith((".xls", ".xlsx")):
        df = pd.read_excel(path, header=None)
        if any("facility" in norm(v) for v in df.iloc[0]):  # a headed spreadsheet
            df = rename_headed(pd.read_excel(path), name)
        elif df.shape[1] != len(COLS):
            raise LayoutError(f"{name}: expected {len(COLS)} columns, found {df.shape[1]}")
        else:
            df.columns = COLS
    else:
        with open(path, encoding="utf-8-sig") as f:
            first = f.readline()
        if "facility" in first.lower():
            df = rename_headed(pd.read_csv(path, encoding="utf-8-sig", dtype=str, keep_default_na=False), name)
        else:
            df = pd.read_csv(path, header=None, dtype=str, keep_default_na=False)
            if df.shape[1] != len(COLS):
                raise LayoutError(f"{name}: expected {len(COLS)} columns, found {df.shape[1]}")
            df.columns = COLS
    df["quarter"] = df.pop("quarter_raw").map(parse_quarter)
    for c in COLS:
        if c != "quarter_raw":
            # Values stay as text: '-', blanks and notes are dealt with in dbt staging.
            df[c] = df[c].map(lambda v: None if pd.isna(v) else
                              (str(int(v)) if isinstance(v, float) and v.is_integer() else str(v)))
    df["source_file"] = name
    df["source_row"] = range(1, len(df) + 1)
    return df[["source_file", "source_row", "quarter"] + [c for c in COLS if c != "quarter_raw"]]


LEGACY_FILE = "ed_quarterly_2020-12_to_2022-12.csv"


def read_legacy(path, covered):
    """Rows of the Dec 2020 - Dec 2022 releases (see data/raw/legacy/README.md), for
    quarters that no downloaded file covers."""
    if not os.path.exists(path):
        return None
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    df["quarter"] = pd.to_datetime(df["quarter"])
    df = df[~df.quarter.isin(covered)].copy()
    df = df.replace({"": None})
    df["source_row"] = df.groupby("source_file").cumcount() + 1
    return df[["source_file", "source_row", "quarter"] + [c for c in COLS if c != "quarter_raw"]]


def rename_headed(df, name):
    mapping, unknown = {}, []
    for h in df.columns:
        k = norm(h)
        if k in HEADERS:
            mapping[h] = HEADERS[k]
        elif k not in IGNORED_HEADERS:
            unknown.append(h)
    if unknown:
        # Extra columns don't break anything, so they're reported, not fatal.
        # A missing column (below) is fatal.
        msg = f"{name}: ignoring column(s) not used by the pipeline: {unknown}"
        print(msg)
        if os.environ.get("GITHUB_ACTIONS"):
            print(f"::warning title=Unmapped columns::{msg}")
    df = df.rename(columns=mapping)
    missing = set(COLS) - set(df.columns)
    if missing:
        raise LayoutError(f"{name}: missing column(s) {sorted(missing)}")
    return df


@report_errors("Load")
def main(raw="data/raw", db="data/ed.duckdb"):
    files = sorted(glob.glob(os.path.join(raw, "*.xls*")) + glob.glob(os.path.join(raw, "*.csv")))
    if not files and not os.path.exists(os.path.join(raw, "legacy", LEGACY_FILE)):
        sys.exit(f"no raw files in {raw}; run pipeline/fetch.py first")
    df = pd.concat([read_one(f) for f in files], ignore_index=True)
    legacy = read_legacy(os.path.join(raw, "legacy", LEGACY_FILE), set(df.quarter))
    if legacy is not None:
        df = pd.concat([legacy, df], ignore_index=True)
    os.makedirs(os.path.dirname(db) or ".", exist_ok=True)
    with duckdb.connect(db) as con:
        con.execute("create schema if not exists raw")
        con.register("df", df)
        con.execute("create or replace table raw.ed_quarterly as select * from df")
        print(con.sql("select strftime(quarter, '%Y-%m') as quarter, count(*) as n_rows, "
                      "count(distinct source_file) as files from raw.ed_quarterly group by 1 order by 1"))


if __name__ == "__main__":
    main(*sys.argv[1:])
