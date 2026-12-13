"""FastAPI application factory.

Run locally:  uvicorn pulseiq.api.main:app --reload --port 8000
"""
from __future__ import annotations

import logging
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .. import __version__, config
from ..service import PredictionService
from ..storage import Storage
from .routes import public_router, router

log = logging.getLogger("pulseiq.api")


def create_app(service: PredictionService | None = None, db_path: Path | str | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.service = service or PredictionService.load_or_train()
        app.state.storage = Storage(db_path or config.DB_PATH)
        app.state.storage.init()
        log.info("PulseIQ ready: model=%s threshold=%.3f", app.state.service.model_name,
                 app.state.service.threshold)
        yield

    app = FastAPI(
        title="PulseIQ API",
        version=__version__,
        description="Calibrated, explainable disease-risk predictions with audit storage.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.CORS_ORIGINS,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "X-API-Key"],
    )

    @app.middleware("http")
    async def request_context(request: Request, call_next):
        """Attach a request id and log latency. Latency here feeds the benchmark and ops dashboards."""
        request_id = request.headers.get("X-Request-ID", uuid.uuid4().hex[:12])
        started = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - started) * 1000
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time-ms"] = f"{elapsed_ms:.2f}"
        log.info("rid=%s method=%s path=%s status=%s ms=%.2f", request_id, request.method,
                 request.url.path, response.status_code, elapsed_ms)
        return response

    @app.exception_handler(Exception)
    async def unhandled(_: Request, exc: Exception):
        log.exception("Unhandled error: %s", exc)
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})

    app.include_router(public_router)
    app.include_router(router)
    return app


app = create_app()
