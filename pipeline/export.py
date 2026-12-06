"""Write the dbt marts out as the CSVs the analysis, figures and qld-ramping read.

Column names and order match the original analysis's data/processed/ files.
Usage: python pipeline/export.py [duckdb_path] [out_dir]
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gha import report_errors, notice  # noqa: E402
import duckdb

TABLES = {
    "ed_quarterly_tidy.csv": "select * exclude (quarter, facility_raw), strftime(quarter, '%Y-%m-%d') as quarter, "
                             "facility_raw from main.fct_ed_quarterly order by quarter, code, triage",
    "statewide.csv": "select * from main.statewide order by quarter",
    "major_eds.csv": "select * from main.major_eds order by quarter, facility",
    "major_eds_summary.csv": "select * from main.major_eds_summary order by quarter",
}


@report_errors("Export")
def main(db="data/ed.duckdb", out="data/processed"):
    os.makedirs(out, exist_ok=True)
    with duckdb.connect(db, read_only=True) as con:
        for name, sql in TABLES.items():
            path = os.path.join(out, name)
            con.sql(sql).write_csv(path)
            print(f"{path}: {con.sql(f'select count(*) from ({sql})').fetchall()[0][0]} rows")


if __name__ == "__main__":
    main(*sys.argv[1:])
