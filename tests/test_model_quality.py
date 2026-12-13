"""Quality gates: the shipped model must keep meeting these bars. A failing test blocks a bad retrain."""
import json

import pytest

from pulseiq import config
from pulseiq.metrics import METRIC_NAMES


@pytest.fixture(scope="module")
def metrics():
    return json.loads((config.ARTIFACT_DIR / "metrics.json").read_text())


def test_test_set_discrimination(metrics):
    assert metrics["test"]["calibrated_at_threshold"]["roc_auc"] >= 0.98


def test_recall_target_met_on_held_out_data(metrics):
    # Recall-oriented screening: missing a malignancy is the costly error.
    assert metrics["test"]["calibrated_at_threshold"]["recall"] >= 0.90


def test_threshold_is_a_valid_probability(metrics):
    assert 0.0 < metrics["threshold"]["threshold"] < 1.0


def test_calibration_does_not_degrade_brier(metrics):
    uncal = metrics["test"]["uncalibrated_at_0.5"]["brier"]
    cal = metrics["test"]["calibrated_at_threshold"]["brier"]
    assert cal <= uncal + 0.005


def test_all_candidate_models_were_evaluated(metrics):
    assert set(metrics["cv_comparison"]) == {
        "logistic_regression", "random_forest", "gradient_boosting", "stacking_ensemble"}


def test_nested_cv_and_reported_metric_intervals_are_present(metrics):
    assert metrics["nested_cv"]["outer_folds"] == config.CV_FOLDS
    assert metrics["nested_cv"]["inner_folds"] == config.NESTED_INNER_FOLDS
    assert len(metrics["nested_cv"]["selected_family_by_outer_fold"]) == config.CV_FOLDS
    assert set(metrics["nested_cv"]["selected_procedure_outer_metrics"]) == set(METRIC_NAMES)
    for model_metrics in metrics["cv_comparison"].values():
        for metric in METRIC_NAMES:
            interval = model_metrics[metric]["ci_95"]
            assert interval["lower"] <= interval["upper"]
    for report in metrics["test"].values():
        assert set(report["confidence_intervals_95"]) == set(METRIC_NAMES)


def test_no_test_leakage_in_split(metrics):
    s = metrics["split"]
    assert s["train_rows"] + s["test_rows"] == metrics["dataset"]["n_rows"]
    assert s["test_rows"] == round(metrics["dataset"]["n_rows"] * config.TEST_SIZE) or \
        abs(s["test_rows"] - metrics["dataset"]["n_rows"] * config.TEST_SIZE) <= 1
