# Architecture

## 1. Context

PulseIQ answers one question for clinicians: *given these measurements, how likely is this tumour to be malignant,
why, and how confident should we be?* It also gives administrators an audit trail and usage analytics.

Primary users: clinicians (assess and review), administrators (analytics and audit), and data analysts (model quality).
The original use-case design lists a Clinician actor and an Administrator actor; the role split is implemented as
a planned capability (see the roadmap) and is not enforced in version 1.0.

## 2. Components

| Component | Responsibility | Key file(s) |
|---|---|---|
| Data layer | Load, validate, de-duplicate and label the dataset. Single entry point for all data reads. | `src/pulseiq/data.py` |
| Model zoo | Four candidate families built fresh per call (no shared state between folds). | `src/pulseiq/models.py` |
| Training pipeline | Model selection, calibration, threshold selection, final evaluation, artifacts. | `src/pulseiq/train.py` |
| Metrics | Discrimination, calibration (ECE), threshold sweep, risk bands. | `src/pulseiq/metrics.py` |
| Explainability | Occlusion per patient; permutation importance globally (computed in training). | `src/pulseiq/explain.py` |
| Inference service | Validate input, predict, attach explanation, expose model card. Loaded once per process. | `src/pulseiq/service.py` |
| Audit store | Persist every assessment. SQLite now; schema is PostgreSQL-compatible. | `src/pulseiq/storage.py` |
| API | Versioned REST contract, auth dependency, request IDs, latency headers, CORS. | `src/pulseiq/api/` |
| Dashboard | Four pages, shared design system, charts, responsive layout. | `frontend/src/` |
| Delivery | Docker images, nginx with CSP, compose, CI. | `Dockerfile`, `frontend/Dockerfile`, `.github/workflows/ci.yml` |

## 3. Request lifecycle (POST /api/v1/predict)

1. nginx (or the dev proxy) forwards `/api/*` to the API. Security headers are added at the edge.
2. Middleware assigns or propagates `X-Request-ID` and starts a latency timer.
3. Auth dependency checks `X-API-Key` when `PULSEIQ_API_KEY` is set.
4. Pydantic validates the body: optional `patient_code` matches `^[A-Za-z0-9_-]{1,64}$`; `features` is a float map.
5. `PredictionService.validate` enforces the exact 30-feature contract: no missing, unknown, non-finite or negative values.
6. The calibrated model returns a probability. The threshold and risk band are applied.
7. If `explain=true`, occlusion runs 30 single-feature replacements in one batched call and returns the top 10 by effect.
8. The assessment, inputs, explanation and model version are written to the audit log.
9. The response returns with status 201, the new record ID and the explanation.

## 4. Key design decisions

**ADR-1: Calibrate the best model, not every model.** Calibration is applied to the selected family only, which keeps
training time bounded and avoids selecting on calibrated scores that the test set would then have to re-verify.

**ADR-2: Choose the threshold on out-of-fold training predictions.** Tuning on the test set would inflate reported
recall. Out-of-fold predictions from the calibrated model give an honest estimate for the threshold choice.

**ADR-3: Recall-oriented selection rule, documented.** Among thresholds that meet the recall target, pick the highest
precision (ties to the higher threshold). If none meets the target, fall back to maximum recall and report that
strategy in `metrics.json`, so a reviewer can see when the target was not achievable.

**ADR-4: Occlusion over SHAP for the serving path.** SHAP's kernel and tree explainers add a heavy dependency and
latency for a stacking ensemble. Occlusion is model-agnostic, exact for the chosen baseline, and cheap (31 predictions).
SHAP remains the recommended upgrade for regulatory-grade attributions and is listed in the roadmap.

**ADR-5: Explanations are opt-in in latency terms.** `explain=false` gives a fast path about 2.7x faster on this
hardware. Dashboards use the full path; bulk integrations can choose the fast path.

**ADR-6: SQLite first, PostgreSQL-ready.** The schema and SQL are portable. The storage class is the only place that
needs to change, which keeps early deployments simple without locking in the design.

**ADR-7: Artifacts are versioned files, not a database.** `model.joblib`, `metrics.json` and `feature_stats.json` ship
with the release. Every prediction stores `model_version`, so historical results remain interpretable after upgrades.

**ADR-8: Health is public, everything else is optional-key protected.** Load balancers need an unauthenticated probe.
Clinical data endpoints require a key in any shared deployment.

## 5. Scaling path

| Stage | Trigger | Change |
|---|---|---|
| 1. Single node | Development, demos, small clinics | Current build. One container, SQLite. |
| 2. Multi-core | p95 above target at one core | `--workers N` (one per core), keep SQLite for modest write rates. |
| 3. Managed DB | Several API instances or heavy writes | Move `storage.py` to PostgreSQL, add connection pooling. |
| 4. Async explanations | Explanation cost dominates | Return the probability synchronously and compute the explanation in a job queue. |
| 5. Model runtime | Latency or cost targets not met on CPU | Export to ONNX and serve through a dedicated inference runtime. |
| 6. Platform | Multiple models or hospitals | Model registry, champion/challenger routing, per-tenant configuration. |

## 6. Failure modes and handling

| Failure | Behaviour |
|---|---|
| Model artifacts missing at startup | Trained on first start (about 3.5 minutes on the measured Windows environment). Logged as a warning; ship artifacts to avoid it. |
| Invalid or incomplete input | HTTP 422 with the list of missing or unknown fields. Nothing is stored. |
| Storage write error | HTTP 500 with a generic message. The error is logged with stack trace and request ID. |
| API unreachable from dashboard | Status chip turns red and a banner explains how to start the backend. |
| Retrain degrades recall | Quality-gate tests fail in CI before the artifact can be released. |
