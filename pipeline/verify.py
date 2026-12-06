"""Compare a fresh build against the last published outputs and an independent extract.

1. Every value in the previous data/processed/ed_quarterly_tidy.csv must reappear
   unchanged in the new build. A difference means Queensland Health revised an old
   release (or the pipeline changed); it's reported, not hidden.
2. Optionally, the independent extract kept in qld-ramping (same source, pulled
   separately) must agree with the new build for every quarter and column it holds.

Prints a summary and, in GitHub Actions, a notice/warning annotation.
Usage: python pipeline/verify.py [--strict] OLD_TIDY NEW_TIDY [RAMPING_EXTRACT_URL_OR_PATH]
Differences are reported as warnings (Queensland Health can legitimately revise old
releases). With --strict, a disagreement with the independent extract exits 1.
"""
import os, sys
import numpy as np
import pandas as pd

KEY = ["quarter", "code", "triage"]


def annotate(level, title, lines):
    print(f"\n== {title} ==\n" + "\n".join(lines))
    if os.environ.get("GITHUB_ACTIONS"):
        print(f"::{level} title={title}::" + "%0A".join(lines))


def compare(a, b, key, cols, tol=1e-9):
    m = a.merge(b, on=key, how="left", suffixes=("_old", "_new"), indicator=True)
    missing = int((m._merge == "left_only").sum())
    diffs = {}
    for c in cols:
        x, y = m[f"{c}_old"], m[f"{c}_new"]
        if x.dtype == object or y.dtype == object or str(x.dtype).startswith("str"):
            bad = (x.fillna("<NA>").astype(str) != y.fillna("<NA>").astype(str))
        else:
            x, y = x.astype(float), y.astype(float)
            bad = ~(np.isclose(x, y, rtol=0, atol=tol) | (x.isna() & y.isna()))
        bad &= m._merge == "both"
        if bad.any():
            diffs[c] = m.loc[bad, key + [f"{c}_old", f"{c}_new"]]
    return len(m), missing, diffs


def main(old_path, new_path, ramping=None, strict=False):
    new = pd.read_csv(new_path, dtype={"triage": str})
    lines = [f"New build: {len(new):,} rows, {new.quarter.nunique()} quarters "
             f"({new.quarter.min()[:7]} to {new.quarter.max()[:7]}), {new.code.nunique()} facilities."]
    failed = False

    if os.path.exists(old_path):
        old = pd.read_csv(old_path, dtype={"triage": str})
        cols = [c for c in old.columns if c not in KEY + ["source_file"]]
        n, missing, diffs = compare(old, new, KEY, cols)
        nq = sorted(set(new.quarter) - set(old.quarter))
        lines.append(f"Previous release: {n:,} rows checked, {missing} missing from new build, "
                     f"{sum(len(d) for d in diffs.values())} changed values; new quarters: {[q[:7] for q in nq] or 'none'}.")
        for c, d in diffs.items():
            lines.append(f"  changed {c}: {len(d)} rows, e.g. {d.head(3).to_dict('records')}")
        latest = new[new.quarter == new.quarter.max()].drop_duplicates("code")
        added = latest[~latest.code.isin(old.code)]
        dropped = sorted(set(old[old.quarter == old.quarter.max()].code) - set(latest.code))
        if len(added) or dropped:
            lines.append(f"Facilities new since previous release: "
                         f"{added[['code', 'facility']].to_dict('records') or 'none'}; no longer reporting: {dropped or 'none'}.")
        level = "warning" if (missing or diffs) else "notice"
        annotate(level, "Check against previous release", lines)
    else:
        annotate("notice", "Build summary", lines)

    if ramping:
        try:
            r = pd.read_csv(ramping)
        except Exception as e:  # the cross-check is optional; don't fail the pipeline on network trouble
            annotate("warning", "Cross-check with qld-ramping extract skipped", [str(e)])
            sys.exit(0)
        r = r.assign(triage="ALL", quarter=pd.to_datetime(r.quarter).dt.strftime("%Y-%m-%d"))
        cols = [c for c in r.columns if c not in ("quarter", "code", "triage")]
        n, missing, diffs = compare(r, new, KEY, cols, tol=1e-6)
        out = [f"{n} hospital-quarters ({r.quarter.min()[:7]} to {r.quarter.max()[:7]}) x {len(cols)} columns: "
               f"{missing} missing, {sum(len(d) for d in diffs.values())} differing values."]
        for c, d in diffs.items():
            out.append(f"  {c}: {d.head(3).to_dict('records')}")
        failed = bool(missing or diffs)
        annotate(("error" if strict else "warning") if failed else "notice",
                 "Cross-check with qld-ramping extract", out)
    sys.exit(1 if failed and strict else 0)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--strict"]
    main(*args, strict="--strict" in sys.argv)
