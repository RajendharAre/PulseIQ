"""Explainability: per-patient occlusion and global permutation importance.

Occlusion (per patient): replace one feature with the training-set median and measure how
much the predicted probability changes. A positive contribution pushes risk UP.
This is model-agnostic and needs no retraining, so it works for the stacking ensemble too.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def occlusion_explanation(model, row: pd.DataFrame, baseline: pd.Series, top_k: int = 10) -> dict:
    """Explain one prediction. ``row`` must be a single-row DataFrame with model feature names."""
    features = list(row.columns)
    base_p = float(model.predict_proba(row)[:, 1][0])

    # Build all single-feature occlusions in one batch for speed: n rows, one per feature.
    batch = np.repeat(row.values, len(features), axis=0)
    for j, feat in enumerate(features):
        batch[j, j] = float(baseline[feat])
    occluded = model.predict_proba(pd.DataFrame(batch, columns=features))[:, 1]

    contributions = base_p - occluded  # >0 means this feature is raising the risk estimate
    items = [
        {
            "feature": feat,
            "value": float(row.iloc[0][feat]),
            "baseline": float(baseline[feat]),
            "contribution": float(contributions[j]),
            "direction": "increases_risk" if contributions[j] > 0 else "decreases_risk",
        }
        for j, feat in enumerate(features)
    ]
    items.sort(key=lambda d: abs(d["contribution"]), reverse=True)
    return {
        "probability": base_p,
        "baseline_note": "Each feature is replaced with its training-set median to measure its effect.",
        "top_features": items[:top_k],
    }
