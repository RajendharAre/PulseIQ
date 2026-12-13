# PulseIQ — Explainable Health Risk Intelligence Platform

> A calibrated, explainable, end-to-end disease-risk platform: a reproducible ML pipeline, a production-style
> FastAPI service with audit storage, and a clinician-facing React dashboard with per-patient explanations.

[![CI](https://img.shields.io/badge/CI-GitHub%20Actions-blue)](.github/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12-blue)
![React](https://img.shields.io/badge/react-18-61dafb)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688)
![Tests](https://img.shields.io/badge/tests-52%20backend%20%2B%206%20frontend-brightgreen)
![License](https://img.shields.io/badge/license-choose%20before%20release-lightgrey)

PulseIQ takes structured patient measurements, returns a **calibrated probability** of malignancy and a **recall-oriented
decision** with a documented threshold. Single-record assessments include a **per-patient explanation**; batch CSV
predictions score up to 500 rows without explanations. Successful assessments are stored in an **audit log**. A dashboard
exposes model quality, calibration, threshold trade-offs, live usage and global feature importance.

The reference study case is the Wisconsin Diagnostic Breast Cancer (WDBC) dataset: 569 patients, 30 measurements.

---

## Contents

- [Why this design](#why-this-design)
- [Measured results](#measured-results)
- [Architecture](#architecture)
- [Quick start](#quick-start)
- [Using the platform](#using-the-platform)
- [API](#api)
- [Project structure](#project-structure)
- [Testing and quality gates](#testing-and-quality-gates)
- [Performance and scaling](#performance-and-scaling)
- [Deployment](#deployment)
- [Datasets and resources](#datasets-and-resources)
- [Screenshots](#screenshots)
- [Documentation map](#documentation-map)
- [Limitations and clinical disclaimer](#limitations-and-clinical-disclaimer)
- [Roadmap](#roadmap)

---

## Why this design

| Problem in the brief | What PulseIQ does about it |
|---|---|
| Uncalibrated scores are not reliable probabilities | Sigmoid (Platt) calibration, measured with Brier score, ECE and reliability diagrams |
| Recall matters more than accuracy in screening | Threshold chosen on **out-of-fold training data** to maximise precision subject to recall ≥ 95%; test set is never used for tuning |
| Predictions lack patient-level explanations | Occlusion-based explanation per patient (model-agnostic, works on the stacking ensemble) |
| Data scattered and unvalidated | One validated ingestion path (`data.py`) rejects missing values, unknown labels, negative measurements, duplicates |
| Dashboards without an audit trail | Every assessment is persisted with inputs, probability, threshold, band and model version |
| "Works on my machine" | Pinned dependencies, Dockerfile, compose stack, CI, 51 fast backend and 6 frontend tests, reproducible seeded training |

## Measured results

All numbers below were produced by `make train` on the bundled dataset (seed 42, 80/20 stratified split).
The 455-row training split uses 5-fold outer CV with 3-fold inner hyperparameter search. The 114-row held-out test
set is used once for the final report. Reported 95% intervals are stratified percentile-bootstrap intervals (1,000
resamples) over the outer-fold or held-out predictions; they do not represent external clinical validation.

**Nested model comparison: 5 outer folds, 3 inner folds; classification metrics at threshold 0.50**

| Model family | ROC-AUC (95% CI) | PR-AUC (95% CI) | Recall (95% CI) | Precision (95% CI) | Brier (95% CI) |
|---|---|---|---|---|---|
| Logistic regression | 0.994 [0.988, 0.999] | 0.993 [0.986, 0.998] | 0.953 [0.918, 0.982] | 0.970 [0.943, 0.994] | 0.0247 [0.0173, 0.0336] |
| Random forest | 0.989 [0.976, 0.997] | 0.988 [0.977, 0.996] | 0.935 [0.894, 0.971] | 0.958 [0.929, 0.987] | 0.0319 [0.0232, 0.0422] |
| Gradient boosting | 0.993 [0.985, 0.998] | 0.991 [0.983, 0.997] | 0.935 [0.894, 0.971] | 0.964 [0.935, 0.988] | 0.0283 [0.0169, 0.0414] |
| **Stacking ensemble** | **0.994 [0.983, 0.999]** | **0.994 [0.986, 0.999]** | **0.953 [0.918, 0.982]** | **0.970 [0.942, 0.994]** | **0.0225 [0.0152, 0.0311]** |

The final model family and its hyperparameters are selected by inner-fold ROC-AUC on the full training split; outer-fold
comparisons estimate performance without selecting the final family on those outer predictions. The model-family
confidence intervals overlap, so the comparisons do not show a clear winner. The outer-fold estimate for the full
inner-selected model procedure was ROC-AUC 0.9933 [0.9848, 0.9986] and recall at threshold 0.50 of 0.947
[0.912, 0.976].

**Held-out test set (114 patients, 42 malignant), calibrated model at threshold 0.46**

| Metric | Estimate (95% CI) |
|---|---|
| ROC-AUC | 0.9967 [0.9891, 1.0000] |
| PR-AUC | 0.9950 [0.9846, 1.0000] |
| Recall (sensitivity) | 92.9% [85.7%, 100.0%] (39 of 42 malignant cases caught) |
| Precision | 97.5% [92.5%, 100.0%] (39 of 40 positive predictions correct) |
| Specificity | 98.6% [95.8%, 100.0%] (71 of 72 benign correctly cleared) |
| Accuracy | 96.5% [93.0%, 99.1%] |
| Brier score | 0.0271 [0.0128, 0.0449] (uncalibrated: 0.0222) |
| Expected calibration error | 0.0531 [0.0426, 0.0845] (uncalibrated: 0.0253) |

The test recall is below the 95% training target, and three malignant cases were missed. On this small test set, the
bootstrap intervals are wide. Calibration did not improve the Brier or ECE point estimates in this run; probabilities
and operating thresholds require validation in the intended setting.

**Threshold selection:** the threshold of 0.46 is the highest-precision cut-off whose out-of-fold recall stays at or above
the 95% target, chosen on training data only. The held-out test result does not meet that target. The full sweep is in
the dashboard's *Threshold trade-off* chart.

**Training runtime:** 208 seconds on this Windows environment (model artifact 5.7 KB).

## Architecture

```mermaid
flowchart LR
    subgraph Data
        A[(WDBC CSV)] --> B[data.py<br/>validation]
    end
    subgraph Training ["Training (make train)"]
        B --> C[models.py<br/>LR · RF · GB · Stacking]
        C --> D[Nested CV<br/>tuning + comparison]
        D --> E[Sigmoid calibration]
        E --> F[Recall-oriented threshold<br/>out-of-fold]
        F --> G[(artifacts/model.joblib<br/>metrics.json)]
    end
    subgraph Serving
        G --> H[PredictionService]
        H --> I[FastAPI /api/v1]
        H --> J[Occlusion explanations]
        I --> K[(SQLite audit log)]
    end
    subgraph Clients
        I --> L[React dashboard]
        I --> M[Any EHR / integration client]
    end
```

More detail, including the request lifecycle and scaling path, is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Quick start

**Option A: local (Python 3.12 and Node 22 recommended)**

```bash
git clone <your-repo-url> pulseiq && cd pulseiq
make install            # Python + Node dependencies
make data               # optional: fetch the dataset from UCI (falls back to the bundled copy)
make train              # optional: retrain (about 3.5 minutes here). A trained model is already included.
make api                # terminal 1: API on http://localhost:8000  (docs at /docs)
make web                # terminal 2: dashboard on http://localhost:5173
```

On Windows, run the Python side inside WSL with Python 3.12 (native Python 3.14 is outside the supported range):

```bash
sudo apt install python3.12-venv
python3 -m venv .venv-wsl
make install PY=.venv-wsl/bin/python
make test    PY=.venv-wsl/bin/python
```

**Option B: Docker**

```bash
docker compose up --build
# dashboard: http://localhost:8080      API docs: http://localhost:8000/docs
```

**Run the tests**

```bash
make test               # 51 fast backend tests, no retraining
make test-all           # adds the slow end-to-end retraining test and the frontend tests
```

## Using the platform

1. **Overview**: KPIs, model comparison, calibration, threshold trade-off, confusion matrix, live usage.
2. **Assess risk**: enter 30 measurements (or press *Load sample record*), optionally add an internal reference code,
   and submit. You get the probability ring, the risk band, the predicted diagnosis and the top-10 explanation
   bars in percentage points.
3. **Batch CSV**: download the feature template, upload up to 500 records, review row-level validation, score valid
   rows and download the results. Successful predictions are added to the audit log; the uploaded file is not retained.
4. **Predictions**: audit log with filters and pagination. Click a row for stored inputs and, for single assessments,
   the explanation.
5. **Explainability**: global permutation importance across the held-out set, with variability bars.

Risk bands: **low** below 25%, **moderate** between 25% and the threshold, **high** at or above the threshold.

## API

Base path `/api/v1`. Interactive documentation is served at `/docs` (Swagger) and `/redoc`.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Liveness and model metadata (public, for load balancers) |
| GET | `/features` | Feature catalogue with training-set ranges |
| GET | `/model` | Model card: CV comparison, test metrics, calibration, threshold sweep |
| GET | `/model/importance` | Global permutation importance |
| GET | `/samples/random` | A real record from the dataset (demo and QA) |
| POST | `/predict?explain=true` | Score one patient, store the result, return probability and explanation |
| GET | `/predictions` | Paginated audit log, optional `risk_band` filter |
| GET | `/predictions/{id}` | One assessment with inputs and explanation |
| GET | `/analytics/summary?days=14` | Totals, band distribution, daily volume |

Example:

```bash
# Requires all 30 feature names (see GET /api/v1/features); this request is abbreviated in the docs.
curl -s http://localhost:8000/api/v1/samples/random            # grab a real, valid feature set
curl -s -X POST "http://localhost:8000/api/v1/predict?explain=true" \
  -H "Content-Type: application/json" \
  -d @request.json        # {"patient_code": "P-2041", "features": {...30 values...}}
```

The full contract, error model and examples are in [docs/API.md](docs/API.md). Set `PULSEIQ_API_KEY` to require an
`X-API-Key` header on everything except `/health`.

## Project structure

```
pulseiq/
├── src/pulseiq/
│   ├── config.py          # all tunables, overridable by environment variables
│   ├── data.py            # ingestion + validation (single entry point for data)
│   ├── models.py          # model zoo (LR, RF, gradient boosting, stacking)
│   ├── metrics.py         # ECE, metric card, threshold sweep and selection, risk bands
│   ├── train.py           # reproducible training, calibration, evaluation, artifacts
│   ├── explain.py         # occlusion (per patient) explanations
│   ├── service.py         # inference service: validation, prediction, model card
│   ├── storage.py         # SQLite audit log (swap-ready for PostgreSQL)
│   └── api/               # FastAPI app, routes, schemas, auth dependency
├── frontend/              # React + Vite dashboard (Recharts, custom design system)
├── tests/                 # pytest: data, metrics, explanations, service, API, quality gates
├── scripts/               # dataset download, load benchmark
├── data/wdbc.csv          # the dataset (569 rows) used by training and tests
├── artifacts/             # trained model, metrics, feature statistics, importance
├── docs/                  # architecture, model card, API, datasets, testing, scaling, metrics, roadmap
├── Dockerfile · frontend/Dockerfile · docker-compose.yml
├── Makefile · pytest.ini · pyproject.toml · requirements*.txt
└── .github/workflows/ci.yml
```

## Testing and quality gates

| Layer | What is covered | Command |
|---|---|---|
| Data | shape, labels, missing values, unknown labels, duplicates, negatives | `pytest tests/test_data.py` |
| Metrics | ECE, confusion matrix, threshold feasibility and fallback, risk bands | `pytest tests/test_metrics.py` |
| Explainability | exact sign and ranking against a known linear model, baseline invariance | `pytest tests/test_explain.py` |
| Model quality gates | ROC-AUC ≥ 0.98, recall ≥ 0.90 on held-out data, calibration regression bound, nested CV and confidence intervals | `pytest tests/test_model_quality.py` |
| API | contract, validation errors, persistence, pagination, filters, auth, request-id headers | `pytest tests/test_api.py` |
| End-to-end training | full retrain into a temp directory produces all artifacts | `pytest -m slow` |
| Frontend | formatting and grouping logic (Vitest) | `npm test` |
| Browser smoke | every page loads with zero console errors; assessment flow works end to end (Playwright, needs API and preview server running) | `python scripts/ui_smoke.py` |

Quality gates matter for a real product: a retrain that drops recall below the target fails CI before it can ship.

## Performance and scaling

Measured on a single-vCPU, 4 GB sandbox with one uvicorn worker (full data in [docs/PERFORMANCE_AND_SCALING.md](docs/PERFORMANCE_AND_SCALING.md)):

| Mode | Concurrency | Throughput | p50 latency | p95 latency |
|---|---|---|---|---|
| Fast path (`explain=false`) | 1 | 26.3 req/s | 36 ms | 47 ms |
| Fast path (`explain=false`) | 16 | 25.5 req/s | 578 ms | 1,028 ms |
| With explanation (`explain=true`, default) | 1 | 10.0 req/s | 97 ms | 115 ms |
| With explanation (`explain=true`, default) | 16 | 9.6 req/s | 1,629 ms | 2,119 ms |

Explanations cost about 60 ms per request because they score 31 perturbed rows through the ensemble. Practical levers, in order of impact:
run one worker per CPU core (`--workers N`), serve the explanation asynchronously for dashboards, and export the
ensemble to ONNX for a lower-latency runtime. Throughput scales close to linearly with cores because the service is
stateless apart from the audit write.

## Deployment

- **Container images:** `pulseiq-api` (FastAPI, 2 workers, non-root, health check) and `pulseiq-web` (nginx serving the
  static build, proxying `/api`, with CSP and security headers).
- **Configuration:** environment variables only, see [.env.example](.env.example).
- **Targets:** any container platform (ECS, Cloud Run, Azure Container Apps, Kubernetes). Move `PULSEIQ_DB_PATH` to a
  managed PostgreSQL when write volume or multi-instance deployment requires it.

Details: [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Datasets and resources

- **Dataset:** Wisconsin Diagnostic Breast Cancer, UCI Machine Learning Repository, dataset id 17:
  <https://archive.ics.uci.edu/dataset/17/breast+cancer+wisconsin+diagnostic>
- **Bundled copy:** `data/wdbc.csv` (569 rows, 30 features, `diagnosis` label). Provenance, licence and citation are in
  [docs/DATASETS.md](docs/DATASETS.md).
- **Reproduce the download:** `make data`, which tries UCI first and falls back to the scikit-learn copy.
- **Full reference list with method citations:** [docs/RESOURCES.md](docs/RESOURCES.md)
- **Library docs:** [scikit-learn calibration](https://scikit-learn.org/stable/modules/calibration.html),
  [permutation importance](https://scikit-learn.org/stable/modules/permutation_importance.html),
  [FastAPI](https://fastapi.tiangolo.com/), [Recharts](https://recharts.org/), [Vite](https://vitejs.dev/).

## Documentation map

| Document | Audience | Contents |
|---|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | engineers | components, request lifecycle, design decisions (ADR-style) |
| [docs/MODEL_CARD.md](docs/MODEL_CARD.md) | data science, compliance | intended use, data, metrics, limitations, fairness notes |
| [docs/API.md](docs/API.md) | integrators | full endpoint contract, errors, examples |
| [docs/DATASETS.md](docs/DATASETS.md) | everyone | sources, licences, schema, how to add a dataset |
| [docs/TESTING.md](docs/TESTING.md) | engineers | test strategy and how to add tests |
| [docs/PERFORMANCE_AND_SCALING.md](docs/PERFORMANCE_AND_SCALING.md) | engineers, leads | benchmarks, bottlenecks, scaling plan |
| [docs/IMPACT_METRICS.md](docs/IMPACT_METRICS.md) | leads, clients | what is measured, what must be measured in production |
| [docs/SECURITY_AND_PRIVACY.md](docs/SECURITY_AND_PRIVACY.md) | compliance | PHI handling, auth, audit, threat model |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | ops | build, configure, run, monitor |
| [docs/ROADMAP.md](docs/ROADMAP.md) | client, team | milestones and next steps |
| [docs/CLIENT_HANDOVER.md](docs/CLIENT_HANDOVER.md) | client | setup, demo script, decisions, scope |
| [docs/RESOURCES.md](docs/RESOURCES.md) | everyone | datasets, methods, citations, library links |
| [docs/RESUME_BULLETS.md](docs/RESUME_BULLETS.md) | the builder | quantified, verifiable project bullets |
| [CHANGELOG.md](CHANGELOG.md) | everyone | release history |

## Screenshots

| Overview | Risk assessment |
|---|---|
| ![PulseIQ model and analytics overview](docs/screenshots/PulseIQ_1.png) | ![PulseIQ patient risk assessment](docs/screenshots/PulseIQ_2.png) |

| Global explainability |
|---|
| ![PulseIQ global explainability](docs/screenshots/PulseIQ_3.png) |

## Limitations and clinical disclaimer

PulseIQ is a **research and decision-support prototype**. It is trained on a single public benchmark of 569 patients
whose measurements were digitised from fine-needle aspirates. It has **no external clinical validation**, has not been
evaluated on other populations or devices, and is **not a medical device**. Its outputs must not be used as a diagnosis
or as the sole basis for treatment. A clinician must interpret every result alongside imaging, pathology and history.
See [docs/MODEL_CARD.md](docs/MODEL_CARD.md) for the full list.

## Roadmap

Near term: external validation on a second dataset, hyperparameter search with nested CV, PostgreSQL backend, JWT
authentication with role-based access (clinician vs administrator, per the use-case design), and drift monitoring.
Longer term: FHIR ingestion, model registry with champion/challenger rollout, and clinical governance workflow.
Full plan: [docs/ROADMAP.md](docs/ROADMAP.md).

---

Built as an end-to-end reference implementation of applied ML engineering: data validation, calibrated modelling,
explainability, production API design, testing gates, containerisation and a usable clinical interface.


## Team 
- I am Lokesh Contributed this project in data analysis and some part of modelling.
- I am Prakash from Data Science, and I have been working on modelling and improving the Accuracy scores, till now we built a simple face - looking forward for more contribution to the project.
