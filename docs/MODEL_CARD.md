# Model card: PulseIQ risk model 1.1.0

## Model details

- **Type:** logistic regression with standardised features,
  wrapped in sigmoid (Platt) calibration with 3-fold internal CV.
- **Selection:** family and hyperparameters selected by 3-fold inner-CV ROC-AUC on the training split; performance
  comparisons use 5-fold outer predictions. Selected in this training run: `logistic_regression`.
- **Output:** calibrated probability of malignancy (`P(y=malignant | x)`), a binary decision at the threshold, and
  a three-level risk band.
- **Version:** 1.1.0. Trained with seed 42 on the WDBC dataset.
- **Owner / contact:** to be filled in by the deploying organisation.

## Intended use

- Decision support for research, education and workflow prototyping on tabular measurements from digitised
  fine-needle aspirates of breast masses.
- Ranking and prioritising cases for expert review, with probabilities a clinician can interpret.

**Out of scope:** diagnosis; use on other cancers or populations; use on images or other measurement protocols; any
autonomous clinical decision; use without a qualified clinician in the loop; use outside a validated context.

## Training data

- Wisconsin Diagnostic Breast Cancer dataset: 569 patients, 212 malignant (37.3%), 357 benign.
- 30 real-valued features: mean, standard error and worst value of 10 nucleus measurements (radius, texture, perimeter,
  area, smoothness, compactness, concavity, concave points, symmetry, fractal dimension).
- Provenance: UCI Machine Learning Repository (see [DATASETS.md](DATASETS.md)). The bundled CSV was generated from the
  scikit-learn copy of the same dataset because the UCI host was unreachable during build; `scripts/download_dataset.py`
  fetches the UCI version when network access is available.
- Preprocessing: duplicate removal (none found), missing-value check (none), label normalisation. Scaling is inside the
  logistic-regression pipeline so it is fitted per fold and cannot leak.

## Evaluation

Split: stratified 80/20 (455 train, 114 test), seed 42. Test set used once for reporting.
Nested comparison: 5 outer folds and 3 inner folds on the training split. The inner folds tune each model family;
outer-fold predictions estimate performance. Intervals below are 95% stratified percentile-bootstrap intervals using
1,000 resamples of outer-fold or held-out predictions. They quantify sampling uncertainty on this dataset, not
uncertainty from new hospitals, devices, or populations.

The outer-fold estimate for the complete inner-selected model procedure was ROC-AUC 0.9933 [0.9848, 0.9986] and recall
0.947 [0.912, 0.976] at threshold 0.50.

| Measure | Test (calibrated, threshold 0.46; 95% CI) |
|---|---|
| ROC-AUC | 0.9967 [0.9891, 1.0000] |
| PR-AUC | 0.9950 [0.9846, 1.0000] |
| Recall | 0.929 [0.857, 1.000] (39/42) |
| Precision | 0.975 [0.925, 1.000] (39/40) |
| Specificity | 0.986 [0.958, 1.000] (71/72) |
| Accuracy | 0.965 [0.930, 0.991] |
| Brier | 0.0271 [0.0128, 0.0449] (uncalibrated 0.0222) |
| ECE | 0.0531 [0.0426, 0.0845] (uncalibrated 0.0253) |

The test recall is below the 0.95 training target, with three false negatives. The bootstrap interval is wide, as
expected with only 42 positive test cases. Calibration's Brier and ECE point estimates are worse than the uncalibrated
reference in this run; the probability outputs need validation and recalibration for the target setting.

## Explainability

- **Global:** permutation importance on held-out data (10 repeats, ROC-AUC drop). The top drivers are the "worst" family
  (concave points, perimeter, area, texture, radius), consistent with clinical intuition about nuclear size and shape.
  The absolute drops are small (about 0.003 at most), which reflects redundancy among correlated features.
- **Per patient:** occlusion against the training median. Results are reported in percentage points.
- **Caveats:** correlated features share credit; explanations describe the model, not causal biology.

## Calibration and thresholds

- Calibration: sigmoid, 3-fold internal CV. Reliability curves are in the dashboard Overview.
- Threshold: chosen on out-of-fold training predictions to maximise precision subject to recall ≥ 0.95. The chosen
  threshold is 0.46. The held-out test recall is 0.929, below that target. The strategy is recorded in
  `metrics.json` (`max_precision_subject_to_recall`).
- Risk bands: low < 25%, moderate from 25% to the threshold, high ≥ threshold.

## Limitations

1. **Small, single-source dataset (569 rows).** Generalisation to other hospitals, scanners, staining protocols and
   populations is unknown.
2. **No external or prospective validation.**
3. **Benchmark label, not clinical outcome.** Ground truth is the pathology label in the dataset. Clinical workflows have
   other endpoints and prevalence.
4. **Prevalence shift.** The dataset is 37% malignant. Screening populations are usually far less enriched, so the
   positive predictive value of the same model would be lower in practice. Re-thresholding is required per setting.
5. **Input quality.** Measurements are assumed to come from a standard digitisation protocol. Out-of-range values are
   accepted (non-negative) and flagged only by the range hints in the UI. Add distribution checks before production.
6. **Fairness.** The dataset has no demographic fields, so subgroup performance cannot be evaluated. This must be done
   before any deployment.

## Ethical and regulatory notes

Software that informs diagnosis is typically regulated as a medical device in many jurisdictions. This project is not
cleared or certified for clinical use. A production deployment would need a regulatory pathway, clinical validation,
a risk-management file and post-market monitoring.

## Monitoring plan (for production)

Track: input distribution drift per feature, predicted-probability distribution, calibration drift once outcomes are
known (weekly ECE), recall on confirmed cases, and the share of high-band assessments. Trigger review when ECE moves more
than 0.02 from the validated value or recall on confirmed cases falls below 0.90.
