# Raw data

A mirror of every release in Queensland Health's [Emergency departments – quarterly data](https://www.data.qld.gov.au/dataset/emergency-departments-quarterly-data) dataset, kept up to date by the scheduled GitHub Actions pipeline (`.github/workflows/pipeline.yml`).

- `python pipeline/fetch.py data/raw` lists the dataset through the portal's CKAN API and pulls each release from its DataStore (`/datastore/dump/<resource id>`), because the portal's direct download links answer automated clients with a bot challenge. Each file is named `<first 8 characters of the resource id>-<original file name>`.
- The Dec 2020 – Dec 2022 releases aren't in the DataStore; their rows are in `legacy/` (see its README).
- `manifest.json` records each file's source URL, portal resource id, size and SHA-256, so a revised release shows up as a changed hash in the git history.
- Files are committed unchanged. All cleaning happens in `pipeline/load.py` (layout only) and the dbt models in `transform/`.
