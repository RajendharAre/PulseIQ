# Resume and portfolio bullets

Every bullet below is backed by a file in this repository. Bullets marked `[FILL]` need a number from your own pilot or
client data; do not invent one. Before use, confirm each number still matches your latest `make train` and `make bench`
output.

## Engineering and ML (verified)

- Built an end-to-end explainable health-risk platform (Python, scikit-learn, FastAPI, React) that reaches **0.9967
  ROC-AUC (95% CI 0.9891–1.0000) and 92.9% recall (95% CI 85.7%–100.0%)** on 114 held-out benchmark records.
- Designed a **recall-oriented decision threshold** selected on out-of-fold training predictions, which keeps the test
  set untouched for tuning and reports the selection strategy in the model artifact.
- Implemented sigmoid probability calibration (3-fold internal CV) and surfaced Brier/ECE results with uncertainty;
  calibration did not improve those point estimates in the current run.
- Compared four model families using nested 5x3 stratified CV with 95% bootstrap intervals; selected the final family
  using inner-fold ROC-AUC, with scaling inside the logistic-regression pipeline.
- Added **per-patient explanations** (occlusion against training medians) and **global permutation importance**, both
  model-agnostic and unit-tested against a closed-form model.
- Shipped a **FastAPI service** with 11 versioned endpoints, Pydantic validation, an append-only audit log of every
  assessment with model version, optional API-key auth and per-request tracing headers.
- Measured **~26 requests/second** on one vCPU on the fast path (**36 ms p50** at single-client load; 25.5 req/s at 16
  concurrent clients) with zero errors across 1,650 measured requests; documented the scaling path (workers per core,
  managed database, ONNX runtime).
- Wrote **52 backend tests** (51 fast plus a slow nested-CV retraining test) and **6 frontend tests**; quality gates
  check held-out performance and evaluation-interval outputs.
- Built a **React dashboard** (Recharts, custom design system, responsive) with five pages, an assessment flow, a
  history drawer and explainability views; browser smoke test shows zero console errors.
- Containerised the stack (non-root API image with health check; nginx serving the SPA with CSP and security headers)
  and wired **GitHub Actions CI** for tests, frontend tests, builds and Docker builds.

## Impact (fill only after measurement)

- `[FILL]` Reduced median assessment time from `[X]` to `[Y]` minutes (−`[Z]`%) in a pilot of `[N]` cases across
  `[M]` clinicians (method: time study, see docs/IMPACT_METRICS.md).
- `[FILL]` Achieved `[%]` agreement with expert final bands on `[N]` blinded cases.
- `[FILL]` Served `[N]` assessments per week for `[M]` active users over `[period]`.

## One-line versions

- **Headline:** Explainable disease-risk platform with nested model validation and confidence intervals: FastAPI + React,
  CI and Docker.
- **Engineering:** Designed a validated, tested, containerised ML service: 36 ms p50 latency and ~26 req/s on one vCPU.
- **Data science:** Calibrated a stacking ensemble with a recall-constrained threshold chosen without test-set leakage.

## Interview talking points (with evidence)

1. *Why recall over accuracy?* Missing a malignancy is the costly error, so the threshold maximises precision subject to
   a recall floor. The threshold is 0.46; test recall is 92.9%, below the 95% training target.
2. *Why calibrate if the model is already accurate?* Calibration is evaluated using Brier and ECE. In this run the
   calibrated point estimates were worse, so target-setting recalibration remains necessary.
3. *How do you know it will not regress?* Quality-gate tests run in CI and fail the build if held-out performance or
   calibration regress beyond the configured tolerances.
4. *What would break first at scale?* Explanation compute; the fix order is in the performance doc.
5. *What are the limits?* One 569-patient dataset, no external validation, not a medical device. The model card lists them.
