"""Central configuration. Every value can be overridden with an environment variable."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

MODEL_VERSION = "1.1.0"
RANDOM_STATE = int(os.getenv("PULSEIQ_SEED", "42"))
TEST_SIZE = float(os.getenv("PULSEIQ_TEST_SIZE", "0.2"))
CV_FOLDS = int(os.getenv("PULSEIQ_CV_FOLDS", "5"))
NESTED_INNER_FOLDS = int(os.getenv("PULSEIQ_NESTED_INNER_FOLDS", "3"))
METRIC_BOOTSTRAP_REPEATS = int(os.getenv("PULSEIQ_METRIC_BOOTSTRAP_REPEATS", "1000"))
CALIBRATION_CV = int(os.getenv("PULSEIQ_CALIBRATION_CV", "3"))
STACK_CV = int(os.getenv("PULSEIQ_STACK_CV", "3"))
RF_TREES = int(os.getenv("PULSEIQ_RF_TREES", "300"))

# Recall-oriented screening: the decision threshold is the highest-precision
# threshold that still catches at least this fraction of true malignancies.
TARGET_RECALL = float(os.getenv("PULSEIQ_TARGET_RECALL", "0.95"))

# Risk bands shown to clinicians. "high" always means "at or above the threshold".
LOW_BAND_UPPER = float(os.getenv("PULSEIQ_LOW_BAND_UPPER", "0.25"))

DATA_PATH = Path(os.getenv("PULSEIQ_DATA_PATH", ROOT / "data" / "wdbc.csv"))
ARTIFACT_DIR = Path(os.getenv("PULSEIQ_ARTIFACT_DIR", ROOT / "artifacts"))
DB_PATH = Path(os.getenv("PULSEIQ_DB_PATH", ROOT / "data" / "pulseiq.db"))

CORS_ORIGINS = [o.strip() for o in os.getenv(
    "PULSEIQ_CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",") if o.strip()]

# Optional shared-secret protection for the API. Leave unset for local development.
API_KEY = os.getenv("PULSEIQ_API_KEY") or None
