# Impact and metrics

This document separates three kinds of numbers so none is overstated:

1. **Measured** — produced by code in this repository and reproducible with the commands shown.
2. **Derived** — arithmetic on measured numbers, with the assumption stated.
3. **To measure** — business or user outcomes that need real deployment data. Templates are provided. Do not quote a
   value in this category until it has been measured with the method described.

## 1. Measured model quality (reproduce: `make train`)

| Metric | Value | Source |
|---|---|---|
| Held-out ROC-AUC | 0.9967 [0.9891, 1.0000] | `artifacts/metrics.json` → `test.calibrated_at_threshold` |
| Held-out recall (sensitivity) | 92.9% [85.7%, 100.0%] (39/42) | same |
| Held-out precision | 97.5% [92.5%, 100.0%] (39/40) | same |
| Held-out specificity | 98.6% [95.8%, 100.0%] (71/72) | same |
| Held-out Brier score | 0.0271 [0.0128, 0.0449] (uncalibrated 0.0222) | same |
| Held-out ECE | 0.0531 [0.0426, 0.0845] (uncalibrated 0.0253) | same |
| Nested CV ROC-AUC, selected family | 0.9943 [0.9877, 0.9986] | `cv_comparison.logistic_regression.roc_auc` |
| Training time | 207.9 s in the current Windows environment | `runtime_seconds` |
| Model artifact size | 5.7 KB | `artifacts/model.joblib` |

All intervals are 95% stratified percentile-bootstrap intervals with 1,000 resamples. **Interpretation for stakeholders:**
on 114 held-out patients the model caught 39 of 42 malignant cases and produced one false alarm. Test recall is below
the 95% training target; uncertainty is material and this benchmark is not external validation.

## 2. Measured engineering performance (reproduce: `make api` then `make bench`)

| Measure | Value | Conditions |
|---|---|---|
| Fast-path throughput | 26.3 req/s (1 client), 25.5 req/s (16 clients) | 1 vCPU, 1 worker |
| Fast-path p50 / p95 | 36 ms / 47 ms (1 client) | same |
| Full-explanation throughput | 10.0 req/s (1 client), 9.6 req/s (16 clients) | same |
| Full-explanation p50 / p95 | 97 ms / 115 ms (1 client) | same |
| Errors | 0 in 1,650 measured requests | all runs in `docs/PERFORMANCE_AND_SCALING.md` |
| Automated tests | 52 backend (51 fast, 1 slow), 6 frontend | `make test-all` |
| Browser smoke | 4 pages + assessment flow, 0 console errors | `scripts/ui_smoke.py` |
| Container image hardening | non-root user, health check, CSP at the edge | `Dockerfile`, `frontend/nginx.conf` |

**Derived capacity.** At 26 req/s per core and a 60% target utilisation, one core handles about 15.6 req/s sustained,
which is about 1.35 million fast-path predictions per day. Explanation-enabled traffic at 10 req/s gives 6 req/s
sustained, about 520 thousand per day per core. These are single-machine, synthetic-load figures. They are a floor for
planning, not a production guarantee.

## 3. Reliability targets

Set these with the client; the numbers below are proposed starting points, not measured results.

| Indicator | Definition | Proposed target | How it is measured |
|---|---|---|---|
| Availability | successful health checks ÷ total checks | ≥ 99.5% monthly | Uptime monitor on `/api/v1/health` |
| Error rate | 5xx responses ÷ all responses | < 0.5% | Access logs or gateway metrics |
| Latency (fast path) | p95 of `X-Response-Time-ms` | ≤ 250 ms | Log aggregation |
| Latency (explained) | p95 of `X-Response-Time-ms` | ≤ 500 ms | Log aggregation |
| Recovery | time from failed deploy to rollback | ≤ 15 min | Release log |
| Model regression | recall on confirmed cases | ≥ 0.90 (gate) | Monitoring job, see model card |

## 4. Outcome metrics to measure in deployment (templates)

These are the numbers that clients and recruiters ask about. None exists yet. Measure them in a pilot before reporting.

| Metric | Definition | Method | Value |
|---|---|---|---|
| Time per assessment | minutes from record available to decision documented | time study, before vs after, at least 30 cases each | `[MEASURE]` |
| Time saved | (baseline − with tool) ÷ baseline | from the time study | `[MEASURE]` % |
| Review throughput | cases reviewed per clinician per day | workflow logs | `[MEASURE]` |
| Clinician agreement | share of cases where the tool's band matches the expert's final band | blinded reviews | `[MEASURE]` % |
| Missed-case rate | confirmed malignancies in the low band ÷ all confirmed malignancies | follow-up outcomes | `[MEASURE]` % |
| Explanation usefulness | share of clinicians who rate the explanation as "helpful" or better | short survey | `[MEASURE]` % |
| Adoption | active clinicians per week ÷ licensed clinicians | audit log distinct users (requires auth) | `[MEASURE]` % |
| Data completeness | records passing validation on first submission | API 422 rate | `[MEASURE]` % |

### How to write a user-benefit percentage honestly

```
user_benefit_% = (baseline_metric − new_metric) / baseline_metric × 100
```

State the baseline, the sample size, the time window and the population. Example of the format only (not a result):

> "In a pilot of [N] cases across [sites] over [period], median assessment time fell from [X] to [Y] minutes
> (−[Z]%, 95% CI [a]–[b]%)."

Replace every bracket with your own measurement. If the pilot has not run, write the template as a planned evaluation,
not as a result.

## 5. Scale statements

Describe scale with the figures you can defend:

- "Designed for horizontal scale: stateless inference workers, with a documented path from one worker per core to a
  managed PostgreSQL backend and a model runtime export." (Design statement; true.)
- "Measured 25 req/s per vCPU on the fast path with zero errors in 1,650 requests." (Measured; true.)
- "Serves [N] clinicians across [M] sites." (Only after deployment; `[FILL]`.)

Avoid "millions of users" or similar claims unless a load test has shown that throughput at the required concurrency
and a production-representative workload.

## 6. Quality and reliability story (for interviews and the client)

- **Evaluation:** nested 5x3 CV for model and hyperparameter selection, bootstrap confidence intervals on reported
  metrics, and a held-out test split used once. In the current run, test recall is below the training target and
  calibration did not improve Brier/ECE point estimates.
- **What makes it reliable:** strict input contract, typed API, audit trail with model versions, health checks, rollback
  by image tag, and tests that cover contract, maths and quality.
- **What is still unproven:** generalisation beyond one dataset, real-world prevalence, and clinical outcomes. These are
  the honest limits, and they are on the roadmap as validation milestones.

## 7. Refresh schedule

Re-run `make train`, `make bench` and `scripts/ui_smoke.py` at each release and update the tables in this file and the
README. Keep the previous values in CHANGELOG so trends are visible.
