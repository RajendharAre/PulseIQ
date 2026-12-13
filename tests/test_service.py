import pytest

from pulseiq.service import FeatureValidationError


def test_predict_returns_probability_and_band(service, sample_features):
    out = service.predict(sample_features, explain=False)
    assert 0.0 <= out["probability"] <= 1.0
    assert out["risk_band"] in {"low", "moderate", "high"}
    assert out["predicted_diagnosis"] in {"malignant", "benign"}


def test_explanation_has_ten_ranked_features(service, sample_features):
    out = service.predict(sample_features, explain=True, top_k=10)
    assert len(out["explanation"]["top_features"]) == 10


def test_missing_feature_raises(service, sample_features):
    bad = dict(sample_features)
    bad.pop("mean radius")
    with pytest.raises(FeatureValidationError, match="mean radius"):
        service.validate(bad)


def test_unknown_feature_raises(service, sample_features):
    bad = {**sample_features, "patient_name": 1.0}
    with pytest.raises(FeatureValidationError, match="Unknown"):
        service.validate(bad)


@pytest.mark.parametrize("value", [-1.0, float("nan"), float("inf")])
def test_invalid_values_raise(service, sample_features, value):
    bad = {**sample_features, "mean radius": value}
    with pytest.raises(FeatureValidationError):
        service.validate(bad)
