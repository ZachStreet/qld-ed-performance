"""Summarise dbt's run_results.json: print it and, in GitHub Actions, annotate the run.

Usage: python pipeline/report_dbt.py transform/target/run_results.json
"""
import collections, json, os, sys


def main(path):
    if not os.path.exists(path):
        sys.exit(f"{path} not found: dbt did not get as far as running")
    res = json.load(open(path))["results"]
    count = collections.Counter(r["status"] for r in res)
    gh = bool(os.environ.get("GITHUB_ACTIONS"))
    print(f"dbt: {dict(count)}")
    bad = [r for r in res if r["status"] in ("fail", "error", "warn", "runtime error")]
    for r in bad:
        name = r["unique_id"].split(".")[-2] if r["unique_id"].startswith("test.") else r["unique_id"]
        msg = (r.get("message") or "").replace("\n", " ")
        level = "warning" if r["status"] == "warn" else "error"
        print(f"  {r['status'].upper()}: {name}: {msg}")
        if gh:
            print(f"::{level} title=dbt {r['status']}: {name}::{msg}")
    if gh:
        tests = sum(1 for r in res if r["unique_id"].startswith("test."))
        print(f"::notice title=dbt build::{len(res)} nodes, {tests} data tests: "
              + ", ".join(f"{k}={v}" for k, v in sorted(count.items())))


if __name__ == "__main__":
    main(*sys.argv[1:])
