# Raw data

A mirror of every file in Queensland Health's [Emergency departments – quarterly data](https://www.data.qld.gov.au/dataset/emergency-departments-quarterly-data) dataset, kept up to date by the scheduled GitHub Actions pipeline (`.github/workflows/pipeline.yml`).

- `python pipeline/fetch.py data/raw` downloads the files through the portal's CKAN API. Each file is named `<first 8 characters of an id>-<original file name>`.
- `manifest.json` records each file's source URL, portal resource id, size and SHA-256, so a revised release shows up as a changed hash in the git history.
- Files are committed unchanged. All cleaning happens in `pipeline/load.py` (layout only) and the dbt models in `transform/`.
