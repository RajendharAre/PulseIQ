# Roadmap

Status key: ✅ done in 1.0.0 · 🔜 next · 🧭 later · 🔬 research

## Milestone 0: Foundation (done in 1.0.0)
- ✅ Validated data layer and reproducible training (seeded, artifacts versioned)
- ✅ Four-model comparison, stacking ensemble, sigmoid calibration, recall-oriented threshold
- ✅ Permutation and occlusion explanations
- ✅ FastAPI service with audit storage, request tracing and optional API key
- ✅ React dashboard: overview, assessment, history, explainability; responsive; zero console errors in smoke test
- ✅ Tests, CI, Docker images, CSP-hardened nginx
- ✅ CSV batch prediction with per-row validation, partial success and results export

## Milestone 1: Validation and evidence (in progress)
- ✅ Nested 5x3 cross-validation for hyperparameter tuning, with 95% confidence intervals on reported CV and test metrics
- 🔜 Second, independent dataset to test generalisation; report the gap
- 🔜 Subgroup analysis once demographic-equivalent data is available with governance approval
- 🔜 Calibration on a prevalence matched to the target setting (re-threshold per site)
- 🔜 Replace the single split with repeated stratified splits for the headline numbers

## Milestone 2: Production hardening
- 🔜 PostgreSQL storage, migrations (Alembic), connection pooling
- 🔜 OIDC authentication and role-based access (clinician, administrator, analyst)
- 🔜 Read-access audit log and retention jobs
- 🔜 Rate limiting and per-client credentials
- 🔜 Structured JSON logs and OpenTelemetry traces; Prometheus metrics endpoint
- 🔜 Load test in CI against a staging deployment with a latency budget

## Milestone 3: Model operations
- 🧭 Drift monitoring (feature distributions, predicted-probability distribution, weekly calibration error once outcomes arrive)
- 🧭 Model registry with champion/challenger and shadow scoring
- 🧭 ONNX export and a faster runtime
- 🧭 Human-feedback loop: clinicians record the confirmed outcome, feeding monitoring and retraining

## Milestone 4: Interoperability and clinical workflow
- 🧭 FHIR R4 ingestion (Observation, Patient with pseudonymised references) and export of risk observations
- 🧭 Worklist view with prioritisation by band and time since assessment
- 🧭 PDF report export for the case file

## Research track
- 🔬 SHAP-based attributions for regulatory-grade explanations, compared against occlusion for stability
- 🔬 Uncertainty estimates (conformal prediction) that abstain on borderline cases
- 🔬 Counterfactual explanations: "what change would move this case below the threshold?"

## Non-negotiable before clinical use
External validation, regulatory pathway, clinical governance, and a monitored post-deployment plan. See the model card.
