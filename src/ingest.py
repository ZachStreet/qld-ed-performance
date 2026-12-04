"""Ingest Queensland Health quarterly ED open-data files into one tidy table.

Two source layouts exist:
  * Legacy (Dec-2020 .. Dec-2022): no header row, 15 fixed columns.
  * Headed  (Mar-2023 ..):        named columns (minor variations in naming).
Usage: python src/ingest.py data/raw data/processed
"""
import glob, os, re, sqlite3, sys
import pandas as pd

LEGACY_COLS = ["code", "facility", "quarter_raw", "triage", "attendances", "variation_pct",
               "median_wait_min", "seen_in_time_pct", "admitted_pct", "admit_within_4h_pct",
               "stay_within_4h_pct", "left_after_tx_n", "left_after_tx_pct", "dnw_n", "dnw_pct"]

HEADED_MAP = {
    "Facility/HHS Code": "code", "Facility/HHS Desc": "facility", "Last Month in QTR": "quarter_raw",
    "Triage Category": "triage", "Triage_Category": "triage", "Number of Attendances": "attendances",
    "Variation in the number of attendances (%)": "variation_pct",
    "Patients Seen within clinically recommended times (%)": "seen_in_time_pct",
    "Median Waiting time to treatment (minutes)": "median_wait_min",
    "Patients who did not wait for treatment (%)": "dnw_pct",
    "Patients admitted from the Emergency Department (%)": "admitted_pct",
    "Admissions to hospital within 4 hours (%)": "admit_within_4h_pct",
    "Patients whose ED stay was within 4 hours (%)": "stay_within_4h_pct",
    "Number of patients who left after treatment commenced": "left_after_tx_n",
    "Percentage of patients who left after treatment commenced (%)": "left_after_tx_pct",
    "Number of patients who did not wait for treatment": "dnw_n",
}
NUMERIC = [c for c in LEGACY_COLS if c not in ("code", "facility", "quarter_raw", "triage")]
MONTHS = {m: i for i, m in enumerate(
    ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"], 1)}


def parse_quarter(v):
    if isinstance(v, pd.Timestamp):
        return pd.Timestamp(v.year, v.month, 1)
    s = str(v).strip().upper()
    m = re.match(r"([A-Z]{3})[A-Z]*[ -](\d{2,4})", s)
    if not m:
        raise ValueError(f"bad quarter {v!r}")
    yr = int(m.group(2)); yr = yr + 2000 if yr < 100 else yr
    return pd.Timestamp(yr, MONTHS[m.group(1)], 1)


def read_one(path):
    if path.lower().endswith((".xls", ".xlsx")):
        df = pd.read_excel(path, header=None)
        df.columns = LEGACY_COLS
    else:
        first = open(path, encoding="utf-8-sig").readline()
        if "Facility" in first:
            df = pd.read_csv(path, encoding="utf-8-sig", dtype=str)
            df = df.rename(columns=HEADED_MAP)
            df = df[[c for c in LEGACY_COLS if c in df.columns]]
        else:
            df = pd.read_csv(path, header=None, dtype=str)
            df.columns = LEGACY_COLS
    df["source_file"] = os.path.basename(path)
    return df


def main(src, out):
    files = sorted(glob.glob(os.path.join(src, "*.xls*")) + glob.glob(os.path.join(src, "*.csv")))
    df = pd.concat([read_one(f) for f in files], ignore_index=True)
    df["code"] = pd.to_numeric(df["code"]).astype(int)
    df["quarter"] = df["quarter_raw"].map(parse_quarter)
    df["triage"] = df["triage"].astype(str).str.strip().str.upper()
    for c in NUMERIC:  # '-' / blanks / text notes -> NaN
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["facility"] = df["facility"].str.strip()
    # canonical name = earliest (full) name used for that code
    latest = df.sort_values("quarter").groupby("code")["facility"].first()  # full original name
    df["facility_raw"] = df["facility"]
    df["facility"] = df["code"].map(latest)
    df.loc[df.code == 99999, "facility"] = "Queensland (statewide)"
    df = df.drop(columns="quarter_raw").sort_values(["quarter", "code", "triage"])
    dup = df.duplicated(["quarter", "code", "triage"]).sum()
    assert dup == 0, f"{dup} duplicate rows"
    os.makedirs(out, exist_ok=True)
    df.to_csv(os.path.join(out, "ed_quarterly_tidy.csv"), index=False)
    with sqlite3.connect(os.path.join(out, "ed.sqlite")) as con:
        df.assign(quarter=df.quarter.dt.strftime("%Y-%m")).to_sql("ed_quarterly", con, if_exists="replace", index=False)
    print(df.groupby("quarter").agg(rows=("code", "size"), facilities=("code", "nunique"),
                                     files=("source_file", "nunique")).to_string())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
