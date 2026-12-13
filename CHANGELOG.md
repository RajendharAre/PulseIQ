# Changelog

All notable changes are recorded here. Versions follow semantic versioning. The API path carries the major version.

## [Unreleased]

### Added
- Nested stratified cross-validation with inner-fold hyperparameter tuning and outer-fold performance estimates.
- 95% stratified-bootstrap confidence intervals for nested-CV and held-out test metrics.
- Dashboard confidence intervals for test KPIs and nested model-comparison charts.

### Changed
- Selected the model family using nested outer-fold ROC-AUC; the current winner is logistic regression.
- Incremented the model version to 1.1.0 and refreshed the shipped model and evaluation artifacts.

## [1.0.0] — initial release

### Added
- Validated WDBC data layer with duplicate, missing-value, label and sign checks.
- Model zoo: logistic regression, random forest, histogram gradient boosting, stacking ensemble.
- Training pipeline: 5-fold CV model selection, sigmoid calibration, recall-oriented threshold on out-of-fold predictions,
  held-out evaluation, permutation importance, versioned artifacts.
- Explainability: per-patient occlusion explanations and global permutation importance.
- FastAPI service `/api/v1`: health, features, model card, importance, sample record, predict (with optional
  explanation), prediction history with filters and pagination, analytics summary.
- SQLite audit store with indexes on time and risk band.
- Optional API-key authentication; request ID and latency headers; CORS configuration; generic 500 handler.
- React dashboard: overview, risk assessment, prediction history with detail drawer, explainability; responsive layout.
- Test suite: 43 backend tests (1 opt-in slow), 4 frontend tests, Playwright browser smoke script.
- Load-test script and documented baseline measurements.
- Docker images for API and dashboard, docker-compose stack, nginx with security headers, GitHub Actions CI.
- Documentation: README, architecture, model card, API reference, datasets, testing, performance, impact metrics,
  security and privacy, deployment, roadmap, resume bullets, client handover.

### Known limitations
- Single public dataset; no external validation. Not a medical device.
- Shared API key only; no user roles yet.
- Explanation path is compute-heavy on a single core (see performance doc).
