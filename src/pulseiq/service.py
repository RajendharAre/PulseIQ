"""Inference service: loads trained artifacts once and serves predictions with explanations."""
from __future__ import annotations

import json
import logging
import math
from pathlib import Path

import joblib
import pandas as pd

from . import config
from .explain import occlusion_explanation
from .metrics import risk_band

log = logging.getLogger(__name__)


class FeatureValidationError(ValueError):
    """Raised when an input record does not match the model's feature contract."""


class PredictionService:
    def __init__(self, artifact_dir: Path | str):
        artifact_dir = Path(artifact_dir)
        bundle = joblib.load(artifact_dir / "model.joblib")
        self.model = bundle["model"]
        self.threshold: float = float(bundle["threshold"])
        self.features: list[str] = list(bundle["features"])
        self.model_name: str = bundle["model_name"]
        self.model_version: str = bundle["model_version"]
        self.metrics = json.loads((artifact_dir / "metrics.json").read_text())
        self.stats = json.loads((artifact_dir / "feature_stats.json").read_text())
        self.importance = json.loads((artifact_dir / "importance.json").read_text())
        self.baseline = pd.Series({f: self.stats[f]["median"] for f in self.features})
        self.low_upper = config.LOW_BAND_UPPER

    @classmethod
    def load_or_train(cls, artifact_dir: Path | str | None = None) -> "PredictionService":
        artifact_dir = Path(artifact_dir or config.ARTIFACT_DIR)
        if not (artifact_dir / "model.joblib").exists():
            log.warning("No trained model found in %s; training now (about one minute).", artifact_dir)
            from .train import run_training
            run_training(artifact_dir=artifact_dir)
        return cls(artifact_dir)

    # ---- validation -------------------------------------------------------
    def validate(self, payload: dict[str, float]) -> pd.DataFrame:
        missing = [f for f in self.features if f not in payload]
        extra = [k for k in payload if k not in self.features]
        if missing:
            raise FeatureValidationError(f"Missing features: {', '.join(missing)}")
        if extra:
            raise FeatureValidationError(f"Unknown features: {', '.join(extra)}")
        values = {}
        for f in self.features:
            v = payload[f]
            if v is None or not isinstance(v, (int, float)) or not math.isfinite(v):
                raise FeatureValidationError(f"'{f}' must be a finite number")
            if v < 0:
                raise FeatureValidationError(f"'{f}' must be non-negative")
            values[f] = float(v)
        return pd.DataFrame([values], columns=self.features)

    # ---- inference --------------------------------------------------------
    def predict(self, payload: dict[str, float], explain: bool = True, top_k: int = 10) -> dict:
        row = self.validate(payload)
        probability = float(self.model.predict_proba(row)[:, 1][0])
        band = risk_band(probability, self.threshold, self.low_upper)
        result = {
            "probability": round(probability, 6),
            "predicted_label": int(probability >= self.threshold),
            "predicted_diagnosis": "malignant" if probability >= self.threshold else "benign",
            "risk_band": band,
            "threshold": self.threshold,
            "model_name": self.model_name,
            "model_version": self.model_version,
        }
        if explain:
            result["explanation"] = occlusion_explanation(self.model, row, self.baseline, top_k=top_k)
        return result

    # ---- metadata for the UI ---------------------------------------------
    def feature_catalog(self) -> list[dict]:
        return [{"name": f, **self.stats[f]} for f in self.features]

    def model_card(self) -> dict:
        m = self.metrics
        return {
            "model_name": self.model_name,
            "model_version": self.model_version,
            "trained_at": m["trained_at"],
            "seed": m["seed"],
            "threshold": self.threshold,
            "threshold_strategy": m["threshold"]["strategy"],
            "target_recall": m["threshold"]["target_recall"],
            "dataset": m["dataset"],
            "split": m["split"],
            "nested_cv": m["nested_cv"],
            "selected_hyperparameters": m["selected_hyperparameters"],
            "test": m["test"],
            "cv_comparison": m["cv_comparison"],
            "reliability": m["reliability"],
            "threshold_sweep": m["threshold"]["sweep"],
        }
