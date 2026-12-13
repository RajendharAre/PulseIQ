# Performance and scaling

## What was measured

Environment: 1 vCPU, 4 GB RAM sandbox, Python 3.12.3, scikit-learn 1.5.2, one uvicorn worker, loopback network.
Load generator: `scripts/benchmark.py` (async httpx), 5 warm-up requests, then N requests at a given concurrency,
using one real dataset record per run.

| Run | Path | Concurrency | Requests | Throughput | p50 | p95 | p99 | Errors |
|---|---|---|---|---|---|---|---|---|
| A | `explain=false` | 1 | 300 | 26.3 req/s | 36.5 ms | 47.0 ms | 52.2 ms | 0 |
| B | `explain=false` | 16 | 800 | 25.5 req/s | 577.8 ms | 1,028.0 ms | 1,850.6 ms | 0 |
| C | `explain=true` | 1 | 150 | 10.0 req/s | 97.5 ms | 115.1 ms | 131.5 ms | 0 |
| D | `explain=true` | 16 | 400 | 9.6 req/s | 1,629.1 ms | 2,118.6 ms | 2,281.3 ms | 0 |

Reading the numbers:
- Throughput saturates at about 25 req/s for the fast path on one core. At concurrency 16 the extra latency is queueing,
  not work. The service is CPU-bound, as expected for in-process inference.
- The explanation adds about 61 ms per request (31 extra rows scored in batched calls). It halves throughput on one core.
- No errors at any concurrency tested. Latency is measured on the server side by the `X-Response-Time-ms` header and
  client side by the benchmark; the two agree within a few milliseconds.

Re-run on your target hardware before quoting numbers:

```bash
uvicorn pulseiq.api.main:app --port 8000 --workers 1 &
python scripts/benchmark.py --requests 800 --concurrency 16 --no-explain
python scripts/benchmark.py --requests 400 --concurrency 16
```

## Where the time goes

Profiling the single-prediction path: the stacking model dominates. It calls three base learners (including a
300-tree random forest), and each calibrated fold repeats that work. Validation, JSON and SQLite together take a few
milliseconds. The highest-leverage optimisations, in order:

1. **Reduce model cost at equal quality.** Fewer RF trees or a lighter meta-learner, validated with the quality gates.
2. **Export to ONNX** (or use a compiled tree runtime) for the ensemble. Expect a multiple-x reduction in CPU time.
3. **Batch scoring** for bulk endpoints: score many rows in one `predict_proba` call. Vectorised cost is far below
   per-row cost.
4. **Asynchronous explanations** for dashboards and bulk jobs.
5. **Horizontal scale** with one worker per core behind a load balancer.

## Capacity planning (formula, to be filled with your measurements)

```
required_instances = ceil( peak_requests_per_second / (measured_rps_per_worker × workers_per_instance × target_utilisation) )
target_utilisation  = 0.6 (leave headroom for bursts)
```

Example with the measured numbers (fast path, one worker per core, one core per instance, target utilisation 0.6):
`required_instances = ceil(peak_rps / (26 × 1 × 0.6))`, so 10 requests/second at peak needs 1 instance, and 100
requests/second needs 7 instances. Explanation-enabled traffic needs `ceil(peak_rps / (10 × 1 × 0.6))`.

## Reliability

- Health endpoint is public and cheap. Container health check and load-balancer probes use it.
- Stateless workers: any instance can serve any request. The only shared state is the audit database.
- Failure isolation: validation errors never reach the model; unhandled exceptions return a generic 500 and are logged
  with request ID.
- Graceful degradation: the dashboard shows an offline banner and actionable guidance instead of a blank page.
- Model rollback: artifacts are versioned. Re-deploying the previous image restores the previous model, and every stored
  prediction keeps its `model_version`.

## Database scale notes

SQLite is adequate for a single writer at modest volume. Each prediction is one small insert. Move to PostgreSQL before
running multiple API instances against shared history, or when sustained writes exceed what one file-backed database
handles comfortably. Indexes exist on `created_at` and `risk_band`, which cover the dashboard queries.
