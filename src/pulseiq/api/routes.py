"""HTTP endpoints under /api/v1."""
from __future__ import annotations

import csv
import io
import random
from datetime import datetime, timezone

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query, Request

from .. import config
from ..data import load_dataset
from ..service import FeatureValidationError, PredictionService
from .deps import require_api_key
from .schemas import PATIENT_CODE_PATTERN, PredictRequest, PredictResponse

# Public routes (no API key) so load balancers and uptime probes can reach them.
public_router = APIRouter(prefix="/api/v1")
# Everything else requires the API key when PULSEIQ_API_KEY is set.
router = APIRouter(prefix="/api/v1", dependencies=[Depends(require_api_key)])

BATCH_MAX_ROWS = 500
BATCH_MAX_BYTES = 2 * 1024 * 1024


def _parse_batch_csv(content: bytes, service: PredictionService) -> list[dict]:
    if len(content) > BATCH_MAX_BYTES:
        raise HTTPException(status_code=413, detail="CSV file exceeds the 2 MB upload limit.")
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="CSV must be encoded as UTF-8.") from exc

    try:
        reader = csv.DictReader(io.StringIO(text, newline=""))
        if reader.fieldnames is None:
            raise HTTPException(status_code=422, detail="CSV is empty or missing its header row.")

        headers = [header.strip() for header in reader.fieldnames]
        if any(not header for header in headers):
            raise HTTPException(status_code=422, detail="CSV headers cannot be blank.")
        if len(headers) != len(set(headers)):
            raise HTTPException(status_code=422, detail="CSV contains duplicate column names.")

        reader.fieldnames = headers
        expected = set(service.features)
        provided = set(headers)
        missing = sorted(expected - provided)
        extra = sorted(provided - expected - {"patient_code"})
        if missing or extra:
            details = []
            if missing:
                details.append(f"Missing columns: {', '.join(missing)}")
            if extra:
                details.append(f"Unexpected columns: {', '.join(extra)}")
            raise HTTPException(status_code=422, detail="; ".join(details))

        rows = []
        for row_number, raw in enumerate(reader, start=2):
            if len(rows) >= BATCH_MAX_ROWS:
                raise HTTPException(
                    status_code=413,
                    detail=f"CSV exceeds the {BATCH_MAX_ROWS}-row limit.",
                )

            source = {header: raw.get(header) for header in headers}
            patient_code = (raw.get("patient_code") or "").strip() or None
            error = None
            features = {}

            if raw.get(None):
                error = "Row contains more values than the header."
            elif any(raw.get(name) is None for name in service.features):
                error = "Row has fewer values than the header."
            elif patient_code and not PATIENT_CODE_PATTERN.fullmatch(patient_code):
                error = "patient_code may contain only letters, digits, '-' and '_' (max 64)."
            else:
                for name in service.features:
                    value = raw[name].strip()
                    if not value:
                        error = f"'{name}' is required."
                        break
                    try:
                        features[name] = float(value)
                    except ValueError:
                        error = f"'{name}' must be numeric."
                        break

                if error is None:
                    try:
                        service.validate(features)
                    except FeatureValidationError as exc:
                        error = str(exc)

            rows.append({
                "row_number": row_number,
                "patient_code": patient_code,
                "input": source,
                "features": features if error is None else None,
                "error": error,
            })
    except csv.Error as exc:
        raise HTTPException(status_code=422, detail=f"Invalid CSV: {exc}") from exc

    if not rows:
        raise HTTPException(status_code=422, detail="CSV must contain at least one data row.")
    return rows


