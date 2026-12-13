# Data

`wdbc.csv` is the Wisconsin Diagnostic Breast Cancer dataset: 569 rows, 30 measurement columns and a `diagnosis` label
(`malignant` or `benign`).

- Source and licence: see [docs/DATASETS.md](../docs/DATASETS.md).
- Refresh from UCI: `make data` (falls back to the bundled copy when offline).
- `pulseiq.db` is created at runtime for the audit log. It is git-ignored. Never commit real patient records.
