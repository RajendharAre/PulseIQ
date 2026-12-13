import numpy as np
import pandas as pd
import pytest

from pulseiq.explain import occlusion_explanation


class LinearProbModel:
    """Deterministic stand-in: probability = sigmoid(w . x). Lets us verify explanations exactly."""

    def __init__(self, weights):
        self.w = np.asarray(weights, dtype=float)

    def predict_proba(self, X):
        z = np.asarray(X, dtype=float) @ self.w
        p = 1 / (1 + np.exp(-z))
        return np.column_stack([1 - p, p])


@pytest.fixture()
def setup():
    cols = ["a", "b", "c"]
    model = LinearProbModel([2.0, -1.0, 0.0])
    row = pd.DataFrame([[1.0, 3.0, 5.0]], columns=cols)
    baseline = pd.Series({"a": 0.0, "b": 0.0, "c": 0.0})
    return model, row, baseline


def test_contribution_sign_matches_weight_direction(setup):
    model, row, baseline = setup
    out = occlusion_explanation(model, row, baseline, top_k=3)
    by_feat = {d["feature"]: d for d in out["top_features"]}
    assert by_feat["a"]["direction"] == "increases_risk"
    assert by_feat["b"]["direction"] == "decreases_risk"
    assert by_feat["c"]["contribution"] == pytest.approx(0.0, abs=1e-12)


def test_ranking_is_by_absolute_contribution(setup):
    model, row, baseline = setup
    out = occlusion_explanation(model, row, baseline, top_k=3)
    mags = [abs(d["contribution"]) for d in out["top_features"]]
    assert mags == sorted(mags, reverse=True)


def test_feature_equal_to_baseline_has_zero_effect(setup):
    model, row, _ = setup
    baseline = pd.Series({"a": 1.0, "b": 3.0, "c": 5.0})  # equal to the row values
    out = occlusion_explanation(model, row, baseline, top_k=3)
    assert all(abs(d["contribution"]) < 1e-12 for d in out["top_features"])
