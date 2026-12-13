# Deployment

## Targets

| Environment | How | Notes |
|---|---|---|
| Local development | `make install && make api && make web` | Hot reload on both sides. |
| Single host | `docker compose up -d` | API on :8000, dashboard on :8080, volume for the audit DB. |
| Container platform | Push `pulseiq-api` and `pulseiq-web` to a registry, then deploy with your platform's manifest | Run the API with 1 instance per core, scaled horizontally. |

## Configuration

Environment variables (see `.env.example`):

| Variable | Default | Purpose |
|---|---|---|
| `PULSEIQ_API_KEY` | unset | Enables `X-API-Key` protection. Set in every shared environment. |
| `PULSEIQ_CORS_ORIGINS` | localhost dev ports | Comma-separated allowed origins for direct browser access. Not needed behind the nginx proxy. |
| `PULSEIQ_DB_PATH` | `data/pulseiq.db` (`/app/var/pulseiq.db` in the image) | Location of the audit database. Put it on a persistent volume. |
| `PULSEIQ_ARTIFACT_DIR` | `artifacts` | Directory with `model.joblib` and metrics. |
| `PULSEIQ_TARGET_RECALL` | `0.95` | Training-time setting. Requires `make train`. |
| `PULSEIQ_SEED` | `42` | Training-time setting. |

The dashboard reads `VITE_API_URL` (empty means same origin) and `VITE_API_KEY` at build time. In production, prefer the
same-origin nginx proxy and do not ship the API key to the browser (see [SECURITY_AND_PRIVACY.md](SECURITY_AND_PRIVACY.md)).

## Release checklist

1. `make test-all` passes (quality gates included).
2. Model changes: `make train`, review `artifacts/metrics.json` against the previous release, update
   [MODEL_CARD.md](MODEL_CARD.md) and [CHANGELOG.md](../CHANGELOG.md).
3. `docker compose build` succeeds. Run `make bench` against the image and record the numbers.
4. Smoke test: `python scripts/ui_smoke.py --base http://localhost:8080`.
5. Tag the release and push images with the version tag, not only `latest`.

## Rollback

Redeploy the previous image tag. The audit database is unchanged, and each record keeps its `model_version`, so history
remains interpretable.

## Monitoring

Minimum viable: alert on health-check failures, 5xx rate above 1%, and p95 latency above the agreed target (for example
250 ms for the fast path on your hardware). Dashboards: request rate, latency percentiles, error rate, and the band mix
from `/analytics/summary`. A sudden shift in the high-band share is a signal to investigate drift, not a success metric.

## Backups

Back up the audit database daily (for SQLite, use `sqlite3 .backup` or a volume snapshot while the service is idle).
Test restores quarterly.
