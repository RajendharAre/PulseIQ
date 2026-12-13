"""Evaluation utilities: discrimination, calibration, and threshold selection."""
from __future__ import annotations

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

METRIC_NAMES = (
    "roc_auc", "pr_auc", "brier", "ece", "accuracy",
    "precision", "recall", "specificity", "f1",
)


def expected_calibration_error(y_true, proba, n_bins: int = 10) -> float:
    """Mean absolute gap between predicted probability and observed frequency, weighted by bin size."""
    y_true = np.asarray(y_true)
    proba = np.asarray(proba)
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        mask = (proba >= lo) & (proba < hi) if hi < 1.0 else (proba >= lo) & (proba <= hi)
        if mask.any():
            ece += mask.mean() * abs(proba[mask].mean() - y_true[mask].mean())
    return float(ece)


def summarize(y_true, proba, threshold: float) -> dict:
    """Full metric card for one set of probabilities at one decision threshold."""
    y_true = np.asarray(y_true)
    pred = (np.asarray(proba) >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, pred, labels=[0, 1]).ravel()
    return {
        "roc_auc": float(roc_auc_score(y_true, proba)),
        "pr_auc": float(average_precision_score(y_true, proba)),
        "brier": float(brier_score_loss(y_true, proba)),
        "ece": expected_calibration_error(y_true, proba),
        "threshold": float(threshold),
        "accuracy": float(accuracy_score(y_true, pred)),
        "precision": float(precision_score(y_true, pred, zero_division=0)),
        "recall": float(recall_score(y_true, pred, zero_division=0)),
        "specificity": float(tn / (tn + fp)) if (tn + fp) else 0.0,
        "f1": float(f1_score(y_true, pred, zero_division=0)),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def bootstrap_confidence_intervals(
    y_true,
    proba,
    threshold: float,
    n_resamples: int = 1000,
    random_state: int = 42,
) -> dict[str, dict[str, float]]:
    """Return stratified percentile 95% CIs for the metrics returned by ``summarize``."""
    y_true = np.asarray(y_true)
    proba = np.asarray(proba, dtype=float)
    if y_true.ndim != 1 or proba.ndim != 1 or len(y_true) != len(proba):
        raise ValueError("y_true and proba must be one-dimensional arrays of equal length.")
    if set(np.unique(y_true)) != {0, 1}:
        raise ValueError("Both binary classes must be present to compute confidence intervals.")
    if n_resamples < 1:
        raise ValueError("n_resamples must be at least 1.")

    class_indices = [np.flatnonzero(y_true == label) for label in (0, 1)]
    rng = np.random.default_rng(random_state)
    samples = {name: np.empty(n_resamples, dtype=float) for name in METRIC_NAMES}
    for sample_index in range(n_resamples):
        indices = np.concatenate([
            rng.choice(indices, size=len(indices), replace=True)
            for indices in class_indices
        ])
        rng.shuffle(indices)
        metrics = summarize(y_true[indices], proba[indices], threshold)
        for name in METRIC_NAMES:
            samples[name][sample_index] = metrics[name]

    return {
        name: {
            "lower": float(np.quantile(values, 0.025)),
            "upper": float(np.quantile(values, 0.975)),
        }
        for name, values in samples.items()
    }


def threshold_sweep(y_true, proba, grid=None) -> list[dict]:
    """Precision / recall / F1 across a grid of thresholds (used for the dashboard chart)."""
    grid = np.linspace(0.01, 0.99, 99) if grid is None else grid
    y_true = np.asarray(y_true)
    rows = []
    for t in grid:
        pred = (proba >= t).astype(int)
        rows.append({
            "threshold": round(float(t), 3),
            "precision": float(precision_score(y_true, pred, zero_division=0)),
            "recall": float(recall_score(y_true, pred, zero_division=0)),
            "f1": float(f1_score(y_true, pred, zero_division=0)),
        })
    return rows


def select_threshold(y_true, proba, target_recall: float) -> dict:
    """Pick the decision threshold on out-of-fold probabilities.

    Strategy: among thresholds whose recall meets ``target_recall``, choose the one with the
    highest precision (ties broken toward the higher threshold, i.e. fewer false alarms).
    If no threshold reaches the target, fall back to the threshold with the highest recall.
    """
    sweep = threshold_sweep(y_true, proba)
    feasible = [r for r in sweep if r["recall"] >= target_recall]
    if feasible:
        best = max(feasible, key=lambda r: (r["precision"], r["threshold"]))
        strategy = "max_precision_subject_to_recall"
    else:
        best = max(sweep, key=lambda r: (r["recall"], -r["threshold"]))
        strategy = "fallback_max_recall"
    return {
        "threshold": best["threshold"],
        "strategy": strategy,
        "target_recall": target_recall,
        "oof_at_threshold": best,
        "sweep": sweep,
    }


def risk_band(probability: float, threshold: float, low_upper: float) -> str:
    """Translate a calibrated probability into a clinician-facing band."""
    if probability >= threshold:
        return "high"
    if probability < low_upper:
        return "low"
    return "moderate"
