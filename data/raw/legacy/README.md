# Releases Dec 2020 – Dec 2022

`ed_quarterly_2020-12_to_2022-12.csv`: 5,670 rows, the nine releases from Dec 2020 to Dec 2022.

**Why this file exists.** Those nine releases are .xls/.xlsx (one .csv) files that aren't in the portal's DataStore, and the portal's direct download links answer automated clients with a bot challenge. So the scheduled pipeline can't download them. They're historical and haven't changed since publication, so their rows are kept here instead.

**Where the rows come from.** The original analysis downloaded the nine files by hand and parsed them with its ingest script (headerless 15-column layout, quarter labels as Excel dates or text). This file is that script's output for those quarters, with each hospital's name exactly as published (`facility`) and the original file name (`source_file`). Values are unchanged; missing values are blank.

**If you download the originals.** Put them in `data/raw/` (any name). `pipeline/load.py` uses a raw file in preference to this extract for any quarter both cover, and the dbt tests and `pipeline/verify.py` will show whether they agree.
