# API reference (v1)

Base URL: `http://<host>/api/v1`. Interactive docs: `/docs` (Swagger UI) and `/redoc`. Schemas are generated from the
Pydantic models, so `/openapi.json` is always the source of truth.

## Authentication

If `PULSEIQ_API_KEY` is set, send `X-API-Key: <key>` on every request except `GET /health`. Missing or wrong keys return
`401`. Rotate the key by changing the environment variable and restarting. Use TLS in any shared deployment.

## Conventions

- JSON in and out. Timestamps are ISO 8601 UTC.
- Every response carries `X-Request-ID` (echoed from the request if supplied) and `X-Response-Time-ms`.
- Errors use `{"detail": ...}`. Validation errors return `422`; unknown resources return `404`.

## Endpoints

### GET /health
Public liveness probe.
```json
{"status": "ok", "model_name": "logistic_regression", "model_version": "1.1.0", "threshold": 0.46, "time": "2026-12-10T09:17:39+00:00"}
```

### GET /features
Returns the 30 features with training-set `min`, `max`, `mean` and `median`. Use the median as the occlusion baseline and
as the form placeholder.

### GET /model
Model card includes `model_name`, `model_version`, `trained_at`, `seed`, `threshold`, `threshold_strategy`,
`target_recall`, `dataset`, `split`, `nested_cv`, `selected_hyperparameters`, `test`, `cv_comparison`, `reliability`,
and `threshold_sweep`. Every scalar test metric has a `confidence_intervals_95` entry with `lower` and `upper`.
Each metric in `cv_comparison` has `mean`, outer-fold `std`, and a `ci_95` interval. Intervals use stratified
percentile bootstrap over held-out or outer-fold predictions.

### GET /model/importance
Permutation importance, sorted descending: `[{feature, importance_mean, importance_std}]`.

### GET /samples/random
A random real record from the bundled dataset, with its reference label. For demonstrations and QA only. Disable in
production by removing the route or restricting it by role.

### POST /predict
Query: `explain` (boolean, default `true`). Body:

```json
{
  "patient_code": "P-2041",
  "features": {"mean radius": 14.2, "mean texture": 20.1, "...": "all 30 names from /features"}
}
```

Rules:
- `patient_code` is optional. Allowed: letters, digits, `-`, `_`, up to 64 characters. Never a name.
- `features` must contain exactly the 30 names from `/features`, with finite, non-negative numbers.

Response `201`:
```json
{
  "id": 1827,
  "patient_code": "P-2041",
  "probability": 0.0186,
  "predicted_label": 0,
  "predicted_diagnosis": "benign",
  "risk_band": "low",
  "threshold": 0.46,
  "model_name": "logistic_regression",
  "model_version": "1.1.0",
  "explanation": {
    "probability": 0.0186,
    "baseline_note": "Each feature is replaced with its training-set median to measure its effect.",
    "top_features": [
      {"feature": "concavity", "value": 0.0195, "baseline": 0.0, "contribution": -0.0028, "direction": "decreases_risk"}
    ]
  },
  "created_at": "2026-11-24T08:01:54+00:00"
}
```

Errors: `422` for missing, unknown, negative or non-finite features, or an invalid `patient_code`.

### POST /predict/batch/validate and POST /predict/batch
Send the raw UTF-8 CSV bytes with `Content-Type: text/csv`. The header must contain all 30 feature names returned
by `/features`; `patient_code` is optional. Files are limited to 2 MB and 500 data rows.

`/predict/batch/validate` checks the header and each row without running the model or writing assessment records.
`/predict/batch` scores valid rows, reports invalid rows individually, and saves each successful prediction to the
audit history. Batch predictions do not calculate per-patient explanations. The uploaded file itself is not retained.

Both endpoints return row numbers starting at 2 (the header is row 1). The scoring response includes the original
input values, prediction, risk band, probability, assessment ID, and any validation error, so clients can generate a
results CSV while preserving invalid rows.

### GET /predictions
Query: `limit` (1–200, default 50), `offset` (default 0), `risk_band` (`low`, `moderate`, `high`), and optional
`patient_code` (up to 64 characters). Patient-code search is case-insensitive substring matching across all stored
records, combined with the risk-band filter before pagination. Returns `{"total": N, "items": [...]}`, newest first;
`total` reflects the active filters.

### GET /predictions/{id}
Full record including `features` and `explanation`. `404` if unknown.

### GET /analytics/summary
Query: `days` (1–90, default 14). Returns totals, `mean_probability`, `positive_rate`, `risk_band_counts` and a daily
series.

## Client examples

```bash
# Python
import httpx
r = httpx.post("http://localhost:8000/api/v1/predict?explain=true", json={"features": features})
r.raise_for_status(); print(r.json()["risk_band"])
```

```javascript
const res = await fetch("/api/v1/predict?explain=false", {
  method: "POST",
  headers: { "Content-Type": "application/json", "X-API-Key": key },
  body: JSON.stringify({ features }),
});
```

## Versioning and compatibility

The path carries the major version (`/api/v1`). Additive changes (new optional fields, new endpoints) are non-breaking.
Removing or renaming fields requires `/api/v2`. Model upgrades change `model_version`, not the contract.
