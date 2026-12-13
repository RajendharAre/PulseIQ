"""Train, calibrate, threshold and evaluate the PulseIQ risk model.

Run:  python -m pulseiq.train

Pipeline
  1. Stratified 80/20 split (the test set is touched exactly once, for the final report).
  2. Nested stratified CV tunes and compares four model families on the training split.
  3. The best family (by nested CV ROC-AUC) is wrapped in sigmoid (Platt) calibration.
  4. Out-of-fold calibrated probabilities on the training set choose a recall-oriented threshold.
  5. The calibrated model is refit on the full training set and evaluated on the held-out test set.
  6. Permutation importance is computed on the held-out test set.

Artifacts written to ``artifacts/``:
  model.joblib        calibrated model + threshold + feature order
  metrics.json        CV comparison, test metrics, reliability curves, threshold sweep
  feature_stats.json  per-feature min/max/mean/median from the training split
  importance.json     permutation importance (global explanation)
"""
from __future__ import annotations

import json
import logging
import time
import warnings
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
from scipy.optimize import OptimizeWarning
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.inspection import permutation_importance
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_predict, train_test_split

from . import config
from .data import dataset_summary, load_dataset
from .metrics import METRIC_NAMES, bootstrap_confidence_intervals, select_threshold, summarize
from .models import HYPERPARAMETER_GRIDS, build_candidates

log = logging.getLogger("pulseiq.train")
warnings.filterwarnings("ignore", category=OptimizeWarning)  # scipy/sklearn solver-option noise

def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(f"Not serialisable: {type(o)}")


def _nested_cv_comparison(X, y, seed: int) -> tuple[dict, dict]:
    """Tune each candidate inside outer folds and estimate metrics on untouched fold rows."""
    outer_cv = StratifiedKFold(n_splits=config.CV_FOLDS, shuffle=True, random_state=seed)
    candidates = build_candidates(seed)
    predictions = {name: np.empty(len(y), dtype=float) for name in candidates}
    fold_metrics = {name: [] for name in candidates}
    best_params = {name: [] for name in candidates}
    selected_predictions = np.empty(len(y), dtype=float)
    selected_families = []

    for fold, (train_indices, validation_indices) in enumerate(outer_cv.split(X, y)):
        inner_cv = StratifiedKFold(
            n_splits=config.NESTED_INNER_FOLDS,
            shuffle=True,
            random_state=seed + fold,
        )
        searches = {}
        for name in candidates:
            search = GridSearchCV(
                estimator=candidates[name],
                param_grid=HYPERPARAMETER_GRIDS[name],
                scoring="roc_auc",
                cv=inner_cv,
                n_jobs=1,
                refit=True,
            )
            search.fit(X.iloc[train_indices], y.iloc[train_indices])
            probabilities = search.predict_proba(X.iloc[validation_indices])[:, 1]
            predictions[name][validation_indices] = probabilities
            fold_metrics[name].append(
                summarize(y.iloc[validation_indices], probabilities, threshold=0.5)
            )
            best_params[name].append(search.best_params_)
            searches[name] = search

        selected_name = max(searches, key=lambda name: searches[name].best_score_)
        selected_families.append(selected_name)
        selected_predictions[validation_indices] = searches[selected_name].predict_proba(
            X.iloc[validation_indices]
        )[:, 1]

    comparison = {}
    for name in candidates:
        pooled = summarize(y, predictions[name], threshold=0.5)
        intervals = bootstrap_confidence_intervals(
            y,
            predictions[name],
            threshold=0.5,
            n_resamples=config.METRIC_BOOTSTRAP_REPEATS,
            random_state=seed,
        )
        comparison[name] = {
            metric: {
                "mean": float(pooled[metric]),
                "std": float(np.std([fold[metric] for fold in fold_metrics[name]], ddof=1)),
                "ci_95": intervals[metric],
            }
            for metric in METRIC_NAMES
        }

    selected_outer_metrics = summarize(y, selected_predictions, threshold=0.5)
    selected_outer_intervals = bootstrap_confidence_intervals(
        y,
        selected_predictions,
        threshold=0.5,
        n_resamples=config.METRIC_BOOTSTRAP_REPEATS,
        random_state=seed,
    )
    metadata = {
        "outer_folds": config.CV_FOLDS,
        "inner_folds": config.NESTED_INNER_FOLDS,
        "selection_metric": "roc_auc",
        "confidence_interval_method": "stratified percentile bootstrap of outer-fold predictions",
        "bootstrap_repeats": config.METRIC_BOOTSTRAP_REPEATS,
        "best_params_by_outer_fold": best_params,
        "selected_family_by_outer_fold": selected_families,
        "selected_procedure_outer_metrics": {
            metric: {
                "estimate": float(selected_outer_metrics[metric]),
                "ci_95": selected_outer_intervals[metric],
            }
            for metric in METRIC_NAMES
        },
    }
    return comparison, metadata