@public_router.get("/health", tags=["system"])
def health(request: Request) -> dict:
    svc = request.app.state.service
    return {
        "status": "ok",
        "model_name": svc.model_name,
        "model_version": svc.model_version,
        "threshold": svc.threshold,
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


@router.get("/features", tags=["model"])
def features(request: Request) -> list[dict]:
    """Feature names with training-set ranges, used to build the input form."""
    return request.app.state.service.feature_catalog()


@router.get("/model", tags=["model"])
def model_card(request: Request) -> dict:
    """Model card: chosen model, CV comparison, held-out test metrics, calibration and threshold analysis."""
    return request.app.state.service.model_card()


@router.get("/model/importance", tags=["model"])
def importance(request: Request) -> list[dict]:
    """Global feature importance (permutation importance on held-out data)."""
    return request.app.state.service.importance


@router.get("/samples/random", tags=["demo"])
def random_sample(request: Request) -> dict:
    """A random real record from the bundled dataset, for demos and QA. Includes the reference label."""
    svc = request.app.state.service
    X, y = load_dataset(config.DATA_PATH)
    idx = random.randrange(len(X))
    row = X.iloc[idx]
    return {
        "features": {f: float(row[f]) for f in svc.features},
        "reference_diagnosis": "malignant" if int(y.iloc[idx]) == 1 else "benign",
    }


@router.post("/predict", response_model=PredictResponse, status_code=201, tags=["inference"])
def predict(body: PredictRequest, request: Request,
            explain: bool = Query(True, description="Set false for the fast path (about 30x less compute).")
            ) -> PredictResponse:
    svc = request.app.state.service
    try:
        result = svc.predict(body.features, explain=explain, top_k=10)
    except FeatureValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    rid = request.app.state.storage.save_prediction(
        patient_code=body.patient_code, features=body.features, result=result)
    return PredictResponse(
        id=rid,
        patient_code=body.patient_code,
        created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        **{k: result[k] for k in ("probability", "predicted_label", "predicted_diagnosis",
                                  "risk_band", "threshold", "model_name", "model_version")},
        explanation=result.get("explanation"),
    )


@router.post("/predict/batch/validate", tags=["inference"])
async def validate_batch(request: Request) -> dict:
    """Validate a CSV without making predictions or writing any assessment records."""
    service = request.app.state.service
    rows = _parse_batch_csv(await request.body(), service)
    return {
        "total_rows": len(rows),
        "valid_rows": sum(row["error"] is None for row in rows),
        "invalid_rows": sum(row["error"] is not None for row in rows),
        "max_rows": BATCH_MAX_ROWS,
        "rows": [
            {
                "row_number": row["row_number"],
                "patient_code": row["patient_code"],
                "valid": row["error"] is None,
                "error": row["error"],
            }
            for row in rows
        ],
    }


@router.post("/predict/batch", tags=["inference"])
async def predict_batch(request: Request) -> dict:
    """Predict valid CSV rows, persist successful assessments, and report row-level errors."""
    service = request.app.state.service
    rows = _parse_batch_csv(await request.body(), service)
    results = []

    for row in rows:
        result_row = {
            "row_number": row["row_number"],
            "patient_code": row["patient_code"],
            "input": row["input"],
        }
        if row["error"] is not None:
            results.append({**result_row, "status": "invalid", "error": row["error"]})
            continue

        try:
            prediction = service.predict(row["features"], explain=False)
        except FeatureValidationError as exc:
            results.append({**result_row, "status": "invalid", "error": str(exc)})
            continue

        prediction_id = request.app.state.storage.save_prediction(
            patient_code=row["patient_code"],
            features=row["features"],
            result=prediction,
        )
        results.append({
            **result_row,
            "status": "predicted",
            "assessment_id": prediction_id,
            "probability": prediction["probability"],
            "predicted_diagnosis": prediction["predicted_diagnosis"],
            "risk_band": prediction["risk_band"],
            "threshold": prediction["threshold"],
            "model_version": prediction["model_version"],
        })

    predicted_rows = sum(row["status"] == "predicted" for row in results)
    return {
        "total_rows": len(results),
        "predicted_rows": predicted_rows,
        "invalid_rows": len(results) - predicted_rows,
        "rows": results,
    }


@router.get("/predictions", tags=["inference"])
def list_predictions(request: Request, limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
                     risk_band: str | None = Query(None, pattern="^(low|moderate|high)$"),
                     patient_code: str | None = Query(None, max_length=64)) -> dict:
    patient_code = patient_code.strip() if patient_code and patient_code.strip() else None
    return request.app.state.storage.list_predictions(
        limit=limit, offset=offset, risk_band=risk_band, patient_code=patient_code
    )


@router.get("/predictions/{prediction_id}", tags=["inference"])
def get_prediction(prediction_id: int, request: Request) -> dict:
    item = request.app.state.storage.get_prediction(prediction_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Prediction not found")
    return item


@router.get("/analytics/summary", tags=["analytics"])
def analytics(request: Request, days: int = Query(14, ge=1, le=90)) -> dict:
    return request.app.state.storage.analytics_summary(days=days)
