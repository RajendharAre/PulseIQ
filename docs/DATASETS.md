# Datasets

## Primary dataset: Wisconsin Diagnostic Breast Cancer (WDBC)

| Item | Detail |
|---|---|
| Source | UCI Machine Learning Repository, dataset id 17 |
| URL | <https://archive.ics.uci.edu/dataset/17/breast+cancer+wisconsin+diagnostic> |
| Original citation | W. N. Street, W. H. Wolberg, O. L. Mangasarian. *Nuclear feature extraction for breast tumor diagnosis.* IS&T/SPIE 1993 International Symposium on Electronic Imaging: Science and Technology, 1905, 861–870. |
| Licence | Creative Commons Attribution 4.0 (verify the current licence statement on the UCI page before redistribution). |
| Rows | 569 (212 malignant, 357 benign) |
| Features | 30 real-valued: mean, standard error and worst of 10 nuclear measurements |
| Missing values | None |
| Bundled copy | `data/wdbc.csv` (generated from the scikit-learn copy of the same data) |
| Also available | `sklearn.datasets.load_breast_cancer()`, and community mirrors on Kaggle |

### Column schema of `data/wdbc.csv`

| Column | Type | Notes |
|---|---|---|
| `diagnosis` | string | `malignant` or `benign`. The target. Mapped to 1 and 0 in `data.py`. |
| 30 feature columns | float | Names such as `mean radius`, `radius error`, `worst concave points`. Order is fixed by `/features`. |

The UCI patient `id` column is intentionally excluded: it is an identifier and must never be a model input.

### Refreshing the data

```bash
make data              # tries UCI first, falls back to the bundled scikit-learn copy
make train             # retrains and runs the quality gates
make test              # confirms the contract still holds
```

Manually overwrite `data/wdbc.csv` only if you keep the same column names and the `diagnosis` label. The loader
validates shape, labels, missing values, duplicates and non-negative values, and refuses anything else with a clear
error.

## Bringing your own data

The platform is tied to the WDBC feature contract (30 features). To use a different tabular dataset:

1. Add a loader beside `data.py` that returns `X` (DataFrame) and `y` (0/1 Series) and passes the same validation.
2. Update `EXPECTED_FEATURES`, the feature-group helpers in the frontend (`groupFeatures`) and the tests.
3. Retrain, then review the quality-gate thresholds in `tests/test_model_quality.py` for the new task.
4. Re-run the threshold selection with the target recall that the clinical owner agrees.

Any real patient data must be de-identified and handled under the agreements that govern it. See
[SECURITY_AND_PRIVACY.md](SECURITY_AND_PRIVACY.md). Do not commit real data to the repository; `.gitignore` excludes
database files, and real datasets should live in a secured location outside version control.
