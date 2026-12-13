import numpy as np
import pytest

from pulseiq.metrics import (
    bootstrap_confidence_intervals,
    expected_calibration_error,
    risk_band,
    select_threshold,
    summarize,
)


def test_ece_is_zero_for_perfect_probabilities():
    y = np.array([0, 0, 1, 1])
    assert expected_calibration_error(y, y.astype(float)) == pytest.approx(0.0)


def test_ece_detects_overconfidence():
    y = np.array([0, 0, 0, 1])
    overconfident = np.array([0.99, 0.99, 0.99, 0.99])
    assert expected_calibration_error(y, overconfident) > 0.5


def test_summarize_confusion_matrix_consistency():
    y = np.array([1, 1, 0, 0, 1])
    p = np.array([0.9, 0.2, 0.1, 0.7, 0.8])
    m = summarize(y, p, threshold=0.5)
    cm = m["confusion_matrix"]
    assert cm == {"tn": 1, "fp": 1, "fn": 1, "tp": 2}
    assert m["recall"] == pytest.approx(2 / 3)
    assert m["precision"] == pytest.approx(2 / 3)


def test_bootstrap_confidence_intervals_are_repeatable_and_cover_all_metrics():
    y = np.array([0, 0, 0, 1, 1, 1])
    proba = np.array([0.1, 0.2, 0.4, 0.6, 0.8, 0.9])
    first = bootstrap_confidence_intervals(y, proba, threshold=0.5, n_resamples=100, random_state=7)
    second = bootstrap_confidence_intervals(y, proba, threshold=0.5, n_resamples=100, random_state=7)

    assert first == second
    assert set(first) == {
        "roc_auc", "pr_auc", "brier", "ece", "accuracy",
        "precision", "recall", "specificity", "f1",
    }
    assert all(0 <= interval["lower"] <= interval["upper"] <= 1 for interval in first.values())


@pytest.mark.parametrize(
    "y,proba,kwargs",
    [
        ([0, 1], [0.2], {}),
        ([0, 0], [0.2, 0.3], {}),
        ([0, 1], [0.2, 0.8], {"n_resamples": 0}),
    ],
)
def test_bootstrap_confidence_intervals_reject_invalid_inputs(y, proba, kwargs):
    with pytest.raises(ValueError):
        bootstrap_confidence_intervals(y, proba, threshold=0.5, **kwargs)


def test_threshold_meets_recall_target_when_feasible():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 2, 400)
    p = np.clip(0.5 * y + rng.normal(0.25, 0.2, 400), 0, 1)
    info = select_threshold(y, p, target_recall=0.9)
    assert info["strategy"] == "max_precision_subject_to_recall"
    assert info["oof_at_threshold"]["recall"] >= 0.9


def test_threshold_falls_back_when_target_unreachable():
    # Every positive scores below the search grid's lowest threshold (0.01), so no threshold
    # can recover them: recall is 0 everywhere and the function must fall back, not crash.
    y = np.array([1, 1, 1, 0])
    p = np.array([0.001, 0.002, 0.003, 0.9])
    info = select_threshold(y, p, target_recall=0.99)
    assert info["strategy"] == "fallback_max_recall"


@pytest.mark.parametrize("prob,expected", [(0.1, "low"), (0.4, "moderate"), (0.6, "high")])
def test_risk_bands(prob, expected):
    assert risk_band(prob, threshold=0.53, low_upper=0.25) == expected