def run_training(artifact_dir: Path | str | None = None, data_path: Path | str | None = None,
                 seed: int | None = None, target_recall: float | None = None) -> dict:
    artifact_dir = Path(artifact_dir or config.ARTIFACT_DIR)
    artifact_dir.mkdir(parents=True, exist_ok=True)
    seed = config.RANDOM_STATE if seed is None else seed
    target_recall = config.TARGET_RECALL if target_recall is None else target_recall
    started = time.time()

    X, y = load_dataset(data_path)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=config.TEST_SIZE, stratify=y, random_state=seed)
    cv = StratifiedKFold(n_splits=config.CV_FOLDS, shuffle=True, random_state=seed)
    log.info("Train=%d Test=%d Features=%d", len(X_train), len(X_test), X.shape[1])

    # 1) Tune each family within inner folds and estimate performance on outer folds.
    cv_results, nested_cv = _nested_cv_comparison(X_train, y_train, seed)
    for name, result in cv_results.items():
        log.info("%-20s nested ROC-AUC %.4f (95%% CI %.4f-%.4f)", name,
                 result["roc_auc"]["mean"], result["roc_auc"]["ci_95"]["lower"],
                 result["roc_auc"]["ci_95"]["upper"])

    # Select both family and hyperparameters using only inner CV on all training rows.
    final_searches = {}
    for name in build_candidates(seed):
        final_searches[name] = GridSearchCV(
            estimator=build_candidates(seed)[name],
            param_grid=HYPERPARAMETER_GRIDS[name],
            scoring="roc_auc",
            cv=StratifiedKFold(
                n_splits=config.NESTED_INNER_FOLDS, shuffle=True, random_state=seed
            ),
            n_jobs=1,
            refit=True,
        ).fit(X_train, y_train)
    best_name = max(final_searches, key=lambda name: final_searches[name].best_score_)
    final_search = final_searches[best_name]
    log.info("Best family by inner-CV ROC-AUC: %s", best_name)

    # Refit the selected family with inner CV on all training rows before calibration.
    final_search = GridSearchCV(
        estimator=build_candidates(seed)[best_name],
        param_grid=HYPERPARAMETER_GRIDS[best_name],
        scoring="roc_auc",
        cv=StratifiedKFold(
            n_splits=config.NESTED_INNER_FOLDS, shuffle=True, random_state=seed
        ),
        n_jobs=1,
        refit=True,
    ).fit(X_train, y_train)
    selected_estimator = final_search.best_estimator_

    def calibrated() -> CalibratedClassifierCV:
        return CalibratedClassifierCV(selected_estimator,
                                      method="sigmoid", cv=config.CALIBRATION_CV)

    # 2) The tuned, uncalibrated estimator is the calibration reference.
    uncal_test_proba = selected_estimator.predict_proba(X_test)[:, 1]

    # 3) Out-of-fold calibrated probabilities on the TRAINING split -> threshold selection.
    oof_proba = cross_val_predict(calibrated(), X_train, y_train, cv=cv, method="predict_proba")[:, 1]
    threshold_info = select_threshold(y_train.values, oof_proba, target_recall)
    threshold = threshold_info["threshold"]
    log.info("Selected threshold %.3f (%s)", threshold, threshold_info["strategy"])

    # 4) Final calibrated model on the full training split, evaluated once on the test split.
    final = calibrated().fit(X_train, y_train)
    cal_test_proba = final.predict_proba(X_test)[:, 1]

    def test_metrics(proba, operating_threshold: float) -> dict:
        result = summarize(y_test, proba, operating_threshold)
        result["confidence_intervals_95"] = bootstrap_confidence_intervals(
            y_test,
            proba,
            threshold=operating_threshold,
            n_resamples=config.METRIC_BOOTSTRAP_REPEATS,
            random_state=seed,
        )
        return result

    test_report = {
        "uncalibrated_at_0.5": test_metrics(uncal_test_proba, 0.5),
        "calibrated_at_threshold": test_metrics(cal_test_proba, threshold),
    }

    def reliability(proba):
        frac_pos, mean_pred = calibration_curve(y_test, proba, n_bins=10, strategy="uniform")
        return {"mean_predicted": mean_pred, "observed_frequency": frac_pos}

    # 5) Global explanation: permutation importance on held-out data.
    perm = permutation_importance(final, X_test, y_test, scoring="roc_auc",
                                  n_repeats=10, random_state=seed, n_jobs=1)
    importance = sorted(
        [{"feature": f, "importance_mean": float(m), "importance_std": float(s)}
         for f, m, s in zip(X.columns, perm.importances_mean, perm.importances_std)],
        key=lambda d: d["importance_mean"], reverse=True)

    stats = {
        col: {
            "min": float(X_train[col].min()),
            "max": float(X_train[col].max()),
            "mean": float(X_train[col].mean()),
            "median": float(X_train[col].median()),
        }
        for col in X.columns
    }

    metrics = {
        "model_version": config.MODEL_VERSION,
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "best_model": best_name,
        "seed": seed,
        "dataset": dataset_summary(X, y),
        "split": {"train_rows": int(len(X_train)), "test_rows": int(len(X_test)),
                  "test_size": config.TEST_SIZE, "cv_folds": config.CV_FOLDS},
        "nested_cv": nested_cv,
        "cv_comparison": cv_results,
        "selected_hyperparameters": final_search.best_params_,
        "threshold": threshold_info,
        "test": test_report,
        "reliability": {"uncalibrated": reliability(uncal_test_proba),
                        "calibrated": reliability(cal_test_proba)},
        "runtime_seconds": round(time.time() - started, 1),
    }

    bundle = {
        "model": final,
        "threshold": threshold,
        "features": list(X.columns),
        "model_name": best_name,
        "model_version": config.MODEL_VERSION,
        "selected_hyperparameters": final_search.best_params_,
    }
    joblib.dump(bundle, artifact_dir / "model.joblib", compress=3)
    (artifact_dir / "metrics.json").write_text(json.dumps(metrics, indent=2, default=_json_default))
    (artifact_dir / "feature_stats.json").write_text(json.dumps(stats, indent=2))
    (artifact_dir / "importance.json").write_text(json.dumps(importance, indent=2))
    log.info("Artifacts written to %s in %.1fs", artifact_dir, metrics["runtime_seconds"])
    return metrics


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    result = run_training()
    t = result["test"]["calibrated_at_threshold"]
    print(json.dumps({"best_model": result["best_model"], "threshold": result["threshold"]["threshold"],
                      "test_roc_auc": round(t["roc_auc"], 4), "test_recall": round(t["recall"], 4),
                      "test_precision": round(t["precision"], 4)}, indent=2))
