"""Load-test the running API and report latency percentiles and throughput.

Usage (server must be running):
  python scripts/benchmark.py --base http://127.0.0.1:8000 --requests 500 --concurrency 16
"""
from __future__ import annotations

import argparse
import asyncio
import json
import statistics
import time

import httpx


async def one_request(client: httpx.AsyncClient, sem: asyncio.Semaphore, payload: dict, latencies: list, errors: list,
                      explain: bool):
    async with sem:
        t0 = time.perf_counter()
        try:
            r = await client.post("/api/v1/predict", json=payload, params={"explain": str(explain).lower()})
            ok = r.status_code == 201
        except httpx.HTTPError as exc:
            ok = False
            errors.append(str(exc))
        latencies.append((time.perf_counter() - t0) * 1000)
        if not ok:
            errors.append(f"status {r.status_code}")


async def run(base: str, n: int, concurrency: int, api_key: str | None, explain: bool) -> dict:
    headers = {"X-API-Key": api_key} if api_key else {}
    async with httpx.AsyncClient(base_url=base, timeout=30, headers=headers) as client:
        sample = (await client.get("/api/v1/samples/random")).json()["features"]
        payload = {"features": sample, "patient_code": "BENCH"}
        # Warm-up so model load and first-call costs do not pollute the numbers.
        for _ in range(5):
            await client.post("/api/v1/predict", json=payload, params={"explain": str(explain).lower()})

        latencies: list[float] = []
        errors: list[str] = []
        sem = asyncio.Semaphore(concurrency)
        started = time.perf_counter()
        await asyncio.gather(*[one_request(client, sem, payload, latencies, errors, explain) for _ in range(n)])
        wall = time.perf_counter() - started

    lat = sorted(latencies)
    pct = lambda p: lat[min(len(lat) - 1, int(round(p / 100 * (len(lat) - 1))))]
    return {
        "requests": n,
        "concurrency": concurrency,
        "explain": explain,
        "errors": len(errors),
        "throughput_rps": round(n / wall, 1),
        "latency_ms": {
            "p50": round(pct(50), 2),
            "p95": round(pct(95), 2),
            "p99": round(pct(99), 2),
            "mean": round(statistics.fmean(lat), 2),
        },
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--base", default="http://127.0.0.1:8000")
    p.add_argument("--requests", type=int, default=500)
    p.add_argument("--concurrency", type=int, default=16)
    p.add_argument("--api-key", default=None)
    p.add_argument("--no-explain", action="store_true", help="benchmark the fast path without explanations")
    a = p.parse_args()
    print(json.dumps(asyncio.run(run(a.base, a.requests, a.concurrency, a.api_key, not a.no_explain)), indent=2))
