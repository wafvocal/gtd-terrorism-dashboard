# Data

This folder is empty in the repository. The Global Terrorism Database terms of use do not allow redistributing the data, so neither the raw file nor the cleaned extract is committed.

## Getting the data

1. Request the GTD from START at <https://www.start.umd.edu/gtd/> (free for research and teaching).
2. Download the June 2022 release, `globalterrorismdb_0522dist.xlsx` (about 104 MB, 209,706 events, 1970 to 2020).
3. Put it in this folder.

## Rebuilding the cleaned file and the extract

```bash
python notebooks/make_notebook.py
jupyter nbconvert --to notebook --execute --inplace notebooks/gtd_processing_and_eda.ipynb
```

The notebook writes `data/gtd_cleaned_for_tableau.csv` (139,872 rows, 15 columns). Open `dashboard/gtd_dashboard.twb` in Tableau, point its connection at that CSV when asked, and create an extract.

## Files ignored by git

`*.xlsx`, `*.csv`, `*.hyper` and `*.twbx` are listed in `.gitignore`, because each of them contains GTD rows.
