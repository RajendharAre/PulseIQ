"""Dataset loading and validation for the Wisconsin Diagnostic Breast Cancer (WDBC) dataset.

The CSV in data/wdbc.csv is the canonical copy used by the project. It is the same
569-row dataset published by UCI (see docs/DATASETS.md). If the file is missing,
it is regenerated from scikit-learn's bundled copy of the same dataset.
"""
from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd

from . import config

log = logging.getLogger(__name__)

TARGET_COL = "diagnosis"
POSITIVE_CLASS = "malignant"  # positive class = the disease we are screening for
EXPECTED_FEATURES = 30


def export_from_sklearn(path: Path) -> Path:
    """Write the bundled WDBC copy from scikit-learn to CSV (offline fallback)."""
    from sklearn.datasets import load_breast_cancer

    bunch = load_breast_cancer(as_frame=True)
    frame = bunch.frame.copy()
    # sklearn encodes malignant=0, benign=1; we store human-readable labels.
    frame[TARGET_COL] = np.where(frame["target"] == 0, "malignant", "benign")
    frame = frame.drop(columns=["target"])
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False)
    log.info("Exported %d rows to %s", len(frame), path)
    return path


def load_dataset(path: Path | str | None = None) -> tuple[pd.DataFrame, pd.Series]:
    """Load features X and binary target y (1 = malignant) with validation."""
    path = Path(path) if path else config.DATA_PATH
    if not path.exists():
        export_from_sklearn(path)

    df = pd.read_csv(path)
    if TARGET_COL not in df.columns:
        raise ValueError(f"Column '{TARGET_COL}' missing from {path}")

    before = len(df)
    df = df.drop_duplicates()
    if len(df) != before:
        log.warning("Dropped %d duplicate rows", before - len(df))

    if df.isna().any().any():
        raise ValueError("Dataset contains missing values; clean the data before training.")

    labels = df[TARGET_COL].astype(str).str.strip().str.lower()
    unknown = set(labels.unique()) - {"malignant", "benign"}
    if unknown:
        raise ValueError(f"Unexpected diagnosis labels: {sorted(unknown)}")

    y = (labels == POSITIVE_CLASS).astype(int)
    X = df.drop(columns=[TARGET_COL]).astype(float)

    if X.shape[1] != EXPECTED_FEATURES:
        raise ValueError(f"Expected {EXPECTED_FEATURES} feature columns, found {X.shape[1]}")
    # Every WDBC measurement is a non-negative size/shape statistic (concavity can legitimately be 0).
    if (X < 0).any().any():
        raise ValueError("WDBC measurements must be non-negative; found negative values.")
    return X, y


def dataset_summary(X: pd.DataFrame, y: pd.Series) -> dict:
    return {
        "n_rows": int(len(X)),
        "n_features": int(X.shape[1]),
        "n_malignant": int(y.sum()),
        "n_benign": int(len(y) - y.sum()),
        "positive_rate": round(float(y.mean()), 4),
    }
