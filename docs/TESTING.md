# Testing strategy

## Pyramid

| Level | Count | Speed | Purpose |
|---|---|---|---|
| Unit (data 5, metrics 12, explain 3) | 20 | < 1 s | Correct maths, validation, bootstrap intervals, edge cases |
| Service | 7 | < 1 s | Input contract, prediction and band logic |
| API (in-process TestClient) | 17 | ~2 s | HTTP contract, persistence, auth, headers |
| Model quality gates | 7 | < 1 s | Held-out performance, nested CV and confidence intervals |
| End-to-end retrain (slow) | 1 | ~3.5 min | Nested tuning and artifact generation |
| Frontend unit (Vitest) | 6 | < 1 s | Formatting and CSV logic |
| Browser smoke (Playwright) | 1 script | ~30 s | All pages render with zero console errors; the assessment flow works |

## Commands

```bash
make test                       # fast backend suite (default)
PYTHONPATH=src pytest -m slow   # retraining test
PYTHONPATH=src pytest -k api    # subset
cd frontend && npm test         # unit tests
python scripts/ui_smoke.py      # needs make api and make web (or a preview build) running
```

On Windows, run the backend in WSL with Python 3.12 (the project supports 3.10–3.12). Create a virtual environment
once, then pass it to `make`:

```bash
sudo apt install python3.12-venv
python3 -m venv .venv-wsl
make install PY=.venv-wsl/bin/python
make test    PY=.venv-wsl/bin/python
```

## Design rules

- Tests never retrain the shipped model. They read the committed artifacts, so they are fast and deterministic.
- The slow retraining test verifies nested 5-fold outer / 3-fold inner tuning and interval output end to end.
- Confidence intervals use stratified percentile bootstrap resampling of out-of-fold or held-out predictions; they do
  not measure cross-site or prospective generalisation.
- The threshold-selection test uses a synthetic case where the target is unreachable, so the fallback path is covered.
- Explanation tests use a closed-form linear model, so the expected sign and ranking are known exactly.
- Quality gates are deliberately strict but not brittle: they bound the metric the product promises (recall, AUC,
  calibration) rather than exact values.
- Every bug found during development has a regression test. Examples: the health endpoint must stay public when an API
  key is configured; the threshold fallback path is reachable.

## Coverage

Run `pytest --cov=pulseiq --cov-report=term-missing`. CI prints the report on every push. Target: at least 85% on
`service`, `metrics`, `explain` and `api`. The training module is covered by the slow test.

## Adding a test

Put backend tests under `tests/` and name them `test_<area>.py`. Use the `client` and `service` fixtures from
`conftest.py`. Use the `slow` marker for anything that retrains.
